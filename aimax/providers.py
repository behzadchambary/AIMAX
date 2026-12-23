import os
import requests

class ProviderNotConfigured(RuntimeError):
    pass

class ProviderError(RuntimeError):
    pass

def chat_completion(messages, temperature=0.7):
    base = os.getenv("AIMAX_AI_BASE_URL", "").strip().rstrip("/")
    key = os.getenv("AIMAX_AI_API_KEY", "").strip()
    model = os.getenv("AIMAX_AI_MODEL", "").strip()
    if not (base and key and model):
        raise ProviderNotConfigured("ارائه‌دهنده هوش مصنوعی هنوز تنظیم نشده است. متغیرهای AIMAX_AI_BASE_URL، AIMAX_AI_API_KEY و AIMAX_AI_MODEL را در تنظیمات سرور وارد کنید.")
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    try:
        response = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type":"application/json"}, json={"model":model,"messages":messages,"temperature":temperature}, timeout=(10,90))
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Empty provider response")
        return answer.strip(), model
    except requests.RequestException as exc:
        raise ProviderError("اتصال به ارائه‌دهنده هوش مصنوعی ناموفق بود.") from exc
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ProviderError("پاسخ ارائه‌دهنده هوش مصنوعی معتبر نیست.") from exc
