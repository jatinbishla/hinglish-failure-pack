"""Spelling-tolerant matching of number-like words.

Speech-to-text writes Hindi number words in many spellings (देड सो, पाचस, हाजार). The strict
parser only knows the spellings in `tables.py`. This module maps a token that is *not* in
the tables onto a table word when it is a spelling variant of exactly one of them.

Method
  1. Every token (Roman or Devanagari) becomes a phonetic *skeleton*: vowel length and
     diphthongs folded, aspirates folded (dh -> d), nukta/chandrabindu folded, z -> j,
     ch/chh -> one symbol, doubled vowels collapsed (doubled consonants are kept), final
     schwa dropped for Devanagari.
  2. Skeletons are compared with a weighted edit distance. Vowel edits cost 0.25, soft
     consonant edits (c/j, k/g, p/b, m/n, d/r, dropping n, m or h) cost 0.5, any other
     consonant edit costs 1.25, so a wrong consonant is never tolerated on its own.
     A match needs a distance of at most 1.0 (skeletons of 2 or fewer symbols must be equal).
  3. The match must be unique: the runner-up word with a different value has to be at least
     0.25 further away (0.5 if the best match is not exact), and a pair listed in
     `NEVER_MERGE` makes both words refuse each other.
  4. Context: number, unit, fraction, clock and month words are only converted next to an
     anchor (a digit, a table number/unit/fraction/currency/clock word, or a word that was
     itself just converted). Currency and weekday words may stand alone but need 4+ symbols.
  5. Tolerance never invents a value from a lone unit or fraction word: a converted unit
     word (sau, hazaar, lakh, crore) needs a digit, number word, fraction word or just-
     converted word before it; a converted fraction word (dedh, dhai, saadhe, sava, paune)
     needs a digit, number, unit or clock word (or a just-converted word) after it. The one
     exception is a fraction + unit pair of two unknown words ("देड सो"), which vouch for
     each other if each resolves uniquely and the pair touches an anchor.

Scope is number words, hazaar/lakh/crore/sau, dedh/dhai/saadhe/sava/paune, rupaye, baje,
month and weekday names. Digits, names, yes/no words, correction markers, letters and a
list of common function words are never touched.
"""

from __future__ import annotations

import itertools
import re

from . import tables as T

THRESHOLD = 1.0
VOWEL_COST, SOFT_COST, HARD_COST = 0.25, 0.5, 1.25
_VOWELS = frozenset("aeiou")
_SOFT_PAIRS = frozenset(frozenset(p) for p in ("Cj", "kg", "pb", "mn", "dr"))
_SOFT_DROP = frozenset("nmh")

# Pairs of table words (canonical forms) that must never be merged: if a heard token is
# within THRESHOLD of both, tolerance refuses it. Identical-skeleton pairs must be listed.
NEVER_MERGE: frozenset[frozenset[str]] = frozenset(
    frozenset(p)
    for p in (
        ("saat", "saath"),
        ("paanch", "pachas"),
        ("char", "chaalis"),
        ("teen", "tees"),
        ("nau", "nabbe"),
    )
)
_PARTNERS: dict[str, set[str]] = {}
for _pair in NEVER_MERGE:
    for _a, _b in itertools.permutations(_pair, 2):
        _PARTNERS.setdefault(_a, set()).add(_b)

# --- phonetic skeleton -----------------------------------------------------------------
def _table(spec: str) -> dict[str, str]:
    return dict(item.split(":") for item in spec.split())


_DEV_CONSONANTS = _table(
    "क:k ख:k ग:g घ:g ङ:n च:C छ:C ज:j झ:j ञ:n ट:t ठ:t ड:d ढ:d ण:n त:t थ:t द:d ध:d न:n "
    "प:p फ:p ब:b भ:b म:m य:y र:r ल:l व:v श:s ष:s स:s ह:h ळ:l"
)
_DEV_VOWELS = _table("अ:a आ:a इ:i ई:i उ:u ऊ:u ए:e ऐ:e ओ:o औ:o ऑ:o ऋ:ri")
_DEV_MATRAS = _table("ा:a ि:i ी:i ु:u ू:u े:e ै:e ो:o ौ:o ॉ:o ृ:ri")
_VIRAMA = "्"
_ANUSVARA = "ं"
_VISARGA_ETC = "ःऽ"
_CLUSTER_RULES = (
    ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"), ("aa", "a"),
    ("ai", "e"), ("ae", "e"), ("ei", "e"), ("au", "o"), ("ao", "o"), ("ou", "o"),
)


def _deva_to_roman(tok: str) -> str | None:
    """Transliterate to the skeleton alphabet; inherent 'a' kept except word-finally."""
    out: list[str] = []
    i, n = 0, len(tok)
    while i < n:
        ch = tok[i]
        nxt = tok[i + 1] if i + 1 < n else ""
        if ch in _DEV_CONSONANTS:
            out.append(_DEV_CONSONANTS[ch])
            if nxt in _DEV_MATRAS:
                out.append(_DEV_MATRAS[nxt])
                i += 2
            elif nxt == _VIRAMA:
                i += 2
            else:
                if nxt:
                    out.append("a")
                i += 1
        elif ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
            i += 1
        elif ch == _ANUSVARA:
            out.append("n")
            i += 1
        elif ch in _VISARGA_ETC:
            i += 1
        else:
            return None
    return "".join(out)


def _roman_prep(tok: str) -> str | None:
    if not re.fullmatch(r"[a-z]+", tok):
        return None
    s = re.sub(r"chh|ch", "C", tok).replace("sh", "s")
    s = re.sub(r"([kgjtdbp])h", r"\1", s)
    s = s.translate(str.maketrans({"z": "j", "f": "p", "w": "v", "q": "k", "c": "k"}))
    return s.replace("x", "ks")


def _fold(s: str) -> str:
    def cluster(m: re.Match) -> str:
        c = m.group()
        for a, b in _CLUSTER_RULES:
            c = c.replace(a, b)
        return re.sub(r"(.)\1+", r"\1", c)

    # Doubled consonants are kept: पच्च (pachch) must not look like पाच (paach, 5).
    return re.sub(r"[aeiou]+", cluster, s)


def skeleton(tok: str) -> str | None:
    """Phonetic skeleton of a Roman or Devanagari word, None if it cannot be mapped."""
    if any("ऀ" <= c <= "ॿ" for c in tok):
        raw = _deva_to_roman(tok)
    else:
        raw = _roman_prep(tok)
    return _fold(raw) if raw else None


def _sub_cost(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if a in _VOWELS and b in _VOWELS:
        return VOWEL_COST
    return SOFT_COST if frozenset((a, b)) in _SOFT_PAIRS else HARD_COST


def _indel_cost(a: str) -> float:
    if a in _VOWELS:
        return VOWEL_COST
    return SOFT_COST if a in _SOFT_DROP else HARD_COST


def distance(a: str, b: str) -> float:
    """Weighted edit distance between two skeletons."""
    prev = [0.0]
    for y in b:
        prev.append(prev[-1] + _indel_cost(y))
    for x in a:
        cur = [prev[0] + _indel_cost(x)]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + _indel_cost(x), cur[j - 1] + _indel_cost(y), prev[j - 1] + _sub_cost(x, y)))
        prev = cur
    return prev[-1]


# --- vocabulary ---------------------------------------------------------------------------
def _families() -> dict[str, str]:
    fam = {c: "number" for c in T.NUM_VALUE}
    fam.update({c: "scale" for c in T.SCALES})
    fam.update({c: "fraction" for c in (*T.FIXED_FRACTION, *T.FRACTION_PREFIX_DELTA)})
    fam.update({c: "currency" for c in T.CURRENCY})
    fam.update({"baje": "clock", "bajkar": "clock"})
    fam.update({c: "month" for c in T.MONTHS})
    fam.update({c: "weekday" for c in T.WEEKDAYS})
    return fam


FAMILY = _families()
_ANCHOR_FAMILIES = {"number", "scale", "fraction", "currency", "clock"}
_ANCHOR_FREE = {"currency", "weekday"}
_ANCHOR_WORDS = {c for c, f in FAMILY.items() if f in _ANCHOR_FAMILIES}


def _vocabulary() -> list[tuple[str, str, str]]:
    seen: set[tuple[str, str]] = set()
    out = []
    for variant, canon in T.VARIANTS.items():
        fam = FAMILY.get(canon)
        sk = skeleton(variant) if fam else None
        if sk and (sk, canon) not in seen:
            seen.add((sk, canon))
            out.append((sk, canon, fam))
    return out


VOCAB = _vocabulary()


def collisions() -> set[frozenset[str]]:
    """Pairs of different table words whose skeletons are identical."""
    by_skel: dict[str, set[str]] = {}
    for sk, canon, _ in VOCAB:
        by_skel.setdefault(sk, set()).add(canon)
    return {frozenset(p) for cs in by_skel.values() for p in itertools.combinations(sorted(cs), 2)}


def resolve_skeleton(skel: str, anchored: bool) -> str | None:
    """Table word for a skeleton, or None when there is no unique close match."""
    best: dict[str, float] = {}
    for sk, canon, fam in VOCAB:
        if not anchored and (fam not in _ANCHOR_FREE or len(skel) < 4 or len(sk) < 4):
            continue
        if len(skel) <= 2 or len(sk) <= 2:
            if sk != skel:
                continue
            d = 0.0
        else:
            if abs(len(sk) - len(skel)) > 2:
                continue
            d = distance(skel, sk)
            if d > THRESHOLD:
                continue
        if d < best.get(canon, float("inf")):
            best[canon] = d
    if not best:
        return None
    ranked = sorted(best.items(), key=lambda kv: (kv[1], kv[0]))
    canon, d0 = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else float("inf")
    if second - d0 < (0.25 if d0 == 0 else 0.5):
        return None
    if _PARTNERS.get(canon, set()) & best.keys():
        return None
    return canon


# --- which tokens may be touched --------------------------------------------------------------
_STOP_ROMAN = """
ka ki ke ko se me mein main mai hai hain ho hu hoon tha thi the to toh ye yeh wo woh or par pe
pr bhi hi na nhi kya kab kuch ab jab tab phir fir kal aaj wala wali jo liye lie bas abhi din
dino de dena diya sab kitna kitne kaun kahan lena leni kar kara karo karna karni raha rahi rahe
gaya gayi gaye tak ne mera meri mere tera apna apni aap hum tum unka uska iska inka
is it in on at of for with from this that my you we are was be by up as an if us so no go too
and he she oh ok hi log lag laga lage lagi won free
"""
_STOP_DEVANAGARI = """
मैं में मे मेरा मेरी मेरे है हैं हूं हो था थी थे तो ये वो और या पर पे भी ही ना क्या कब कुछ
का की के को से कि जो जी अब तब फिर कल आज वाला वाली लिए बस अभी यह वह इस उस हम तुम आप दे दिन
तू रहा रही रहे गया गई तक ने कर करो करना सब कितना लोग लग लगा लगे लगी
"""


def _never_fuzzy() -> frozenset[str]:
    words = set(_STOP_ROMAN.split()) | {T.clean_dev(w) for w in _STOP_DEVANAGARI.split()}
    words |= T.CORRECTION_MARKERS | T.FILLERS | T.YES_TOKENS | T.NO_TOKENS | set(T.LETTER_NAMES)
    for _, variants in T.GAZETTEER:
        for v in variants:
            words.update(v.lower().split())
    return frozenset(words)


_NEVER_FUZZY = _never_fuzzy()


def _eligible(tok: str) -> bool:
    return tok not in T.VARIANTS and tok not in _NEVER_FUZZY and not any(c.isdigit() for c in tok)


def _is_anchor(tok: str) -> bool:
    return tok in _ANCHOR_WORDS or tok[:1].isdigit()


_FRACTION_WORDS = frozenset({"dedh", "dhai", "saadhe", "sava", "paune"})
_UNIT_PREFIX = frozenset({"dedh", "dhai", "saadhe", "sava"})  # may stand before a bare unit word
_PAIR_FRONT = frozenset({"dedh", "dhai", "sava"})  # "dedh sau": the fraction needs no number after it
_CLOCK_WORDS = frozenset({"baje", "bajkar"})


def _is_number_word(tok: str) -> bool:
    return tok in T.NUM_VALUE or tok[:1].isdigit()


def _allowed(out: list[str], i: int, canon: str, converted: set[int]) -> bool:
    """Safety gates: tolerance must never invent a value out of a lone unit or fraction word.

    A converted unit word (sau, hazaar, lakh, crore) needs a number, a fraction word or a
    just-converted word before it. A converted fraction word needs a number, a unit or clock
    word, or a just-converted word after it.
    """
    if canon in T.SCALES:
        return i > 0 and (_is_number_word(out[i - 1]) or out[i - 1] in _UNIT_PREFIX or (i - 1) in converted)
    if canon in _FRACTION_WORDS:
        if i + 1 >= len(out):
            return False
        nxt = out[i + 1]
        return _is_number_word(nxt) or nxt in T.SCALES or nxt in _CLOCK_WORDS or (i + 1) in converted
    return True


def _resolve_pair(out: list[str], i: int, canon: str) -> str | None:
    """'dedh sau' written as two unknown words: the fraction and the unit vouch for each other.

    Both must resolve to a unique table word on their own, and the pair must touch an anchor.
    """
    if canon not in _PAIR_FRONT or i + 1 >= len(out) or not _eligible(out[i + 1]):
        return None
    skel2 = skeleton(out[i + 1])
    unit = resolve_skeleton(skel2, True) if skel2 else None
    touches = (i > 0 and _is_anchor(out[i - 1])) or (i + 2 < len(out) and _is_anchor(out[i + 2]))
    return unit if unit in T.SCALES and touches else None


def convert(toks: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """Map misspelt number-like tokens to table words.

    Returns the new token list and the (heard, table word) pairs that were applied.
    Repeats until stable, because a converted word becomes an anchor for its neighbours.
    """
    out = list(toks)
    log: list[tuple[str, str]] = []
    converted: set[int] = set()
    progress = True
    while progress:
        progress = False
        for i, tok in enumerate(out):
            if not _eligible(tok):
                continue
            skel = skeleton(tok)
            if not skel:
                continue
            front = resolve_skeleton(skel, True)
            if front in _PAIR_FRONT and (unit := _resolve_pair(out, i, front)):
                log += [(tok, front), (out[i + 1], unit)]
                out[i], out[i + 1] = front, unit
                converted.update((i, i + 1))
                progress = True
                continue
            anchored = (i > 0 and _is_anchor(out[i - 1])) or (i + 1 < len(out) and _is_anchor(out[i + 1]))
            canon = resolve_skeleton(skel, anchored)
            if canon and _allowed(out, i, canon, converted):
                out[i] = canon
                converted.add(i)
                log.append((tok, canon))
                progress = True
    return out, log
