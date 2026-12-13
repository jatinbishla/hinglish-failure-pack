# Failure report

150 scored hypotheses, 155 slots. Strict slot accuracy 40.0% (95% CI 32–48%), silent-wrong rate 20.6%, mean WER 90.1%.

Spelling-tolerant mode (misspelt number-like words mapped to table words): strict accuracy 43.9%, silent-wrong rate 20.0%. This is an upper bound that trades strictness for readability; the strict figures are the primary ones.

This is a probe, not a leaderboard. Confidence intervals come from a seeded bootstrap over scenarios and are wide at this sample size. Pattern tags are rule-based guesses from the candidates the parser found.

## By category

| category | scenarios | slots | strict | tolerant strict | lenient | silent wrong | tolerant silent wrong | critical fail | WER | strict 95% CI |
|---|---|---|---|---|---|---|---|---|---|---|
| amount | 30 | 30 | 46.7% | 56.7% | 46.7% | 26.7% | 26.7% | 53.3% | 88.5% | 30–63% |
| code-switch | 20 | 21 | 23.8% | 28.6% | 23.8% | 28.6% | 23.8% | 80.0% | 88.7% | 10–43% |
| confirm-negation | 15 | 15 | 93.3% | 93.3% | 93.3% | 0.0% | 0.0% | 6.7% | 83.3% | 80–100% |
| name-entity | 15 | 15 | 6.7% | 6.7% | 6.7% | 46.7% | 46.7% | 93.3% | 86.0% | 0–20% |
| otp-code | 15 | 15 | 13.3% | 13.3% | 13.3% | 40.0% | 40.0% | 86.7% | 85.6% | 0–33% |
| phone | 20 | 20 | 10.0% | 15.0% | 10.0% | 0.0% | 0.0% | 90.0% | 112.8% | 0–25% |
| self-correction-bargein | 15 | 15 | 66.7% | 66.7% | 66.7% | 33.3% | 33.3% | 33.3% | 81.7% | 47–87% |
| time-date | 20 | 24 | 58.3% | 62.5% | 58.3% | 0.0% | 0.0% | 45.0% | 88.6% | 36–78% |

## Ten worst scenarios

### td-014 (time-date, difficulty 3, clean)
- reference: सोमवार को शाम चार बजे call karna
- hypothesis: सोनवार को शाम चार बजेक कोल करना
- weekday expected `mon`, found nothing → `weekday_missing`
- time expected `16:00`, found nothing → `time_missing`

### sc-010 (self-correction-bargein, difficulty 2, clean)
- reference: mera amount pachas hazaar tha, sorry, paintalis hazaar
- hypothesis: मैं रहा माउन्त पैचर्स हज़ार था सौडी फेंटेलिस हज़ार
- amount expected `45000`, found 1000, 1000 → `amount_wrong_value`

### sc-009 (self-correction-bargein, difficulty 3, clean)
- reference: chaar, nahi paanch, nahi nahi, chhe... haan chhe tickets
- hypothesis: चार नहीं पांच नहीं नहीं सी एच एची हांचे टिकट्स
- correction expected `6`, found 5 → `correction_ignored`

### amt-005 (amount, difficulty 2, clean)
- reference: mujhe do lakh pachas hazaar ka loan chahiye
- hypothesis: मुझे दो लेख पाँचस हज़ार का लोन चाहे
- amount expected `250000`, found 1000 → `amount_wrong_value`

### amt-012 (amount, difficulty 2, clean)
- reference: 2 lakh 50 hazaar rupaye ka transfer karna hai
- hypothesis: ट्यू लैक्पॉज़िट हज़ार रुपाए का ट्रांसफ़ करना है
- amount expected `250000`, found 1000 → `amount_wrong_value`

### amt-017 (amount, difficulty 3, clean)
- reference: ek lakh paintalis hazaar rupaye salary hai meri
- hypothesis: कैक लेइक 45,000 रूपाइये सैलेरी है मैरी
- amount expected `145000`, found 45000 → `amount_wrong_value`

### amt-021 (amount, difficulty 3, clean)
- reference: ek crore pachas lakh ka project hai
- hypothesis: एक क्रोर पैचास लेख का प्रजेक्ट है
- amount expected `15000000`, found 10000000 → `amount_wrong_value`

### amt-024 (amount, difficulty 3, clean)
- reference: teen hazaar chaar sau paanch rupaye baaki hain
- hypothesis: तीन हज़ार सौ पांच रूपाए बाकी हैं
- amount expected `3405`, found 3105 → `amount_wrong_value`

### amt-030 (amount, difficulty 3, clean)
- reference: payment pachpan hazaar aath sau pachas rupaye ki thi
- hypothesis: फेमेंट 558155 रुपाइय की थी
- amount expected `55850`, found 558155 → `amount_wrong_value`

### cs-014 (code-switch, difficulty 2, clean)
- reference: mera plan upgrade kar do, unlimited wala, dedh sau rupees wala
- hypothesis: मैर फ्लैन अपग्रेट कर्डू अनलिमिटेड वाला डेट सौ रुपीज़ वाला
- amount expected `150`, found 100 → `fraction_word_misread`

## What broke

| pattern | count | share | meaning |
|---|---|---|---|
| `digit_drop` | 13 | 14.0% | One or more spoken digits or characters missing. |
| `double_triple_not_expanded` | 12 | 12.9% | 'double' / 'triple' digits lost or collapsed, so the digit string is too short. |
| `amount_missing` | 8 | 8.6% | No amount value found in the hypothesis at all. |
| `amount_wrong_value` | 8 | 8.6% | Amount present but a different value (not a pure scale or fraction slip). |
| `name_replaced` | 8 | 8.6% | A different known name was heard instead. |
| `switch_point_slot_dropped` | 8 | 8.6% | Slot missing in a code-switch sentence, at or near the language switch. |
| `digit_sequence_wrong` | 7 | 7.5% | Digit string differs in a way that is not a plain drop, insertion or substitution. |
| `name_dropped` | 7 | 7.5% | Name not found in the hypothesis. |
| `time_missing` | 5 | 5.4% | No time value found in the hypothesis at all. |
| `correction_ignored` | 4 | 4.3% | Self-correction not honoured: the hypothesis keeps the value the speaker retracted. |
| `date_missing` | 4 | 4.3% | No date value found in the hypothesis at all. |
| `fraction_word_misread` | 3 | 3.2% | dedh / dhai / saadhe / sava / paune amount came out as a different value. |
| `am_pm_flip` | 2 | 2.2% | Right clock time, wrong half of the day. |
| `confirm_missing` | 1 | 1.1% | No confirm value found in the hypothesis at all. |
| `digit_insertion` | 1 | 1.1% | Extra digits or characters inserted. |
| `digit_substitution` | 1 | 1.1% | Same length, one or more digits replaced. |
| `weekday_missing` | 1 | 1.1% | No weekday value found in the hypothesis at all. |

### digit_drop
- ph-002: expected `9876501234`, found nothing. heard: 987 क्रोड 65 लाक 1234 पे खॉल कर लीजिये
- ph-004: expected `9887265143`, found nothing. heard: मेरा नंबर नौ आत आत साथ दो छः पाँच एक चार तीन है
- ph-009: expected `8800112233`, found nothing. heard: खॉल बैक्कर्न 880012233 पर

### double_triple_not_expanded
- ph-003: expected `9877654321`, found nothing. heard: नंब्ब है नौ आठ डबल साथ छः पांच चार तीन दो एक
- ph-005: expected `9994825763`, found nothing. heard: मैर वाट्सअप नंबर ट्रिपल नाइन चार आठ दो पांच साथ से तीन है
- ph-010: expected `7339862514`, found nothing. heard: मर नंबर साथ डबल ती नौ आठ शे दो पांच एक चार है

### amount_missing
- amt-009: expected `125000`, found nothing. heard: कुल मिलाके सवा लेख रूपाए बन रहे हैं
- amt-013: expected `1250`, found nothing. heard: टोटल 1250 रुपीज़ होगे
- amt-014: expected `350000`, found nothing. heard: साढ़े तीन लेख में गाड़ी निकल जाएगी

### amount_wrong_value
- amt-005: expected `250000`, found 1000. heard: मुझे दो लेख पाँचस हज़ार का लोन चाहे
- amt-010: expected `12500`, found 1500. heard: मुझे बारे हज़ार पाँच सौ रुपये वापस चाहिए
- amt-012: expected `250000`, found 1000. heard: ट्यू लैक्पॉज़िट हज़ार रुपाए का ट्रांसफ़ करना है

### name_replaced
- cs-017: expected `Rohan Verma`, found rohan. heard: मैनम रोहन वर्मह है स्पेलिंग r o a j a n
- nm-001: expected `Rahul Sharma`, found rahul. heard: मेरा नाम राहुल सर्मा है
- nm-003: expected `Suresh Iyer`, found suresh. heard: माइन सुरेश आयर बोल रहा हूँ

### switch_point_slot_dropped
- cs-001: expected `50`, found nothing. heard: फ्लीज़ मेरी मोबाइल रीचार्ज 50 रुपीज़ का कार्दो
- cs-005: expected `5000`, found nothing. heard: मुझे एक emei holiday चाहिए amount है 56,000
- cs-006: expected `300000`, found nothing. heard: मेरा credit code लिमिक 3 लाध का है और सापार नहीं जाया ना

### digit_sequence_wrong
- ph-006: expected `9876543210`, found nothing. heard: मरे नंबर फ्लस 9 1 9 8 7 6 5 4 3 2 1 जिरो है
- ph-015: expected `9990123456`, found nothing. heard: कॉन्टैक्ट नंबर 099123456 है
- ph-018: expected `9053146872`, found nothing. heard: एजेंट का नंबर है 903 ने चार 4687 दो

### name_dropped
- nm-002: expected `Priya Gupta`, found nothing. heard: मेरा name प्रयागुतता है
- nm-005: expected `Tata Motors`, found nothing. heard: मुझे टाटा motors के शोरूम का अधरस चाहिए
- nm-006: expected `Lajpat Nagar`, found nothing. heard: delivery लांचपत नगर में करनी है

### time_missing
- td-003: expected `17:45`, found nothing. heard: शाम को पौनि छें बजे आ जाना
- td-004: expected `07:15`, found nothing. heard: साव साथ बाजे की ट्रेन हैं
- td-005: expected `01:30`, found nothing. heard: डेट बजे ताक रुक जाइए

### correction_ignored
- sc-002: expected `7`, found 5. heard: order 5 मतलब साथ items का है
- sc-009: expected `6`, found 5. heard: चार नहीं पांच नहीं नहीं सी एच एची हांचे टिकट्स
- sc-011: expected `17`, found 1. heard: रुको रुको एक मिनिट नंबर घलत बोल दिया संत्र नहीं सत्रा

### date_missing
- td-010: expected `15-08`, found nothing. heard: प्रिंद्र अंगस्त को ऑफ़ेस बैंड रहेगा
- td-012: expected `14-11`, found nothing. heard: दिवाली के बाद चदह नोवेम्बर को फेमेंट ड्यू है
- td-013: expected `25-12`, found nothing. heard: booking to 15 वेट से लबंटी टू की है

### fraction_word_misread
- amt-003: expected `250`, found 100. heard: मेरा बिल्भाई सौ रुपये का आया है
- cs-014: expected `150`, found 100. heard: मैर फ्लैन अपग्रेट कर्डू अनलिमिटेड वाला डेट सौ रुपीज़ वाला
- cs-020: expected `350`, found 300. heard: फ्लीज़ काम करो मेरा डेटा पैक सारे तीन सौ रुपाए का एक्टिवेट कर दो

### am_pm_flip
- cs-004: expected `15:00`, found 03:00. heard: appointment खोरी स्केजूल कर दू टमौरो दो पहर टीन बजे
- cs-019: expected `20:00`, found 08:00. heard: देखो भाई डिनर क्या रेज़रवेशन राथ के 8 बजे का है टेबल फॉर लोग

### confirm_missing
- cf-006: expected `yes`, found nothing. heard: जीहान ये नंबर सही है

### digit_insertion
- ph-007: expected `9812345678`, found nothing. heard: फ़्लस 91 98,000 123 45,678 पे मैसेज भेज दू

### digit_substitution
- otp-002: expected `482910`, found 480090. heard: autifee 480090 है

### weekday_missing
- td-014: expected `mon`, found nothing. heard: सोनवार को शाम चार बजेक कोल करना

## Tolerance audit

Spelling-tolerant mode maps a misspelt number-like word to a table word when it is a unique, close phonetic match (see README). Strict numbers above are untouched. Every slot whose reading changed is listed here.

### Rescued: not strict, strict under tolerance (6)

| id | condition | slot | expected | tolerant found | heard → table word | hypothesis |
|---|---|---|---|---|---|---|
| amt-009 | clean | amount | `125000` | 125000 | लेख → lakh | कुल मिलाके सवा लेख रूपाए बन रहे हैं |
| amt-014 | clean | amount | `350000` | 350000 | लेख → lakh | साढ़े तीन लेख में गाड़ी निकल जाएगी |
| amt-020 | clean | amount | `250` | 250 | रूप → rupaye | 250 रूप आए extra charge लगेगा |
| ph-006 | clean | phone | `9876543210` | 9876543210 | जिरो → shunya | मरे नंबर फ्लस 9 1 9 8 7 6 5 4 3 2 1 जिरो है |
| td-014 | clean | time | `16:00` | 16:00 | बजेक → bajkar | सोनवार को शाम चार बजेक कोल करना |
| cs-020 | clean | amount | `350` | 350 | सारे → saadhe | फ्लीज़ काम करो मेरा डेटा पैक सारे तीन सौ रुपाए का एक्टिवेट … |

### Missing turned into a wrong value by tolerance (0)

None.

### Strict before, not strict under tolerance (0)

None.
