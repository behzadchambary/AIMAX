# AIMAX TITAN — private Android-hosted inference

This mode keeps the model weights and inference process on the owner's Android device. Render only forwards authenticated chat requests to the private model endpoint. No paid AI API is used. The phone must remain powered, online, and running the model server; inference speed and model size depend on the phone's RAM and chipset.

## Server-side Render settings

Add these variables to the AIMAX web service environment (never commit their values):

- `AIMAX_TITAN_REMOTE_URL`: HTTPS base URL of the owner's private model endpoint, with no trailing slash.
- `AIMAX_TITAN_REMOTE_TOKEN`: a random secret of at least 32 characters; must match llama-server's API key.
- `AIMAX_TITAN_REMOTE_MODEL`: `titan-device` (default).
- `AIMAX_TITAN_REMOTE_TIMEOUT`: `180` (default seconds).

Do not set the URL to a plain HTTP address. Do not expose a model server without an authentication token. Never put the token in the Git repository, chat, screenshots, or a public URL.

## Android host setup (Termux)

1. Install Termux from its official F-Droid or GitHub distribution, open it, and update packages:
   `pkg update && pkg upgrade`
2. Install build tools:
   `pkg install git cmake clang make curl openssl`
3. Build llama.cpp for the phone:
   ```sh
   git clone https://github.com/ggml-org/llama.cpp
   cd llama.cpp
   cmake -B build -DGGML_OPENMP=ON
   cmake --build build --config Release -j 2
   ```
   Building may take a long time and requires free storage and RAM. If the build fails, stop and share the error text (not secrets).
4. Create a private model directory and download a GGUF model that fits the device. Start with a small 1.5B/3B instruct model in Q4_K_M quantization; choose a larger model only after checking available RAM. Model weights can be several GB. Check the model publisher's license before use.
5. Generate a server token locally:
   `openssl rand -hex 32`
   Keep it private. Do not paste it into ChatGPT.
6. Start llama-server with the model file and token:
   ```sh
   ./build/bin/llama-server -m /absolute/path/to/model.gguf --host 127.0.0.1 --port 8080 --api-key YOUR_RANDOM_TOKEN --ctx-size 4096 -t 4
   ```
   Replace the model path and token locally. Do not bind to 0.0.0.0.
7. Publish the loopback service through a trusted HTTPS tunnel that supports a private/authenticated origin. Configure the tunnel to forward to `http://127.0.0.1:8080`. Do not use a public unauthenticated tunnel. The bearer token remains required by llama-server.
8. Set the Render URL to the tunnel's HTTPS origin and the Render token to the same random token. Save and deploy. Check `/api/health` and TITAN status; a configured flag alone is not proof that the phone is reachable.
9. Keep Termux and llama-server running. Android battery optimization may stop background processes; disable optimization for Termux if needed.

## Operational limits

- This is free software and avoids per-request AI API charges, but requires device electricity, storage, mobile data/Wi-Fi, and an always-on phone.
- A free tunnel may have changing URLs or usage limits. If its URL changes, update Render's `AIMAX_TITAN_REMOTE_URL`.
- A phone is not a reliable 24/7 production server. Do not promise uptime or high throughput.
- The remote endpoint is only an inference transport. It does not install model weights automatically or turn a small model into a frontier model.
- The current bridge forwards text chat completions. Image/audio/video models require separate local model servers and adapters.
