# CallBooker — Voice Receptionist for Small Businesses

CallBooker turns a phone number into an automated front‑desk receptionist that books appointments, confirms details, and follows up with customers (SMS/email) asking for reviews. It is designed for small restaurants and local businesses who want a low-cost, production-ready automation to handle incoming calls and booking flow while keeping full control of API keys and customer data.

## Why this project
- Designed for small businesses (restaurants, salons, clinics) that need a lightweight front-desk automation.
- Low setup friction — uses Twilio for phone integration and widely available scheduling/email APIs.
- Privacy-first: never hardcode credentials; uses environment variables and `.env` for local development.

## High-level architecture

Twilio (voice/SMS) → Flask webhook server → Conversation NLU (Gemini) → TTS (ElevenLabs) → Booking API (Cal.com) → Notification/email (SendGrid or SMTP)

- Twilio: Receives calls and webhooks. Routes callers to your server and sends SMS follow-ups.
- Flask server: Validates Twilio requests, orchestrates AI conversation, calls booking API, and triggers follow-ups.
- Gemini (or another LLM): Parses caller intent and extracts structured booking details.
- ElevenLabs: Text-to-speech for synthetic voice responses (if outbound calls or callbacks are needed).
- Cal.com API: Check availability and create bookings (or swap for other calendar providers).
- SendGrid / transactional email: Send booking confirmations and a follow-up asking for a Google review.

The same business phone number (Twilio number) can be used for voice calls and SMS follow-ups; emails are sent via a separate transactional provider for deliverability and analytics.

## Features

- Natural conversation handling (LLM) and structured data extraction
- Automatic availability checks and bookings via Cal.com
- Text-to-speech voice responses for inbound/outbound calls
- SMS and email follow-ups (review requests) tied to bookings
- Environment-driven configuration (no hardcoded keys)
- Twilio request validation and basic production hardening guidance

## Quickstart (development)

1. Clone this repo and create a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in values (never commit `.env`):

```bash
cp .env.example .env
# edit .env and populate values
```

3. Run the app locally (development):

```bash
python server.py
```

4. Expose your local server for Twilio testing (ngrok) and set Twilio webhook to `https://<ngrok-id>.ngrok.io/incoming-call`.

## Environment variables (examples)

Populate these via `.env` locally or via your platform's secrets in production.

- `TWILIO_ACCOUNT_SID` — Twilio account SID
- `TWILIO_AUTH_TOKEN` — Twilio auth token
- `TWILIO_PHONE_NUMBER` — Twilio phone number (E.164 format)
- `GEMINI_API_KEY` — Google Gemini or other LLM API key
- `GEMINI_MODEL` — model name (optional)
- `ELEVENLABS_API_KEY` — Eleven Labs API key (TTS)
- `ELEVENLABS_VOICE_ID` — voice id for TTS
- `CALCOM_API_KEY` — Cal.com API key
- `SENDGRID_API_KEY` — (optional) SendGrid API key for emails
- `DATABASE_URL` — (optional) Postgres/SQLite connection string
- `FLASK_ENV` — `development` / `production`
- `SECRET_KEY` — Flask session/CSRF secret

Note: The repo uses `python-dotenv` for local development only. In production, use your host's secret manager or CI secrets.

## Production hardening checklist

1. Never commit secrets. Add `.env` to `.gitignore` (this repo includes `.env.example` only).
2. Validate Twilio requests using `X-Twilio-Signature` and `twilio.request_validator.RequestValidator`.
3. Serve via HTTPS behind a WAF/load balancer. Use Gunicorn or another WSGI server:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 server:app
```

4. Use a managed database (Postgres) for bookings and auditing; keep backups.
5. Run background workers for heavy tasks (email retries, webhooks) using Celery/RQ.
6. Add structured logging, error tracking (Sentry), and metrics (Prometheus/Grafana).
7. Rate-limit incoming requests and implement retry/backoff for API calls.
8. GDPR & privacy: collect only necessary customer data and provide opt-out for SMS.

## Twilio specifics (security & best practices)

- Configure Twilio webhooks to point to HTTPS endpoints.
- Validate incoming webhooks with the Twilio signature header.
- Store Twilio credentials in environment variables and rotate keys periodically.
- Follow Twilio messaging guidelines for review requests (opt-in, frequency limits).

## Sending review requests

Recommended flow:
1. After booking confirmation, schedule a follow-up (e.g., 24–48 hours) in a background job.
2. Send an SMS (via Twilio) with a short review link and an email (SendGrid) with a friendly request and direct link to Google Reviews.
3. Track link clicks and opt-outs; respect local marketing laws.

Example follow-up logic:

- Use the booked customer's email to send a templated message with the review URL.
- Use Twilio SMS for a short reminder; use the same Twilio phone number for consistency.

## Deployment recommendations

- Use Docker for reproducible builds and pinned Python dependencies.
- Provide a `Dockerfile` and `docker-compose.yml` for local testing and CI builds.
- Use managed hosting (AWS Elastic Beanstalk, Heroku, GCP Cloud Run) and configure secrets through the platform.

## Developer notes

- `config.py` loads environment variables and prints configuration status; it should NOT contain secrets.
- `server.py` holds webhook handlers and must validate Twilio signatures.
- `voice_agent.py` contains integration layers (LLM, TTS, booking) and should read credentials from `Config`/env.

## Where to go next

- Add a production `Dockerfile` and a simple GitHub Actions CI that runs linting and tests.
- Add a `migrations/` directory and use Alembic for DB schema changes.
- Add a background worker and scheduled job for review follow-ups.

## Contributing and security

If you find a secret committed accidentally, rotate the secret immediately and remove it from the repo history (use `git filter-repo` or contact support). Open a PR for any changes and use PR checks to prevent accidental secrets.

---

This project is focused on making simple, reliable automation accessible to small local businesses so they can handle calls and bookings professionally without heavy engineering overhead.

For questions, improvements, or help deploying to production, open an issue or reach out directly.

