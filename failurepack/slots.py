"""Hinglish slot normaliser and extractors.

`extract(text, slot_type)` returns every candidate value of that slot type found in
`text`, in order of appearance (for corrections: the value after the last correction
first). Strict scoring looks at the first candidate; lenient scoring at all of them.
All rules live in `tables.py`.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from fractions import Fraction

from . import tables as T
from . import tolerant as TOL

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_DIGIT_TOKEN = re.compile(r"^\d+(?:-\d+)*$")
_DOTTED_DIGITS = re.compile(r"^\d+(?:\.\d+){2,}$")  # 9.8.7.6.5.4.3.2.1.0
_DECIMAL_TOKEN = re.compile(r"^\d+(?:\.\d+)?$")
_CLOCK_TOKEN = re.compile(r"^(\d{1,2})([:.])(\d{2})$")
_DATE_TOKEN = re.compile(r"^(\d{1,2})[/-](\d{1,2})(?:[/-]\d{2,4})?$")
_DOTTED_DATE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{2,4})$")
_MIXED_TOKEN = re.compile(r"^(?=.*[a-z])(?=.*\d)[a-z0-9]{3,}$")
_PHONE_PREFIXES = ("0091", "910", "91", "0")  # +91 (spoken zero zero nine one), 91 0..., 91, trunk 0
_DAYS_IN_MONTH =(31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


# --- normalisation -----------------------------------------------------------
def normalise(text: str) -> str:
    """Lower-case, strip punctuation, ASCII digits, canonical spelling variants."""
    text = T.clean_dev(text).lower().translate(_DEV_DIGITS)
    text = text.replace("₹", " rupaye ")
    text = re.sub(r"(\d)\s*/-", r"\1 rupaye ", text)  # 5000/-
    # A comma with a digit on both sides is dropped: 5,000 / 1,50,000 / 9,8,7,6. A comma
    # followed by a space is a separator and just becomes a space.
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", text)
    text = re.sub(r"(\d)\s*(am|pm)\b", r"\1 \2", text)
    text = re.sub(r"\b([ap])\.m\b\.?", r"\1m", text)
    out: list[str] = []
    last = len(text) - 1
    for i, ch in enumerate(text):
        if ch.isalnum() or unicodedata.category(ch).startswith("M"):
            out.append(ch)
        elif ch in ".:/-" and 0 < i < last and text[i - 1].isdigit() and text[i + 1].isdigit():
            out.append(ch)
        elif ch == "+":
            out.append(" plus ")
        elif ch in "'’`":
            continue
        else:
            out.append(" ")
    return " ".join(T.VARIANTS.get(tok, tok) for tok in "".join(out).split())


def tokenize(text: str, tolerant: bool = False) -> list[str]:
    """Normalised tokens. With `tolerant`, misspelt number-like words are mapped to table words."""
    toks = normalise(text).split()
    return TOL.convert(toks)[0] if tolerant else toks


def tolerant_conversions(text: str) -> list[tuple[str, str]]:
    """(heard token, table word) pairs the tolerant mode applies to `text`."""
    return TOL.convert(normalise(text).split())[1]


# --- numbers ---------------------------------------------------------------
def _num_value(tok: str) -> Fraction | None:
    if tok in T.NUM_VALUE:
        return Fraction(T.NUM_VALUE[tok])
    if _DECIMAL_TOKEN.match(tok):
        # "5.000" could be five or five thousand: ambiguous, so not a number.
        if "." in tok and len(tok.split(".")[1]) == 3:
            return None
        return Fraction(tok)
    return None


def _is_numeric_token(tok: str) -> bool:
    return (
        _num_value(tok) is not None
        or tok in T.SCALES
        or tok in T.FIXED_FRACTION
        or tok in T.FRACTION_PREFIX_DELTA
    )


def _tens_plus_unit(cur: Fraction, nxt: Fraction) -> bool:
    """English 'twenty five': a round tens value followed by a single digit."""
    return cur.denominator == 1 and nxt.denominator == 1 and 20 <= cur < 100 and cur % 10 == 0 and 0 < nxt < 10


@dataclass(frozen=True)
class _Run:
    start: int
    end: int
    value: Fraction
    has_scale: bool


def _scan_run(toks: list[str], i: int) -> _Run | None:
    """Evaluate one maximal number phrase starting at toks[i] (Indian grouping)."""
    n = len(toks)
    total = seg = Fraction(0)
    cur: Fraction | None = None
    pending: str | None = None
    has_scale = False
    j = i
    while j < n:
        t = toks[j]
        nxt = toks[j + 1] if j + 1 < n else ""
        if t == "aur":
            if j > i and _is_numeric_token(nxt):
                j += 1
                continue
            break
        if t in T.FRACTION_PREFIX_DELTA:
            if cur is None and pending is None and _num_value(nxt) is not None:
                pending = t
            elif t == "sava" and cur is None and nxt in T.SCALES:
                cur = Fraction(5, 4)
            else:
                break
        elif t in T.FIXED_FRACTION:
            if cur is not None or pending:
                break
            cur = T.FIXED_FRACTION[t]
        elif (v := _num_value(t)) is not None:
            if pending:
                cur, pending = v + T.FRACTION_PREFIX_DELTA[pending], None
            elif cur is None:
                cur = v
            elif _tens_plus_unit(cur, v):
                cur += v
            else:
                break
        elif t in T.SCALES:
            has_scale = True
            scale = T.SCALES[t]
            if scale == 100:
                seg += (cur if cur is not None else 1) * 100
            else:
                total += ((seg + (cur or 0)) or 1) * scale
                seg = Fraction(0)
            cur = None
        else:
            break
        j += 1
    if j == i:
        return None
    return _Run(i, j, total + seg + (cur or 0), has_scale)


def _runs(toks: list[str], start: int = 0) -> Iterator[_Run]:
    i = start
    while i < len(toks):
        run = _scan_run(toks, i)
        if run:
            yield run
            i = run.end
        else:
            i += 1


def _final_segment_start(toks: list[str]) -> int:
    """Index where the final (post self-correction) segment begins, else 0.

    A correction is a marker ('nahi', 'matlab', 'sorry'...) that follows an earlier
    number and is followed, past fillers, by another number.
    """
    best = 0
    for i, t in enumerate(toks):
        if t not in T.CORRECTION_MARKERS:
            continue
        j = i + 1
        while j < len(toks) and (toks[j] in T.CORRECTION_MARKERS or toks[j] in T.FILLERS):
            j += 1
        if j < len(toks) and _is_numeric_token(toks[j]) and any(_is_numeric_token(x) for x in toks[:i]):
            best = j
    return best


# --- amount / correction ------------------------------------------------------
def parse_amount(text: str, tolerant: bool = False) -> list[int]:
    toks = tokenize(text, tolerant)
    start = _final_segment_start(toks)
    relaxed = start > 0 and any(t in T.CURRENCY for t in toks)
    out = []
    for run in _runs(toks, start):
        near_currency = (run.start > 0 and toks[run.start - 1] in T.CURRENCY) or (
            run.end < len(toks) and toks[run.end] in T.CURRENCY
        )
        if (run.has_scale or near_currency or relaxed) and run.value.denominator == 1 and run.value > 0:
            out.append(int(run.value))
    return out


def parse_correction(text: str, tolerant: bool = False) -> list[str]:
    toks = tokenize(text, tolerant)
    vals = [str(int(r.value)) for r in _runs(toks, _final_segment_start(toks)) if r.value.denominator == 1]
    return list(dict.fromkeys(vals))


def numeric_values(text: str) -> list[int]:
    """All integer number phrases in order (diagnostics for reports)."""
    return [int(r.value) for r in _runs(tokenize(text)) if r.value.denominator == 1]


# --- digit strings: phone, otp, code -----------------------------------------
def _single_char(tok: str, letters: bool) -> str | None:
    if tok in T.DIGIT_WORDS:
        return str(T.DIGIT_WORDS[tok])
    if tok.isdigit() and len(tok) == 1:
        return tok
    if letters:
        if re.fullmatch(r"[a-z]", tok):
            return tok.upper()
        return T.LETTER_NAMES.get(tok)
    return None


def _element(toks: list[str], i: int, letters: bool) -> tuple[str, int] | None:
    t = toks[i]
    if t in ("double", "triple") and i + 1 < len(toks):
        ch = _single_char(toks[i + 1], letters)
        if ch:
            return ch * (2 if t == "double" else 3), 2
        return None
    if _DIGIT_TOKEN.match(t):
        return t.replace("-", ""), 1
    if _DOTTED_DIGITS.match(t) and not _DOTTED_DATE.match(t):
        return t.replace(".", ""), 1
    if (ch := _single_char(t, letters)) is not None:
        return ch, 1
    if letters and _MIXED_TOKEN.match(t):
        return t.upper(), 1
    return None


def char_runs(text: str, letters: bool = False, tolerant: bool = False) -> list[str]:
    """Maximal runs of spoken digits (and letters when `letters`), as strings."""
    toks = tokenize(text, tolerant)
    runs: list[str] = []
    cur: list[str] = []
    i = 0
    while i < len(toks):
        el = _element(toks, i, letters)
        if el:
            cur.append(el[0])
            i += el[1]
        else:
            if cur:
                runs.append("".join(cur))
            cur = []
            i += 1
    if cur:
        runs.append("".join(cur))
    return runs


def parse_phone(text: str, tolerant: bool = False) -> list[str]:
    out = []
    for run in char_runs(text, tolerant=tolerant):
        # A country or trunk prefix is stripped only when exactly 10 digits remain.
        for prefix in _PHONE_PREFIXES:
            if len(run) == 10 + len(prefix) and run.startswith(prefix):
                run = run[len(prefix):]
                break
        if len(run) == 10:
            out.append(run)
    return out


def parse_otp(text: str, tolerant: bool = False) -> list[str]:
    return [r for r in char_runs(text, tolerant=tolerant) if 4 <= len(r) <= 8]


def parse_code(text: str, tolerant: bool = False) -> list[str]:
    return [
        r for r in char_runs(text, letters=True, tolerant=tolerant)
        if 4 <= len(r) <= 20 and any(c.isalpha() for c in r) and any(c.isdigit() for c in r)
    ]


# --- time ---------------------------------------------------------------------
def _hour_at(toks: list[str], i: int) -> int | None:
    v = _num_value(toks[i]) if i < len(toks) else None
    return int(v) if v is not None and v.denominator == 1 and 0 <= v <= 24 else None


def _to_24h(h: int, period: str | None) -> int:
    if h > 12 or period is None:
        return h % 24
    if period == "pm":
        return h + 12 if h < 12 else h
    if period == "am":
        return 0 if h == 12 else h
    if period == "noon":
        return h + 12 if 1 <= h <= 6 else h
    if period == "eve":
        return h + 12 if 1 <= h <= 11 else h
    return {12: 0}.get(h, h + 12 if 6 <= h <= 11 else h)  # night


def _match_time(toks: list[str], i: int) -> tuple[int, int, int, str | None] | None:
    """Return (end, spoken_hour, minute_delta, explicit_period) for a time at toks[i]."""
    n = len(toks)
    t = toks[i]
    if m := _CLOCK_TOKEN.match(t):
        # "5:30" always; "5.30" only with a clock word after it, since 5.30 may be a number.
        follower = toks[i + 1] if i + 1 < n else ""
        hour, delta = int(m[1]), int(m[3])
        if hour > 24 or delta > 59 or (m[2] == "." and follower not in ("baje", "am", "pm")):
            return None
        end = i + 1 + (follower == "baje")
    elif t in T.FRACTION_PREFIX_DELTA and (hour := _hour_at(toks, i + 1)) is not None:
        end = i + 2
        has_baje = end < n and toks[end] == "baje"
        if not has_baje and end < n and (toks[end] in T.SCALES or toks[end] in T.CURRENCY):
            return None
        end += has_baje
        delta = int(T.FRACTION_PREFIX_DELTA[t] * 60)
    elif t in T.FIXED_FRACTION and i + 1 < n and toks[i + 1] == "baje":
        end, hour, delta = i + 2, int(T.FIXED_FRACTION[t]), 30
    elif (hour := _hour_at(toks, i)) is not None and i + 1 < n and toks[i + 1] in ("baje", "bajkar"):
        end, delta = i + 2, 0
        minute = _hour_at(toks, end)
        if toks[i + 1] == "bajkar" and minute is not None:
            end, delta = end + 1, minute
            end += end < n and toks[end] == "minute"
        elif minute is not None and end + 1 < n and toks[end + 1] == "minute":
            end, delta = end + 2, minute
    else:
        return None
    period = toks[end] if end < n and toks[end] in ("am", "pm") else None
    return end + (period is not None), hour, delta, period


def _period_cue(toks: list[str], start: int, end: int) -> str | None:
    best: tuple[int, str] | None = None
    for j in range(max(0, start - 3), min(len(toks), end + 3)):
        if start <= j < end or toks[j] not in T.PERIOD_WORDS:
            continue
        dist = start - j if j < start else j - end + 1
        if best is None or dist < best[0]:
            best = (dist, T.PERIOD_WORDS[toks[j]])
    return best[1] if best else None


def parse_time(text: str, tolerant: bool = False) -> list[str]:
    toks = tokenize(text, tolerant)
    out: list[str] = []
    i = _final_segment_start(toks)
    while i < len(toks):
        hit = _match_time(toks, i)
        if not hit:
            i += 1
            continue
        end, hour, delta, period = hit
        period = period or _period_cue(toks, i, end)
        minutes = _to_24h(hour, period) * 60 + delta
        if delta < 0 and period is None and hour == 1:
            minutes = 12 * 60 + 60 + delta  # "paune ek" with no cue: 12:45
        minutes %= 1440
        out.append(f"{minutes // 60:02d}:{minutes % 60:02d}")
        i = end
    return list(dict.fromkeys(out))


# --- date / weekday ------------------------------------------------------------
def _day_value(toks: list[str], j: int) -> int | None:
    if j < 0 or j >= len(toks):
        return None
    if toks[j] in T.DATE_ORDINALS:
        return T.DATE_ORDINALS[toks[j]]
    v = _num_value(toks[j])
    if v is None or v.denominator != 1:
        return None
    if j > 0 and (prev := _num_value(toks[j - 1])) is not None and _tens_plus_unit(prev, v):
        return int(prev + v)
    return int(v)


def _add_date(out: list[str], day: int | None, month: int) -> None:
    if day and 1 <= month <= 12 and 1 <= day <= _DAYS_IN_MONTH[month - 1]:
        out.append(f"{day:02d}-{month:02d}")


def parse_date(text: str, tolerant: bool = False) -> list[str]:
    toks = tokenize(text, tolerant)
    out: list[str] = []
    for i, t in enumerate(toks):
        if m := (_DATE_TOKEN.match(t) or _DOTTED_DATE.match(t)):
            _add_date(out, int(m[1]), int(m[2]))
        elif t in T.MONTHS:
            before = i - 2 if i >= 1 and toks[i - 1] == "tareekh" else i - 1
            day = _day_value(toks, before)
            if day is None:
                after = i + 2 if i + 1 < len(toks) and toks[i + 1] in ("ki", "ko", "ka", "ke") else i + 1
                day = _day_value(toks, after)
            _add_date(out, day, T.MONTHS[t])
    return list(dict.fromkeys(out))


def parse_weekday(text: str, tolerant: bool = False) -> list[str]:
    return list(dict.fromkeys(T.WEEKDAYS[t] for t in tokenize(text, tolerant) if t in T.WEEKDAYS))


# --- confirm -------------------------------------------------------------------
def _first_polarity(toks: list[str]) -> str | None:
    for i, t in enumerate(toks):
        if t in T.NO_TOKENS:
            return "no"
        if t in T.YES_TOKENS or (t == "theek" and toks[i + 1 : i + 2] == ["hai"]):
            return "yes"
    return None


def parse_confirm(text: str) -> list[str]:
    toks = tokenize(text)
    toks = [
        t for i, t in enumerate(toks)
        if not (t == "bilkul" and _first_polarity(toks[i + 1 : i + 3]) == "no")
    ]
    start = 0
    for i, t in enumerate(toks):
        if t in T.CONFIRM_MARKERS and _first_polarity(toks[i + 1 :]):
            start = i + 1
    answer = _first_polarity(toks[start:])
    return [answer] if answer else []


# --- names ---------------------------------------------------------------------
def _gazetteer_index() -> tuple[dict[tuple[str, ...], str], int]:
    index = {}
    for canon, variants in T.GAZETTEER:
        for v in variants:
            index[tuple(tokenize(v))] = " ".join(tokenize(canon))
    return index, max(len(k) for k in index)


_NAME_INDEX, _NAME_MAX = _gazetteer_index()


def _contains(toks: list[str], phrase: list[str]) -> bool:
    k = len(phrase)
    return k > 0 and any(toks[i : i + k] == phrase for i in range(len(toks) - k + 1))


def parse_name(text: str, value: str | None = None, aliases: tuple[str, ...] | list[str] = ()) -> list[str]:
    """Gazetteer matches (adjacent matches merge into one name).

    If `value` is given, any spelling of it or of its aliases found in the text
    is reported as `normalise(value)` and placed first.
    """
    toks = tokenize(text)
    pieces: list[tuple[int, int, str]] = []
    i = 0
    while i < len(toks):
        for k in range(min(_NAME_MAX, len(toks) - i), 0, -1):
            canon = _NAME_INDEX.get(tuple(toks[i : i + k]))
            if canon:
                pieces.append((i, i + k, canon))
                i += k
                break
        else:
            i += 1
    names: list[str] = []
    last_end = -1
    for start, end, canon in pieces:
        if start == last_end:
            names[-1] += " " + canon
        else:
            names.append(canon)
        last_end = end
    if value:
        key = normalise(value)
        if any(_contains(toks, tokenize(p)) for p in (value, *aliases)):
            names = [key] + [n for n in names if n != key and n not in key]
    return list(dict.fromkeys(names))


# --- dispatch ------------------------------------------------------------------
_TOLERANT_EXTRACTORS = {
    "amount": lambda t, tol: [str(v) for v in parse_amount(t, tol)],
    "phone": parse_phone,
    "time": parse_time,
    "date": parse_date,
    "weekday": parse_weekday,
    "otp": parse_otp,
    "code": parse_code,
    "correction": parse_correction,
}
_EXTRACTORS = {**_TOLERANT_EXTRACTORS, "confirm": parse_confirm}
SLOT_TYPES = tuple(_EXTRACTORS) + ("name",)


def extract(
    text: str,
    slot_type: str,
    *,
    value: str | None = None,
    aliases: tuple[str, ...] | list[str] = (),
    tolerant: bool = False,
) -> list[str]:
    """Candidate values of `slot_type` in `text`.

    `value`/`aliases` only matter for names. `tolerant` turns on spelling-tolerant
    matching of number-like words (see `tolerant.py`); names and yes/no are never fuzzy.
    """
    if slot_type == "name":
        return parse_name(text, value, aliases)
    if slot_type not in _EXTRACTORS:
        raise ValueError(f"unknown slot type: {slot_type}")
    if slot_type in _TOLERANT_EXTRACTORS:
        return _TOLERANT_EXTRACTORS[slot_type](text, tolerant)
    return _EXTRACTORS[slot_type](text)


def slot_key(slot: dict) -> str:
    """Comparable canonical form of a stored slot value."""
    value = str(slot["value"])
    if slot["type"] == "name":
        return normalise(value)
    return value.upper() if slot["type"] == "code" else value


def extract_for_slot(slot: dict, text: str, tolerant: bool = False) -> list[str]:
    return extract(text, slot["type"], value=slot["value"], aliases=slot.get("aliases", ()), tolerant=tolerant)
