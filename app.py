from flask import Flask, request, jsonify, send_from_directory
from aimax.router import answer
import os

app = Flask(__name__, static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

@app.get("/")
def home():
    return send_from_directory("static", "index.html")

@app.get("/api/health")
def health():
    from aimax.providers import configured_providers
    return jsonify({
        "ok": True,
        "app": "AIMAX",
        "configured_providers": configured_providers()
    })

@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "پیام خالی است."}), 400
    if len(message) > 12000:
        return jsonify({"error": "پیام بیش از حد طولانی است."}), 413
    try:
        result = answer(message)
        return jsonify(result)
    except Exception as exc:
        app.logger.exception("Chat request failed")
        return jsonify({"error": "خطای داخلی سرور. تنظیمات موتور هوش مصنوعی را بررسی کنید."}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
