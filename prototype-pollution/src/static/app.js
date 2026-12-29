function submitContact() {
  var name    = document.getElementById("fname").value.trim();
  var message = document.getElementById("fmessage").value.trim();
  var url     = document.getElementById("furl").value.trim();
  var status  = document.getElementById("contactStatus");

  if (!name || !message) {
    status.textContent = "Please fill in your name and message.";
    status.className = "contact-status err";
    return;
  }

  status.textContent = "Sending…";
  status.className = "contact-status";

  fetch("/api/contact", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: name, message: message, url: url || window.location.href })
  })
    .then(function(r) { return r.json(); })
    .then(function(data) {
      if (data.status === "ok") {
        if (data.bot_status === "sent") {
          status.textContent = "Message sent. Our team will review your request shortly.";
        } else if (data.bot_status === "rejected") {
          status.textContent = "Message sent, but we could not reach the review queue automatically.";
        } else {
          status.textContent = "Message received. We'll get back to you within 48 h.";
        }
        status.className = "contact-status ok";
      } else {
        status.textContent = data.message || "Something went wrong.";
        status.className = "contact-status err";
      }
    })
    .catch(function() {
      status.textContent = "Network error. Please try again.";
      status.className = "contact-status err";
    });
}
