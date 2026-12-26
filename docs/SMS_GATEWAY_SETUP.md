# AIMAX SMS Gateway — phone primary, GSM modem fallback

## Delivery order
1. Android companion phone is the primary sender. SMS is sent using the phone's SIM and billed by its carrier.
2. The independent GSM modem is the fallback sender. It can claim a job if the phone has not claimed it within 45 seconds, or after the phone reports a send failure.
3. Both devices authenticate with the server-side `AIMAX_SMS_GATEWAY_TOKEN` and use the same queue API. Never put this token in Git or a public issue.

## Render
Create a long random token and add it as `AIMAX_SMS_GATEWAY_TOKEN` in the AIMAX web service Environment. Restart/redeploy the service after saving it. The server returns a clear configuration error when this value is missing.

## Android primary sender
Build and install the project in `android-sms-gateway/`. Configure the Render service URL and gateway token in the app, grant SMS/notification permissions, and start its foreground service. The Android service polls `POST /api/sms-gateway/claim` with `device_type=phone`, sends the message with the phone SIM, and reports the result.

## GSM modem fallback worker
Connect a supported USB GSM modem to a computer or small Linux host that can reach the internet and the modem serial port. Install dependencies with `pip install requests pyserial`, then set:
- `AIMAX_SMS_GATEWAY_URL` — AIMAX HTTPS base URL
- `AIMAX_SMS_GATEWAY_TOKEN` — same secret as Render
- `AIMAX_GSM_SERIAL_PORT` — serial device such as `/dev/ttyUSB2` or the Windows COM port
- `AIMAX_GSM_BAUD` — modem baud rate (default 115200)

Run `python tools/aimax_gsm_modem_gateway.py`. The worker uses AT commands and UCS2 text mode for Persian messages. Modem firmware, SIM/operator support and serial port selection vary; verify with a test SIM before relying on fallback.

## OTP security
- Six-digit codes are generated server-side.
- A keyed hash of the code is stored for verification; the temporary SMS queue payload is encrypted at rest with a key derived from the server secret and is removed after delivery, failure or expiry.
- Codes expire after five minutes, are single-use, and allow at most five verification attempts.
- A new code is rate-limited to one request per minute and five requests per hour per phone.
- The SMS queue item expires after three minutes and is not included in normal activity logs.
- Phone and email/password user sessions are configured for twelve hours. Session expiry does not delete the account or its data.

## Important implementation status
The backend queue/API and source projects are committed, but the Android APK has not been built or tested on a physical phone, and the modem worker has not been tested with a specific modem/SIM/operator. Do not treat either sender as production-ready until both are tested end-to-end. Local encrypted persistence, resumable project state, and optional encrypted cloud sync are separate AIMAX workstreams and are not completed by this SMS gateway change.
