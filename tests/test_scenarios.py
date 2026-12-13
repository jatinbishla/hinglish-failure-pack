import json
from collections import Counter
from pathlib import Path

from failurepack import slots as S

PATH = Path(__file__).resolve().parent.parent / "failurepack" / "scenarios" / "scenarios.jsonl"
TARGETS = {
    "amount": 30,
    "phone": 20,
    "time-date": 20,
    "otp-code": 15,
    "code-switch": 20,
    "name-entity": 15,
    "confirm-negation": 15,
    "self-correction-bargein": 15,
}


def load() -> list[dict]:
    return [json.loads(line) for line in PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_enough_scenarios():
    assert len(load()) >= 140


def test_required_fields_and_unique_ids():
    rows = load()
    for r in rows:
        assert r["id"] and r["category"] and r["text"].strip()
        assert r["difficulty"] in (1, 2, 3)
        assert r["slots"], r["id"]
        for s in r["slots"]:
            assert s["type"] in S.SLOT_TYPES and str(s["value"]), r["id"]
    assert len({r["id"] for r in rows}) == len(rows)


def test_category_counts_within_three_of_target():
    counts = Counter(r["category"] for r in load())
    assert set(counts) == set(TARGETS)
    for cat, target in TARGETS.items():
        assert abs(counts[cat] - target) <= 3, (cat, counts[cat])


def test_text_length_three_to_twenty_five_words():
    for r in load():
        assert 3 <= len(r["text"].split()) <= 25, (r["id"], len(r["text"].split()))


def test_every_stored_slot_is_recovered_from_its_own_text():
    failures = []
    for r in load():
        for slot in r["slots"]:
            got = S.extract_for_slot(slot, r["text"])
            if S.slot_key(slot) not in got:
                failures.append((r["id"], slot["type"], S.slot_key(slot), got))
    assert not failures, failures


def test_stored_slot_is_first_candidate():
    failures = []
    for r in load():
        for slot in r["slots"]:
            got = S.extract_for_slot(slot, r["text"])
            if not got or got[0] != S.slot_key(slot):
                failures.append((r["id"], S.slot_key(slot), got))
    assert not failures, failures


def test_names_are_found_without_alias_hints():
    for r in load():
        for slot in r["slots"]:
            if slot["type"] == "name":
                assert S.slot_key(slot) in S.extract(r["text"], "name"), r["id"]


def test_both_scripts_present():
    texts = [r["text"] for r in load()]
    assert any(any("ऀ" <= c <= "ॿ" for c in t) for t in texts)
    assert any(t.isascii() for t in texts)
