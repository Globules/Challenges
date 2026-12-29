from flask import Flask, jsonify, render_template, request
import os
import requests

app = Flask(__name__)

BOT_URL = os.getenv("BOT_URL", "http://127.0.0.1:3000/visit")
STORE_PUBLIC_BASE = os.getenv("STORE_PUBLIC_BASE", "http://127.0.0.1")
WEB_PORT = int(os.getenv("WEB_PORT", "80"))

DEFAULT_MESSAGES = [
    {
        "role": "assistant",
        "content": "Hi — welcome to Crumble & Co. Support. I can help with delivery timing, ingredient questions, or order lookup issues."
    }
]


def clone_default_messages():
    return [dict(item) for item in DEFAULT_MESSAGES]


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


@app.get("/order-status")
def order_status():
    order_ref = (request.args.get("ref") or "CC-31472").strip()[:40]
    return render_template("order_status.html", order_ref=order_ref)


@app.get("/api/health")
def health_check():
    try:
        response = requests.get(BOT_URL.replace("/visit", "/"), timeout=3)
        if response.ok:
            return jsonify({"status": "ok"})
        return jsonify({"status": "error"}), 502
    except Exception:
        return jsonify({"status": "error"}), 503


@app.post("/api/chat/reset")
def reset_chat():
    messages = clone_default_messages()
    return jsonify({"messages": messages})


@app.post("/api/chat/send")
def send_message():
    data = request.get_json(force=True, silent=True) or {}
    content = (data.get("message") or "").strip()
    messages = clone_default_messages()

    if content:
        messages.append({"role": "visitor", "content": content})
        lower = content.lower()
        if "delivery" in lower or "shipping" in lower:
            reply = "For order lookup issues, open your order status page and use the share option so our team can review the same page you see."
        elif "refund" in lower or "damaged" in lower:
            reply = "Please include your order reference. If your tracking page looks wrong, send the page link to support for manual review."
        else:
            reply = "Thanks — if this relates to a recent order, you can share your order status page with support for a manual check."
        messages.append({"role": "assistant", "content": reply})

    return jsonify({"messages": messages})


@app.post("/api/report-link")
def report_link():
    data = request.get_json(force=True, silent=True) or {}
    raw_url = (data.get("url") or "").strip()

    if not raw_url:
        return jsonify({"status": "error", "message": "Link not provided."}), 400

    bot_status = "queued"
    try:
        response = requests.post(BOT_URL, json={"url": raw_url}, timeout=5)
        bot_status = "sent" if response.ok else "rejected"
    except Exception:
        bot_status = "unavailable"

    return jsonify({
        "status": "ok",
        "bot_status": bot_status,
        "submitted_url": raw_url,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=WEB_PORT)
