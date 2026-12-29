from flask import Flask, jsonify, render_template, request, url_for
import os
import uuid
import html
import requests

app = Flask(__name__)

BOT_URL = os.getenv("BOT_URL", "http://127.0.0.1:3000/visit")
STORE_PUBLIC_BASE = os.getenv("STORE_PUBLIC_BASE", "http://127.0.0.1")

CONVERSATIONS = {}

DEFAULT_MESSAGES = [
    {
        "role": "assistant",
        "content": "Hi — welcome to Crumble & Co. Support. I can help with ingredients, delivery windows, damaged orders, and store policies."
    }
]


def clone_default_messages():
    return [dict(item) for item in DEFAULT_MESSAGES]


def get_or_create_conversation(chat_id: str):
    if chat_id not in CONVERSATIONS:
        CONVERSATIONS[chat_id] = clone_default_messages()
    return CONVERSATIONS[chat_id]


@app.get("/")
def index():
    products = [
        {
            "name": "Sea Salt Chocolate Chip",
            "price": "$6.50",
            "description": "Warm vanilla dough, dark chocolate chunks, and a light sea salt finish.",
            "badge": "Best Seller"
        },
        {
            "name": "Red Velvet Crinkle",
            "price": "$6.90",
            "description": "Soft cocoa cookie with white chocolate drizzle and a bakery-style crumble.",
            "badge": "Seasonal"
        },
        {
            "name": "Toasted Pistachio Butter",
            "price": "$7.20",
            "description": "Rich butter base with roasted pistachio pieces and a subtle honey note.",
            "badge": "New"
        }
    ]
    return render_template("index.html", products=products)


@app.get("/api/health")
def health_check():
    try:
        response = requests.get(BOT_URL.replace("/visit", "/"), timeout=3)
        if response.ok:
            return jsonify({"status": "ok"})
        return jsonify({"status": "error"}), 502
    except Exception:
        return jsonify({"status": "error"}), 503



def reset_chat():
    chat_id = str(uuid.uuid4())
    CONVERSATIONS[chat_id] = clone_default_messages()
    return jsonify({"chat_id": chat_id, "messages": CONVERSATIONS[chat_id]})


@app.post("/api/chat/send")
def send_message():
    data = request.get_json(force=True, silent=True) or {}
    content = (data.get("message") or "").strip()
    chat_id = (data.get("chat_id") or "").strip() or str(uuid.uuid4())

    conversation = get_or_create_conversation(chat_id)

    if not content:
        return jsonify({"chat_id": chat_id, "messages": conversation})

    conversation.append({"role": "visitor", "content": content})

    lower = content.lower()
    if "allergen" in lower or "ingredient" in lower:
        reply = "For ingredient checks, include the cookie name and any allergy details. We keep a transcript so our team can review it if needed."
    elif "delivery" in lower or "shipping" in lower:
        reply = "Most city deliveries arrive the same day before 8 PM. For peak days, we may review your request manually."
    elif "refund" in lower or "damaged" in lower or "broken" in lower:
        reply = "I’m sorry about that. You can send this conversation to support and an agent will review the transcript."
    else:
        reply = "Thanks — I’ve added that to your conversation. If needed, send the transcript to support for manual review."

    conversation.append({"role": "assistant", "content": reply})
    return jsonify({"chat_id": chat_id, "messages": conversation})


@app.post("/api/report")
def report_transcript():
    data = request.get_json(force=True, silent=True) or {}
    chat_id = (data.get("chat_id") or "").strip()
    conversation = CONVERSATIONS.get(chat_id)

    if not chat_id or not conversation:
        return jsonify({"status": "error", "message": "Conversation not found."}), 404

    review_url = f"{STORE_PUBLIC_BASE}{url_for('review_transcript', chat_id=chat_id)}"

    bot_status = "queued"
    try:
        response = requests.post(BOT_URL, json={"url": review_url}, timeout=5)
        bot_status = "sent" if response.ok else "rejected"
    except Exception:
        bot_status = "unavailable"

    return jsonify({
        "status": "ok",
        "bot_status": bot_status,
        "review_url": review_url
    })


def render_support_message(content: str) -> str:
    # Intended to preserve customer formatting such as line breaks and copied order details.
    # The current implementation keeps rich content as-is.
    return content.replace("\n", "<br>")


@app.get("/review/<chat_id>")
def review_transcript(chat_id):
    conversation = CONVERSATIONS.get(chat_id)
    if not conversation:
        return "Transcript not found.", 404

    rendered_messages = []
    for message in conversation:
        rendered_messages.append({
            "role": html.escape(message.get("role", "visitor")),
            "content": render_support_message(message.get("content", ""))
        })

    return render_template("review.html", transcript=rendered_messages, chat_id=chat_id)


if __name__ == "__main__":
    app.run(host="::", port=80)
