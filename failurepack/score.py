"""Score hypothesis transcripts against the scenario pack.

    python -m failurepack.score --scenarios failurepack/scenarios/scenarios.jsonl \
        --hyps hyps.jsonl --out scores.json

Hypothesis file: one JSON object per line, {"id": ..., "text": ..., "condition": ...}
where `condition` is optional (default "clean").
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from . import slots as S

DEFAULT_CONDITION = "clean"
BOOTSTRAP_RESAMPLES = 1000


def load_jsonl(path: str | Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise ValueError(f"{path}:{n}: invalid JSON ({e})") from e
    return rows


# --- error rates -----------------------------------------------------------------
def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def _rate(ref: list[str], hyp: list[str]) -> float:
    if not ref:
        return 0.0 if not hyp else 1.0
    return edit_distance(ref, hyp) / len(ref)


def plain_tokens(text: str) -> list[str]:
    """Lower-case, punctuation removed, scripts and spellings left as they are."""
    text = unicodedata.normalize("NFC", text).lower()
    kept = [c if (c.isalnum() or unicodedata.category(c).startswith("M")) else " " for c in text]
    return "".join(kept).split()


def wer(ref: str, hyp: str) -> float:
    """Word error rate over plain tokens: a different spelling or script counts as an error."""
    return _rate(plain_tokens(ref), plain_tokens(hyp))


def mer(ref: str, hyp: str) -> float:
    """Mixed error rate as implemented in this pack (not claimed equal to any other tool's MER).

    Word-level edit distance over `slots.tokenize` tokens: punctuation removed, Devanagari
    variants of known words (number words, months, rupee, baje, haan/nahi ...) mapped to
    one Roman spelling, spelling variants of those words merged, and English number words
    ('fifty') folded onto the Hindi canonical form. Words outside the tables compare
    exactly, so a Devanagari name never equals its Roman spelling. There is no general
    transliteration, so MER only forgives script and spelling differences for words that
    appear in `tables.py`.
    """
    return _rate(S.tokenize(ref), S.tokenize(hyp))


# --- per scenario -----------------------------------------------------------------
def _judge(cands: list[str], key: str) -> dict:
    strict = bool(cands) and cands[0] == key
    lenient = key in cands
    if strict:
        status = "exact"
    elif lenient:
        status = "found_not_first"
    elif cands:
        status = "wrong"
    else:
        status = "missing"
    return {
        "candidates": cands[:5],
        "strict": strict,
        "lenient": lenient,
        "silent_wrong": bool(cands) and not lenient,
        "status": status,
    }


def score_slot(slot: dict, hyp_text: str, tolerant: bool = True) -> dict:
    """Strict fields are always computed from the plain parser; `tolerant_*` fields add the
    spelling-tolerant reading of the same hypothesis."""
    key = S.slot_key(slot)
    result = {"type": slot["type"], "value": slot["value"], **_judge(S.extract_for_slot(slot, hyp_text), key)}
    if tolerant:
        t = _judge(S.extract_for_slot(slot, hyp_text, tolerant=True), key)
        result.update({f"tolerant_{k}": v for k, v in t.items()})
    return result


def score_row(scenario: dict, hyp_text: str, condition: str, tolerant: bool = True) -> dict:
    slot_results = [score_slot(s, hyp_text, tolerant) for s in scenario["slots"]]
    extra = {}
    if tolerant:
        extra = {
            "tolerant_critical_fail": not all(s["tolerant_strict"] for s in slot_results),
            "conversions": [list(c) for c in S.tolerant_conversions(hyp_text)],
        }
    return {
        "id": scenario["id"],
        "category": scenario["category"],
        "difficulty": scenario["difficulty"],
        "condition": condition,
        "ref": scenario["text"],
        "hyp": hyp_text,
        "wer": wer(scenario["text"], hyp_text),
        "mer": mer(scenario["text"], hyp_text),
        "slots": slot_results,
        "critical_fail": not all(s["strict"] for s in slot_results),
        **extra,
    }


# --- aggregation --------------------------------------------------------------------
def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def aggregate(rows: list[dict]) -> dict:
    slots = [s for r in rows for s in r["slots"]]
    n_slots = len(slots)

    def frac(key: str) -> float:
        return sum(1 for s in slots if s[key]) / n_slots if n_slots else 0.0

    out = {
        "n_scenarios": len(rows),
        "n_slots": n_slots,
        "strict_acc": frac("strict"),
        "lenient_acc": frac("lenient"),
        "silent_wrong_rate": frac("silent_wrong"),
        "critical_fail_rate": _mean([float(r["critical_fail"]) for r in rows]),
        "mean_wer": _mean([r["wer"] for r in rows]),
        "mean_mer": _mean([r["mer"] for r in rows]),
    }
    if slots and "tolerant_strict" in slots[0]:
        out.update(
            {
                "tolerant_acc": frac("tolerant_strict"),
                "tolerant_lenient_acc": frac("tolerant_lenient"),
                "tolerant_silent_wrong_rate": frac("tolerant_silent_wrong"),
                "tolerant_critical_fail_rate": _mean([float(r["tolerant_critical_fail"]) for r in rows]),
            }
        )
    return out


def bootstrap_ci(
    rows: list[dict], seed: int = 0, resamples: int = BOOTSTRAP_RESAMPLES, key: str = "strict"
) -> list[float]:
    """95% percentile bootstrap CI of slot accuracy (`key` = "strict" or "tolerant_strict"),
    resampling scenarios."""
    if not rows:
        return [0.0, 0.0]
    pairs = [(sum(s[key] for s in r["slots"]), len(r["slots"])) for r in rows]
    rng = random.Random(seed)
    stats = []
    for _ in range(resamples):
        sample = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        total = sum(n for _, n in sample)
        stats.append(sum(h for h, _ in sample) / total if total else 0.0)
    stats.sort()
    return [stats[int(0.025 * resamples)], stats[min(resamples - 1, int(0.975 * resamples))]]


def _add_cis(agg: dict, rows: list[dict], seed: int) -> None:
    agg["strict_ci"] = bootstrap_ci(rows, seed)
    if "tolerant_acc" in agg:
        agg["tolerant_ci"] = bootstrap_ci(rows, seed, key="tolerant_strict")


def _group(rows: list[dict], key: str, seed: int, ci: bool) -> dict:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[str(r[key])].append(r)
    out = {}
    for name in sorted(groups):
        agg = aggregate(groups[name])
        if ci:
            _add_cis(agg, groups[name], seed)
        out[name] = agg
    return out


def aggregate_all(rows: list[dict], seed: int = 0) -> dict:
    overall = aggregate(rows)
    _add_cis(overall, rows, seed)
    return {
        "overall": overall,
        "by_category": _group(rows, "category", seed, ci=True),
        "by_difficulty": _group(rows, "difficulty", seed, ci=False),
        "by_condition": _group(rows, "condition", seed, ci=False),
    }


# --- run ---------------------------------------------------------------------------
def run(scenarios: list[dict], hyps: list[dict], seed: int = 0, tolerant: bool = True) -> dict:
    by_id = {s["id"]: s for s in scenarios}
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    unknown: list[str] = []
    for h in hyps:
        sid = h.get("id")
        if sid not in by_id:
            unknown.append(str(sid))
            continue
        cond = h.get("condition") or DEFAULT_CONDITION
        if (sid, cond) in seen:
            raise ValueError(f"duplicate hypothesis for id={sid} condition={cond}")
        seen.add((sid, cond))
        rows.append(score_row(by_id[sid], h.get("text", ""), cond, tolerant))
    scored = {r["id"] for r in rows}
    return {
        "meta": {
            "n_scenarios_in_pack": len(scenarios),
            "n_scored_rows": len(rows),
            "missing_ids": sorted(set(by_id) - scored),
            "unknown_hyp_ids": unknown,
            "tolerant": tolerant,
            "bootstrap": {"resamples": BOOTSTRAP_RESAMPLES, "seed": seed, "unit": "scenario"},
        },
        "rows": rows,
        "aggregate": aggregate_all(rows, seed),
    }


def format_summary(result: dict) -> str:
    def pct(x: float) -> str:
        return f"{100 * x:5.1f}%"

    lines = []
    meta = result["meta"]
    lines.append(
        f"scored {meta['n_scored_rows']} hypotheses for "
        f"{meta['n_scenarios_in_pack'] - len(meta['missing_ids'])} of {meta['n_scenarios_in_pack']} scenarios"
    )
    if meta["missing_ids"]:
        lines.append(f"  no hypothesis for {len(meta['missing_ids'])} scenarios (not scored)")
    if meta["unknown_hyp_ids"]:
        lines.append(f"  ignored {len(meta['unknown_hyp_ids'])} hypotheses with unknown ids")
    agg = result["aggregate"]
    tol = "tolerant_acc" in agg["overall"]
    header = f"{'group':<26}{'scen':>5}{'slots':>6}{'strict':>8}{'lenient':>8}{'silent':>8}{'crit':>8}{'WER':>8}{'MER':>8}"
    if tol:
        header += f"{'tol':>8}{'tolsil':>8}"
    header += "  strict 95% CI"
    lines.append(header)
    lines.append("-" * len(header))

    def line(name: str, a: dict) -> str:
        ci = a.get("strict_ci")
        ci_s = f"[{100 * ci[0]:.0f}%, {100 * ci[1]:.0f}%]" if ci else ""
        tol_s = f"{pct(a['tolerant_acc']):>8}{pct(a['tolerant_silent_wrong_rate']):>8}" if tol else ""
        return (
            f"{name:<26}{a['n_scenarios']:>5}{a['n_slots']:>6}{pct(a['strict_acc']):>8}"
            f"{pct(a['lenient_acc']):>8}{pct(a['silent_wrong_rate']):>8}{pct(a['critical_fail_rate']):>8}"
            f"{pct(a['mean_wer']):>8}{pct(a['mean_mer']):>8}{tol_s}  {ci_s}"
        )

    lines.append(line("OVERALL", agg["overall"]))
    for title, key in (("category", "by_category"), ("difficulty", "by_difficulty"), ("condition", "by_condition")):
        lines.append(f"-- by {title}")
        for name, a in agg[key].items():
            lines.append(line(name, a))
    lines.append("strict = first candidate equals stored value; lenient = value among candidates;")
    lines.append("silent = a different value of the same slot type, none matching; crit = scenarios with any non-strict slot.")
    if tol:
        lines.append("tol / tolsil = strict accuracy / silent-wrong rate when misspelt number-like words are mapped to")
        lines.append("table words (spelling-tolerant mode). Upper bound on readability, not a replacement for strict.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score hypotheses against the Hinglish failure pack.")
    p.add_argument("--scenarios", required=True)
    p.add_argument("--hyps", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--no-tolerant", action="store_true", help="skip the spelling-tolerant scoring pass")
    args = p.parse_args(argv)
    result = run(load_jsonl(args.scenarios), load_jsonl(args.hyps), args.seed, tolerant=not args.no_tolerant)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(format_summary(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
