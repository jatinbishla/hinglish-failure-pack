"""Write FAILURES.md from a scores.json produced by `failurepack.score`.

    python -m failurepack.report --scores scores.json --out FAILURES.md

Failures are tagged by rules over (stored slot, hypothesis candidates, hypothesis text).
Each failed slot gets exactly one tag; the first matching rule wins.
"""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from collections import defaultdict
from pathlib import Path

from . import slots as S
from . import tables as T

PATTERNS = {
    "correction_ignored": "Self-correction not honoured: the hypothesis keeps the value the speaker retracted.",
    "amount_scale_error": "Right digits, wrong scale (e.g. 150 vs 1500, 2.5 lakh vs 25000).",
    "fraction_word_misread": "dedh / dhai / saadhe / sava / paune amount came out as a different value.",
    "amount_wrong_value": "Amount present but a different value (not a pure scale or fraction slip).",
    "double_triple_not_expanded": "'double' / 'triple' digits lost or collapsed, so the digit string is too short.",
    "digit_drop": "One or more spoken digits or characters missing.",
    "digit_insertion": "Extra digits or characters inserted.",
    "digit_substitution": "Same length, one or more digits replaced.",
    "letter_confusion": "Same length, one or more spelled letters replaced (B/D/E/P/T/C style).",
    "digit_sequence_wrong": "Digit string differs in a way that is not a plain drop, insertion or substitution.",
    "am_pm_flip": "Right clock time, wrong half of the day.",
    "time_half_hour_error": "saadhe / paune / sava / dedh / dhai time with the wrong minutes.",
    "time_wrong": "Time present but a different hour or minute.",
    "date_day_wrong": "Right month, wrong day number.",
    "date_month_wrong": "Right day number, wrong month.",
    "date_wrong": "Day and month both differ.",
    "weekday_wrong": "A different weekday was heard.",
    "negation_flipped": "Yes heard as no or no as yes (negation or tag word mishandled).",
    "name_misspelt": "Name heard with a spelling variant that is not a known alias.",
    "name_replaced": "A different known name was heard instead.",
    "name_dropped": "Name not found in the hypothesis.",
    "switch_point_slot_dropped": "Slot missing in a code-switch sentence, at or near the language switch.",
}

# Generic tags: `<type>_missing` (no candidate found) and `<type>_wrong` (fallback), one per slot type.
for _kind in S.SLOT_TYPES:
    PATTERNS.setdefault(f"{_kind}_missing", f"No {_kind} value found in the hypothesis at all.")
    PATTERNS.setdefault(f"{_kind}_wrong", f"A {_kind} value was found but it differs from the stored one.")

_FRACTION_WORDS =set(T.FRACTION_PREFIX_DELTA) | set(T.FIXED_FRACTION)


def _subsequence(short: str, long: str) -> bool:
    it = iter(long)
    return all(ch in it for ch in short)


def _digit_pattern(row: dict, slot: dict) -> str:
    ref = str(slot["value"]).upper()
    is_code = slot["type"] == "code"
    hyp_runs = S.char_runs(row["hyp"], letters=is_code)
    if slot["candidates"]:
        hyp = slot["candidates"][0]
    elif hyp_runs:
        hyp = max(hyp_runs, key=lambda r: difflib.SequenceMatcher(None, r, ref).ratio())
    else:
        return "switch_point_slot_dropped" if row["category"] == "code-switch" else f"{slot['type']}_missing"
    spoken = S.tokenize(row["ref"])
    if ("double" in spoken or "triple" in spoken) and len(hyp) < len(ref):
        return "double_triple_not_expanded"
    if len(hyp) < len(ref) and _subsequence(hyp, ref):
        return "digit_drop"
    if len(hyp) > len(ref) and _subsequence(ref, hyp):
        return "digit_insertion"
    if len(hyp) == len(ref):
        wrong = [r for r, h in zip(ref, hyp) if r != h]
        return "letter_confusion" if any(c.isalpha() for c in wrong) else "digit_substitution"
    return "digit_sequence_wrong"


def _scale_error(ref: int, hyp: int) -> bool:
    return ref != hyp and str(ref).rstrip("0") == str(hyp).rstrip("0")


def _correction_ignored(row: dict, slot: dict) -> bool:
    toks = S.tokenize(row["ref"])
    start = S._final_segment_start(toks)
    if not start or not slot["candidates"]:
        return False
    retracted = set(S.extract(" ".join(toks[:start]), slot["type"])) - {str(slot["value"])}
    return slot["candidates"][0] in retracted


def tag_failure(row: dict, slot: dict) -> str | None:
    """Pattern tag for a non-strict slot result, None if the slot was exact."""
    if slot["strict"]:
        return None
    kind, value, cands = slot["type"], str(slot["value"]), slot["candidates"]
    if kind in ("amount", "time", "correction") and _correction_ignored(row, slot):
        return "correction_ignored"
    if not cands and kind in ("phone", "otp", "code"):
        return _digit_pattern(row, slot)
    if not cands and kind != "name":
        return "switch_point_slot_dropped" if row["category"] == "code-switch" else f"{kind}_missing"
    first = cands[0] if cands else ""
    if kind == "amount":
        if _scale_error(int(value), int(first)):
            return "amount_scale_error"
        if _FRACTION_WORDS & set(S.tokenize(row["ref"])):
            return "fraction_word_misread"
        return "amount_wrong_value"
    if kind in ("phone", "otp", "code"):
        return _digit_pattern(row, slot)
    if kind == "time":
        rh, rm = (int(x) for x in value.split(":"))
        hh, hm = (int(x) for x in first.split(":"))
        if rm == hm and (rh - hh) % 12 == 0:
            return "am_pm_flip"
        if rm != hm and _FRACTION_WORDS & set(S.tokenize(row["ref"])):
            return "time_half_hour_error"
        return "time_wrong"
    if kind == "date":
        same_day, same_month = value[:2] == first[:2], value[3:] == first[3:]
        return "date_day_wrong" if same_month else "date_month_wrong" if same_day else "date_wrong"
    if kind == "weekday":
        return "weekday_wrong"
    if kind == "confirm":
        return "negation_flipped"
    if kind == "name":
        return _name_pattern(row, value, cands)
    return f"{kind}_wrong"


def _name_pattern(row: dict, value: str, cands: list[str]) -> str:
    hyp_toks = S.tokenize(row["hyp"])
    for ref_tok in S.tokenize(value):
        if ref_tok in hyp_toks:
            continue
        if any(difflib.SequenceMatcher(None, ref_tok, h).ratio() >= 0.7 for h in hyp_toks):
            return "name_misspelt"
    if cands:
        return "name_replaced"
    if row["category"] == "code-switch":
        return "switch_point_slot_dropped"
    return "name_dropped"


def collect_failures(rows: list[dict]) -> dict[str, list[tuple[dict, dict]]]:
    out: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
    for row in rows:
        for slot in row["slots"]:
            tag = tag_failure(row, slot)
            if tag:
                out[tag].append((row, slot))
    return out


# --- markdown ----------------------------------------------------------------------
def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def _cell(text: str, limit: int = 90) -> str:
    text = text.replace("|", "/").replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _table(header: list[str], body: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in body]
    return lines


def _agg_rows(groups: dict, with_ci: bool) -> list[list[str]]:
    rows = []
    for name, a in groups.items():
        r = [name, str(a["n_scenarios"]), str(a["n_slots"]), _pct(a["strict_acc"])]
        if "tolerant_acc" in a:
            r.append(_pct(a["tolerant_acc"]))
        r += [_pct(a["lenient_acc"]), _pct(a["silent_wrong_rate"])]
        if "tolerant_acc" in a:
            r.append(_pct(a["tolerant_silent_wrong_rate"]))
        r += [_pct(a["critical_fail_rate"]), _pct(a["mean_wer"])]
        if with_ci:
            lo, hi = a["strict_ci"]
            r.append(f"{100 * lo:.0f}–{100 * hi:.0f}%")
        rows.append(r)
    return rows


def _header(has_tolerant: bool) -> list[str]:
    cols = ["scenarios", "slots", "strict"]
    if has_tolerant:
        cols.append("tolerant strict")
    cols += ["lenient", "silent wrong"]
    if has_tolerant:
        cols.append("tolerant silent wrong")
    return cols + ["critical fail", "WER"]


def _shorten(pairs: list[list[str]]) -> str:
    return ", ".join(f"{a} → {b}" for a, b in pairs) or "(none)"


def tolerance_audit(rows: list[dict]) -> dict[str, list[tuple[dict, dict]]]:
    """Slots whose reading changed under tolerant mode, so nothing is hidden."""
    audit: dict[str, list[tuple[dict, dict]]] = {"rescued": [], "missing_to_wrong": [], "made_worse": []}
    for row in rows:
        for s in row["slots"]:
            if "tolerant_strict" not in s:
                continue
            if not s["strict"] and s["tolerant_strict"]:
                audit["rescued"].append((row, s))
            if s["status"] == "missing" and s["tolerant_status"] == "wrong":
                audit["missing_to_wrong"].append((row, s))
            if s["strict"] and not s["tolerant_strict"]:
                audit["made_worse"].append((row, s))
    return audit


def _audit_lines(rows: list[dict], limit: int = 40) -> list[str]:
    audit = tolerance_audit(rows)
    lines = ["## Tolerance audit", "",
             "Spelling-tolerant mode maps a misspelt number-like word to a table word when it is a unique, close "
             "phonetic match (see README). Strict numbers above are untouched. Every slot whose reading changed is listed here.", ""]
    titles = {
        "rescued": "Rescued: not strict, strict under tolerance",
        "missing_to_wrong": "Missing turned into a wrong value by tolerance",
        "made_worse": "Strict before, not strict under tolerance",
    }
    for key, title in titles.items():
        items = audit[key]
        lines += [f"### {title} ({len(items)})", ""]
        if not items:
            lines += ["None.", ""]
            continue
        body = []
        for row, s in items[:limit]:
            found = ", ".join(s["tolerant_candidates"]) or "nothing"
            body.append([row["id"], row["condition"], s["type"], f"`{s['value']}`", found,
                         _cell(_shorten(row.get("conversions", [])), 80), _cell(row["hyp"], 60)])
        lines += _table(["id", "condition", "slot", "expected", "tolerant found", "heard → table word", "hypothesis"], body)
        if len(items) > limit:
            lines.append(f"\n… and {len(items) - limit} more.")
        lines.append("")
    return lines


def _worst(rows: list[dict], n: int = 10) -> list[dict]:
    def key(r: dict):
        failed = sum(not s["strict"] for s in r["slots"])
        silent = sum(s["silent_wrong"] for s in r["slots"])
        return (-failed, -silent, -r["wer"], r["id"], r["condition"])

    return sorted((r for r in rows if r["critical_fail"]), key=key)[:n]


def build_report(scores: dict) -> str:
    rows, agg = scores["rows"], scores["aggregate"]
    ov = agg["overall"]
    lines = ["# Failure report", ""]
    lines.append(
        f"{ov['n_scenarios']} scored hypotheses, {ov['n_slots']} slots. Strict slot accuracy {_pct(ov['strict_acc'])} "
        f"(95% CI {100 * ov['strict_ci'][0]:.0f}–{100 * ov['strict_ci'][1]:.0f}%), "
        f"silent-wrong rate {_pct(ov['silent_wrong_rate'])}, mean WER {_pct(ov['mean_wer'])}."
    )
    lines += ["", "This is a probe, not a leaderboard. Confidence intervals come from a seeded bootstrap over scenarios "
              "and are wide at this sample size. Pattern tags are rule-based guesses from the candidates the parser found.", ""]
    has_tol = "tolerant_acc" in ov
    if has_tol:
        lines.insert(3, "")
        lines.insert(
            4,
            f"Spelling-tolerant mode (misspelt number-like words mapped to table words): strict accuracy "
            f"{_pct(ov['tolerant_acc'])}, silent-wrong rate {_pct(ov['tolerant_silent_wrong_rate'])}. "
            "This is an upper bound that trades strictness for readability; the strict figures are the primary ones.",
        )
    header = _header(has_tol)
    lines += ["## By category", ""]
    lines += _table(["category"] + header + ["strict 95% CI"], _agg_rows(agg["by_category"], True))
    if len(agg["by_condition"]) > 1:
        lines += ["", "## By condition", ""]
        lines += _table(["condition"] + header, _agg_rows(agg["by_condition"], False))

    lines += ["", "## Ten worst scenarios", ""]
    worst = _worst(rows)
    if not worst:
        lines.append("No failing scenarios.")
    for r in worst:
        lines.append(f"### {r['id']} ({r['category']}, difficulty {r['difficulty']}, {r['condition']})")
        lines.append(f"- reference: {r['ref']}")
        lines.append(f"- hypothesis: {r['hyp']}")
        for s in r["slots"]:
            if not s["strict"]:
                found = ", ".join(s["candidates"]) or "nothing"
                lines.append(f"- {s['type']} expected `{s['value']}`, found {found} → `{tag_failure(r, s)}`")
        lines.append("")

    failures = collect_failures(rows)
    lines += ["## What broke", ""]
    if not failures:
        lines.append("No slot failures.")
    else:
        total = sum(len(v) for v in failures.values())
        body = [[f"`{tag}`", str(len(v)), _pct(len(v) / total), PATTERNS.get(tag, tag.replace("_", " "))]
                for tag, v in sorted(failures.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
        lines += _table(["pattern", "count", "share", "meaning"], body)
        lines.append("")
        for tag, items in sorted(failures.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            lines.append(f"### {tag}")
            for r, s in items[:3]:
                found = ", ".join(s["candidates"]) or "nothing"
                lines.append(f"- {r['id']}: expected `{s['value']}`, found {found}. heard: {_cell(r['hyp'])}")
            lines.append("")
    if has_tol:
        lines += _audit_lines(rows)
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Write FAILURES.md from scores.json.")
    p.add_argument("--scores", required=True)
    p.add_argument("--out", default="FAILURES.md")
    args = p.parse_args(argv)
    scores = json.loads(Path(args.scores).read_text(encoding="utf-8"))
    Path(args.out).write_text(build_report(scores), encoding="utf-8")
    patterns = collect_failures(scores["rows"])
    print(f"wrote {args.out}: {len(patterns)} distinct failure patterns, {sum(len(v) for v in patterns.values())} tagged slots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
