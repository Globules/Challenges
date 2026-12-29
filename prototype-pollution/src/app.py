from flask import Flask, jsonify, render_template, request
import os
import requests as http_requests
import uuid
import html

app = Flask(__name__)

BOT_URL = os.getenv("BOT_URL", "http://127.0.0.1:3000/visit")
STORE_PUBLIC_BASE = os.getenv("STORE_PUBLIC_BASE", "http://127.0.0.1")

# Pending contact/review requests — stored in memory
REVIEWS = {}

PROTOTYPES = [
    {
        "id": "AX-01",
        "name": "AeroDesk Pro",
        "tagline": "Motorised standing desk with posture feedback",
        "category": "Ergonomics",
        "price": "1 290 €",
        "lead": "8–12 weeks",
        "description": (
            "Height-adjustable frame with a discreet pressure-sensor array "
            "and haptic armrest pad. BLE sync to companion app. "
            "Available in white oak and anodised black."
        ),
        "specs": ["Load capacity: 120 kg", "Height range: 60–125 cm", "BLE 5.2", "USB-C hub integrated"],
    },
    {
        "id": "LT-02",
        "name": "LumenTile",
        "tagline": "Modular ambient light panels",
        "category": "Lighting",
        "price": "340 € / panel",
        "lead": "4–6 weeks",
        "description": (
            "Magnetically-interlocking panels that negotiate colour and "
            "brightness over a mesh protocol. No hub required. "
            "Ships in sets of 3, 6 or 12."
        ),
        "specs": ["2 700–6 500 K", "CRI > 95", "Zigbee + BLE", "Max 48 panels per mesh"],
    },
    {
        "id": "PA-03",
        "name": "PocketAir",
        "tagline": "Wearable real-time air quality monitor",
        "category": "Health",
        "price": "219 €",
        "lead": "2–3 weeks",
        "description": (
            "Clip-on sensor measuring PM2.5, CO₂, VOCs and humidity. "
            "Data streams over BLE and generates a daily exposure score. "
            "IP54, 72 h battery."
        ),
        "specs": ["PM2.5 / CO₂ / VOC / RH", "BLE 5.0", "IP54", "72 h battery"],
    },
    {
        "id": "FF-04",
        "name": "FlatForge",
        "tagline": "Portable PID induction workbench",
        "category": "Workshop",
        "price": "490 €",
        "lead": "6–8 weeks",
        "description": (
            "Foldable induction surface for small metalwork, reflow soldering "
            "and heat-shrink. Four independent PID zones, USB-C powered, "
            "fits in a 15″ laptop bag."
        ),
        "specs": ["4 × PID zones", "Max 450 °C", "USB-C PD 100 W", "Folds to 32 × 22 cm"],
    },
]


@app.get("/")
def index():
    return render_template("index.html", prototypes=PROTOTYPES)


@app.get("/order/<proto_id>")
def order(proto_id):
    proto = next((p for p in PROTOTYPES if p["id"] == proto_id), None)
    if not proto:
        return "Product not found", 404
    return render_template("order.html", proto=proto)


@app.post("/api/contact")
def contact():
    """
    Receive a contact/review request.
    Stores the submitted URL and sends it to the admin bot for review.
    """
    data = request.get_json(force=True, silent=True) or {}
    review_url = (data.get("url") or "").strip()
    name = html.escape((data.get("name") or "").strip()[:80])
    message = html.escape((data.get("message") or "").strip()[:500])

    if not review_url:
        return jsonify({"status": "error", "message": "Missing URL."}), 400

    review_id = str(uuid.uuid4())[:8]
    REVIEWS[review_id] = {"name": name, "message": message, "url": review_url}

    bot_status = "queued"
    try:
        resp = http_requests.post(BOT_URL, json={"url": review_url}, timeout=5)
        bot_status = "sent" if resp.ok else "rejected"
    except Exception:
        bot_status = "unavailable"

    return jsonify({"status": "ok", "bot_status": bot_status, "review_id": review_id})


if __name__ == "__main__":
    app.run(host="::", port=80)
