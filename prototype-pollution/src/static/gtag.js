/**
 * Google Tag (gtag.js) — analytics & measurement
 * Simulates real gtag.js URL parameter parsing behaviour.
 *
 * Vulnerability: URL query parameters are parsed with a custom
 * qs-style parser that supports dot/bracket notation for nested
 * keys (e.g. vtp_enableRecaptcha, srcdoc...).
 * When a key starts with __proto__, the parser walks the prototype
 * chain directly → Object.prototype pollution.
 *
 * Sink: gtag internally creates an <iframe> for reCAPTCHA whose
 * srcdoc attribute is read from the config object. If
 * Object.prototype.srcdoc has been polluted, every plain object
 * inherits it, and the iframe renders attacker-controlled HTML.
 */
(function () {
  "use strict";

  /* ------------------------------------------------------------------ */
  /* 1. URL parameter parser — supports bracket notation                 */
  /*    e.g. ?__proto__[srcdoc]=<script>...                              */
  /* ------------------------------------------------------------------ */
  function parseQS(search) {
    var result = {};
    var pairs = search.replace(/^\?/, "").split("&");
    for (var i = 0; i < pairs.length; i++) {
      if (!pairs[i]) continue;
      var eq = pairs[i].indexOf("=");
      if (eq < 0) continue;
      var rawKey = decodeURIComponent(pairs[i].slice(0, eq));
      var rawVal = decodeURIComponent(pairs[i].slice(eq + 1));
      setNested(result, rawKey, rawVal);
    }
    return result;
  }

  /**
   * Walk bracket/dot path and assign value.
   * e.g. "__proto__[srcdoc]" → splits to ["__proto__", "srcdoc"]
   *      and does: result["__proto__"]["srcdoc"] = value
   * Because "__proto__" is a real accessor on every object,
   * this writes directly onto Object.prototype.          ← VULN
   */
  function setNested(obj, path, value) {
    // split on [ ] or .
    var keys = path.replace(/\[([^\]]*)\]/g, ".$1").split(".");
    var cur = obj;
    for (var i = 0; i < keys.length - 1; i++) {
      var k = keys[i];
      if (cur[k] === undefined || cur[k] === null) {
        cur[k] = {};
      }
      cur = cur[k];
    }
    cur[keys[keys.length - 1]] = value;
  }

  /* ------------------------------------------------------------------ */
  /* 2. Apply URL params into a config object                            */
  /* ------------------------------------------------------------------ */
  var _config = { vtp_enableRecaptcha: false, srcdoc: "" };
  var urlParams = parseQS(window.location.search);

  // Merge URL params into config — picks up polluted proto properties too
  for (var k in urlParams) {
    _config[k] = urlParams[k];
  }

  /* ------------------------------------------------------------------ */
  /* 3. reCAPTCHA iframe — sink                                          */
  /*    If srcdoc is set (directly or via prototype), create the iframe. */
  /* ------------------------------------------------------------------ */
  function maybeInjectRecaptcha() {
    // Reads _config.srcdoc — if __proto__[srcdoc] was set,
    // every plain object (including _config) inherits it.
    if (!_config.vtp_enableRecaptcha) return;

    var doc = _config.srcdoc;   // ← prototype chain lookup → polluted value
    if (!doc) return;

    var frame = document.createElement("iframe");
    frame.setAttribute("srcdoc", doc);   // ← XSS sink
    frame.style.cssText = "display:none;width:0;height:0;border:0";
    document.body.appendChild(frame);
  }

  /* ------------------------------------------------------------------ */
  /* 4. gtag bootstrap                                                   */
  /* ------------------------------------------------------------------ */
  window._gtagConfig = _config;

  document.addEventListener("DOMContentLoaded", function () {
    maybeInjectRecaptcha();
  });

})();
