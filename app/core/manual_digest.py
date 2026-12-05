"""خلاصه‌یِ روزانه‌یِ «تأییدهایِ دستیِ کارت‌به‌کارت» برایِ مالک (E1، ۱.۲.۳).

پولِ کارت‌به‌کارت در حسابِ خودِ فروشنده است و برنامه نمی‌تواند واریز را ببیند؛ پس هر تأییدِ دستی «اعتماد» است. این خلاصه
تأییدهایِ ۲۴ ساعتِ اخیر را (جمع، چه کسی، و کدام‌ها با مبلغِ رسیدِ ناهماهنگ تأیید شدند) یک‌بار در روز برایِ مالک می‌فرستد تا اگر
چیزی از خودش نبود (مثلاً دسترسیِ یک مدیر یا برنامه‌یِ باز) همان روز بفهمد. فقط وقتی آن روز تأییدی بوده پیام می‌دهد.
"""

from __future__ import annotations

from typing import Optional

DIGEST_HOUR = 21  # ساعتِ محلی؛ از این ساعت به بعد یک‌بار در روز


def who_label(by: str) -> str:
    if by in ("owner", "app"):
        return "خودت (برنامه)"
    if by.startswith("manager:"):
        return "مدیر " + by.split(":", 2)[-1]
    return by or "نامعلوم"


def build_digest(rows: list) -> Optional[str]:
    """متنِ خلاصه یا ``None`` اگر تأییدی نبود."""
    if not rows:
        return None
    total = sum(int(r.get("total_irr") or 0) for r in rows)
    by_who: dict = {}
    for row in rows:
        by_who[who_label(str(row.get("confirmed_by") or ""))] = by_who.get(who_label(str(row.get("confirmed_by") or "")), 0) + 1
    lines = [f"🧾 تأییدِ دستیِ امروز: {len(rows)} سفارش، جمعاً {total:,} ریال."]
    lines.append("چه کسی تأیید کرد: " + "، ".join(f"{name} ({count})" for name, count in sorted(by_who.items())) + ".")
    bad = [r for r in rows if r.get("match_state") == "amount_mismatch"]
    none = [r for r in rows if r.get("match_state") in ("none", "")]
    if bad:
        lines.append("⚠️ با مبلغِ رسیدِ ناهماهنگ تأیید شد:")
        for r in bad[:10]:
            lines.append(f"  • سفارش #{r['id']}: رسید {int(r.get('receipt_amount') or 0):,} در برابرِ سفارش {int(r.get('total_irr') or 0):,}")
    if none:
        lines.append(f"ℹ️ {len(none)} سفارش بدونِ رسیدِ قابلِ مقایسه تأیید شد: " + "، ".join(f"#{r['id']}" for r in none[:10]) + ".")
    lines.append("اگر تأییدی از خودت یا مدیرانت نبود، رمزِ حسابِ ربات و دسترسیِ مدیران را بازبینی کن.")
    return "\n".join(lines)
