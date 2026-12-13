"""Regenerate the two sample hypothesis files from the scenario pack.

    python examples/make_examples.py

sample_hyps_perfect.jsonl   hypothesis text == reference text.
sample_hyps_realistic.jsonl MADE UP. Reference lower-cased, except for the hand-written
                            ASR-style mistakes listed below. Not output of any real model.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "failurepack" / "scenarios" / "scenarios.jsonl"

# id -> made-up hypothesis. A (text, condition) tuple means: the clean line stays correct and
# this mistaken text is added under that condition.
MISTAKES: dict[str, str | tuple[str, str]] = {
    # amounts
    "amt-001": "mera bill ek sau rupaye ka hai",
    "amt-005": "mujhe do lakh pachis hazaar ka loan chahiye",
    "amt-006": "premium saadhe teen sau rupaye saal ka hai",
    "amt-010": "मुझे बारह हज़ार रुपये वापस चाहिए",
    "amt-014": "teen lakh mein gaadi nikal jayegi",
    "amt-018": "ek hazaar se zyada nahi de sakta",
    "amt-021": "ek crore paanch lakh ka project hai",
    "amt-026": "25000 ka limit approve hua hai",
    "amt-030": "payment pachpan hazaar aath sau rupaye ki thi",
    # phone
    "ph-001": ("mera number nau aath saat chhe paanch char teen do ek hai", "tel_mulaw"),
    "ph-003": ("number hai nau aath saat chhe paanch char teen do ek", "tel_mulaw"),
    "ph-005": "mera whatsapp number nau char aath do paanch saat chhe teen hai",
    "ph-009": "call back karna 8 8 0 0 1 1 2 2 3 8 pe",
    "ph-012": "alternate number chhe chhe paanch char char teen do ek shunya hai",
    "ph-013": "number note kijiye chhe do teen, aath ek nau, saat paanch char shunya shunya",
    "ph-018": "agent ka number hai nau shunya paanch teen ek char chhe aath saat",
    # time and date
    "td-003": ("shaam ko saadhe chhe baje aa jaana", "tel_mulaw"),
    "td-006": "dopahar do baje delivery aayegi",
    "td-007": "subah ke saadhe gyarah baje",
    "td-008": "10:30 am pe flight hai",
    "td-010": "solah august ko office band rahega",
    "td-012": "Diwali ke baad, chaudah december ko payment due hai",
    "td-014": "मंगलवार को शाम चार बजे call karna",
    "td-019": "भाई शनिवार को रात नौ बजे मिलते हैं",
    # otp and codes
    "otp-001": ("aapka OTP hai chaar paanch do", "tel_mulaw"),
    "otp-004": "code hai teen teen paanch",
    "otp-006": "OTP aaya hai aath saat chhe paanch",
    "otp-008": "PAN hai A B C D E 1 2 3 4 T",
    "otp-010": "IFSC code S B I N zero zero zero one two three five hai",
    "otp-012": "order ID O D 4 5 2 1 8 hai",
    "otp-013": "coupon code S A V E 2 laga do",
    # code-switch
    "cs-001": "please mera mobile recharge fifteen rupees ka kar do",
    "cs-003": "मेरा ऑर्डर कल deliver होना था but abhi tak nahi aaya, order ID O D 9 9 1 3 hai",
    "cs-004": "appointment ko reschedule kar do to tomorrow, dopahar baje",
    "cs-007": "sir please confirm kar dijiye ki payment char hazaar ki hui hai",
    "cs-009": "app mein login nahi ho raha, verification code hai paanch shunya teen ek ek",
    "cs-011": "my KYC is pending, kya aap mera phone number chhe saat aath nau do teen char paanch shunya verify kar sakte hain",
    "cs-012": "delivery boy ko bol dena ki parcel gate pe chhod de, total ₹14,990 hai",
    "cs-013": "aap please call back kariye after, I'm in a meeting right now",
    "cs-017": "mera name Rohan Vermaa hai, spelling R O H A N",
    "cs-020": "please ek kaam karo, mera data pack teen sau rupaye ka activate kar do",
    # names
    "nm-001": "mera naam Rahil Sharma hai",
    "nm-003": "main Suresh Eyer bol raha hoon",
    "nm-005": "mujhe Tara Motors ke showroom ka address chahiye",
    "nm-008": "maine Flipcart se order kiya tha",
    "nm-010": "hamara office Pune mein hai",
    "nm-014": "mera ghar Kotrud mein hai",
    # confirmations
    "cf-002": "haan abhi nahi",
    "cf-004": "haan haan, cancel mat karo",
    "cf-005": "haan, cancel karna, order rehne do",
    "cf-007": "haan... matlab abhi bhejiye",
    "cf-009": "bilkul, maine ye order kiya hi nahi",
    "cf-012": "theek hai, rehne do",
    "cf-015": "ji mujhe ye plan chahiye",
    # self-corrections
    "sc-001": ("mujhe tees kilo chahiye", "tel_mulaw"),
    "sc-002": "order paanch items ka hai",
    "sc-003": "mera bill do sau teen sau rupaye ka hai",
    "sc-004": "umm, wo, delivery teen baje chaar baje karwa do",
    "sc-008": "kal subah aath baje nau baje ki meeting rakhiye",
    "sc-009": "chaar paanch chhe tickets",
    "sc-010": "mera amount pachas hazaar tha paintalis hazaar",
    "sc-014": "sixty fifteen percent discount chahiye",
}


def build(scenarios: list[dict]) -> tuple[list[dict], list[dict]]:
    perfect, realistic = [], []
    for sc in scenarios:
        perfect.append({"id": sc["id"], "text": sc["text"]})
        mistake = MISTAKES.get(sc["id"])
        if mistake is None:
            realistic.append({"id": sc["id"], "text": sc["text"].lower()})
        elif isinstance(mistake, tuple):
            realistic.append({"id": sc["id"], "text": sc["text"].lower()})
            realistic.append({"id": sc["id"], "text": mistake[0], "condition": mistake[1]})
        else:
            realistic.append({"id": sc["id"], "text": mistake})
    return perfect, realistic


def main() -> None:
    scenarios = [json.loads(line) for line in SCENARIOS.read_text(encoding="utf-8").splitlines() if line.strip()]
    perfect, realistic = build(scenarios)
    for name, rows in (("sample_hyps_perfect.jsonl", perfect), ("sample_hyps_realistic.jsonl", realistic)):
        with open(Path(__file__).parent / name, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{name}: {len(rows)} lines")


if __name__ == "__main__":
    main()
