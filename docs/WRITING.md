# Writing rules

How we write the app's texts, the bot's default messages, the README, release notes and the changelog.
`tests/test_text_quality.py` enforces the mechanical parts.

## Voice

- **The app talks to the shop owner with «تو».** Spoken, simple Persian: «می‌شه»، «می‌تونی»، «رو». No formal verb forms
  such as «می‌شود» or «را» in the same app.
- **The bot talks to the customer with «شما».** Warm and short. No «لطفاً», no «با تشکر», no stiff «بفرمایید».
  Button labels stay short and neutral.
- English is plain too: short sentences, active verbs, no marketing voice.

## Write it like a person

- Short, specific sentences. One idea each.
- A real example beats an adjective: «پیراهنِ مشکی چنده؟» and the answer.
- Say what the screen does, not how clever it is.
- Every claim can be checked: a number, a real feature. If it was not tested, do not write that it works.
- Explain a technical term the first time, or leave it out.
- Name a button exactly as it appears in the app. The test checks every «quoted» name against the real labels.

## Banned

- Hype: «انقلابی»، «بی‌نظیر»، «قدرتمند»، «بی‌دردسر»، «فوق‌العاده»، «بهترین»; *revolutionary, seamless, powerful,
  cutting-edge, game-changing, effortless, next-generation, unleash, supercharge, empower*.
- Vague AI claims such as «با هوش مصنوعیِ پیشرفته».
- Piles of emoji, symmetrical triples ("fast, simple, powerful"), decorative dashes, «همچنین» and «علاوه بر این»
  chained one after another.
- Stating that something works when it was only tested on Linux or CI. Say what was actually run.

## Where the texts live

| What | File |
|---|---|
| App texts (Persian and English) | `app/i18n.py` |
| Bot messages to customers | `app/core/shop_texts.py` |
| Release notes | `.github/workflows/release.yml` and `CHANGELOG.md` |
| README | `README.md` (English) and `README.fa.md` (Persian), same structure |

When you add a text, add both languages and keep the `{placeholders}` identical.
