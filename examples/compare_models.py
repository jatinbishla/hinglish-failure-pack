"""Write one Markdown comparison of several models from score JSONs.

    python examples/compare_models.py --scores-dir runs/scores \
        --models "small=faster-whisper small,turbo=faster-whisper large-v3-turbo,lora=Hinglish LoRA fine-tune (whisper-small, int8)" \
        --conditions clean,tel_mulaw,tel_loss5,noise10 --out runs/COMPARISON.md

Reads `<scores-dir>/<key>_<condition>.json` (written by `python -m failurepack.score`).
Standard library only. Missing files or fields are skipped with a note, never guessed.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

KEY_RE = re.compile(r"^[A-Za-z0-9_-]+=")
SPOTLIGHT_MAX = 12
HARD_BELOW = 0.25


# ---------------------------------------------------------------- parsing

def parse_models(spec: str) -> list[tuple[str, str]]:
    """'a=desc one,b=desc, with comma' -> [(a, desc one), (b, 'desc, with comma')].

    A piece that does not start with `key=` is a continuation of the previous description,
    so descriptions may contain commas.
    """
    out: list[list[str]] = []
    for piece in spec.split(","):
        if KEY_RE.match(piece.strip()) or not out:
            key, _, desc = piece.strip().partition("=")
            out.append([key, desc])
        else:
            out[-1][1] += "," + piece
    return [(k, d.strip()) for k, d in out]


def load_scores(scores_dir: Path, key: str, cond: str, notes: list[str]) -> dict | None:
    path = scores_dir / f"{key}_{cond}.json"
    if not path.exists():
        notes.append(f"missing file: {path.name}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        notes.append(f"unreadable file: {path.name} ({exc})")
        return None
    if not isinstance(data, dict) or "rows" not in data or "aggregate" not in data:
        notes.append(f"unexpected layout (no rows/aggregate): {path.name}")
        return None
    return data


# ---------------------------------------------------------------- formatting

def esc(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def ci_text(ci) -> str:
    if not ci or len(ci) != 2:
        return ""
    return f" [{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]"


def with_ci(overall: dict, key: str) -> str:
    val = overall.get(key)
    if val is None:
        return "n/a"
    return pct(val) + ci_text(overall.get(key.replace("_acc", "_ci")))


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return lines


# ---------------------------------------------------------------- slot access

def slot_map(data: dict) -> dict:
    """(row id, slot index) -> (row, slot)."""
    out = {}
    for row in data.get("rows", []):
        for i, slot in enumerate(row.get("slots", [])):
            out[(row.get("id", "?"), i)] = (row, slot)
    return out


def is_strict(slot: dict) -> bool:
    if "strict" in slot:
        return bool(slot["strict"])
    return slot.get("status") == "exact"


def first_candidate(slot: dict) -> str:
    cands = slot.get("candidates") or []
    return str(cands[0]) if cands else "none"


# ---------------------------------------------------------------- statistics

def sign_test_p(b: int, c: int) -> float:
    """Two-sided exact sign test on discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1))
    return min(1.0, 2.0 * tail / 2 ** n)


def ci_overlap(a, b):
    if not a or not b or len(a) != 2 or len(b) != 2:
        return None
    return a[0] <= b[1] and b[0] <= a[1]


def fmt_p(p: float) -> str:
    return f"{p:.4f}" if p >= 0.0001 else "<0.0001"


# ---------------------------------------------------------------- sections

def section_scope(models, conds, ref_overall, link) -> list[str]:
    n_sc = ref_overall.get("n_scenarios", "?")
    n_sl = ref_overall.get("n_slots", "?")
    lines = ["# Three-model comparison on the Hinglish failure pack", ""]
    lines.append(
        f"This report compares {len(models)} speech-to-text setups on {n_sc} scenarios and {n_sl} stored slots "
        "(amounts, phone digits, times, dates, codes, names, yes/no, self-corrections). The audio is synthetic "
        "text-to-speech, each model was run once per condition, and there are no repeats, so differences between "
        "models can be noise. Conditions: " + ", ".join(f"`{c}`" for c in conds) + "."
    )
    lines.append("")
    lines.append("Models:")
    lines.append("")
    for key, desc in models:
        lines.append(f"- `{key}`: {desc}")
    lines.append("")
    lines.append(
        "Strict accuracy counts a slot as right only when the first value the parser finds equals the stored one. "
        "Tolerant accuracy first maps phonetic spelling variants of Hindi number words to the words the parser knows, "
        "so it is an upper bound that trades strictness for readability; strict is the primary number. "
        f"See the [README]({link}) for the exact rules."
    )
    lines.append("")
    return lines


def section_headline(models, conds, data) -> list[str]:
    lines = ["## Headline", ""]
    rows = []
    for key, _ in models:
        for cond in conds:
            d = data.get((key, cond))
            if not d:
                continue
            o = d["aggregate"].get("overall", {})
            sw = f"{pct(o.get('silent_wrong_rate'))} -> {pct(o.get('tolerant_silent_wrong_rate'))}"
            cf = f"{pct(o.get('critical_fail_rate'))} / {pct(o.get('tolerant_critical_fail_rate'))}"
            rows.append([key, cond, with_ci(o, "strict_acc"), with_ci(o, "tolerant_acc"), sw, cf])
    lines += table(
        ["model", "condition", "strict acc (95% CI)", "tolerant acc (95% CI)",
         "silent-wrong strict -> tolerant", "critical-fail strict / tolerant"], rows)
    lines += ["", "Intervals are bootstrap 95% intervals over scenarios (1000 resamples, seed 0), where the score files "
              "carry them. Critical fail means at least one slot in the scenario was not right.", ""]
    return lines


def section_category(models, data) -> list[str]:
    lines = ["## By category (clean)", ""]
    avail = [k for k, _ in models if (k, "clean") in data]
    if not avail:
        return lines + ["No clean score files found; section skipped.", ""]
    cats = set()
    for k in avail:
        cats |= set(data[(k, "clean")]["aggregate"].get("by_category", {}))
    header = ["category", "slots"] + [f"{k} strict / tolerant" for k in avail]
    rows = []
    for cat in sorted(cats):
        n_sl = ""
        cells = []
        for k in avail:
            e = data[(k, "clean")]["aggregate"].get("by_category", {}).get(cat)
            if not e:
                cells.append("n/a")
                continue
            n_sl = str(e.get("n_slots", n_sl))
            cells.append(f"{pct(e.get('strict_acc'))} / {pct(e.get('tolerant_acc'))}")
        rows.append([cat, n_sl] + cells)
    lines += table(header, rows)
    lines.append("")
    return lines


def section_robustness(models, conds, data) -> list[str]:
    lines = ["## Robustness: change from clean in strict points", ""]
    degraded = [c for c in conds if c != "clean"]
    if not degraded:
        return lines + ["No degraded conditions requested; section skipped.", ""]
    rows = []
    for key, _ in models:
        base = data.get((key, "clean"))
        if not base:
            rows.append([key] + ["n/a (no clean file)"] * (len(degraded) + 1))
            continue
        b = base["aggregate"].get("overall", {}).get("strict_acc")
        cells = [pct(b)]
        for cond in degraded:
            d = data.get((key, cond))
            v = d["aggregate"].get("overall", {}).get("strict_acc") if d else None
            if v is None or b is None:
                cells.append("n/a")
            else:
                cells.append(f"{100 * (v - b):+.1f} pts ({pct(v)})")
        rows.append([key] + cells)
    lines += table(["model", "clean strict"] + degraded, rows)
    lines += ["", "A positive change means the degraded audio scored higher than clean for that model; with one run per "
              "condition and these interval widths, small moves in either direction are within noise.", ""]
    return lines


def section_significance(models, data) -> list[str]:
    lines = ["## Significance", ""]
    avail = [k for k, _ in models if (k, "clean") in data]
    if len(avail) < 2:
        return lines + ["Fewer than two models with clean files; section skipped.", ""]

    lines += ["### Confidence intervals, clean strict", ""]
    rows = []
    for a, b in itertools.combinations(avail, 2):
        oa = data[(a, "clean")]["aggregate"].get("overall", {})
        ob = data[(b, "clean")]["aggregate"].get("overall", {})
        ov = ci_overlap(oa.get("strict_ci"), ob.get("strict_ci"))
        if ov is None:
            verdict = "no interval in the score files; cannot say"
        elif ov:
            verdict = "intervals overlap; no winner is claimed"
        else:
            verdict = "intervals do not overlap; the gap is larger than the resampling noise (still one run on synthetic audio)"
        rows.append([f"{a} vs {b}", f"{pct(oa.get('strict_acc'))}{ci_text(oa.get('strict_ci'))}",
                     f"{pct(ob.get('strict_acc'))}{ci_text(ob.get('strict_ci'))}", verdict])
    lines += table(["pair", "first", "second", "result"], rows)
    lines.append("")

    lines += ["### Paired per-slot comparison, strict", "",
              "Same slots across models. `A only` is the count of slots A got right and B wrong; `B only` is the reverse. "
              "p is a two-sided exact sign test (binomial, p = 0.5) on those discordant slots; slots both got right or "
              "both got wrong do not enter it. Slots are not fully independent (some share a scenario), so treat p as approximate.", ""]
    rows = []
    for cond in ("clean", "noise10"):
        maps = {k: slot_map(data[(k, cond)]) for k in avail if (k, cond) in data}
        for a, b in itertools.combinations(list(maps), 2):
            common = sorted(set(maps[a]) & set(maps[b]))
            only_a = sum(1 for key in common if is_strict(maps[a][key][1]) and not is_strict(maps[b][key][1]))
            only_b = sum(1 for key in common if is_strict(maps[b][key][1]) and not is_strict(maps[a][key][1]))
            p = sign_test_p(only_a, only_b)
            note = "difference unlikely to be chance alone" if p < 0.05 else "not distinguishable"
            rows.append([cond, f"{a} vs {b}", str(len(common)), str(only_a), str(only_b), fmt_p(p), note])
    if rows:
        lines += table(["condition", "pair (A vs B)", "slots", "A only", "B only", "p", "reading"], rows)
    else:
        lines.append("No paired data available.")
    lines += ["", f"With {len(rows)} comparisons of this kind, a p below 0.05 can appear by chance; none of this is "
              "corrected for multiple tests.", ""]
    return lines


def _wrong_group(items) -> bool:
    """True if at least two models share the same wrong candidate value."""
    seen = defaultdict(int)
    for slot in items:
        if slot.get("status") == "wrong":
            seen[first_candidate(slot)] += 1
    return any(v >= 2 for v in seen.values())


def section_spotlight(models, data) -> list[str]:
    lines = ["## Silent-wrong spotlight (clean)", ""]
    avail = [k for k, _ in models if (k, "clean") in data]
    if len(avail) < 2:
        return lines + ["Fewer than two models with clean files; section skipped.", ""]
    maps = {k: slot_map(data[(k, "clean")]) for k in avail}
    common = sorted(set.intersection(*[set(m) for m in maps.values()]))
    picked = []
    for key in common:
        slots = [maps[k][key][1] for k in avail]
        if not any(s.get("status") == "wrong" for s in slots):
            continue
        same = _wrong_group(slots)
        outcomes = {(is_strict(s), first_candidate(s)) for s in slots}
        if same or len(outcomes) > 1:
            picked.append((key, same))
    lines.append(
        f"Clean slots where at least one model produced a wrong value (a value of the right type, but not the stored one) "
        f"and either two or more models produced the same wrong value or the models disagree. {len(picked)} slots qualify; "
        f"the first {min(SPOTLIGHT_MAX, len(picked))} by id are shown. `none` means the parser found no candidate.")
    lines.append("")
    for (rid, idx), same in picked[:SPOTLIGHT_MAX]:
        row, slot = maps[avail[0]][(rid, idx)]
        kind = "shared wrong value" if same else "models disagree"
        lines.append(f"### {esc(rid)} (slot {idx}, {esc(slot.get('type', '?'))}; {kind})")
        lines.append("")
        lines.append(f"- reference: {esc(row.get('ref', ''))}")
        lines.append(f"- expected value: `{esc(slot.get('value', ''))}`")
        lines.append("")
        rows = []
        for k in avail:
            r2, s2 = maps[k][(rid, idx)]
            rows.append([k, esc(r2.get("hyp", "")), f"`{esc(first_candidate(s2))}`", esc(s2.get("status", "?"))])
        lines += table(["model", "hypothesis", "candidate value", "status"], rows)
        lines.append("")
    if not picked:
        lines.append("No slots matched.")
        lines.append("")
    return lines


def section_hard(models, data) -> list[str]:
    lines = ["## Hard for everyone (clean)", ""]
    avail = [k for k, _ in models if (k, "clean") in data]
    if not avail:
        return lines + ["No clean score files found; section skipped.", ""]
    maps = {k: slot_map(data[(k, "clean")]) for k in avail}
    common = sorted(set.intersection(*[set(m) for m in maps.values()]))
    groups = {"category": defaultdict(list), "slot type": defaultdict(list)}
    for key in common:
        row, slot = maps[avail[0]][key]
        groups["category"][row.get("category", "?")].append(key)
        groups["slot type"][slot.get("type", "?")].append(key)
    rows = []
    for kind, g in groups.items():
        for name in sorted(g):
            keys = g[name]
            rights = [sum(1 for key in keys if is_strict(maps[k][key][1])) for k in avail]
            if all(r / len(keys) < HARD_BELOW for r in rights):
                rows.append([kind, esc(name), str(len(keys))] +
                            [f"{r}/{len(keys)} ({pct(r / len(keys))})" for r in rights])
    lines.append(f"Categories and slot types where every model's strict accuracy is below {int(HARD_BELOW * 100)}% on clean "
                 f"({', '.join(avail)}). Counts are right slots over total slots.")
    lines.append("")
    if rows:
        lines += table(["group", "name", "slots"] + avail, rows)
    else:
        lines.append("None: in every category and slot type at least one model reaches 25% or more.")
    lines.append("")
    return lines


def section_caveats(link) -> list[str]:
    return [
        "## Caveats", "",
        "- The audio is synthetic. English-India text-to-speech voices read Roman-script Hinglish with an unnatural accent, "
        "so this is a stress test, not a measure of real callers.",
        "- Each model was run once per condition. There are no repeated runs, no seeds varied, and no check on run-to-run "
        "variation of the decoder.",
        "- The scorer reads values from text. Speech-to-text often writes Hindi number words in spellings the parser does not "
        f"know, so strict accuracy under-counts what a person would read; the limits are described in the [README]({link}).",
        "- A strict parser can read part of a spelled-out number: if one word of the phrase is not a table word, it reads "
        "the rest (for example `सौ` alone as 100), so silent-wrong in strict mode is an upper bound on wrong numbers heard.",
        "- Tolerant mode is an upper bound. Its phonetic rules are hand-made, can read a wrong word as a number, and can "
        "refuse a word a person would read; the audit in each model's FAILURES file lists such cases.",
        "- The fine-tuned model was trained on real speech, and these tests use synthetic speech. Do not read its numbers "
        "as a general verdict on the fine-tune or on how it behaves with real callers.",
        "- Models differ in script and spelling habits (Devanagari versus Roman output), which interacts with the scorer; "
        "a lower strict score can partly reflect spelling the parser does not know rather than a wrong word heard.",
        "",
    ]


# ---------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scores-dir", required=True, type=Path)
    ap.add_argument("--models", required=True, help="key=description,key=description (descriptions may contain commas)")
    ap.add_argument("--conditions", default="clean,tel_mulaw,tel_loss5,noise10")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)

    models = parse_models(args.models)
    conds = [c.strip() for c in args.conditions.split(",") if c.strip()]
    notes: list[str] = []
    data = {}
    for key, _ in models:
        for cond in conds:
            d = load_scores(args.scores_dir, key, cond, notes)
            if d is not None:
                data[(key, cond)] = d
    if not data:
        print("no score files found", file=sys.stderr)
        for n in notes:
            print("  " + n, file=sys.stderr)
        return 1

    ref_overall = next(iter(data.values()))["aggregate"].get("overall", {})
    readme = Path(__file__).resolve().parent.parent / "README.md"
    out_dir = args.out.resolve().parent
    link = Path(os.path.relpath(readme, out_dir)).as_posix()

    lines: list[str] = []
    lines += section_scope(models, conds, ref_overall, link)
    lines += section_headline(models, conds, data)
    lines += section_category(models, data)
    lines += section_robustness(models, conds, data)
    lines += section_significance(models, data)
    lines += section_spotlight(models, data)
    lines += section_hard(models, data)
    lines += section_caveats(link)
    if notes:
        lines += ["## Skipped inputs", ""] + [f"- {esc(n)}" for n in notes] + [""]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {args.out} ({len(data)} score files, {len(notes)} skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
