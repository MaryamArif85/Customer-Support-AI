# Enterprise Customer Support AI Assistant

A modular Flask web application for an AI-powered customer support assistant. It uses the Groq API for LLM responses and a browser-based chat interface built with HTML, CSS, and vanilla JavaScript.

**Repo:** https://github.com/MaryamArif85/Customer-Support-AI

## 🚀 Live App

👉 **[Click here to open the Live App](https://customer-support-ai-lime.vercel.app/)**

![Customer-Support-AI](images/Customer-Support%20AI.png)

## Business problem

Customer support teams spend significant time answering repetitive questions. This application demonstrates how an LLM assistant can respond in a consistent, professional support voice while retaining recent conversation context. It is a support-assistant foundation, not a replacement for authenticated account systems or human escalation workflows.

## Features

- Responsive chat interface served by Flask at `GET /`.
- `POST /chat` accepts user/assistant conversation turns and returns an assistant response.
- Multi-turn context is maintained in the browser and submitted with each new message.
- New Chat resets the current conversation locally.
- Enterprise support system persona with accuracy, privacy, and escalation guidance.
- Backend validation for message shape, roles, content, final user turn, and message-count limits.
- Clear JSON errors for invalid requests, missing configuration, and provider failures.
- Secrets loaded from `.env`.
- Markdown rendering is sanitized in the browser before insertion into the page.
- Deterministic offline pytest suite mocks Groq calls.

## Project structure

```text
customer-support-ai/
├── app.py
├── test_app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── templates/
    └── index.html
```

## Requirements

- Python 3.10+
- A Groq API key
- Internet access when making live requests to Groq

## Local setup

### 1. Create and activate a virtual environment

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows Command Prompt**
```bat
python -m venv .venv
.venv\Scripts\activate.bat
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env`:

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux**
```bash
cp .env.example .env
```

Open `.env` and replace `your_groq_api_key_here` with your own Groq API key. You can keep the provided model value or set another model available to your Groq account.

### 4. Run the application

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Stop the development server with `Ctrl+C`.

### 5. Run tests

```bash
pytest -v
```

Tests mock the Groq SDK, so they do not require a real API key or network access.

![Pytest-Results](images/pytest-result.png)

## API contract

### `GET /`

Returns the chat interface HTML page.

### `POST /chat`

Request content type: `application/json`

Request body:
```json
{
  "messages": [
    {"role": "user", "content": "My order is delayed."},
    {"role": "assistant", "content": "I'm sorry to hear that. I can help."},
    {"role": "user", "content": "What should I do next?"}
  ]
}
```

Success response (`200`):
```json
{
  "response": "I can help you with the next steps..."
}
```

Error response example (`400`, `502`, or `503`):
```json
{
  "error": "A clear, user-safe explanation."
}
```

Validation rules:
- The request must be JSON containing a non-empty `messages` array.
- Each item must be an object with `role` equal to `user` or `assistant`.
- `content` must be a non-empty string and no longer than 12,000 characters.
- The array may contain at most 20 messages.
- The last message must have the `user` role.
- The server prepends its own system prompt; clients cannot provide a system role.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `GROQ_API_KEY` | Secret API key used by the Groq SDK | Required |
| `GROQ_MODEL` | Model identifier sent to Groq | `openai/gpt-oss-120b` |
| `LOG_LEVEL` | Server log verbosity | `INFO` |
| `PORT` | Local server port | `5000` |

If `GROQ_API_KEY` is missing, the endpoint returns a safe `503` JSON error. If `GROQ_MODEL` is unset or blank, the application uses the documented default model.

## Conversation memory

The browser stores the current conversation as an in-memory JavaScript array of `{role, content}` messages. Each request sends that history plus the latest user turn. Selecting **New Chat** clears the array and visible thread. The backend does not persist conversations between browser sessions or users.

The backend limits each request to 20 messages. The frontend keeps the most recent 19 prior turns before appending a new user message, keeping the request within the cap. This is short-term request context, not durable database-backed memory.

## Security and production notes

- Never commit `.env`; `.gitignore` excludes it. Use `.env.example` only as a placeholder template.
- Rotate any API key that is accidentally exposed. Do not paste secrets into support conversations or logs.
- The server never returns raw provider exception details to the browser. Detailed exceptions are logged server-side; configure log access and retention appropriately.
- Markdown output is sanitized with DOMPurify before being inserted into the page. The UI loads the `marked` and `DOMPurify` libraries from public CDNs; production deployments may self-host and pin audited versions under an approved dependency process.
- This demo has no user authentication, rate limiting, persistent storage, CSRF protection for authenticated browser sessions, or account/order-system integration. Add these controls before exposing it publicly or connecting sensitive customer data.
- Use a production WSGI server such as Gunicorn (commonly on Linux) behind HTTPS and a reverse proxy. Do not run Flask's development server as a public production server.
- Set appropriate request-size limits, monitoring, rate limits, privacy notices, retention policies, and human escalation procedures for your deployment.

## Troubleshooting

- **AI service is not configured:** ensure `.env` exists beside `app.py` and contains a valid `GROQ_API_KEY`; restart Flask after changing environment variables.
- **AI service temporarily unavailable:** check network connectivity, Groq service status, model access, and API quota. The UI preserves the conversation so you can retry.
- **Port already in use:** set another `PORT` in `.env`, then restart the app.
- **Tests fail due to imports:** activate the intended virtual environment and run `pip install -r requirements.txt`.


