import importlib.util
import json
import tempfile
from pathlib import Path

from failurepack import report as R
from failurepack import score as SC

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "failurepack" / "scenarios" / "scenarios.jsonl"


def _realistic_scores() -> dict:
    spec = importlib.util.spec_from_file_location("make_examples", ROOT / "examples" / "make_examples.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sc = SC.load_jsonl(SCENARIOS)
    return SC.run(sc, mod.build(sc)[1])


def _tag(slot: dict, ref: str, hyp: str, category: str = "amount") -> str | None:
    row = {"ref": ref, "hyp": hyp, "category": category}
    return R.tag_failure(row, SC.score_slot(slot, hyp))


def test_perfect_scores_have_no_failures_and_report_says_so():
    sc = SC.load_jsonl(SCENARIOS)
    res = SC.run(sc, [{"id": s["id"], "text": s["text"]} for s in sc])
    assert R.collect_failures(res["rows"]) == {}
    text = R.build_report(res)
    assert "No failing scenarios." in text and "No slot failures." in text


def test_realistic_report_has_at_least_four_distinct_patterns():
    res = _realistic_scores()
    patterns = R.collect_failures(res["rows"])
    assert len(patterns) >= 4, sorted(patterns)
    text = R.build_report(res)
    assert text.strip() and "## What broke" in text and "## By category" in text
    for tag in patterns:
        assert f"`{tag}`" in text


def test_realistic_report_covers_the_named_patterns():
    patterns = set(R.collect_failures(_realistic_scores()["rows"]))
    wanted = {
        "amount_scale_error", "fraction_word_misread", "digit_drop", "double_triple_not_expanded",
        "negation_flipped", "correction_ignored", "switch_point_slot_dropped", "time_half_hour_error",
        "name_misspelt", "am_pm_flip", "letter_confusion", "digit_substitution",
    }
    assert wanted <= patterns, sorted(wanted - patterns)


def test_every_tag_has_a_description():
    for tag in R.collect_failures(_realistic_scores()["rows"]):
        assert tag in R.PATTERNS, tag


def test_individual_rules():
    amt = {"type": "amount", "value": "1500", "unit": "INR"}
    assert _tag(amt, "dedh hazaar rupaye", "ek hazaar rupaye") == "fraction_word_misread"
    assert _tag({"type": "amount", "value": "3500", "unit": "INR"}, "saadhe teen hazaar", "teen sau pachas rupaye") is not None
    assert _tag({"type": "amount", "value": "2500", "unit": "INR"}, "dhai hazaar rupaye", "dhai sau rupaye") == "amount_scale_error"
    assert _tag({"type": "amount", "value": "250", "unit": "INR"}, "dhai sau rupaye", "do sau rupaye") == "fraction_word_misread"
    assert _tag({"type": "amount", "value": "26000", "unit": "INR"}, "chhabbis hazaar rupaye", "chhabbis sau rupaye") is not None
    assert _tag({"type": "amount", "value": "250000", "unit": "INR"}, "do lakh pachas hazaar", "25000 rupaye") == "amount_scale_error"
    phone = {"type": "phone", "value": "9876543210"}
    assert _tag(phone, "nau aath saat chhe paanch char teen do ek shunya", "nau aath saat chhe paanch char teen do ek", "phone") == "digit_drop"
    assert _tag(phone, "nau aath saat chhe paanch char teen do ek shunya", "9876543211", "phone") == "digit_substitution"
    assert _tag({"type": "confirm", "value": "no"}, "nahi nahi", "haan haan", "confirm-negation") == "negation_flipped"
    assert _tag({"type": "time", "value": "17:45"}, "shaam ko paune chhe baje", "shaam ko saadhe chhe baje", "time-date") == "time_half_hour_error"
    assert _tag({"type": "time", "value": "23:30"}, "raat ke saadhe gyarah baje", "subah ke saadhe gyarah baje", "time-date") == "am_pm_flip"
    assert _tag({"type": "date", "value": "15-08"}, "pandrah august", "solah august", "time-date") == "date_day_wrong"
    assert _tag({"type": "time", "value": "15:00"}, "dopahar teen baje", "dopahar baje", "code-switch") == "switch_point_slot_dropped"
    fix = {"type": "correction", "value": "40"}
    assert _tag(fix, "tees nahi chaalis", "tees", "self-correction-bargein") == "correction_ignored"


def test_generic_tags_exist_for_every_slot_type():
    from failurepack import slots as S

    for kind in S.SLOT_TYPES:
        assert f"{kind}_missing" in R.PATTERNS and f"{kind}_wrong" in R.PATTERNS


def test_report_shows_tolerant_column_and_audit_section():
    sc = [{"id": "amt-001", "category": "amount", "difficulty": 1, "text": "mera bill dedh sau rupaye ka hai",
           "slots": [{"type": "amount", "value": "150", "unit": "INR"}], "notes": ""}]
    res = SC.run(sc, [{"id": "amt-001", "text": "मेरा बिल डीड सो रुपाये का है"}])
    text = R.build_report(res)
    assert "tolerant strict" in text and "## Tolerance audit" in text
    rescued = text.split("### Rescued")[1].split("### Missing turned")[0]
    assert "amt-001" in rescued and "डीड → dedh" in rescued
    audit = R.tolerance_audit(res["rows"])
    assert len(audit["rescued"]) == 1 and not audit["missing_to_wrong"] and not audit["made_worse"]


def test_audit_lists_missing_turned_wrong():
    sc = [{"id": "amt-002", "category": "amount", "difficulty": 1, "text": "isme pachas rupaye lagenge",
           "slots": [{"type": "amount", "value": "50", "unit": "INR"}], "notes": ""}]
    # 'पचीस' is a clean spelling of pachchis (25), unique and next to a currency word: the stored
    # 50 was missing under strict reading and becomes a wrong value (25) under tolerance.
    res = SC.run(sc, [{"id": "amt-002", "text": "इस में पचीस रुपये लगेंगे"}])
    (row,) = res["rows"]
    assert row["slots"][0]["status"] == "missing" and row["slots"][0]["tolerant_candidates"] == ["25"]
    audit = R.tolerance_audit(res["rows"])
    assert len(audit["missing_to_wrong"]) == 1
    assert "Missing turned into a wrong value by tolerance (1)" in R.build_report(res)


def test_report_without_tolerant_fields_has_no_audit():
    sc = SC.load_jsonl(SCENARIOS)[:3]
    res = SC.run(sc, [{"id": s["id"], "text": s["text"]} for s in sc], tolerant=False)
    text = R.build_report(res)
    assert "Tolerance audit" not in text and "tolerant strict" not in text


def test_exact_slot_has_no_tag():
    assert _tag({"type": "amount", "value": "150", "unit": "INR"}, "dedh sau rupaye", "dedh sau rupaye") is None


def test_cli_writes_nonempty_markdown():
    res = _realistic_scores()
    with tempfile.TemporaryDirectory() as d:
        scores = Path(d) / "s.json"
        scores.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        out = Path(d) / "FAILURES.md"
        assert R.main(["--scores", str(scores), "--out", str(out)]) == 0
        assert len(out.read_text(encoding="utf-8")) > 500


def test_worst_scenarios_are_at_most_ten_and_all_failing():
    rows = _realistic_scores()["rows"]
    worst = R._worst(rows)
    assert 0 < len(worst) <= 10 and all(r["critical_fail"] for r in worst)
