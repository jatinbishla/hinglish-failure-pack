import importlib.util
import json
import tempfile
from pathlib import Path

from failurepack import score as SC

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "failurepack" / "scenarios" / "scenarios.jsonl"


def _examples_module():
    spec = importlib.util.spec_from_file_location("make_examples", ROOT / "examples" / "make_examples.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def scenarios() -> list[dict]:
    return SC.load_jsonl(SCENARIOS)


def test_wer_basics():
    assert SC.wer("a b c d", "a b c d") == 0.0
    assert SC.wer("a b c d", "a x c d") == 0.25
    assert SC.wer("a b", "") == 1.0
    assert SC.wer("", "") == 0.0
    assert SC.wer("Haan, theek hai!", "haan theek hai") == 0.0


def test_mer_forgives_script_and_number_spelling_but_wer_does_not():
    ref, hyp = "मुझे पाँच सौ रुपये चाहिए", "mujhe paanch sau rupaye chahiye"
    assert SC.mer("paanch sau rupaye", "पाँच सौ रुपये") == 0.0
    assert SC.wer("paanch sau rupaye", "पाँच सौ रुपये") == 1.0
    assert SC.mer("fifty rupees", "pachas rupaye") == 0.0
    assert SC.mer(ref, hyp) > 0.0  # unknown words (mujhe, chahiye) still differ by script


def test_edit_distance():
    assert SC.edit_distance(list("kitten"), list("sitting")) == 3
    assert SC.edit_distance([], ["a"]) == 1


def test_perfect_hypotheses_score_100_percent():
    sc = scenarios()
    hyps = [{"id": s["id"], "text": s["text"]} for s in sc]
    res = SC.run(sc, hyps)
    ov = res["aggregate"]["overall"]
    assert ov["strict_acc"] == 1.0 and ov["lenient_acc"] == 1.0
    assert ov["silent_wrong_rate"] == 0.0 and ov["critical_fail_rate"] == 0.0
    assert ov["mean_wer"] == 0.0 and ov["mean_mer"] == 0.0
    assert res["meta"]["missing_ids"] == []


def test_realistic_hypotheses_score_clearly_below_100_percent():
    sc = scenarios()
    _, realistic = _examples_module().build(sc)
    res = SC.run(sc, realistic)
    ov = res["aggregate"]["overall"]
    assert ov["strict_acc"] < 0.95
    assert ov["critical_fail_rate"] > 0.15
    assert ov["silent_wrong_rate"] > 0.0
    assert set(res["aggregate"]["by_condition"]) == {"clean", "tel_mulaw"}


def test_example_files_match_generator_if_present():
    sc = scenarios()
    perfect, realistic = _examples_module().build(sc)
    for name, expected in (("sample_hyps_perfect.jsonl", perfect), ("sample_hyps_realistic.jsonl", realistic)):
        path = ROOT / "examples" / name
        assert path.exists(), f"run python examples/make_examples.py ({name} missing)"
        assert SC.load_jsonl(path) == expected


def test_slot_statuses_and_silent_wrong():
    slot = {"type": "amount", "value": "150", "unit": "INR"}
    assert SC.score_slot(slot, "dedh sau rupaye")["status"] == "exact"
    wrong = SC.score_slot(slot, "ek sau rupaye")
    assert wrong["status"] == "wrong" and wrong["silent_wrong"] and not wrong["lenient"]
    missing = SC.score_slot(slot, "bill bhej do")
    assert missing["status"] == "missing" and not missing["silent_wrong"]
    late = SC.score_slot(slot, "ek sau rupaye nahi sorry dedh sau rupaye ya phir ek sau rupaye")
    assert late["lenient"]


def test_found_not_first_is_lenient_but_not_strict():
    slot = {"type": "phone", "value": "9876543210"}
    # two ten-digit numbers; the stored one is second
    r = SC.score_slot(slot, "9123456780 aur 9876543210")
    assert r["lenient"] and not r["strict"] and r["status"] == "found_not_first"


def test_bootstrap_is_seeded_and_bounded():
    sc = scenarios()
    rows = SC.run(sc, [{"id": s["id"], "text": s["text"].lower()} for s in sc])["rows"]
    a = SC.bootstrap_ci(rows, seed=3)
    assert a == SC.bootstrap_ci(rows, seed=3)
    assert 0.0 <= a[0] <= a[1] <= 1.0


def test_ci_is_degenerate_when_everything_passes_and_wide_for_small_groups():
    rows = [{"slots": [{"strict": True}]} for _ in range(10)]
    assert SC.bootstrap_ci(rows) == [1.0, 1.0]
    mixed = [{"slots": [{"strict": i % 2 == 0}]} for i in range(10)]
    lo, hi = SC.bootstrap_ci(mixed)
    assert hi - lo > 0.3


def test_duplicate_hypothesis_is_an_error():
    sc = scenarios()[:1]
    hyps = [{"id": sc[0]["id"], "text": "a"}, {"id": sc[0]["id"], "text": "b"}]
    try:
        SC.run(sc, hyps)
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_missing_and_unknown_ids_are_reported():
    sc = scenarios()
    res = SC.run(sc, [{"id": sc[0]["id"], "text": sc[0]["text"]}, {"id": "zzz-999", "text": "x"}])
    assert len(res["meta"]["missing_ids"]) == len(sc) - 1
    assert res["meta"]["unknown_hyp_ids"] == ["zzz-999"]


AMT = {"id": "amt-001", "category": "amount", "difficulty": 1, "text": "mera bill dedh sau rupaye ka hai",
       "slots": [{"type": "amount", "value": "150", "unit": "INR"}], "notes": ""}
MISSPELT = "मेरा बिल डीड सो रुपाये का है"


def test_tolerant_fields_are_added_and_strict_fields_are_unchanged():
    plain = SC.score_slot(AMT["slots"][0], MISSPELT, tolerant=False)
    both = SC.score_slot(AMT["slots"][0], MISSPELT, tolerant=True)
    assert "tolerant_status" not in plain
    assert {k: both[k] for k in plain} == plain
    assert both["status"] == "missing" and not both["strict"]
    assert both["tolerant_status"] == "exact" and both["tolerant_strict"] and not both["tolerant_silent_wrong"]


def test_row_lists_conversions_and_tolerant_critical_fail():
    row = SC.score_row(AMT, MISSPELT, "clean")
    assert row["critical_fail"] is True and row["tolerant_critical_fail"] is False
    assert ["डीड", "dedh"] in row["conversions"]


def test_tolerant_never_changes_strict_aggregates():
    sc = scenarios()
    _, realistic = _examples_module().build(sc)
    with_tol = SC.run(sc, realistic)["aggregate"]["overall"]
    without = SC.run(sc, realistic, tolerant=False)["aggregate"]["overall"]
    for k, v in without.items():
        assert with_tol[k] == v, k
    assert "tolerant_acc" in with_tol and "tolerant_acc" not in without


def test_perfect_hypotheses_are_also_perfect_under_tolerance():
    sc = scenarios()
    res = SC.run(sc, [{"id": s["id"], "text": s["text"]} for s in sc])
    ov = res["aggregate"]["overall"]
    assert ov["tolerant_acc"] == 1.0 and ov["tolerant_silent_wrong_rate"] == 0.0
    assert res["meta"]["tolerant"] is True


def test_summary_shows_tolerant_columns_only_when_computed():
    sc = scenarios()[:5]
    hyps = [{"id": s["id"], "text": s["text"]} for s in sc]
    assert "tolsil" in SC.format_summary(SC.run(sc, hyps))
    assert "tolsil" not in SC.format_summary(SC.run(sc, hyps, tolerant=False))


def test_cli_no_tolerant_flag():
    sc = scenarios()
    with tempfile.TemporaryDirectory() as d:
        hyps = Path(d) / "h.jsonl"
        hyps.write_text("\n".join(json.dumps({"id": s["id"], "text": s["text"]}, ensure_ascii=False) for s in sc), encoding="utf-8")
        out = Path(d) / "s.json"
        assert SC.main(["--scenarios", str(SCENARIOS), "--hyps", str(hyps), "--out", str(out), "--no-tolerant"]) == 0
        assert "tolerant_acc" not in json.loads(out.read_text(encoding="utf-8"))["aggregate"]["overall"]


def test_cli_writes_scores_json():
    sc = scenarios()
    with tempfile.TemporaryDirectory() as d:
        hyps = Path(d) / "h.jsonl"
        hyps.write_text("\n".join(json.dumps({"id": s["id"], "text": s["text"]}, ensure_ascii=False) for s in sc), encoding="utf-8")
        out = Path(d) / "s.json"
        assert SC.main(["--scenarios", str(SCENARIOS), "--hyps", str(hyps), "--out", str(out)]) == 0
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["aggregate"]["overall"]["strict_acc"] == 1.0
