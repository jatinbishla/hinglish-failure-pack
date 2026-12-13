"""Rule tables for the Hinglish slot parser.

Each table line is `canonical roman-variants... | devanagari-variants...`.
Extend a table by adding a variant to a line; nothing else needs to change.
"""

from __future__ import annotations

import unicodedata
from fractions import Fraction

_NUKTA = "़"
_CHANDRABINDU = "ँ"
_ANUSVARA = "ं"


def clean_dev(text: str) -> str:
    """NFC, drop nukta and joiners, fold chandrabindu into anusvara."""
    text = unicodedata.normalize("NFC", text)
    for ch in (_NUKTA, "‌", "‍"):
        text = text.replace(ch, "")
    return text.replace(_CHANDRABINDU, _ANUSVARA)


def _parse(table: str) -> list[tuple[str, list[str], list[str]]]:
    rows = []
    for line in table.strip().splitlines():
        left, _, right = line.partition("|")
        roman = left.split()
        rows.append((roman[0], roman[1:], [clean_dev(w) for w in right.split()]))
    return rows


def _variants(table: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for canon, roman, deva in _parse(table):
        out[canon] = canon
        for w in roman + deva:
            out[w] = canon
    return out


# --- numbers 0-99 (value first, then canonical + variants) -----------------
_NUMBER_LINES = """
0 shunya zero sifar | शुन्या शुनी शुनें शन्य शून्य जीरो सिफर शूने शुने शुन्य
1 ek one | एक वन
2 do two | दो टू
3 teen tin three | टीन तिन तीन थ्री
4 char chaar four | चार फोर
5 paanch panch paach five | पान्च पाच पांच फाइव
6 chhe chhah chah che chhai six | छह छः छे छै सिक्स
7 saat sat seven | सात सेवन
8 aath ath eight | आथ आत आट आठ एट
9 nau nao nine | नौ नाइन
10 das dus ten | दस टेन
11 gyarah gyaarah eleven | ग्यारा ग्यारह
12 barah baarah twelve | बारह
13 terah thirteen | तेरह
14 chaudah chaudaha fourteen | चौदह
15 pandrah pandra fifteen | पंद्रह पन्द्रह
16 solah sixteen | सोलह
17 satrah seventeen | सत्रह
18 atharah athaarah eighteen | अठारह
19 unnis unnees nineteen | उन्नीस
20 bees bis twenty | बीस
21 ikkis ikkees | इक्कीस
22 baais baaees | बाईस
23 teis | तेईस
24 chaubis chaubees | चौबीस
25 pachchis pachis pacchis | पच्चस पच्छस पच्चीस
26 chhabbis chabbis | छब्बीस
27 sattais | सत्ताईस
28 atthais athais | अट्ठाईस अठाईस
29 untis unatees | उनतीस
30 tees thirty | तीस
31 ikatis iktis | इकतीस
32 battis | बत्तीस
33 taintis | तैंतीस
34 chauntis | चौतीस चौटीस चांतीस चौंतीस
35 paintis | पैंतीस
36 chhattis | छत्तीस
37 saintis | सैंतीस
38 adtis | अड़तीस
39 untalis | उनतालीस
40 chaalis chalis forty | चालीस
41 iktalis | इकतालीस
42 bayalis | बयालीस
43 taintalis | तैंतालीस
44 chauvalis | चौवालीस
45 paintalis | पैंतालीस
46 chhiyalis | छियालीस
47 saintalis | सैंतालीस
48 adtalis | अड़तालीस
49 unchas | उनचास
50 pachas fifty | पाचस पचास
51 ikyavan | इक्यावन
52 bavan | बावन
53 tirpan | तिरपन
54 chauvan | चौवन
55 pachpan | पच्पन पचपन
56 chhappan | छप्पन
57 sattavan | सत्तावन
58 atthavan | अट्ठावन
59 unsath | उनसठ
60 saath sixty | साठ
61 iksath | इकसठ
62 baasath | बासठ
63 tirsath | तिरसठ
64 chausath | चौंसठ
65 painsath | पैंसठ
66 chhiyasath | छियासठ
67 sadsath | सड़सठ
68 adsath | अड़सठ
69 unhattar | उनहत्तर
70 sattar seventy | सत्तर
71 ikhattar | इकहत्तर
72 bahattar | बहत्तर
73 tihattar | तिहत्तर
74 chauhattar | चौहत्तर
75 pachhattar | पचहत्तर
76 chhihattar | छिहत्तर
77 satahattar | सतहत्तर
78 athahattar | अठहत्तर
79 unasi | उनासी
80 assi eighty | अस्सी
81 ikyasi | इक्यासी
82 bayasi | बयासी
83 tirasi | तिरासी
84 chaurasi | चौरासी
85 pachasi | पचासी
86 chhiyasi | छियासी
87 sattasi | सत्तासी
88 atthasi | अट्ठासी
89 navasi | नवासी
90 nabbe ninety | नब्बे
91 ikyanave | इक्यानवे
92 baanave | बानवे
93 tiranave | तिरानवे
94 chauranave | चौरानवे
95 pachanave | पचानवे
96 chhiyanave | छियानवे
97 sattanave | सत्तानवे
98 atthanave | अट्ठानवे
99 ninyanave | निन्यानवे
"""

NUM_VALUE: dict[str, int] = {}
_NUM_VARIANTS: dict[str, str] = {}
DIGIT_WORDS: dict[str, int] = {}
for _line in _NUMBER_LINES.strip().splitlines():
    _val, _rest = _line.split(None, 1)
    _canon = _rest.split()[0]
    NUM_VALUE[_canon] = int(_val)
    _NUM_VARIANTS.update(_variants(_rest))
    if int(_val) < 10:
        for _w, _c in _variants(_rest).items():
            DIGIT_WORDS[_w] = int(_val)

# --- other word classes ------------------------------------------------------
_SCALE_LINES = """
sau hundred | सौ
hazaar hazar hajar thousand | हाजार हजार
lakh lac lakhs lacs | लेक लैक लाक लेक्स लेक्ष लेएक लाख
crore cr crores karod | क्रोर करोर क्रोड करोड
"""
SCALES = {"sau": 100, "hazaar": 1000, "lakh": 100_000, "crore": 10_000_000}

_FRACTION_LINES = """
dedh derh | डेड देड देद देढ डेढ
dhai dhaai dhayi | धाई दाई ढाई
saadhe sade sadhe sadey | साढे साडे
sava savaa sawa | साव सवा
paune pone | पने पॉने पणें पौने
"""
FIXED_FRACTION = {"dedh": Fraction(3, 2), "dhai": Fraction(5, 2)}
FRACTION_PREFIX_DELTA = {
    "saadhe": Fraction(1, 2),
    "sava": Fraction(1, 4),
    "paune": Fraction(-1, 4),
}

_MISC_LINES = """
rupaye rupay rupees rupee rupaya rupiye rupiya rupye rupaiye rupai rs inr | रुपाए रूपाए रूपाएं रूपाय रुपाय रुपाइय रुपाइये रूपाइये रुपै रुपय रूपया रूपे रुपाई रुपिस रूपीस रुपीस रुपये रुपए रुपया रूपये रूपाये रुपाये रूपए रुपे रु
aur | और
baje bajey bajae bje | बाजे बाजें बजें बजी बजे
bajkar bajke | बजकर बजके
minute min mins minutes minat mint | मिनट
tareekh tarikh taareekh taarikh | तारीख तारिख
plus | प्लस
double dabal | डबल
triple treble | ट्रिपल
hai hain | है हैं
subah savere morning | सुबह सवेरे
dopahar dopehar afternoon | दोपहर
shaam sham evening | शाम
raat ratri night | रात
"""
CURRENCY = {"rupaye"}
PERIOD_WORDS = {"subah": "am", "dopahar": "noon", "shaam": "eve", "raat": "night"}

_MONTH_LINES = """
january jan janvari janwari | जन्वरी जनवरी
february feb farvari | फरवरी
march | मार्च
april | एप्रिल एप्रल अप्रैल
may | मई
june joon | जून
july julai | जुलाई
august agast | अगस्त
september sept sitambar | सितंबर सितम्बर
october oct aktoobar oktober | ऑक्टोबर अक्टोबर अक्टूबर
november nov navambar | नोवेंबर नोवेम्बर नवंबर नवम्बर
december dec disambar | डिसेंबर डिसेम्बर दिसेंबर डिस्मेंबर दिसंबर दिसम्बर
"""
MONTHS = {
    m: i + 1
    for i, m in enumerate(
        "january february march april may june july august september october november december".split()
    )
}

_WEEKDAY_LINES = """
monday somvaar somvar | सोमवार
tuesday mangalvaar mangalvar | मंगलवार
wednesday budhvaar budhvar | बुधवार
thursday guruvaar veervaar | गुरुवार वीरवार
friday shukravaar shukrvar | शुक्रवार
saturday shanivaar shanivar | शनिवार
sunday ravivaar itwaar | रविवार इतवार
"""
WEEKDAYS = {
    "monday": "mon", "tuesday": "tue", "wednesday": "wed", "thursday": "thu",
    "friday": "fri", "saturday": "sat", "sunday": "sun",
}

_ORDINAL_LINES = """
pehli pehla pahli pahla | पहली पहला
doosri | दूसरी
teesri | तीसरी
chauthi | चौथी
"""
DATE_ORDINALS = {"pehli": 1, "doosri": 2, "teesri": 3, "chauthi": 4}

_POLARITY_LINES = """
haan han haa ha | हां
nahi nahin nai nahee | नहीं नही नहि
theek thik thek | ठीक
bilkul bilkool | बिल्कुल बिलकुल
mat | मत
chalega | चलेगा
pakka | पक्का
ji | जी
bhi | भी
"""
YES_TOKENS = {"haan", "yes", "yeah", "yep", "ok", "okay", "bilkul", "chalega", "pakka", "sure"}
NO_TOKENS = {"nahi", "no", "nope", "mat"}

_MARKER_LINES = """
matlab mtlb | मतलब
sorry | सॉरी
actually | एक्चुअली
wait | वेट
ruko ruk | रुको रुकिए
mean | मीन
umm um uhm ummm uh uhh hmm mm mmm er | उम्म उम
wo woh | वो वह
"""
CORRECTION_MARKERS = {"nahi", "no", "matlab", "sorry", "actually", "wait", "ruko", "mean"}
FILLERS = {"umm", "wo", "i", "ji", "arre", "aa", "ah"}
CONFIRM_MARKERS = {"matlab", "sorry", "actually", "wait", "ruko", "mean"}

# Letter names for spelled codes (single Roman letters need no entry).
LETTER_NAMES = {
    "ay": "A", "bee": "B", "cee": "C", "dee": "D", "eff": "F", "jee": "G",
    "aitch": "H", "jay": "J", "kay": "K", "ell": "L", "emm": "M", "enn": "N",
    "pee": "P", "cue": "Q", "arr": "R", "ess": "S", "tee": "T", "vee": "V",
    "ex": "X", "zed": "Z", "zee": "Z",
    "ए": "A", "बी": "B", "सी": "C", "डी": "D", "एफ": "F", "जी": "G",
    "एच": "H", "आई": "I", "जे": "J", "एल": "L", "एम": "M", "एन": "N",
    "ओ": "O", "पी": "P", "क्यू": "Q", "आर": "R", "एस": "S", "टी": "T",
    "यू": "U", "वी": "V", "डब्ल्यू": "W", "एक्स": "X", "वाई": "Y", "जेड": "Z",
}

# --- name gazetteer: canonical (may be multi-word) | roman variants | devanagari ---
_GAZETTEER_LINES = """
rahul | rahool | राहुल
sharma | sarma | शर्मा
priya | preeya priyaa | प्रिया
gupta | | गुप्ता
suresh | | सुरेश
iyer | iyyer | अय्यर
mohammed | mohd muhammad mohamed | मोहम्मद
irfan | | इरफान
tata motors | tata motor | टाटा मोटर्स
lajpat nagar | | लाजपत नगर
amit | | अमित
verma | varma | वर्मा
flipkart | | फ्लिपकार्ट
deepika | dipika | दीपिका
menon | | मेनन
bengaluru | bangalore bengalooru | बेंगलुरु बैंगलोर
rohit | | रोहित
singh | sing | सिंह
rathore | rathod | राठौड राठौर
anjali | | अंजलि
nair | | नायर
karthik | karthick | कार्तिक
reddy | | रेड्डी
kothrud | | कोथरुड
ananya | | अनन्या
banerjee | bannerjee banerji | बनर्जी
rohan | | रोहन
kumar | | कुमार
pooja | puja | पूजा
neha | | नेहा
vikram | | विक्रम
sanjay | | संजय
arjun | | अर्जुन
kavita | | कविता
patel | | पटेल
khan | | खान
joshi | | जोशी
mehta | | मेहता
mumbai | bombay | मुंबई
delhi | dilli | दिल्ली
pune | poona | पुणे
chennai | madras | चेन्नई
kolkata | calcutta | कोलकाता
hyderabad | | हैदराबाद
jaipur | | जयपुर
reliance | | रिलायंस
infosys | | इंफोसिस
swiggy | | स्विगी
zomato | | ज़ोमैटो
paytm | | पेटीएम
amazon | | अमेज़न
airtel | | एयरटेल
"""

def _gazetteer(table: str) -> list[tuple[str, list[str]]]:
    """Fields are split on whitespace for one-word names, kept whole otherwise."""
    rows = []
    for line in table.strip().splitlines():
        canon, roman, deva = (f.strip() for f in line.split("|"))
        multiword = len(canon.split()) > 1
        split = (lambda f: [f] if f else []) if multiword else str.split
        rows.append((canon, [canon] + split(roman) + [clean_dev(v) for v in split(deva)]))
    return rows


GAZETTEER = _gazetteer(_GAZETTEER_LINES)

# --- merged spelling-variant map used by slots.normalise ---------------------
VARIANTS: dict[str, str] = {}
for _table in (
    _SCALE_LINES, _FRACTION_LINES, _MISC_LINES, _MONTH_LINES, _WEEKDAY_LINES,
    _ORDINAL_LINES, _POLARITY_LINES, _MARKER_LINES,
):
    VARIANTS.update(_variants(_table))
VARIANTS.update(_NUM_VARIANTS)
