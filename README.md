# Mobile YouTube Assistant

A cloud-first YouTube production assistant with:

- Android/Telegram-friendly status commands
- Scheduled morning and evening reports
- YouTube topic discovery
- Script and metadata generation hooks
- FFmpeg video rendering
- YouTube OAuth and resumable upload support
- One-upload-per-day limit
- Quality, rights, duplicate, and policy gates
- Private/unlisted pilot mode

## Quick start

1. Copy `.env.example` to `.env` and fill only the credentials you have.
2. Install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start the service:

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. Open `http://localhost:8000/docs` for the API.

## Safety

This project is **not guaranteed to earn money**. Every public upload must use original or rights-cleared content and comply with YouTube policies. The default privacy mode is `private`, and public publishing is disabled until `ALLOW_PUBLIC_UPLOAD=true`.