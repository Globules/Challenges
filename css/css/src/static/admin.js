(() => {
  "use strict";

  const review = JSON.parse(document.getElementById("review-data").textContent);
  const status = document.getElementById("review-status");
  const allowedProperties = new Set([
    "color", "background-color", "font-family", "font-size", "font-style", "font-weight",
    "line-height", "letter-spacing", "text-align", "text-decoration", "border", "border-color",
    "border-radius", "border-style", "border-width", "margin", "margin-bottom", "margin-left",
    "margin-right", "margin-top", "padding", "padding-bottom", "padding-left", "padding-right",
    "padding-top", "white-space"
  ]);

  function safeDeclarations(style) {
    const declarations = [];
    for (let index = 0; index < style.length; index += 1) {
      const property = style[index].toLowerCase();
      const value = style.getPropertyValue(property);
      if (!allowedProperties.has(property)) continue;
      if (/url\s*\(|image-set|expression|javascript|@import/i.test(value)) continue;
      declarations.push(`${property}:${value}${style.getPropertyPriority(property) ? "!important" : ""}`);
    }
    return declarations.join(";");
  }

  function simpleSelector(selector) {
    return selector.split(",").every(part => /^[.#]?[a-z][a-z0-9_-]*(?::(?:first-child|last-child|hover))?$/i.test(part.trim()));
  }

  function sanitizeStyles(raw) {
    if (!raw.trim()) return "";
    const sheet = new CSSStyleSheet();
    try {
      sheet.replaceSync(raw);
    } catch {
      return "";
    }
    const output = [];
    for (const rule of sheet.cssRules) {
      if (rule.type === CSSRule.STYLE_RULE && simpleSelector(rule.selectorText)) {
        const declarations = safeDeclarations(rule.style);
        if (declarations) output.push(`.mail-content ${rule.selectorText}{${declarations}}`);
      } else if (rule.type === CSSRule.KEYFRAMES_RULE) {
        const frames = [];
        for (const frame of rule.cssRules) {
          const declarations = safeDeclarations(frame.style);
          if (declarations) frames.push(`${frame.keyText}{${declarations}}`);
        }
        if (frames.length) output.push(`@keyframes ${rule.name}{${frames.join("")}}`);
      }
    }
    // The scoping wrapper is the intended trust boundary. The keyframe name is
    // read from CSSOM and serialized without being re-escaped.
    return `@scope (.mail-content){${output.join("")}}`;
  }

  document.getElementById("email-style").textContent = sanitizeStyles(review.css);

  async function adminAction(path) {
    const response = await fetch(path, {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Admin-Key": review.adminKey},
      body: JSON.stringify({messageId: review.messageId})
    });
    const data = await response.json();
    status.textContent = data.message || "Review updated.";
    return data;
  }

  document.getElementById("grant-sender-access").addEventListener("click", () => adminAction("/api/admin/grant"));
  document.getElementById("archive-message").addEventListener("click", () => adminAction("/api/admin/archive"));

  // Deterministic reviewer behaviour: the administrator reads the message,
  // then clicks the normal archive control at its visible coordinates.
  setTimeout(() => {
    const archive = document.getElementById("archive-message");
    const rect = archive.getBoundingClientRect();
    const target = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
    (target || archive).click();
  }, 900);
})();
