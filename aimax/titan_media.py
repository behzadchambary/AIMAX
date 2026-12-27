"""Multimodal transport adapters for AIMAX TITAN.

Adapters use explicit OpenAI-compatible endpoints and disclose missing services.
"""
from __future__ import annotations
import base64, os, subprocess, tempfile, shutil
from pathlib import Path
import requests

class MediaNotConfigured(RuntimeError): pass
class MediaProviderError(RuntimeError): pass

def _auth_headers():
    key=os.getenv("AIMAX_TITAN_API_KEY","").strip() or os.getenv("AIMAX_AI_API_KEY","").strip()
    return {"Authorization":f"Bearer {key}"} if key else {}

def _request(url, *, json_body=None, data=None, files=None, timeout=120):
    if os.getenv("AIMAX_TITAN_ENGINE", "self_hosted").strip().lower() == "self_hosted":
        raise MediaNotConfigured("در حالت خودمیزبان، سرویس چندرسانه‌ای خارجی مسدود است؛ آداپتور محلی این قابلیت هنوز نصب نشده است.")
    if not url or not url.startswith(("https://","http://")):
        raise MediaNotConfigured("آدرس سرویس چندرسانه‌ای در تنظیمات سرور تعریف نشده است.")
    try:
        response=requests.post(url,json=json_body,data=data,files=files,headers=_auth_headers(),
                               timeout=(10,max(5,min(int(timeout),240))))
        response.raise_for_status()
        return response
    except requests.RequestException as exc:
        raise MediaProviderError("ارتباط با سرویس چندرسانه‌ای برقرار نشد.") from exc

def transcribe_audio(data: bytes, filename: str, content_type: str) -> dict:
    if not data or len(data)>20*1024*1024: raise ValueError("حجم فایل صوتی باید کمتر از ۲۰ مگابایت باشد.")
    url=os.getenv("AIMAX_TITAN_TRANSCRIPTION_URL","").strip()
    model=os.getenv("AIMAX_TITAN_TRANSCRIPTION_MODEL","").strip()
    if not url or not model: raise MediaNotConfigured("تبدیل گفتار به متن فعال نیست؛ نشانی و مدل transcription را در تنظیمات سرور وارد کنید.")
    response=_request(url,data={"model":model},files={"file":(Path(filename).name,data,content_type or "application/octet-stream")},timeout=180)
    try:
        result=response.json(); transcript=result.get("text") or result.get("transcript")
        if not isinstance(transcript,str) or not transcript.strip(): raise ValueError("empty")
        return {"text":transcript.strip(),"model":model}
    except (ValueError,AttributeError) as exc: raise MediaProviderError("پاسخ سرویس تبدیل گفتار به متن معتبر نیست.") from exc

def synthesize_speech(text: str, voice: str="") -> tuple[bytes,str,str]:
    url=os.getenv("AIMAX_TITAN_SPEECH_URL","").strip(); model=os.getenv("AIMAX_TITAN_SPEECH_MODEL","").strip()
    if not url or not model: raise MediaNotConfigured("تولید گفتار فعال نیست؛ نشانی و مدل speech را در تنظیمات سرور وارد کنید.")
    response=_request(url,json_body={"model":model,"input":text,"voice":voice or os.getenv("AIMAX_TITAN_SPEECH_VOICE","alloy"),"response_format":"mp3"},timeout=180)
    if not response.content or len(response.content)>20*1024*1024: raise MediaProviderError("فایل صوتی خروجی خالی یا بیش از حد بزرگ است.")
    return response.content,response.headers.get("Content-Type","audio/mpeg"),model

def extract_video_frames(data: bytes, filename: str, max_frames: int=6) -> list[str]:
    if not data or len(data)>80*1024*1024: raise ValueError("حجم ویدئو باید کمتر از ۸۰ مگابایت باشد.")
    frames=max(1,min(int(max_frames),6))
    with tempfile.TemporaryDirectory(prefix="aimax-video-") as directory:
        source=Path(directory)/("input"+(Path(filename).suffix.lower() or ".mp4")); source.write_bytes(data)
        pattern=str(Path(directory)/"frame-%02d.jpg")
        try:
            subprocess.run([os.getenv("FFMPEG_PATH") or shutil.which("ffmpeg") or "ffmpeg","-nostdin","-v","error","-i",str(source),"-vf","fps=1/5,scale=768:-2","-frames:v",str(frames),"-q:v","5",pattern],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=45)
        except FileNotFoundError as exc: raise MediaNotConfigured("برای درک ویدئو باید FFmpeg روی سرور نصب باشد.") from exc
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc: raise ValueError("خواندن فریم‌های ویدئو ناموفق بود؛ قالب ویدئو را بررسی کنید.") from exc
        paths=sorted(Path(directory).glob("frame-*.jpg"))
        if not paths: raise ValueError("هیچ فریم قابل‌خواندنی از ویدئو استخراج نشد.")
        output=[]
        for path in paths:
            raw=path.read_bytes()
            if len(raw)<=2*1024*1024: output.append("data:image/jpeg;base64,"+base64.b64encode(raw).decode("ascii"))
        if not output: raise ValueError("فریم‌های ویدئو از حد مجاز بزرگ‌تر هستند.")
        return output

def realtime_session() -> dict:
    url=os.getenv("AIMAX_TITAN_REALTIME_URL","").strip(); model=os.getenv("AIMAX_TITAN_REALTIME_MODEL","").strip()
    if not url or not model: raise MediaNotConfigured("مکالمه زنده فعال نیست؛ سرویس realtime در تنظیمات سرور تعریف نشده است.")
    response=_request(url,json_body={"session":{"type":"realtime","model":model,"audio":{"output":{"voice":os.getenv("AIMAX_TITAN_SPEECH_VOICE","alloy")}}}},timeout=30)
    try:
        payload=response.json(); secret=(payload.get("client_secret") or {}).get("value")
        if not secret: raise ValueError("missing secret")
        return {"session":payload,"model":model}
    except (ValueError,AttributeError) as exc: raise MediaProviderError("سرویس realtime اعتبار نشست موقت را برنگرداند.") from exc


def generate_image(prompt: str, size: str="1024x1024") -> tuple[bytes,str,str]:
    url=os.getenv("AIMAX_TITAN_IMAGE_URL","").strip()
    model=os.getenv("AIMAX_TITAN_IMAGE_MODEL","").strip()
    if not url or not model: raise MediaNotConfigured("تولید تصویر فعال نیست؛ endpoint و مدل تصویر را در تنظیمات سرور وارد کنید.")
    if size not in {"512x512","768x768","1024x1024","1024x1536","1536x1024"}: raise ValueError("ابعاد تصویر پشتیبانی نمی‌شود.")
    response=_request(url,json_body={"model":model,"prompt":prompt,"size":size,"n":1,"response_format":"b64_json"},timeout=240)
    try:
        payload=response.json()
        encoded=payload["data"][0]["b64_json"]
        raw=base64.b64decode(encoded,validate=True)
        if not raw or len(raw)>20*1024*1024: raise ValueError("image size")
        return raw,"image/png",model
    except (ValueError,KeyError,IndexError,TypeError) as exc: raise MediaProviderError("پاسخ مدل تولید تصویر معتبر نیست؛ خروجی base64_json لازم است.") from exc


def generate_music(prompt: str, duration: int=30, output_format: str="mp3") -> tuple[bytes,str,str]:
    url=os.getenv("AIMAX_TITAN_MUSIC_URL","").strip()
    model=os.getenv("AIMAX_TITAN_MUSIC_MODEL","").strip()
    if not url or not model: raise MediaNotConfigured("تولید موسیقی فعال نیست؛ endpoint و مدل موسیقی را در تنظیمات سرور وارد کنید.")
    if not 5<=int(duration)<=120 or output_format not in {"mp3","wav","ogg"}: raise ValueError("مدت یا قالب موسیقی معتبر نیست.")
    response=_request(url,json_body={"model":model,"prompt":prompt,"duration":int(duration),"format":output_format},timeout=240)
    mime=response.headers.get("Content-Type","")
    if mime.startswith("audio/"):
        raw=response.content
    else:
        try:
            payload=response.json()
            encoded=payload.get("audio_base64") or payload.get("b64_audio")
            raw=base64.b64decode(encoded,validate=True)
        except (ValueError,TypeError,AttributeError) as exc: raise MediaProviderError("پاسخ مدل موسیقی باید فایل صوتی یا audio_base64 باشد.") from exc
    if not raw or len(raw)>40*1024*1024: raise MediaProviderError("فایل موسیقی خروجی خالی یا بیش از حد بزرگ است.")
    return raw,("audio/"+("mpeg" if output_format=="mp3" else output_format)),model
