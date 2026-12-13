"""Parser rule tests. Each group is a table of (text, expected candidates)."""

from failurepack import slots as S

AMOUNT = [
    ("dedh sau rupaye", ["150"]),
    ("dhai sau rupaye", ["250"]),
    ("saadhe teen hazaar rupaye", ["3500"]),
    ("paune do lakh", ["175000"]),
    ("sava lakh rupaye", ["125000"]),
    ("ek crore", ["10000000"]),
    ("2 lakh 50 hazaar", ["250000"]),
    ("₹750", ["750"]),
    ("1,250 rupees", ["1250"]),
    ("पाँच सौ रुपये", ["500"]),
    ("twenty five thousand rupees", ["25000"]),
    ("sau rupaye", ["100"]),
    ("do sau pachas rupaye", ["250"]),
    ("teen hazaar chaar sau paanch rupaye", ["3405"]),
    ("डेढ़ लाख रुपये", ["150000"]),
    ("2.5 lakh", ["250000"]),
    ("paanch sau", ["500"]),
    ("ek lakh paintalis hazaar", ["145000"]),
    ("pachas rupaye", ["50"]),
    ("ek crore pachas lakh", ["15000000"]),
    ("saadhe teen lakh", ["350000"]),
    ("mere paas teen din hain", []),
    ("mere saath 500 rupaye", ["500"]),
    ("Rs. 500", ["500"]),
    ("dedh hazaar", ["1500"]),
    ("dhai lakh rupaye", ["250000"]),
    ("बीस हज़ार रुपये", ["20000"]),
    ("nahi, paanch sau nahi, saat sau rupaye", ["700"]),
]

PHONE = [
    ("nau aath saat chhe paanch char teen do ek shunya", ["9876543210"]),
    ("9876543210", ["9876543210"]),
    ("98765 43210", ["9876543210"]),
    ("98765-43210", ["9876543210"]),
    ("double nine eight seven six five four three two one", ["9987654321"]),
    ("triple nine char aath do paanch saat chhe teen", ["9994825763"]),
    ("plus 91 9876543210", ["9876543210"]),
    ("+91 98123 45678", ["9812345678"]),
    ("0 9 9 9 0 1 2 3 4 5 6", ["9990123456"]),
    ("नौ आठ आठ सात दो छह पाँच एक चार तीन", ["9887265143"]),
    ("nau aath saat", []),
    ("nine eight seven six five four three two one zero", ["9876543210"]),
    ("saat double teen nau aath chhe do paanch ek char", ["7339862514"]),
]

OTP = [
    ("otp 1234", ["1234"]),
    ("otp 123", []),
    ("otp 123456789", []),
    ("chaar paanch saat do", ["4572"]),
    ("code double paanch teen ek", ["5531"]),
    ("5 5 0 1", ["5501"]),
    ("सात आठ दो एक नौ चार", ["782194"]),
    ("triple teen paanch", ["3335"]),
]

CODE = [
    ("A B C D E 1 2 3 4 F", ["ABCDE1234F"]),
    ("code abc123", ["ABC123"]),
    ("S B I N zero zero zero one two three four", ["SBIN0001234"]),
    ("1 2 3 4", []),
    ("A B C D", []),
    ("O D 4 5 2 1 9", ["OD45219"]),
    ("D L V double nine teen char", ["DLV9934"]),
    ("ए एक्स 7 7 3 1", ["AX7731"]),
]

TIME = [
    ("saadhe paanch baje", ["05:30"]),
    ("paune chhe baje", ["05:45"]),
    ("sava saat baje", ["07:15"]),
    ("dedh baje", ["01:30"]),
    ("dhai baje", ["02:30"]),
    ("subah saadhe paanch baje", ["05:30"]),
    ("shaam ko paune chhe baje", ["17:45"]),
    ("raat ke saadhe gyarah baje", ["23:30"]),
    ("dopahar dhai baje", ["14:30"]),
    ("10:30 pm", ["22:30"]),
    ("3:45 am", ["03:45"]),
    ("14:30", ["14:30"]),
    ("paanch bajkar bees minute", ["05:20"]),
    ("paune ek baje", ["12:45"]),
    ("raat ke baarah baje", ["00:00"]),
    ("subah das baje", ["10:00"]),
    ("saadhe teen lakh", []),
    ("do din se bukhar hai", []),
    ("subah 9 baje", ["09:00"]),
    ("teen baje... sorry, chaar baje", ["04:00"]),
    ("शाम चार बजे", ["16:00"]),
]

DATE = [
    ("paanch march", ["05-03"]),
    ("15 august", ["15-08"]),
    ("25/12", ["25-12"]),
    ("21 जनवरी", ["21-01"]),
    ("march ki paanch tareekh", ["05-03"]),
    ("31 april", []),
    ("pehli january", ["01-01"]),
    ("15-08-2025", ["15-08"]),
    ("twelve December", ["12-12"]),
    ("5th March", ["05-03"]),
    ("kal milte hain", []),
]

WEEKDAY = [
    ("somvaar ko", ["mon"]),
    ("शुक्रवार", ["fri"]),
    ("next Monday", ["mon"]),
    ("kuch nahi", []),
]

CONFIRM = [
    ("haan bilkul theek hai", ["yes"]),
    ("nahi, abhi nahi", ["no"]),
    ("हाँ हाँ ठीक है", ["yes"]),
    ("nahi nahi, cancel mat karo", ["no"]),
    ("haan... matlab nahi, abhi mat bhejiye", ["no"]),
    ("bilkul nahi", ["no"]),
    ("bilkul haan", ["yes"]),
    ("theek nahi hai", ["no"]),
    ("ok sure", ["yes"]),
    ("umm... haan theek hai", ["yes"]),
    ("नहीं नहीं", ["no"]),
    ("kal milte hain", []),
]

CORRECTION = [
    ("tees nahi chaalis", ["40"]),
    ("paanch matlab saat", ["7"]),
    ("ek do teen", ["1", "2", "3"]),
    ("chaar nahi paanch", ["5"]),
    ("sixty, no wait, fifteen", ["15"]),
    ("ruko ruko ek minute sattar nahi satrah", ["17"]),
]

NAME = [
    ("mera naam Rahul Sharma hai", ["rahul sharma"]),
    ("Tata Motors", ["tata motors"]),
    ("Bangalore", ["bengaluru"]),
    ("unknown person Zzz", []),
    ("मेरा नाम प्रिया गुप्ता है", ["priya gupta"]),
]


# Formats seen in real ASR output: (slot type, text, expected candidates).
ASR_FORMATS = [
    ("amount", "काल का किराया 5,000 रूपाये है", ["5000"]),
    ("amount", "1,50,000 rupaye", ["150000"]),
    ("amount", "₹5,000", ["5000"]),
    ("amount", "Rs. 5000", ["5000"]),
    ("amount", "5000/-", ["5000"]),
    ("amount", "Rs.5,000/-", ["5000"]),
    ("amount", "5.000 rupaye", []),  # ambiguous (5 or 5000): refused
    ("amount", "5,000 rupaye", ["5000"]),
    ("phone", "मेरा नमर 9, 8, 7, 6, 5, 4, 3, 2, 1 शूने है", ["9876543210"]),
    ("phone", "9,8,7,6,5,4,3,2,1,0", ["9876543210"]),
    ("phone", "9.8.7.6.5.4.3.2.1.0", ["9876543210"]),
    ("phone", "9876-543-210", ["9876543210"]),
    ("phone", "+91 98765 43210", ["9876543210"]),
    ("phone", "+91-98765-43210", ["9876543210"]),
    ("phone", "98765, 43210", ["9876543210"]),
    ("phone", "919876543210", ["9876543210"]),
    ("phone", "09876543210", ["9876543210"]),
    ("phone", "9, 8, 7", []),
    ("phone", "5,000 rupaye", []),
    ("phone", "91987654321", []),  # 11 digits and no valid prefix: not guessed
    ("phone", "9 8 7 6 5 4 3 2 1", []),  # nine digits
    ("otp", "4 5 7 2", ["4572"]),
    ("otp", "4-5-7-2", ["4572"]),
    ("otp", "4572", ["4572"]),
    ("otp", "4, 5, 7, 2", ["4572"]),
    ("time", "5:30 baje", ["05:30"]),
    ("time", "5.30 baje", ["05:30"]),
    ("time", "5.30 pm", ["17:30"]),
    ("time", "shaam 5:30 baje", ["17:30"]),
    ("time", "5.30", []),  # could be a decimal number
    ("time", "25:00", []),
    ("date", "15/12", ["15-12"]),
    ("date", "15-12-2026", ["15-12"]),
    ("date", "15.12.2026", ["15-12"]),
    ("date", "15.12", []),
]


# Spellings added after reading real model output (see README, "Spelling variants").
ADDED_VARIANTS = {
    "shunya": "शुन्या शुनी शुनें शन्य शुने शुन्य शूने",
    "teen": "टीन तिन",
    "paanch": "पान्च पाच पांच पाँच",
    "aath": "आथ आत आट",
    "gyarah": "ग्यारा",
    "pachchis": "पच्चस पच्छस",
    "chauntis": "चौतीस चौटीस चांतीस",
    "pachas": "पाचस",
    "pachpan": "पच्पन",
    "hazaar": "हाजार हज़ार हजार",
    "lakh": "लेक लैक लाक लेक्स लेक्ष लेएक",
    "crore": "क्रोर करोर क्रोड",
    "dedh": "डेड डेड़ देड देद देढ़ डेढ़ डेढ",
    "dhai": "धाई दाई ढाई",
    "sava": "साव",
    "paune": "पने पॉने पणें",
    "rupaye": "रुपाए रूपाए रूपाएं रूपाय रुपाय रुपाइय रुपाइये रूपाइये रुपै रुपय रूपया रूपे रुपाई रुपिस रूपीस रुपीस rupai",
    "baje": "बाजे बाजें बजें बजी",
    "january": "जन्वरी",
    "april": "एप्रिल एप्रल",
    "october": "ऑक्टोबर अक्टोबर oktober",
    "november": "नोवेंबर नोवेम्बर",
    "december": "डिसेंबर डिसेम्बर दिसेंबर डिस्मेंबर",
}

# Mishearings and real other words: deliberately NOT table words (the gated tolerant mode may
# still read some of them next to a number).
NOT_TABLE_WORDS = (
    "सो नो नों सारे सर सौरी सोरी साम साल चाहिए चे पहर पढे फॉर emi एमआई वान औने उन्हुन उन्हों नाव "
    "रूको रिफन दुपे खारोदू बजेक idod अडर dead पाने बारे"
).split()


def test_added_spellings_normalise_to_their_word():
    bad = [(v, c, S.normalise(v)) for c, vs in ADDED_VARIANTS.items() for v in vs.split() if S.normalise(v) != c]
    assert not bad, bad


def test_mishearings_and_other_real_words_are_not_table_words():
    from failurepack import tables as T

    assert [w for w in NOT_TABLE_WORDS if T.clean_dev(w.lower()) in T.VARIANTS] == []
    assert all(len(S.normalise(w).split()) == 1 and S.normalise(w) == T.clean_dev(w.lower()) for w in NOT_TABLE_WORDS)


def test_spelling_variants_in_amounts():
    assert S.extract("डेड़ सौ रुपाइय", "amount") == ["150"]
    assert S.extract("डेड सौ", "amount") == ["150"]
    assert S.extract("डेढ़ सौ", "amount") == ["150"]  # unchanged
    assert S.extract("500 रुपै", "amount") == ["500"]
    assert S.extract("500 rupai", "amount") == ["500"]
    assert S.extract("पाँच सौ रूपीस", "amount") == ["500"]
    assert S.extract("तिन सौ रुपये", "amount") == ["300"]
    assert S.extract("दाई सौ रुपये", "amount") == ["250"]
    assert S.extract("दो लेक", "amount") == ["200000"]
    assert S.extract("एक क्रोर", "amount") == ["10000000"]


def test_partial_phrase_is_a_known_limitation_not_a_correct_read():
    # 'बारे' ("about") is not a table word, so strict reads only 'हज़ार पाँच सौ' = 1500 and never the
    # spoken 12500. This is the partial-phrase effect: strict silent-wrong is an upper bound.
    got = S.extract("बारे हज़ार पाँच सौ", "amount")
    assert got == ["1500"] and "12500" not in got


def test_spelling_variants_in_other_slots():
    assert S.extract("9 8 7 6 5 4 3 2 1 शुन्या", "phone") == ["9876543210"]
    assert S.extract("तीन बाजे", "time") == ["03:00"]
    assert S.extract("चार बजी", "time") == ["04:00"]
    assert S.extract("आत बजे", "time") == ["08:00"]
    assert S.extract("15 एप्रिल", "date") == ["15-04"]
    assert S.extract("5 डिसेंबर", "date") == ["05-12"]
    assert S.extract("21 जन्वरी", "date") == ["21-01"]
    assert S.extract("20 oktober", "date") == ["20-10"]
    assert S.extract("3 ऑक्टोबर", "date") == ["03-10"]
    assert S.extract("14 नोवेंबर", "date") == ["14-11"]


def test_asr_output_formats():
    bad = [(k, t, want, S.extract(t, k)) for k, t, want in ASR_FORMATS if S.extract(t, k) != want]
    assert not bad, bad


def test_comma_grouping_equals_plain_number():
    assert S.extract("1,50,000 rupaye", "amount") == S.extract("150000 rupaye", "amount") == ["150000"]


def _mismatches(slot_type: str, cases: list) -> list:
    return [(t, want, S.extract(t, slot_type)) for t, want in cases if S.extract(t, slot_type) != want]


def test_amount_rules():
    assert not _mismatches("amount", AMOUNT)


def test_phone_rules():
    assert not _mismatches("phone", PHONE)


def test_otp_rules():
    assert not _mismatches("otp", OTP)


def test_code_rules():
    assert not _mismatches("code", CODE)


def test_time_rules():
    assert not _mismatches("time", TIME)


def test_date_rules():
    assert not _mismatches("date", DATE)


def test_weekday_rules():
    assert not _mismatches("weekday", WEEKDAY)


def test_confirm_rules():
    assert not _mismatches("confirm", CONFIRM)


def test_correction_rules():
    assert not _mismatches("correction", CORRECTION)


def test_name_rules():
    assert not _mismatches("name", NAME)


def test_name_alias_hint_reports_stored_value():
    got = S.extract("mera naam rahool sharma hai", "name", value="Rahul Sharma", aliases=["rahool sharma"])
    assert got == ["rahul sharma"]


def test_at_least_80_cases():
    total = sum(map(len, (AMOUNT, PHONE, OTP, CODE, TIME, DATE, WEEKDAY, CONFIRM, CORRECTION, NAME)))
    assert total >= 80


def test_normalise():
    assert S.normalise("₹1,250!") == "rupaye 1250"
    assert S.normalise("पाँच") == "paanch"
    assert S.normalise("Rs. 500") == "rupaye 500"
    assert S.normalise("१२३") == "123"
    assert S.normalise("5th March") == "5 march"
    assert S.normalise("HAZAR") == "hazaar"
    assert S.normalise("Twenty-Five") == "bees paanch"


def test_normalise_is_deterministic_and_idempotent():
    text = "Mera bill डेढ़ सौ रुपये ka hai, 2.5 lakh!"
    once = S.normalise(text)
    assert once == S.normalise(text)
    assert S.normalise(once) == once


def test_unknown_slot_type_raises():
    try:
        S.extract("x", "nonsense")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_slot_key():
    assert S.slot_key({"type": "name", "value": "Rahul Sharma"}) == "rahul sharma"
    assert S.slot_key({"type": "code", "value": "abc1"}) == "ABC1"
    assert S.slot_key({"type": "amount", "value": "150"}) == "150"
