const state = { credit: 6600, products: [], cart: null, filter: "all", sort: "featured" };

const euro = cents => new Intl.NumberFormat("en-IE", { style: "currency", currency: "EUR" }).format(cents / 100);
const escapeHtml = value => String(value).replace(/[&<>'"]/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[char]);

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...options, headers });
  const payload = await response.json().catch(() => ({ ok: false, message: "The shop returned an unreadable response." }));
  if (!response.ok) {
    const error = new Error(payload.message || "Request failed.");
    error.code = payload.error;
    throw error;
  }
  return payload;
}

function toast(message, tone = "good") {
  const element = document.querySelector("#toast");
  element.textContent = message;
  element.className = `toast show ${tone}`;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { element.className = "toast"; }, 3200);
}

function updateHeader() {
  const credit = document.querySelector("#creditValue");
  const count = document.querySelector("#cartCount");
  if (credit) credit.textContent = euro(state.credit);
  if (count) {
    count.textContent = state.cart?.itemCount || 0;
    count.classList.toggle("has-items", Boolean(state.cart?.itemCount));
  }
}

function productCard(product) {
  return `<article class="product-card" data-category="${escapeHtml(product.category)}">
    <a class="product-photo image-${product.image}" href="/product/${encodeURIComponent(product.id)}">
      <span class="product-badge">${escapeHtml(product.badge)}</span>
      <span class="quick-view">View details</span>
    </a>
    <div class="product-info">
      <div><p>${escapeHtml(product.category)}</p><a href="/product/${encodeURIComponent(product.id)}">${escapeHtml(product.name)}</a><span>${escapeHtml(product.subtitle)}</span></div>
      <strong>${euro(product.price)}</strong>
    </div>
    <button class="add-button" type="button" data-add="${escapeHtml(product.id)}"><span>Add to bag</span><b>＋</b></button>
  </article>`;
}

function visibleProducts() {
  let products = state.filter === "all" ? [...state.products] : state.products.filter(product => product.category === state.filter);
  if (state.sort === "low") products.sort((a, b) => a.price - b.price);
  if (state.sort === "high") products.sort((a, b) => b.price - a.price);
  return products;
}

function renderProducts() {
  document.querySelectorAll("[data-product-grid]").forEach(grid => {
    const limit = Number(grid.dataset.limit || 0);
    const products = visibleProducts();
    grid.innerHTML = (limit ? products.slice(0, limit) : products).map(productCard).join("");
  });
  const counter = document.querySelector("#productCount");
  if (counter) counter.textContent = `${visibleProducts().length} product${visibleProducts().length === 1 ? "" : "s"}`;
}

async function addToCart(productId, button) {
  if (button) button.disabled = true;
  try {
    const payload = await api("/api/cart/items", { method: "POST", body: JSON.stringify({ productId }) });
    state.cart = payload.cart;
    updateHeader();
    toast(payload.message);
    if (button) {
      const original = button.innerHTML;
      button.innerHTML = "Added ✓";
      setTimeout(() => { button.innerHTML = original; }, 1200);
    }
  } catch (error) {
    toast(error.message, "bad");
  } finally {
    if (button) button.disabled = false;
  }
}

function emptyCart() {
  return `<section class="empty-cart"><div class="empty-bag">▢</div><h2>Your bag is waiting.</h2><p>Good things come in small batches. Pick something before it disappears.</p><a class="primary-button" href="/store">Explore all sweets</a></section>`;
}

function cartItem(item) {
  return `<article class="cart-item">
    <a class="cart-thumb product-photo image-${item.image}" href="/product/${encodeURIComponent(item.id)}"></a>
    <div class="cart-item-main"><p>${escapeHtml(item.category)}</p><a href="/product/${encodeURIComponent(item.id)}">${escapeHtml(item.name)}</a><span>${escapeHtml(item.weight)} · Qty ${item.quantity}</span></div>
    <strong>${euro(item.lineTotal)}</strong>
  </article>`;
}

function renderCart() {
  const root = document.querySelector("#cartView");
  if (!root || !state.cart) return;
  if (!state.cart.items.length) { root.className = ""; root.innerHTML = emptyCart(); return; }
  const discountRows = state.cart.promotions.map(promotion => `<div class="discount-row"><span>Promotion ${escapeHtml(promotion.code)} · ${promotion.percent}% off${promotion.count > 1 ? ` × ${promotion.count}` : ""}</span><span><strong>−${euro(promotion.amount)}</strong><button class="remove-promo" type="button" data-remove-promo="${escapeHtml(promotion.code)}">Remove</button></span></div>`).join("");
  const promoForm = `<label for="couponInput">Promotion code</label><div class="coupon-entry"><input id="couponInput" placeholder="Enter your code" autocomplete="off"><button id="applyCoupon" type="button">Apply</button></div><small>Codes are case-insensitive and can be removed before checkout.</small>`;
  root.className = "cart-layout";
  root.innerHTML = `<section class="cart-items"><div class="cart-items-head"><span>${state.cart.itemCount} item${state.cart.itemCount === 1 ? "" : "s"}</span><span>Price</span></div>${state.cart.items.map(cartItem).join("")}<p class="cart-final-note">Items are reserved once added and cannot be removed from this bag.</p></section>
    <aside class="cart-summary"><h2>Order summary</h2><div class="summary-row"><span>Subtotal</span><strong>${euro(state.cart.subtotal)}</strong></div>${discountRows}<div class="summary-row"><span>Delivery</span><strong>Complimentary</strong></div><div class="summary-total"><span>Total</span><strong>${euro(state.cart.total)}</strong></div><div class="credit-row"><span>Available store credit</span><strong>${euro(state.cart.credit)}</strong></div>
    <button id="checkoutButton" class="checkout-button" type="button" ${state.cart.canCheckout ? "" : "disabled"}>${state.cart.canCheckout ? "Complete order" : `Still needed: ${euro(Math.max(0, state.cart.total - state.cart.credit))}`}</button>
    <div class="promo-box">${promoForm}</div></aside>`;
}

async function removePromotion(code, button) {
  button.disabled = true;
  try {
    const payload = await api("/api/cart/coupon/remove", { method: "POST", body: JSON.stringify({ code }) });
    state.cart = payload.cart;
    renderCart();
    toast(payload.message);
  } catch (error) { toast(error.message, "bad"); }
}

async function applyCoupon(button) {
  const input = document.querySelector("#couponInput");
  if (!input.value.trim()) { toast("Enter a promotion code.", "bad"); input.focus(); return; }
  button.disabled = true;
  try {
    const payload = await api("/api/cart/coupon", {
      method: "POST",
      body: JSON.stringify({ code: input.value.trim() }),
    });
    state.cart = payload.cart;
    renderCart();
    toast(payload.message);
  } catch (error) { toast(error.message, "bad"); button.disabled = false; }
}

function receiptModal(receipt) {
  const overlay = document.createElement("div");
  overlay.className = "receipt-overlay";
  overlay.innerHTML = `<section class="receipt"><button class="receipt-close" aria-label="Close">×</button><div class="receipt-check">✓</div><p class="kicker">Order confirmed</p><h2>Thank you for your order.</h2><p>Your October collection is now being prepared.</p><div class="receipt-details"><span>Order</span><strong>${escapeHtml(receipt.orderId)}</strong><span>Paid with store credit</span><strong>${euro(receipt.paid)}</strong></div>${receipt.flag ? `<div class="flag-box"><small>Inside the archive</small><code>${escapeHtml(receipt.flag)}</code></div>` : ""}<a class="primary-button" href="/store">Back to the shop</a></section>`;
  document.body.append(overlay);
  overlay.querySelector(".receipt-close").addEventListener("click", () => overlay.remove());
}

async function checkout(button) {
  button.disabled = true;
  try {
    const payload = await api("/api/checkout", { method: "POST", body: "{}" });
    state.credit = payload.receipt.credit;
    state.cart = { items: [], itemCount: 0, credit: state.credit };
    updateHeader();
    renderCart();
    receiptModal(payload.receipt);
  } catch (error) { toast(error.message, "bad"); button.disabled = false; }
}

document.addEventListener("click", event => {
  const add = event.target.closest("[data-add]");
  const removePromo = event.target.closest("[data-remove-promo]");
  if (add) { event.preventDefault(); addToCart(add.dataset.add, add); }
  if (removePromo) removePromotion(removePromo.dataset.removePromo, removePromo);
  if (event.target.closest("#applyCoupon")) applyCoupon(event.target.closest("#applyCoupon"));
  if (event.target.closest("#checkoutButton")) checkout(event.target.closest("#checkoutButton"));
});

document.querySelectorAll(".filter").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll(".filter").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  state.filter = button.dataset.filter;
  renderProducts();
}));

document.querySelector("#sortProducts")?.addEventListener("change", event => { state.sort = event.target.value; renderProducts(); });

document.querySelector("#newsletterForm")?.addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const input = form.querySelector("#newsletterEmail");
  const result = form.querySelector("#newsletterResult");
  const button = form.querySelector("button");
  if (!input.checkValidity()) { input.reportValidity(); return; }
  button.disabled = true;
  try {
    const payload = await api("/api/newsletter", { method: "POST", body: JSON.stringify({ email: input.value.trim() }) });
    result.innerHTML = `Subscription confirmed. Your welcome code: <strong>${escapeHtml(payload.code)}</strong>`;
  } catch (error) {
    result.textContent = error.message;
  } finally { button.disabled = false; }
});

async function initialise() {
  const session = await api("/api/session");
  state.credit = session.credit;
  const [products, cart] = await Promise.all([api("/api/products"), api("/api/cart")]);
  state.products = products.products;
  state.cart = cart.cart;
  updateHeader();
  renderProducts();
  renderCart();
}

initialise().catch(() => toast("The shop could not be loaded. Please refresh.", "bad"));
