#!/usr/bin/env python3
"""BLE — intentionally vulnerable Halloween shopping cart."""

import json
import os
import re
import secrets
import threading
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

PORT = int(os.environ.get("PORT", "80"))
FLAG = Path(os.environ.get("FLAG_PATH", "/flag.txt")).read_text(encoding="utf-8").strip()
STATIC = Path(__file__).resolve().parent / "static"
LOCK = threading.RLock()
SESSIONS = {}
WELCOME_CREDIT = 6_600
NIGHT_CODE = "NIGHT20"
NEWS_CODE = "NEWS30"
COUPON_PERCENT = {NIGHT_CODE:20, NEWS_CODE:30}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PRODUCTS = (
    {"id":"citrus-loops","name":"Citrus Loops","subtitle":"Bright, soft & sparkling","description":"Soft fruit rings dusted with fine sugar, with notes of blood orange, lemon and pear.","price":890,"weight":"180 g","category":"Gummies","image":0,"badge":"Bestseller"},
    {"id":"berry-hearts","name":"Berry Hearts","subtitle":"Blackberry & wild strawberry","description":"Glossy berry gummies with a tender centre and a tart, sugar-kissed finish.","price":950,"weight":"160 g","category":"Gummies","image":1,"badge":"New"},
    {"id":"orchard-drops","name":"Orchard Drops","subtitle":"Hand-pulled hard candy","description":"Traditional striped drops in apple, mandarin and raspberry, finished by hand.","price":1090,"weight":"220 g","category":"Hard candy","image":2,"badge":"Small batch"},
    {"id":"cloud-twists","name":"Cloud Twists","subtitle":"Vanilla & summer fruit","description":"Pillowy marshmallow ropes folded with vanilla, peach and strawberry.","price":1250,"weight":"200 g","category":"Marshmallow","image":3,"badge":"Vegan"},
    {"id":"cocoa-crunch","name":"Cocoa Crunch","subtitle":"Dark chocolate honeycomb","description":"Airy caramel honeycomb covered in bittersweet chocolate and roasted cocoa nibs.","price":1490,"weight":"150 g","category":"Chocolate","image":4,"badge":"Staff pick"},
    {"id":"midnight-vault","name":"The Midnight Collection","subtitle":"One box. Made only once.","description":"Our numbered Halloween archive: rare fruit jellies, black cocoa truffles and hand-wrapped midnight caramels in a keepsake chest.","price":66600,"weight":"2.4 kg","category":"Gift boxes","image":5,"badge":"Only one available"},
)
BY_ID = {product["id"]: product for product in PRODUCTS}


def money(cents):
    return f"€{cents / 100:,.2f}"


def nav(active):
    links = (("home", "/", "Home"), ("store", "/store", "Shop"), ("about", "/about", "Our story"))
    return "".join(f'<a class="nav-link{" active" if active == key else ""}" href="{url}">{label}</a>' for key, url, label in links)


def shell(title, page, content):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="The October candy collection."><title>{title} — BLE</title>
<link rel="stylesheet" href="/static/style.css"></head>
<body data-page="{page}">
<div class="announcement"><span>Complimentary delivery over €45</span><span class="announcement-promo">October exclusive: <strong>NIGHT20</strong> gives 20% off The Midnight Collection</span><span>Only here until midnight</span></div>
<header class="site-header"><a class="wordmark" href="/"><i class="pumpkin-mark"></i>Halloween Store</a><nav>{nav(page)}</nav>
<div class="header-tools"><span class="credit-chip">Credit <strong id="creditValue">€66.00</strong></span><a class="cart-link" href="/cart" aria-label="Shopping bag"><span>Bag</span><b id="cartCount">0</b></a></div></header>
{content}
<footer><div><a class="wordmark footer-mark" href="/"><i class="pumpkin-mark"></i>Halloween Store</a><p>The October candy collection, available for one month only.</p></div><div><h4>Shop</h4><a href="/store">All sweets</a><a href="/store#gift-boxes">Gift boxes</a><a href="/cart">Your bag</a></div><div><h4>Information</h4><a href="/about">Our story</a><span>Delivery & returns</span><span>Open throughout October</span></div><form class="newsletter" id="newsletterForm"><h4>October newsletter</h4><p>Seasonal drops, opening hours and occasional surprises.</p><div><input id="newsletterEmail" type="email" required aria-label="Email address" placeholder="Email address"><button type="submit">Subscribe</button></div><p id="newsletterResult" class="newsletter-result" aria-live="polite"></p></form></footer>
<div id="toast" class="toast" role="status"></div><script src="/static/app.js" defer></script></body></html>'''


HOME = '''<main>
<section class="hero"><div class="hero-image"></div><div class="hero-copy"><div class="season-stamp"><i class="pumpkin-outline"></i><span><b>31 October</b><small>The annual midnight release</small></span></div><p class="kicker">The October candy collection</p><h1>A little magic.<br>A lot of sugar.</h1><p>Small batches, bright flavours and a limited Halloween collection—packed by hand and available until the last night of October.</p><a class="primary-button" href="/store">Shop the collection <span>→</span></a></div></section>
<section class="benefits"><div><b>01</b><span><strong>Small batches</strong>Made fresh every week</span></div><div><b>02</b><span><strong>Thoughtful ingredients</strong>No unnecessary extras</span></div><div><b>03</b><span><strong>Free delivery</strong>On orders over €45</span></div></section>
<section class="section"><div class="section-head"><div><p class="kicker">Shop favourites</p><h2>The good stuff</h2></div><a class="text-link" href="/store">View all sweets →</a></div><div class="product-grid" data-product-grid data-limit="4"></div></section>
<section class="feature"><div class="feature-photo product-photo image-5"></div><div class="feature-copy"><p class="kicker light">The Halloween archive</p><h2>For the collector<br>who has everything.</h2><p>One numbered chest. Six recipes. Available until midnight—or until somebody claims it.</p><a href="/product/midnight-vault">Discover the collection →</a></div></section>
<section class="quote"><div class="tiny-pumpkins"><i></i><i></i><i></i></div><p>“October deserves its own kind of sweet.”</p><span>Made for crisp evenings and late-night sharing</span></section></main>'''

STORE = '''<main><section class="page-hero"><p class="breadcrumbs"><a href="/">Home</a> / Shop</p><div><h1>All sweets</h1><p>Made to gift. Even better to keep.</p></div></section>
<section class="store-layout"><aside><p>Browse by</p><button class="filter active" data-filter="all">All sweets <span>6</span></button><button class="filter" data-filter="Gummies">Gummies <span>2</span></button><button class="filter" data-filter="Hard candy">Hard candy <span>1</span></button><button class="filter" data-filter="Marshmallow">Marshmallow <span>1</span></button><button class="filter" data-filter="Chocolate">Chocolate <span>1</span></button><button class="filter" data-filter="Gift boxes">Gift boxes <span>1</span></button></aside>
<div class="store-main"><div class="store-toolbar"><span id="productCount">6 products</span><label>Sort by <select id="sortProducts"><option value="featured">Featured</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option></select></label></div><div class="product-grid store-grid" data-product-grid></div></div></section></main>'''

CART = '''<main class="cart-page"><p class="breadcrumbs"><a href="/store">Shop</a> / Your bag</p><div class="cart-title"><h1>Your bag</h1><a href="/store">Continue shopping →</a></div><div class="shipping-meter"><div><span></span></div><p>You have complimentary delivery.</p></div><div id="cartView" class="cart-loading">Loading your bag…</div></main>'''

ABOUT = '''<main><section class="about-hero"><div><p class="kicker">Our story</p><h1>A candy shop that appears every October.</h1></div><p>Halloween Store opens for one month each year with familiar sweets, limited recipes and one collection made only once. We keep the mood warm, the batches small and the flavours worth waiting for.</p></section><section class="about-values"><article><span>01</span><h2>Made slowly</h2><p>Every batch is mixed, poured and packed by hand in our small confectionery kitchen.</p></article><article><span>02</span><h2>Chosen carefully</h2><p>We favour real fruit, good chocolate and ingredients you would recognise in your own pantry.</p></article><article><span>03</span><h2>Gone by November</h2><p>The store closes after Halloween. When a collection is gone, it does not return.</p></article></section></main>'''


def product_page(product):
    return f'''<main class="product-page"><p class="breadcrumbs"><a href="/store">Shop</a> / {product["name"]}</p><section class="product-detail"><div class="detail-photo product-photo image-{product["image"]}"><span>{product["badge"]}</span></div><div class="detail-info"><p class="kicker">{product["category"]}</p><h1>{product["name"]}</h1><p class="detail-subtitle">{product["subtitle"]}</p><p class="detail-description">{product["description"]}</p><div class="detail-meta"><span><small>Box size</small>{product["weight"]}</span><span><small>Price</small>{money(product["price"])}</span></div><button class="primary-button add-detail" data-add="{product["id"]}">Add to bag — {money(product["price"])}</button><ul><li>Complimentary delivery</li><li>Hand-packed with care</li><li>Available in October</li></ul></div></section></main>'''


def cart_snapshot(session):
    lines, subtotal, count = [], 0, 0
    for product_id, quantity in session["cart"].items():
        product = BY_ID[product_id]
        line_total = product["price"] * quantity
        subtotal += line_total
        count += quantity
        lines.append({**product, "quantity":quantity, "lineTotal":line_total})
    promotions = {}
    for entry in session["discounts"]:
        current = promotions.setdefault(entry["code"], {"code":entry["code"], "percent":entry["percent"], "amount":0, "count":0})
        current["amount"] += entry["amount"]
        current["count"] += 1
    raw_discount = sum(entry["amount"] for entry in session["discounts"])
    discount = min(raw_discount, subtotal)
    total = max(0, subtotal - discount)
    return {"items":lines, "itemCount":count, "subtotal":subtotal, "discount":discount, "total":total,
            "credit":session["credit"], "canCheckout":bool(lines) and total <= session["credit"],
            "promotions":list(promotions.values())}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    protocol_version, server_version, sys_version = "HTTP/1.1", "BLE/1.0", ""

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} - {fmt % args}", flush=True)

    def send_bytes(self, status, data, content_type, headers=()):
        self.send_response(status)
        fixed = (("Cache-Control","no-store"),("Content-Type",content_type),("Content-Length",str(len(data))))
        for key, value in (*fixed, *headers): self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            try: self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError): pass

    def send_json(self, status, payload, headers=()):
        self.send_bytes(status, json.dumps(payload, separators=(",", ":")).encode(), "application/json; charset=utf-8", headers)

    def error(self, status, code, message):
        self.send_json(status, {"ok":False,"error":code,"message":message})

    def json_body(self):
        try: length = int(self.headers.get("Content-Length", "0"))
        except ValueError: length = 0
        if not 0 < length <= 32768:
            self.error(400, "invalid_body", "Invalid request body."); return None
        try: value = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.error(400, "invalid_json", "A JSON object is required."); return None
        if not isinstance(value, dict):
            self.error(400, "invalid_json", "A JSON object is required."); return None
        return value

    def cookie_token(self):
        try: cookie = SimpleCookie(self.headers.get("Cookie", ""))
        except Exception: return None
        return cookie["session"].value if "session" in cookie else None

    def session(self, create=False):
        token = self.cookie_token()
        with LOCK: session = SESSIONS.get(token)
        created = False
        if session is None and create:
            token, created = secrets.token_urlsafe(32), True
            session = {"credit":WELCOME_CREDIT, "cart":{}, "discounts":[], "last_coupon":None, "newsletter":False, "first_order":True}
            with LOCK: SESSIONS[token] = session
        return token, session, created

    def require_session(self):
        token, session, _ = self.session(False)
        if session is None:
            self.error(401, "session_required", "Refresh the store to begin a shopping session."); return None
        return token, session

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health": self.send_json(200, {"ok":True,"service":"ble"}); return
        pages = {"/":("Halloween Store","home",HOME), "/store":("Shop","store",STORE), "/cart":("Your bag","cart",CART), "/about":("Our story","about",ABOUT)}
        if path in pages:
            title, page, body = pages[path]; self.send_bytes(200, shell(title, page, body).encode(), "text/html; charset=utf-8"); return
        if path.startswith("/product/"):
            product = BY_ID.get(path.rsplit("/", 1)[1])
            if product:
                self.send_bytes(200, shell(product["name"], "store", product_page(product)).encode(), "text/html; charset=utf-8"); return
        assets = {"/static/style.css":("style.css","text/css; charset=utf-8"), "/static/app.js":("app.js","text/javascript; charset=utf-8"),
                  "/static/images/hero.png":("images/hero.png","image/png"), "/static/images/products.png":("images/products.png","image/png")}
        if path in assets:
            filename, content_type = assets[path]
            try: data = (STATIC / filename).read_bytes()
            except OSError: self.error(404,"not_found","Asset not found."); return
            self.send_bytes(200, data, content_type); return
        if path == "/api/session":
            token, session, created = self.session(True)
            headers = (("Set-Cookie",f"session={token}; Path=/"),) if created else ()
            self.send_json(200, {"ok":True,"credit":session["credit"]}, headers); return
        if path == "/api/products": self.send_json(200, {"ok":True,"products":PRODUCTS}); return
        if path == "/api/cart":
            token, session, created = self.session(True)
            headers = (("Set-Cookie",f"session={token}; Path=/"),) if created else ()
            with LOCK: cart = cart_snapshot(session)
            self.send_json(200, {"ok":True,"cart":cart}, headers); return
        self.error(404, "not_found", "The requested page does not exist.")

    def do_POST(self):
        path = urlsplit(self.path).path
        action = {"/api/cart/items":self.add_item, "/api/cart/coupon":self.redeem_coupon,
                  "/api/cart/coupon/remove":self.remove_coupon, "/api/newsletter":self.newsletter,
                  "/api/checkout":self.checkout}.get(path)
        if action: action()
        else: self.error(404, "not_found", "The requested endpoint does not exist.")

    def add_item(self):
        auth = self.require_session()
        if not auth: return
        session, body = auth[1], self.json_body()
        if body is None: return
        product = BY_ID.get(body.get("productId"))
        if not product:
            self.error(404, "unknown_product", "That sweet is not available."); return
        with LOCK:
            current = session["cart"].get(product["id"], 0)
            if current:
                self.error(409, "already_in_cart", "That item is already in your bag."); return
            session["cart"][product["id"]] = 1
            cart = cart_snapshot(session)
        self.send_json(200, {"ok":True,"message":f'{product["name"]} added to your bag.',"cart":cart})

    def newsletter(self):
        auth = self.require_session()
        if not auth: return
        session, body = auth[1], self.json_body()
        if body is None: return
        email = body.get("email", "")
        if not isinstance(email, str) or not EMAIL_RE.fullmatch(email.strip()):
            self.error(400, "invalid_email", "Enter a valid email address."); return
        with LOCK:
            session["newsletter"] = True
        self.send_json(200, {"ok":True,"code":NEWS_CODE,"message":"Your first-order code is ready."})

    def redeem_coupon(self):
        auth = self.require_session()
        if not auth: return
        session, body = auth[1], self.json_body()
        if body is None: return
        code = body.get("code", "").strip().upper()
        if code not in COUPON_PERCENT:
            self.error(400, "invalid_coupon", "That promotion code is not recognised."); return
        with LOCK:
            if not session["cart"]:
                self.error(400, "empty_cart", "Add something to your bag first."); return
            if code == NEWS_CODE and not session["newsletter"]:
                self.error(400, "newsletter_required", "Join the newsletter to reveal this code."); return
            if code == NEWS_CODE and not session["first_order"]:
                self.error(409, "first_order_only", "NEWS30 is only valid on your first order."); return
            if "midnight-vault" not in session["cart"]:
                self.error(400, "coupon_restricted", "Promotions are reserved for The Midnight Collection."); return
            if session["last_coupon"] == code:
                self.error(409, "coupon_already_applied", "Coupon already applied."); return
            subtotal = cart_snapshot(session)["subtotal"]
            percent = COUPON_PERCENT[code]
            amount = (subtotal * percent + 50) // 100
            session["discounts"].append({"code":code,"percent":percent,"amount":amount})
            session["last_coupon"] = code
            cart = cart_snapshot(session)
        message = f"{percent}% promotion applied."
        self.send_json(200, {"ok":True,"message":message,"cart":cart})

    def remove_coupon(self):
        auth = self.require_session()
        if not auth: return
        session, body = auth[1], self.json_body()
        if body is None: return
        code = body.get("code", "").strip().upper()
        with LOCK:
            if not any(entry["code"] == code for entry in session["discounts"]):
                self.error(404, "coupon_not_applied", "That promotion is not applied."); return
            session["discounts"] = [entry for entry in session["discounts"] if entry["code"] != code]
            session["last_coupon"] = session["discounts"][-1]["code"] if session["discounts"] else None
            cart = cart_snapshot(session)
        self.send_json(200, {"ok":True,"message":f"{code} removed.","cart":cart})

    def checkout(self):
        auth = self.require_session()
        if not auth: return
        session = auth[1]
        body = self.json_body()
        if body is None: return
        with LOCK:
            cart = cart_snapshot(session)
            if not cart["items"]:
                self.error(400, "empty_cart", "Your bag is empty."); return
            if cart["total"] > session["credit"]:
                self.error(402, "insufficient_credit", "Your store credit does not cover this order."); return
            has_vault = any(item["id"] == "midnight-vault" for item in cart["items"])
            session["credit"] -= cart["total"]
            order_id = "BLE-" + secrets.token_hex(5).upper()
            paid = cart["total"]
            session["cart"], session["discounts"] = {}, []
            session["last_coupon"] = None
            session["first_order"] = False
        receipt = {"orderId":order_id,"paid":paid,"credit":session["credit"],"message":"Your order is confirmed and being prepared."}
        if has_vault: receipt["flag"] = FLAG
        self.send_json(200, {"ok":True,"receipt":receipt})


if __name__ == "__main__":
    print(f"BLE is listening on 0.0.0.0:{PORT}", flush=True)
    Server(("0.0.0.0", PORT), Handler).serve_forever()
