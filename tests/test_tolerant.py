import json
from pathlib import Path

from failurepack import slots as S
from failurepack import tolerant as TOL

SCENARIOS = Path(__file__).resolve().parent.parent / "failurepack" / "scenarios" / "scenarios.jsonl"


def amount(text: str, tolerant: bool = True) -> list[str]:
    return S.extract(text, "amount", tolerant=tolerant)


# --- skeletons ---------------------------------------------------------------------
def test_skeletons_of_spelling_variants_agree():
    assert TOL.skeleton("hazaar") == TOL.skeleton("हाजार") == TOL.skeleton("hajar") == "hajar"
    assert TOL.skeleton("pachas") == TOL.skeleton("पाचस") == "paCas"
    assert TOL.skeleton("dedh") == TOL.skeleton("देड") == TOL.skeleton("डेढ") == "ded"
    assert TOL.skeleton("sau") == TOL.skeleton("सो") == TOL.skeleton("सौ") == "so"
    assert TOL.skeleton("lakh") == TOL.skeleton("लाख") == "lak"
    assert (TOL.skeleton("लेख"), TOL.skeleton("लेग")) == ("lek", "leg")
    assert TOL.skeleton("पच्च") == "paCC"  # doubled consonant kept: not the same as पाच (paC)


def test_skeleton_refuses_what_it_cannot_map():
    assert TOL.skeleton("12a") is None
    assert TOL.skeleton("") is None


def test_distance_weights():
    assert TOL.distance("lak", "lak") == 0.0
    assert TOL.distance("lek", "lak") == 0.25  # vowel
    assert TOL.distance("leg", "lak") == 0.75  # vowel + soft consonant
    assert TOL.distance("sare", "sade") == 0.5  # d/r is a soft pair
    assert TOL.distance("bil", "bis") > TOL.THRESHOLD  # a wrong consonant is never tolerated


# --- collision safety --------------------------------------------------------------
def test_identical_skeletons_of_different_words_are_all_listed_in_never_merge():
    unlisted = TOL.collisions() - TOL.NEVER_MERGE
    assert not unlisted, sorted(sorted(p) for p in unlisted)


def test_never_merge_words_exist_in_the_vocabulary():
    canons = {c for _, c, _ in TOL.VOCAB}
    for pair in TOL.NEVER_MERGE:
        assert pair <= canons, sorted(pair)


def test_no_table_word_resolves_to_a_different_word():
    for sk, canon, _ in TOL.VOCAB:
        got = TOL.resolve_skeleton(sk, anchored=True)
        assert got is None or got == canon, (sk, canon, got)


def test_listed_conflicts_are_not_merged():
    pairs = [("saat", "saath"), ("paanch", "pachas"), ("char", "chaalis"), ("teen", "tees"), ("nau", "nabbe")]
    for a, b in pairs:
        assert frozenset((a, b)) in TOL.NEVER_MERGE
        for word, other in ((a, b), (b, a)):
            for sk, canon, _ in TOL.VOCAB:
                if canon == word:
                    assert TOL.resolve_skeleton(sk, True) != other
    assert TOL.resolve_skeleton(TOL.skeleton("saat"), True) is None  # identical skeleton: refuse
    for word in ("paanch", "pachas", "char", "chaalis", "teen", "tees", "nau", "nabbe"):
        assert TOL.resolve_skeleton(TOL.skeleton(word), True) == word, word


def test_paanch_pachaas_pachees_stay_apart():
    assert TOL.resolve_skeleton(TOL.skeleton("pachees"), True) == "pachchis"
    assert TOL.resolve_skeleton(TOL.skeleton("pachaas"), True) == "pachas"
    assert TOL.resolve_skeleton(TOL.skeleton("paanch"), True) == "paanch"


# --- the six real examples ----------------------------------------------------------
def test_dedh_sau_misspelt():
    # 'देड' became a table spelling; 'डीड' is a spelling the table does not list
    text = "मेरा बिल डीड सो रुपाये का है"
    assert amount(text, tolerant=False) == []
    assert amount(text) == ["150"]


def test_pachas_pachch_is_refused_as_ambiguous():
    # 'पच्च' is as close to पच्चीस (25) as to पचास (50), and a consonant short of either.
    text = "इस में सेर्फ पच्च रूपाय लगेंगे"
    assert amount(text) == []
    assert "पच्च" not in [h for h, _ in S.tolerant_conversions(text)]
    assert "rupaye" in S.normalise(text).split()  # 'रूपाय' is now an exact spelling


def test_do_lakh_pachas_hazaar_spellings_are_now_exact():
    # लेएक, पाचस and हाजार were added to the table after reading real model output
    text = "मुजे दो लेएक पाचस हाजार का लों चाहे"
    assert amount(text, tolerant=False) == ["250000"]
    assert amount(text) == ["250000"]


def test_barah_hazaar_paanch_sau_partial_phrase():
    # Known limitation, documented in the README: 'बारे' ("about") is not a table word, so the
    # strict parser reads only the part it knows ('हाजार' = 1000) and never the stored 12500.
    # 'पाज' is as close to baje as to paanch, and a unit word after an unknown word is refused.
    text = "मुजी बारे हाजार पाज सो रुपे वापस चाहिए"
    assert amount(text, tolerant=False) == ["1000"]
    assert amount(text) in (["1000"], ["12000"])  # 12000 if 'बारे' is read as barah
    assert "12500" not in amount(text) and "100" not in amount(text)
    assert S.tolerant_conversions(text) in ([], [("बारे", "barah")])


def test_ambiguous_paj_is_refused():
    assert S.tolerant_conversions("इस में पाज रुपये लगेंगे") == []


def test_saadhe_teen_lakh_misspelt():
    text = "सारे तीन लेख में गारी निकल जाएगी"
    assert amount(text, tolerant=False) == []
    assert amount(text) == ["350000"]


def test_sava_lakh_misspelt():
    text = "कुल मिलाके सवा लेग रूपाये बान रहे हैं"
    assert amount(text, tolerant=False) == []
    assert amount(text) == ["125000"]


# --- things that must stay wrong or untouched -----------------------------------------
def test_genuinely_wrong_reading_stays_wrong():
    text = "तुलक पोजित हजार"  # a mis-hearing of "2 lakh 50 hazaar"
    assert "250000" not in amount(text)
    assert amount(text) == amount(text, tolerant=False)


def test_ordinary_words_and_digits_are_untouched():
    for text in ("मैं कल बाजार गया था", "kuch random baat hai bhai", "paanch bakwas hazaar", "5000 रुपये", "do din baad"):
        assert S.tokenize(text, tolerant=True) == S.tokenize(text), text
    assert TOL.convert(["9876543210", "12a"])[0] == ["9876543210", "12a"]


def test_function_words_next_to_numbers_are_not_converted():
    for toks in (["paanch", "din"], ["char", "log"], ["table", "for", "char"], ["paanch", "so"], ["do", "to"]):
        assert TOL.convert(toks)[0] == toks, toks


def test_anchor_is_required_for_number_words():
    assert TOL.convert(["लेख", "में"])[0] == ["लेख", "में"]  # no number next to it
    assert TOL.convert(["teen", "लेख"])[0] == ["teen", "lakh"]


def test_lone_unit_word_next_to_currency_is_not_converted():
    # 'सो' ("so") must not become sau (100) just because rupaye follows
    assert S.tolerant_conversions("वापस सो रुपये") == []
    assert S.tolerant_conversions("सो रुपये") == []
    assert amount("वापस सो रुपये") == []


def test_unit_word_after_a_number_is_converted():
    assert S.tolerant_conversions("दो सो रुपये") == [("सो", "sau")]
    assert amount("दो सो रुपये") == ["200"]


def test_lone_fraction_word_is_not_converted():
    text = "कुल मिलाके सवा लेग रूपाये बान रहे हैं"
    assert S.tolerant_conversions(text) == [("लेग", "lakh")]  # बान ("ban") is not paune
    assert amount(text) == ["125000"]
    assert TOL.convert(["rupaye", "बान", "रहे"])[0] == ["rupaye", "बान", "रहे"]


def test_fraction_and_unit_pair_still_converts():
    conv = S.tolerant_conversions("मेरा बिल डीड सो रुपाये का है")
    assert conv == [("डीड", "dedh"), ("सो", "sau")]


def test_conversions_are_reported():
    conv = S.tolerant_conversions("मेरा बिल डीड सो रुपाये का है")
    assert ("डीड", "dedh") in conv and ("सो", "sau") in conv


# --- tolerance must not disturb clean text ---------------------------------------------
def test_strict_default_is_unchanged_by_the_flag():
    for text, kind in (("dedh sau rupaye", "amount"), ("nau aath saat", "phone"), ("saadhe paanch baje", "time")):
        assert S.extract(text, kind) == S.extract(text, kind, tolerant=False)


def test_every_scenario_still_recovers_its_slots_when_tolerant():
    failures = []
    for line in SCENARIOS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        sc = json.loads(line)
        for slot in sc["slots"]:
            got = S.extract_for_slot(slot, sc["text"], tolerant=True)
            if not got or got[0] != S.slot_key(slot):
                failures.append((sc["id"], S.slot_key(slot), got, S.tolerant_conversions(sc["text"])))
    assert not failures, failures
