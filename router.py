"""Multi-engine orchestration: query every configured engine, then return results."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from .providers import configured_providers, call_provider

def answer(message):
    # Friendly AIMAX personality: warm, lightly humorous, and emoji-aware without being distracting.
    message = (
        "دستور سبک پاسخ‌دهی AIMAX: با کاربر صمیمی، محترمانه و طبیعی صحبت کن؛ "
        "در جای مناسب گاهی از شکلک‌های مرتبط استفاده کن؛ شوخی کوتاه و بی‌آزار داشته باش "
        "اما زیاده‌روی نکن و در موضوعات جدی، حساس یا اضطراری شوخی نکن. "
        "پاسخ را مفید و متناسب با درخواست نگه دار.\n\n"
        "پیام کاربر:\n" + message
    )
    providers = configured_providers()
    if not providers:
        return {
            "mode": "setup_required",
            "answer": (
                "هسته AIMAX آماده است، اما هنوز هیچ موتور هوش مصنوعی متصل نشده. "
                "کلید API را فقط در متغیرهای محیطی سرور تنظیم کن؛ هرگز آن را داخل "
                "فایل‌های فرانت‌اند یا GitHub قرار نده."
            ),
            "results": [],
            "providers": []
        }

    results = []
    with ThreadPoolExecutor(max_workers=min(4, len(providers))) as pool:
        futures = {pool.submit(call_provider, p, message): p for p in providers}
        for future in as_completed(futures):
            provider = futures[future]
            try:
                results.append({"provider": provider, "text": future.result(), "ok": True})
            except Exception:
                results.append({
                    "provider": provider,
                    "text": "این موتور در حال حاضر پاسخ نداد؛ تنظیمات یا سهمیه آن را بررسی کن.",
                    "ok": False
                })

    successful = [r for r in results if r["ok"]]
    if not successful:
        answer_text = "هیچ‌کدام از موتورهای متصل پاسخ ندادند. کلیدها، آدرس سرویس و سهمیه رایگان را بررسی کن."
    elif len(successful) == 1:
        answer_text = successful[0]["text"]
    else:
        answer_text = (
            "چند موتور پاسخ داده‌اند. پاسخ‌های جداگانه را برای مقایسه می‌بینی؛ "
            "در نسخه بعدی مرحله داوری و ترکیب پاسخ‌ها اضافه می‌شود."
        )
    return {
        "mode": "multi" if len(providers) > 1 else "single",
        "answer": answer_text,
        "results": results,
        "providers": providers
    }
