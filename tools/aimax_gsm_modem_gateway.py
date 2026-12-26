#!/usr/bin/env python3
"""AIMAX GSM modem fallback worker.

Requires: pip install requests pyserial
The modem is only used as fallback after the Android phone route times out or fails.
"""
import os
import time
import json
import logging
import requests
import serial

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("aimax-gsm-gateway")

BASE = os.environ["AIMAX_SMS_GATEWAY_URL"].rstrip("/")
TOKEN = os.environ["AIMAX_SMS_GATEWAY_TOKEN"]
PORT = os.environ["AIMAX_GSM_SERIAL_PORT"]
BAUD = int(os.getenv("AIMAX_GSM_BAUD", "115200"))
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}


def api(path, payload):
    response = requests.post(BASE + path, headers=HEADERS, json=payload, timeout=15)
    response.raise_for_status()
    return response.json()


def read_until(modem, marker, timeout=12):
    deadline = time.time() + timeout
    buffer = b""
    while time.time() < deadline:
        if modem.in_waiting:
            buffer += modem.read(modem.in_waiting)
            if marker in buffer:
                return buffer
        time.sleep(0.1)
    raise TimeoutError(f"Modem response timeout: {buffer[-200:]!r}")


def ucs2(value):
    return value.encode("utf-16-be").hex().upper()


def send_sms(modem, phone, message):
    # UCS2 mode supports Persian text on compatible GSM modems.
    modem.write(b'AT+CMGF=1\r')
    read_until(modem, b"OK")
    modem.write(b'AT+CSCS="UCS2"\r')
    read_until(modem, b"OK")
    destination = ucs2("+" + phone.lstrip("+"))
    modem.write(('AT+CMGS="' + destination + '"\r').encode("ascii"))
    read_until(modem, b">")
    modem.write(ucs2(message).encode("ascii") + bytes([26]))
    result = read_until(modem, b"OK", timeout=45)
    if b"+CMS ERROR" in result or b"ERROR" in result:
        raise RuntimeError(result.decode("ascii", "replace")[-200:])


def main():
    with serial.Serial(PORT, BAUD, timeout=1, write_timeout=5) as modem:
        modem.write(b"AT\r")
        read_until(modem, b"OK")
        log.info("GSM modem connected; waiting for fallback jobs")
        while True:
            try:
                result = api("/api/sms-gateway/claim", {"device_type": "modem"})
                job = result.get("job")
                if not job:
                    time.sleep(4)
                    continue
                try:
                    send_sms(modem, job["to"], job["text"])
                    api("/api/sms-gateway/result", {"job_id": job["id"], "status": "sent"})
                    log.info("Fallback SMS submitted")
                except Exception as exc:
                    log.warning("Fallback SMS failed: %s", type(exc).__name__)
                    api("/api/sms-gateway/result", {"job_id": job["id"], "status": "failed", "error": type(exc).__name__})
            except Exception as exc:
                log.warning("Gateway/modem connection issue: %s", type(exc).__name__)
                time.sleep(8)


if __name__ == "__main__":
    main()
