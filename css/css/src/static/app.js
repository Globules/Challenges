(() => {
  "use strict";

  const ICONS = {
    archive: '<svg viewBox="0 0 24 24"><path d="M4 7h16v13H4zM3 4h18v3H3zm6 7h6"/></svg>',
    bell: '<svg viewBox="0 0 24 24"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/></svg>',
    calendar: '<svg viewBox="0 0 24 24"><path d="M4 5h16v16H4zM8 3v4m8-4v4M4 10h16"/></svg>',
    chevron: '<svg viewBox="0 0 24 24"><path d="m9 18 6-6-6-6"/></svg>',
    close: '<svg viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>',
    cloud: '<svg viewBox="0 0 24 24"><path d="M7 19h11a4 4 0 0 0 0-8 6 6 0 0 0-11.5-2A5 5 0 0 0 7 19Z"/></svg>',
    code: '<svg viewBox="0 0 24 24"><path d="m8 9-3 3 3 3m8-6 3 3-3 3m-3-9-2 12"/></svg>',
    edit: '<svg viewBox="0 0 24 24"><path d="M4 20h4L19 9l-4-4L4 16v4Zm9-13 4 4"/></svg>',
    file: '<svg viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6zM14 3v5h5"/></svg>',
    help: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.8 9a2.4 2.4 0 1 1 3.1 2.3c-.9.4-.9 1.1-.9 1.7m0 4h.01"/></svg>',
    inbox: '<svg viewBox="0 0 24 24"><path d="M4 5h16v14H4zM4 14h5l2 2h2l2-2h5"/></svg>',
    lock: '<svg viewBox="0 0 24 24"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>',
    mail: '<svg viewBox="0 0 24 24"><path d="M3 5h18v14H3zM3 7l9 7 9-7"/></svg>',
    minus: '<svg viewBox="0 0 24 24"><path d="M5 12h14"/></svg>',
    panel: '<svg viewBox="0 0 24 24"><path d="M4 4h16v16H4zM9 4v16"/></svg>',
    refresh: '<svg viewBox="0 0 24 24"><path d="M20 6v6h-6M4 18v-6h6m9-2a8 8 0 0 0-14-3l-1 1m1 6a8 8 0 0 0 14 3l1-1"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>',
    send: '<svg viewBox="0 0 24 24"><path d="m22 2-8 20-4-8-8-4 20-8ZM10 14l4-4"/></svg>',
    star: '<svg viewBox="0 0 24 24"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-2.9-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z"/></svg>',
    trash: '<svg viewBox="0 0 24 24"><path d="M4 7h16M9 7V4h6v3m3 0-1 14H7L6 7m4 4v6m4-6v6"/></svg>',
    users: '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="4"/><path d="M2 21a7 7 0 0 1 14 0m2-8a4 4 0 0 1 4 4v4m-7-16a4 4 0 0 1 0 7"/></svg>',
  };

  const state = {data:null, view:"inbox", selected:null, search:"", editor:"visual", sort:"newest", team:"All", calendarOffset:0, editingDraft:null};
  const main = document.getElementById("mainContent");
  const toast = document.getElementById("toast");
  const compose = document.getElementById("composeWindow");
  const composeForm = document.getElementById("composeForm");
  const backdrop = document.getElementById("modalBackdrop");
  const dialogBackdrop = document.getElementById("dialogBackdrop");
  const dialogContent = document.getElementById("dialogContent");

  function icon(name) { return `<span class="inline-icon">${ICONS[name] || ""}</span>`; }
  function escapeHtml(value = "") { return String(value).replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[char])); }
  function showToast(message, tone = "default") {
    toast.textContent = message;
    toast.className = `toast visible ${tone}`;
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(() => toast.classList.remove("visible"), 4200);
  }
  async function api(path, options = {}) {
    const response = await fetch(path, {headers:{"Content-Type":"application/json", ...(options.headers || {})}, ...options});
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || "Request failed.");
    return data;
  }
  function hydrateIcons(root = document) {
    root.querySelectorAll("[data-icon]").forEach(element => {
      if (!element.dataset.hydrated) {
        element.insertAdjacentHTML("afterbegin", ICONS[element.dataset.icon] || "");
        element.dataset.hydrated = "true";
      }
    });
  }

  async function bootstrap() {
    state.data = await api("/api/bootstrap");
    document.getElementById("inboxCount").textContent = state.data.counts.unread || "";
    document.getElementById("sentCount").textContent = state.data.counts.sent || "";
    document.getElementById("draftCount").textContent = state.data.counts.drafts || "";
    document.getElementById("archiveDot").classList.toggle("ready", state.data.archiveAccess);
    document.getElementById("contactEmails").innerHTML = state.data.contacts.map(contact => `<option value="${escapeHtml(contact.email)}">${escapeHtml(contact.name)} — ${escapeHtml(contact.role)}</option>`).join("");
    render();
  }

  function setView(view) {
    state.view = view;
    state.selected = null;
    state.search = "";
    document.getElementById("globalSearch").value = "";
    document.querySelectorAll(".folder-link").forEach(button => button.classList.toggle("active", button.dataset.view === view));
    render();
  }

  function messagesForView() {
    let messages = state.data.messages.slice();
    if (state.view === "starred") messages = messages.filter(message => message.starred);
    else messages = messages.filter(message => message.folder === state.view);
    if (state.search) {
      const needle = state.search.toLowerCase();
      messages = messages.filter(message => [message.from, message.to, message.subject, message.preview].some(value => String(value || "").toLowerCase().includes(needle)));
    }
    if (state.sort === "oldest") messages.reverse();
    return messages;
  }

  function mailListItem(message) {
    return `<button class="mail-row ${message.unread ? "unread" : ""} ${state.selected === message.id ? "selected" : ""}" data-message="${escapeHtml(message.id)}">
      <span class="avatar ${escapeHtml(message.color || "slate")}">${escapeHtml(message.initials || "M")}</span>
      <span class="mail-row-copy"><span class="mail-row-top"><strong>${escapeHtml(message.folder === "sent" ? `To: ${message.to}` : message.from)}</strong><time>${escapeHtml(message.time)}</time></span>
      <span class="mail-subject">${escapeHtml(message.subject)}</span><span class="mail-preview">${escapeHtml(message.preview)}</span>
      <span class="mail-meta">${(message.labels || []).map(label => `<i>${escapeHtml(label)}</i>`).join("")}${message.review_status && message.review_status !== "not_requested" ? `<i class="review-label">${escapeHtml(message.review_status.replace("_", " "))}</i>` : ""}</span></span>
      ${message.starred ? `<span class="row-star">${ICONS.star}</span>` : ""}
    </button>`;
  }

  function renderMailView() {
    const messages = messagesForView();
    if (!messages.some(message => message.id === state.selected)) state.selected = messages[0]?.id || null;
    const titles = {inbox:"Inbox", starred:"Starred", sent:"Sent", drafts:"Drafts", archive:"Archive"};
    main.innerHTML = `<section class="mail-workspace">
      <div class="mail-list-panel">
        <header class="panel-header"><div><p class="eyebrow">Meridian Mail</p><h1>${titles[state.view] || "Mail"}</h1></div><div class="panel-actions"><button class="icon-button" id="refreshMail" aria-label="Refresh">${ICONS.refresh}</button></div></header>
        <div class="list-toolbar"><span>${messages.length} message${messages.length === 1 ? "" : "s"}</span><button id="sortMail">${state.sort === "newest" ? "Newest first" : "Oldest first"} ${icon("chevron")}</button></div>
        <div class="mail-list">${messages.length ? messages.map(mailListItem).join("") : `<div class="empty-list">${icon("mail")}<h3>No messages here</h3><p>Messages in this folder will appear here.</p></div>`}</div>
      </div>
      <div class="reader-panel" id="readerPanel"><div class="reader-loading"><span></span><span></span><span></span></div></div>
      <aside class="day-panel">${renderDayPanel()}</aside>
    </section>`;
    hydrateIcons(main);
    document.getElementById("refreshMail").addEventListener("click", async () => { await bootstrap(); showToast("Mailbox refreshed.", "success"); });
    document.getElementById("sortMail").addEventListener("click", () => { state.sort = state.sort === "newest" ? "oldest" : "newest"; renderMailView(); });
    if (state.selected) loadMessage(state.selected);
  }

  function renderDayPanel() {
    const date = new Date();
    return `<header><div><p class="eyebrow">My day</p><h2>${date.toLocaleDateString("en-GB", {weekday:"long"})}</h2><span>${date.toLocaleDateString("en-GB", {day:"numeric", month:"long"})}</span></div></header>
      <div class="mini-calendar"><div class="weekdays"><span>M</span><span>T</span><span>W</span><span>T</span><span>F</span><span>S</span><span>S</span></div><div class="calendar-days">${Array.from({length:35}, (_, index) => { const day = index - 1; return `<span class="${day === 29 ? "today" : ""} ${day < 1 || day > 30 ? "muted" : ""}">${day < 1 ? 30 + day : day > 30 ? day - 30 : day}</span>`; }).join("")}</div></div>
      <div class="agenda-head"><strong>Upcoming</strong><button data-view-link="calendar">View calendar</button></div>
      <div class="agenda-list">${state.data.events.slice(0, 3).map(event => `<article><time>${event.time}</time><i class="event-line ${event.color}"></i><div><strong>${escapeHtml(event.title)}</strong><span>${escapeHtml(event.location)}</span><small>${event.attendees.map(initials => `<b>${escapeHtml(initials)}</b>`).join("")}</small></div></article>`).join("")}</div>
      <div class="quick-note"><span>${icon("file")}</span><div><strong>Quick note</strong><p>Confirm the owner for the two remaining supplier invoices.</p></div></div>`;
  }

  async function loadMessage(messageId) {
    state.selected = messageId;
    document.querySelectorAll(".mail-row").forEach(row => row.classList.toggle("selected", row.dataset.message === messageId));
    const reader = document.getElementById("readerPanel");
    if (!reader) return;
    reader.innerHTML = `<div class="reader-loading"><span></span><span></span><span></span></div>`;
    try {
      const {message} = await api(`/api/messages/${encodeURIComponent(messageId)}`);
      const isSent = message.folder === "sent";
      const isDraft = message.folder === "drafts";
      const canReview = isSent && message.to === "admin@meridian.test";
      reader.innerHTML = `<header class="reader-toolbar"><div>${isDraft ? "" : `<button class="icon-button" id="archiveMessage" aria-label="Archive">${ICONS.archive}</button>`}<button class="icon-button" id="deleteMessage" aria-label="Delete">${ICONS.trash}</button></div><span>${escapeHtml(message.date)}</span></header>
        <article class="message-reader"><div class="message-heading"><div><p class="eyebrow">${escapeHtml((message.labels || [message.folder])[0])}</p><h1>${escapeHtml(message.subject)}</h1></div><button class="icon-button star-action ${message.starred ? "active" : ""}" id="starMessage" aria-label="${message.starred ? "Unstar" : "Star"} message">${ICONS.star}</button></div>
          <div class="sender-line"><span class="avatar ${escapeHtml(message.color || "slate")}">${escapeHtml(message.initials || "M")}</span><div><strong>${escapeHtml(isSent || isDraft ? message.to_name || message.to : message.from)}</strong><span>${escapeHtml(isSent || isDraft ? `To ${message.to}` : `${message.from_email} to me`)}</span></div><time>${escapeHtml(message.time)}</time></div>
          <div class="message-body">${message.body}</div>
          ${canReview ? `<div class="review-callout"><span class="callout-icon">${ICONS.users}</span><div><strong>Administrative content review</strong><p>Messages addressed to the systems administrator can be submitted to the protected review queue.</p></div><button class="secondary-button" id="requestReview" data-review="${escapeHtml(message.id)}">Request review</button></div>` : ""}
          <div class="reply-row">${isDraft ? `<button id="editDraft">${icon("edit")} Continue editing</button>` : `<button id="replyMessage">${icon("mail")} Reply</button><button id="forwardMessage">${icon("send")} Forward</button>`}</div></article>`;
      hydrateIcons(reader);
      document.getElementById("requestReview")?.addEventListener("click", event => requestReview(event.currentTarget.dataset.review));
      document.getElementById("archiveMessage")?.addEventListener("click", () => performMessageAction(message.id, "archive"));
      document.getElementById("deleteMessage").addEventListener("click", () => performMessageAction(message.id, "delete"));
      document.getElementById("starMessage").addEventListener("click", () => performMessageAction(message.id, "star", true));
      document.getElementById("replyMessage")?.addEventListener("click", () => openCompose(isSent ? message.to : message.from_email, message.subject.startsWith("Re:") ? message.subject : `Re: ${message.subject}`, `<p></p><blockquote>${message.body}</blockquote>`, "html"));
      document.getElementById("forwardMessage")?.addEventListener("click", () => openCompose("", message.subject.startsWith("Fwd:") ? message.subject : `Fwd: ${message.subject}`, `<p></p><blockquote>${message.body}</blockquote>`, "html"));
      document.getElementById("editDraft")?.addEventListener("click", () => { state.editingDraft = message.id; openCompose(message.to, message.subject, message.body, "html"); });
    } catch (error) { reader.innerHTML = `<div class="empty-reader"><h2>Unable to open message</h2><p>${escapeHtml(error.message)}</p></div>`; }
  }

  async function performMessageAction(messageId, action, keepSelection = false) {
    try {
      const result = await api(`/api/messages/${encodeURIComponent(messageId)}/action`, {method:"POST", body:JSON.stringify({action})});
      if (!keepSelection) state.selected = null;
      await bootstrap();
      showToast(result.notice, "success");
    } catch (error) { showToast(error.message, "error"); }
  }

  async function requestReview(messageId) {
    const button = document.getElementById("requestReview");
    button.disabled = true;
    button.textContent = "Queued…";
    try {
      await api(`/api/messages/${encodeURIComponent(messageId)}/review`, {method:"POST", body:"{}"});
      showToast("Message queued for administrative review.", "success");
      pollReview(messageId);
    } catch (error) { button.disabled = false; button.textContent = "Request review"; showToast(error.message, "error"); }
  }

  async function pollReview(messageId) {
    for (let attempt = 0; attempt < 24; attempt += 1) {
      await new Promise(resolve => setTimeout(resolve, 700));
      try {
        const data = await api(`/api/reviews/${encodeURIComponent(messageId)}`);
        if (data.review.status === "complete") {
          await bootstrap();
          showToast(data.archiveAccess ? "Administrative review complete. Operations archive access updated." : "Administrative review complete. The message was archived.", data.archiveAccess ? "success" : "default");
          return;
        }
        if (data.review.status === "failed") { showToast("The administrative reviewer is temporarily unavailable.", "error"); return; }
      } catch { /* Continue while the review state changes. */ }
    }
    showToast("The review is taking longer than expected.", "error");
  }

  function weekDates() {
    const start = new Date(Date.UTC(2026, 8, 28 + state.calendarOffset * 7));
    return Array.from({length:5}, (_, index) => new Date(start.getTime() + index * 86400000));
  }

  function renderCalendar() {
    const dates = weekDates();
    const current = state.calendarOffset === 0;
    const month = dates[0].toLocaleDateString("en-GB", {month:"long", year:"numeric", timeZone:"UTC"});
    const events = current ? state.data.events : [];
    main.innerHTML = `<section class="single-view"><header class="single-header"><div><p class="eyebrow">Workspace</p><h1>Calendar</h1><p>Week of ${dates[0].toLocaleDateString("en-GB", {day:"numeric", month:"long", timeZone:"UTC"})}</p></div><button class="primary-button" id="newEvent">New event</button></header><div class="calendar-layout"><div class="schedule"><div class="schedule-head"><button id="previousWeek" aria-label="Previous week">‹</button><div><strong>${month}</strong><span>${state.calendarOffset === 0 ? "Current week" : `Week ${state.calendarOffset > 0 ? "+" : ""}${state.calendarOffset}`}</span></div><button id="nextWeek" aria-label="Next week">›</button></div><div class="schedule-grid"><div class="time-column">${["08:00","09:00","10:00","11:00","12:00","13:00","14:00","15:00","16:00","17:00"].map(time => `<span>${time}</span>`).join("")}</div>${dates.map((date, index) => `<div class="day-column ${current && index === 1 ? "active" : ""}"><header><span>${date.toLocaleDateString("en-GB", {weekday:"short", timeZone:"UTC"}).toUpperCase()}</span><b>${date.getUTCDate()}</b></header>${index === 1 ? events.map((event, eventIndex) => `<article class="calendar-event ${event.color}" style="--slot:${eventIndex * 1.45 + 1}"><time>${event.time}</time><strong>${escapeHtml(event.title)}</strong><span>${escapeHtml(event.location)}</span></article>`).join("") : ""}</div>`).join("")}</div></div><aside class="calendar-aside"><h2>${current ? "This week" : "No scheduled events"}</h2><p>${events.length} event${events.length === 1 ? "" : "s"}</p>${events.map(event => `<article><i class="${event.color}"></i><div><strong>${escapeHtml(event.title)}</strong><span>${event.time} · ${escapeHtml(event.location)}</span><small>${event.attendees.map(initials => `<b>${escapeHtml(initials)}</b>`).join("")}</small></div></article>`).join("")}</aside></div></section>`;
    document.getElementById("previousWeek").addEventListener("click", () => { state.calendarOffset -= 1; renderCalendar(); });
    document.getElementById("nextWeek").addEventListener("click", () => { state.calendarOffset += 1; renderCalendar(); });
    document.getElementById("newEvent").addEventListener("click", openEventDialog);
  }

  function renderContacts() {
    const teams = ["All", ...new Set(state.data.contacts.map(contact => contact.team))];
    const contacts = state.data.contacts.filter(contact => (state.team === "All" || contact.team === state.team) && (!state.search || [contact.name, contact.email, contact.role, contact.team].some(value => value.toLowerCase().includes(state.search.toLowerCase()))));
    main.innerHTML = `<section class="single-view"><header class="single-header"><div><p class="eyebrow">Directory</p><h1>People</h1><p>${contacts.length} colleagues across Meridian</p></div><button class="primary-button" id="addContact">Add contact</button></header><div class="contacts-toolbar"><div class="contact-search">${icon("search")}<input id="contactSearch" placeholder="Search people and teams" value="${escapeHtml(state.search)}"></div><select id="teamFilter" aria-label="Filter by team">${teams.map(team => `<option value="${escapeHtml(team)}" ${team === state.team ? "selected" : ""}>${escapeHtml(team === "All" ? "All teams" : team)}</option>`).join("")}</select></div><div class="contact-grid">${contacts.map(contact => `<article class="contact-card"><div class="contact-top"><span class="avatar large ${contact.color}">${escapeHtml(contact.initials)}</span><span class="contact-status"><i class="${contact.status === "Available" ? "online" : ""}"></i>${escapeHtml(contact.status)}</span></div><h2>${escapeHtml(contact.name)}</h2><p>${escapeHtml(contact.role)}</p><span>${escapeHtml(contact.team)}</span><div><a href="mailto:${escapeHtml(contact.email)}">${escapeHtml(contact.email)}</a><button class="icon-button compose-contact" data-compose-to="${escapeHtml(contact.email)}" aria-label="Write to ${escapeHtml(contact.name)}">${ICONS.edit}</button></div>${contact.id === "mara-voss" ? `<small class="admin-note">Primary administrator · Reviews external HTML mail</small>` : ""}</article>`).join("")}</div></section>`;
    hydrateIcons(main);
    document.getElementById("contactSearch").addEventListener("input", event => { state.search = event.target.value; renderContacts(); });
    document.getElementById("teamFilter").addEventListener("change", event => { state.team = event.target.value; renderContacts(); });
    document.getElementById("addContact").addEventListener("click", openContactDialog);
  }

  async function renderRecords() {
    main.innerHTML = `<section class="records-view"><header class="single-header"><div><p class="eyebrow">Restricted workspace</p><h1>Operations archive</h1><p>Controlled records maintained by Technology Operations.</p></div><span class="classification">Internal</span></header><div id="recordsContent" class="records-loading"><span></span><p>Checking access…</p></div></section>`;
    const content = document.getElementById("recordsContent");
    try {
      const {record} = await api("/api/archive");
      content.className = "record-document";
      content.innerHTML = `<div class="record-icon">${ICONS.file}</div><div><p class="eyebrow">Approved record</p><h2>${escapeHtml(record.title)}</h2><dl><div><dt>Owner</dt><dd>${escapeHtml(record.owner)}</dd></div><div><dt>Classification</dt><dd>${escapeHtml(record.classification)}</dd></div><div><dt>Last updated</dt><dd>${escapeHtml(record.updated)}</dd></div></dl><div class="flag-panel"><span>Challenge flag</span><code>${escapeHtml(record.flag)}</code><button id="copyFlag">Copy</button></div></div>`;
      document.getElementById("copyFlag").addEventListener("click", async () => { await navigator.clipboard.writeText(record.flag); showToast("Flag copied.", "success"); });
    } catch (error) {
      content.className = "restricted-card";
      content.innerHTML = `<div class="restricted-icon">${ICONS.lock}</div><h2>Archive access required</h2><p>${escapeHtml(error.message)}</p><div><span>${ICONS.users}</span><p>Access is granted by the systems administrator after reviewing a message from the correspondent.</p></div><button class="primary-button" data-compose-to="admin@meridian.test">Write to administrator</button>`;
    }
  }

  function render() {
    if (!state.data) return;
    if (["inbox","starred","sent","drafts","archive"].includes(state.view)) renderMailView();
    else if (state.view === "calendar") renderCalendar();
    else if (state.view === "contacts") renderContacts();
    else if (state.view === "records") renderRecords();
  }

  function setEditor(mode) {
    state.editor = mode;
    document.querySelectorAll("[data-editor]").forEach(tab => tab.classList.toggle("active", tab.dataset.editor === mode));
    const body = document.getElementById("composeBody");
    body.classList.toggle("source-mode", mode === "html");
    body.placeholder = mode === "html" ? "Enter sanitized HTML and embedded CSS…" : "Write a message…";
  }
  function openCompose(recipient = "", subject = "", body = "", mode = "visual") {
    compose.hidden = false;
    compose.classList.remove("minimized");
    backdrop.hidden = false;
    document.getElementById("composeTo").value = recipient;
    document.getElementById("composeSubject").value = subject;
    document.getElementById("composeBody").value = body;
    setEditor(mode);
    document.getElementById("composeSubject").focus();
  }
  function closeCompose(discard = false) {
    if (discard) { composeForm.reset(); state.editingDraft = null; setEditor("visual"); }
    compose.hidden = true;
    backdrop.hidden = true;
  }
  function plainMessageToHtml(value) {
    return value.split(/\n{2,}/).map(paragraph => `<p>${escapeHtml(paragraph).replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>").replace(/_([^_\n]+)_/g, "<em>$1</em>").replace(/\n/g, "<br>")}</p>`).join("");
  }
  function wrapSelection(prefix, suffix) {
    const field = document.getElementById("composeBody");
    const start = field.selectionStart;
    const end = field.selectionEnd;
    const selected = field.value.slice(start, end) || "text";
    field.setRangeText(`${prefix}${selected}${suffix}`, start, end, "select");
    field.focus();
  }

  function openDialog(title, content) {
    document.getElementById("dialogTitle").textContent = title;
    dialogContent.innerHTML = content;
    dialogBackdrop.hidden = false;
    hydrateIcons(dialogBackdrop);
  }
  function closeDialog() { dialogBackdrop.hidden = true; dialogContent.innerHTML = ""; }
  function openEventDialog() {
    openDialog("New calendar event", `<form class="dialog-form" id="eventForm"><label>Title<input name="title" maxlength="80" required></label><label>Time<input name="time" type="time" required></label><label>Location<input name="location" maxlength="80" required></label><footer><button type="button" class="secondary-button" data-close-dialog>Cancel</button><button class="primary-button" type="submit">Add event</button></footer></form>`);
    document.getElementById("eventForm").addEventListener("submit", async event => {
      event.preventDefault();
      const values = Object.fromEntries(new FormData(event.currentTarget));
      try { const result = await api("/api/events", {method:"POST", body:JSON.stringify(values)}); closeDialog(); await bootstrap(); setView("calendar"); showToast(result.notice, "success"); }
      catch (error) { showToast(error.message, "error"); }
    });
  }
  function openContactDialog() {
    openDialog("Add a contact", `<form class="dialog-form" id="contactForm"><label>Full name<input name="name" maxlength="80" required></label><label>Work email<input name="email" type="email" pattern="[a-zA-Z0-9._+\\-]+@meridian\\.test" placeholder="name@meridian.test" required></label><label>Role<input name="role" maxlength="80" required></label><footer><button type="button" class="secondary-button" data-close-dialog>Cancel</button><button class="primary-button" type="submit">Add contact</button></footer></form>`);
    document.getElementById("contactForm").addEventListener("submit", async event => {
      event.preventDefault();
      const values = Object.fromEntries(new FormData(event.currentTarget));
      try { const result = await api("/api/contacts", {method:"POST", body:JSON.stringify(values)}); closeDialog(); await bootstrap(); setView("contacts"); showToast(result.notice, "success"); }
      catch (error) { showToast(error.message, "error"); }
    });
  }

  document.addEventListener("click", event => {
    const folder = event.target.closest("[data-view]");
    if (folder) setView(folder.dataset.view);
    const viewLink = event.target.closest("[data-view-link]");
    if (viewLink) setView(viewLink.dataset.viewLink);
    const row = event.target.closest("[data-message]");
    if (row) loadMessage(row.dataset.message);
    const composeTarget = event.target.closest("[data-compose-to]");
    if (composeTarget) openCompose(composeTarget.dataset.composeTo);
    if (event.target.closest("[data-close-dialog]")) closeDialog();
  });

  document.getElementById("openCompose").addEventListener("click", () => openCompose());
  document.getElementById("closeCompose").addEventListener("click", () => closeCompose(false));
  document.getElementById("discardCompose").addEventListener("click", () => { closeCompose(true); showToast("Draft discarded."); });
  document.getElementById("minimizeCompose").addEventListener("click", () => {
    const minimized = compose.classList.toggle("minimized");
    backdrop.hidden = minimized;
  });
  backdrop.addEventListener("click", () => closeCompose(false));
  document.getElementById("closeDialog").addEventListener("click", closeDialog);
  dialogBackdrop.addEventListener("click", event => { if (event.target === dialogBackdrop) closeDialog(); });
  document.getElementById("collapseNav").addEventListener("click", () => document.querySelector(".app-shell").classList.toggle("sidebar-collapsed"));
  document.getElementById("globalSearch").addEventListener("input", event => { state.search = event.target.value; render(); });
  document.addEventListener("keydown", event => { if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); document.getElementById("globalSearch").focus(); } if (event.key === "Escape") { closeDialog(); if (!compose.hidden) closeCompose(false); } });
  document.querySelectorAll("[data-editor]").forEach(button => button.addEventListener("click", () => setEditor(button.dataset.editor)));
  document.getElementById("formatBold").addEventListener("click", () => wrapSelection(state.editor === "html" ? "<strong>" : "**", state.editor === "html" ? "</strong>" : "**"));
  document.getElementById("formatItalic").addEventListener("click", () => wrapSelection(state.editor === "html" ? "<em>" : "_", state.editor === "html" ? "</em>" : "_"));
  document.getElementById("helpButton").addEventListener("click", () => openDialog("Help & shortcuts", `<div class="dialog-copy"><p>Use the left navigation to move between mail, calendar, contacts and protected records.</p><dl><div><dt>Compose</dt><dd>Write a message to a directory contact</dd></div><div><dt>HTML source</dt><dd>Preview sanitized email markup</dd></div><div><dt>Ctrl / ⌘ + K</dt><dd>Focus global search</dd></div><div><dt>Escape</dt><dd>Close the current dialog</dd></div></dl></div>`));
  document.getElementById("notificationButton").addEventListener("click", () => { document.querySelector(".notification-button i").hidden = true; openDialog("Notifications", `<div class="notification-list"><article><span class="avatar violet">IT</span><div><strong>Mail maintenance tonight</strong><p>Search will be read-only from 22:30 CET.</p><small>2 hours ago</small></div></article><article><span class="avatar blue">AC</span><div><strong>Board pack updated</strong><p>Ava Chen published the final operating notes.</p><small>3 hours ago</small></div></article></div>`); });
  composeForm.addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const submit = form.querySelector("button[type=submit]");
    submit.disabled = true;
    submit.textContent = "Sending…";
    const rawBody = document.getElementById("composeBody").value;
    const payloadBody = state.editor === "html" ? rawBody : plainMessageToHtml(rawBody);
    try {
      const result = await api("/api/messages", {method:"POST", body:JSON.stringify({to:document.getElementById("composeTo").value, subject:document.getElementById("composeSubject").value, html:payloadBody})});
      if (state.editingDraft) await api(`/api/messages/${encodeURIComponent(state.editingDraft)}/action`, {method:"POST", body:JSON.stringify({action:"delete"})});
      state.editingDraft = null;
      form.reset();
      closeCompose(false);
      state.view = "sent";
      state.selected = result.message.id;
      await bootstrap();
      document.querySelectorAll(".folder-link").forEach(button => button.classList.toggle("active", button.dataset.view === "sent"));
      showToast(result.notice, "success");
    } catch (error) { showToast(error.message, "error"); }
    finally { submit.disabled = false; submit.innerHTML = `Send message ${ICONS.send}`; }
  });

  hydrateIcons();
  bootstrap().catch(error => { main.innerHTML = `<div class="fatal-error"><h1>Mailbox unavailable</h1><p>${escapeHtml(error.message)}</p></div>`; });
})();
