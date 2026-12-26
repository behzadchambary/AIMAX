# AIMAX SMS Gateway — Android companion

This is the Android-first SMS sender for AIMAX. It uses the phone's SIM and Android's SMS service, so carrier SMS charges are deducted from that SIM's balance/plan.

## Build
Open this folder as a Gradle project in Android Studio, install Android SDK 35, then build the debug APK. This source has not yet been built or device-tested.

## Configure the AIMAX server
Set `AIMAX_SMS_GATEWAY_TOKEN` as a long random secret in the Render Environment for the AIMAX web service. Never commit or share it publicly.

## Configure the Android app
1. Install the APK on the Android phone that contains the sending SIM.
2. Enter the AIMAX HTTPS base URL (for example `https://aimax-2sot.onrender.com`).
3. Enter the same gateway token configured in Render.
4. Grant SMS and notification permissions.
5. Start the gateway service and keep its persistent notification visible.

The phone polls the authenticated queue and sends one-time verification messages. The server marks the phone as the primary route. If a queued message has not been claimed by the phone after 45 seconds, a configured GSM modem worker may claim it as fallback.

## Important Android limitations
- The user must explicitly grant SMS permission.
- Battery optimization, force-stop, reboot, vendor background restrictions, and Android foreground-service limits can stop delivery. Reopen the app and start the service if it stops.
- SMS delivery reports from Android indicate modem/network submission status, not guaranteed handset delivery.
- Keep the phone powered, connected to the internet, and the SIM active.
- SMS charges depend on the mobile operator and the SIM plan.
- Distribution through Google Play may be restricted by its SMS permissions policy; private installation/testing may be more appropriate.
