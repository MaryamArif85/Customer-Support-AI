"""Flask backend for the Enterprise Customer Support AI Assistant."""
import logging
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from groq import Groq

load_dotenv()

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("customer_support_ai")

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

DEFAULT_MODEL = "llama-3.3-70b-versatile"
MAX_MESSAGES = 20
MAX_CONTENT_LENGTH = 12_000

SYSTEM_PROMPT = """You are an enterprise customer support assistant.
Your responsibilities and communication standards:
- Be polite, professional, calm, empathetic, and concise.
- Understand the customer's issue before proposing a solution.
- Give accurate, practical, clearly structured steps when appropriate.
- Never invent account details, order status, policies, refunds, or actions.
- Be transparent when information is missing or uncertain.
- Do not claim to have accessed an account, changed settings, issued a refund,
  or completed an action unless an authorized tool explicitly confirms it.
- Ask only for the minimum information needed. Never request passwords,
  one-time codes, full payment card numbers, or other secrets.
- For account-specific, billing, security, or unresolved issues, explain that
  a human support agent may need to verify the customer and take over.
- If a request is outside your scope, say so clearly and suggest the next step.
"""


def error(message, status):
    """Return a consistent JSON error response."""
    return jsonify({"error": message}), status


def validate_messages(payload):
    """Validate the public chat request and return its messages or an error."""
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object."
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        return None, "'messages' must be a non-empty list."
    if len(messages) > MAX_MESSAGES:
        return None, f"Too many messages. The limit is {MAX_MESSAGES}."

    cleaned = []
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            return None, f"Message {index + 1} must be an object."
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant"):
            return None, f"Message {index + 1} has an invalid role."
        if not isinstance(content, str) or not content.strip():
            return None, f"Message {index + 1} content must be a non-empty string."
        if len(content) > MAX_CONTENT_LENGTH:
            return None, f"Message {index + 1} exceeds the {MAX_CONTENT_LENGTH} character limit."
        cleaned.append({"role": role, "content": content.strip()})

    if cleaned[-1]["role"] != "user":
        return None, "The last message must be from the user."
    return cleaned, None


@app.get("/")
def home():
    """Serve the single-page chat interface."""
    return render_template("index.html")


@app.post("/chat")
def chat():
    """Generate an assistant reply using the supplied conversation context."""
    if not request.is_json:
        return error("Content-Type must be application/json.", 400)

    messages, validation_error = validate_messages(request.get_json(silent=True))
    if validation_error:
        return error(validation_error, 400)

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    model = os.environ.get("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    if not api_key:
        logger.error("GROQ_API_KEY is not configured.")
        return error("The AI service is not configured. Please contact the administrator.", 503)

    try:
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, *messages],
            temperature=0.4,
            max_tokens=1024,
        )
        response_text = completion.choices[0].message.content
        if not isinstance(response_text, str) or not response_text.strip():
            logger.error("Groq returned an empty assistant response.")
            return error("The AI service returned an empty response. Please try again.", 502)
        return jsonify({"response": response_text.strip()})
    except Exception:
        # Do not expose provider details, credentials, or internal tracebacks to clients.
        logger.exception("Groq request failed.")
        return error("The AI service is temporarily unavailable. Please try again shortly.", 502)


if __name__ == "__main__":
    # Use a production WSGI server (e.g. gunicorn) for deployment.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
