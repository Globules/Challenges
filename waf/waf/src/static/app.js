"use strict";

const LEGACY_PREVIEW_ROUTE = "/api/documents/legacy-preview";

const state = {
  view: "overview",
  query: "",
  documents: [],
  activity: [],
  user: null,
  workspace: null,
  previewing: null,
};

const content = document.querySelector("#content");
const searchInput = document.querySelector("#search");
const previewModal = document.querySelector("#preview-modal");
const previewTitle = document.querySelector("#preview-title");
const previewKind = document.querySelector("#preview-kind");
const previewMeta = document.querySelector("#preview-meta");
const previewContent = document.querySelector("#preview-content");

function configureMediaAssets() {
  const port = document.querySelector('meta[name="waf-media-port"]')?.content;
  if (!port) return;
  const hostname = window.location.hostname.includes(":")
    ? `[${window.location.hostname}]`
    : window.location.hostname;
  const mediaOrigin = `${window.location.protocol}//${hostname}:${port}`;
  document.querySelectorAll("[data-media-asset]").forEach((element) => {
    element.src = mediaOrigin + element.dataset.mediaAsset;
  });
}

const icons = {
  chevron: '<svg viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg>',
  download: '<svg viewBox="0 0 24 24"><path d="M12 3v12m0 0 4-4m-4 4-4-4M5 20h14"/></svg>',
  eye: '<svg viewBox="0 0 24 24"><path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6Z"/><circle cx="12" cy="12" r="2.5"/></svg>',
  star: '<svg viewBox="0 0 24 24"><path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.4l6.1-.9z"/></svg>',
};

async function api(path, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const contentType = response.headers.get("content-type") || "";
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (contentType.includes("application/json")) {
      const error = await response.json();
      message = error.error || message;
    } else if (response.status === 403) {
      message = "The edge security policy blocked this request.";
    }
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return contentType.includes("application/json") ? response.json() : response.text();
}

function escapeHTML(value) {
  return String(value).replace(/[&<>'"]/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;",
  })[character]);
}

function toast(message, kind = "success") {
  const region = document.querySelector("#toast-region");
  const item = document.createElement("div");
  item.className = `toast ${kind}`;
  item.innerHTML = `<span>${kind === "success" ? "✓" : "!"}</span><p>${escapeHTML(message)}</p>`;
  region.append(item);
  requestAnimationFrame(() => item.classList.add("visible"));
  window.setTimeout(() => {
    item.classList.remove("visible");
    window.setTimeout(() => item.remove(), 220);
  }, 3600);
}

function filteredDocuments({ starredOnly = false } = {}) {
  const query = state.query.trim().toLowerCase();
  return state.documents.filter((document) => {
    if (starredOnly && !document.starred) return false;
    if (!query) return true;
    return [document.name, document.owner, document.collection, document.kind]
      .some((field) => field.toLowerCase().includes(query));
  });
}

function documentRow(document) {
  return `
    <article class="document-row" data-document-id="${escapeHTML(document.id)}">
      <button class="document-main" data-action="preview" aria-label="Preview ${escapeHTML(document.name)}">
        <span class="file-tile ${escapeHTML(document.tone)}">${escapeHTML(document.kind)}</span>
        <span class="document-title"><strong>${escapeHTML(document.name)}</strong><small>${escapeHTML(document.summary)}</small></span>
      </button>
      <span class="document-collection">${escapeHTML(document.collection)}</span>
      <span class="document-owner"><span class="mini-avatar">${escapeHTML(initials(document.owner))}</span>${escapeHTML(document.owner)}</span>
      <span class="document-updated">${escapeHTML(document.updated)}</span>
      <div class="row-actions">
        <button class="icon-button star-button ${document.starred ? "selected" : ""}" data-action="star" aria-label="${document.starred ? "Remove from" : "Add to"} starred">${icons.star}</button>
        <button class="icon-button" data-action="download" aria-label="Download ${escapeHTML(document.name)}">${icons.download}</button>
        <button class="icon-button" data-action="preview" aria-label="Preview ${escapeHTML(document.name)}">${icons.chevron}</button>
      </div>
    </article>`;
}

function initials(name) {
  return name.split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase();
}

function documentTable(documents, emptyMessage = "No documents match your search.") {
  if (!documents.length) {
    return `<div class="empty-state"><span>${icons.eye}</span><h3>No documents found</h3><p>${escapeHTML(emptyMessage)}</p></div>`;
  }
  return `
    <div class="document-table">
      <div class="table-heading"><span>Name</span><span>Collection</span><span>Owner</span><span>Updated</span><span></span></div>
      ${documents.map(documentRow).join("")}
    </div>`;
}

function pageHeader(label, title, description, action = "") {
  return `
    <div class="page-heading">
      <div><span class="eyebrow">${escapeHTML(label)}</span><h1>${escapeHTML(title)}</h1><p>${escapeHTML(description)}</p></div>
      ${action}
    </div>`;
}

function overviewView() {
  const recent = filteredDocuments().slice(0, 4);
  const starred = state.documents.filter((document) => document.starred).length;
  return `
    ${pageHeader("WORKSPACE OVERVIEW", "Good afternoon, John", "Access the documents and updates that need your attention.")}
    <div class="metric-grid">
      <button class="metric-card" data-navigate="documents"><span class="metric-icon blue">${icons.eye}</span><span><strong>${state.documents.length}</strong><small>Active documents</small></span>${icons.chevron}</button>
      <button class="metric-card" data-navigate="starred"><span class="metric-icon amber">${icons.star}</span><span><strong>${starred}</strong><small>Starred items</small></span>${icons.chevron}</button>
      <button class="metric-card" data-navigate="activity"><span class="metric-icon green"><svg viewBox="0 0 24 24"><path d="M4 17 9 12l3 3 7-8"/></svg></span><span><strong>4</strong><small>Updates this week</small></span>${icons.chevron}</button>
    </div>

    <div class="section-heading"><div><h2>Recently updated</h2><p>Documents changed across your workspace</p></div><button class="text-button" data-navigate="documents">View all ${icons.chevron}</button></div>
    ${documentTable(recent)}

    <div class="two-column">
      <section class="panel">
        <div class="panel-heading"><div><h2>Recent activity</h2><p>Latest workspace changes</p></div><button class="text-button" data-navigate="activity">Full history ${icons.chevron}</button></div>
        <div class="activity-list compact-activity">${state.activity.slice(0, 3).map(activityItem).join("")}</div>
      </section>
      <section class="panel workspace-panel">
        <div class="workspace-badge"><span class="brand-mark">W</span></div>
        <div><span class="eyebrow">ARDEN SYSTEMS</span><h2>Enterprise workspace</h2><p>Managed document controls and company-wide retention.</p></div>
        <dl><div><dt>Data region</dt><dd>Europe West</dd></div><div><dt>Edge policy</dt><dd><span class="live-dot"></span> Active</dd></div></dl>
      </section>
    </div>`;
}

function documentsView(starredOnly = false) {
  const documents = filteredDocuments({ starredOnly });
  return `
    ${pageHeader(
      starredOnly ? "SAVED FOR LATER" : "DOCUMENT LIBRARY",
      starredOnly ? "Starred documents" : "All documents",
      starredOnly ? "Your priority documents in one place." : "Browse the published documents available in your workspace."
    )}
    <div class="filter-bar"><span>${documents.length} ${documents.length === 1 ? "document" : "documents"}</span><span class="filter-chip">All collections</span><span class="filter-chip">Updated recently</span></div>
    ${documentTable(documents, starredOnly ? "Star a document to keep it here." : undefined)}`;
}

function activityItem(item) {
  return `
    <article class="activity-item">
      <span class="activity-avatar ${escapeHTML(item.tone)}">${escapeHTML(item.initials)}</span>
      <div><p><strong>${escapeHTML(item.actor)}</strong> ${escapeHTML(item.action)} <b>${escapeHTML(item.target)}</b></p><small>${escapeHTML(item.time)}</small></div>
    </article>`;
}

function activityView() {
  return `
    ${pageHeader("AUDIT TRAIL", "Workspace activity", "Review document and platform events from the last 30 days.")}
    <section class="panel activity-panel"><div class="timeline-date">Today</div><div class="activity-list">${state.activity.map(activityItem).join("")}</div></section>`;
}

function compatibilityView() {
  return `
    ${pageHeader("PLATFORM SERVICES", "Compatibility", "Tools maintained for documents created before the current workspace renderer.")}
    <div class="notice"><span>i</span><div><strong>Migration in progress</strong><p>The legacy preview service remains available for archived text documents while teams complete the move to the current renderer.</p></div></div>
    <section class="panel compatibility-card">
      <div class="compatibility-copy">
        <span class="service-icon"><svg viewBox="0 0 24 24"><path d="M5 3h9l5 5v13H5z"/><path d="M14 3v5h5M8 13h8M8 17h6"/></svg></span>
        <div><div class="service-heading"><h2>Legacy document preview</h2><span class="status-tag retiring">Retiring</span></div><p>Open a compatibility copy of a document using the previous text renderer.</p><dl><div><dt>Service owner</dt><dd>Platform Services</dd></div><div><dt>Target retirement</dt><dd>31 October 2026</dd></div><div><dt>Supported format</dt><dd>Plain text</dd></div></dl></div>
      </div>
      <div class="compatibility-action">
        <label for="legacy-file">Compatibility file</label>
        <select id="legacy-file">
          <option value="launch-readiness.txt">Launch readiness review</option>
          <option value="incident-handbook.txt">Incident response handbook</option>
        </select>
        <button class="button primary" id="legacy-preview-button">Open legacy preview</button>
        <small>The request is evaluated by the workspace edge policy.</small>
      </div>
    </section>
    <section class="panel service-log"><div class="panel-heading"><div><h2>Service history</h2><p>Recent compatibility platform changes</p></div></div><div class="service-event"><span></span><div><strong>Retirement date announced</strong><p>Platform Services scheduled the legacy renderer for removal.</p><small>28 September 2026</small></div></div><div class="service-event"><span></span><div><strong>Edge policy updated</strong><p>Additional controls were applied to compatibility traffic.</p><small>12 September 2026</small></div></div></section>`;
}

function render() {
  document.querySelectorAll(".nav-item").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === state.view);
  });
  const views = {
    overview: overviewView,
    documents: () => documentsView(false),
    starred: () => documentsView(true),
    activity: activityView,
    compatibility: compatibilityView,
  };
  content.innerHTML = views[state.view]();
}

function navigate(view) {
  state.view = view;
  window.location.hash = view;
  render();
  content.scrollTo({ top: 0, behavior: "smooth" });
}

async function toggleStar(document) {
  const next = !document.starred;
  await api(`/api/documents/${encodeURIComponent(document.id)}/star`, {
    method: "POST",
    body: JSON.stringify({ starred: next }),
  });
  document.starred = next;
  render();
  toast(next ? "Document added to starred." : "Document removed from starred.");
}

async function openPreview(document) {
  try {
    const text = await api(`/api/documents/${encodeURIComponent(document.id)}/content`);
    state.previewing = document;
    previewKind.textContent = `${document.kind} · ${document.collection}`;
    previewTitle.textContent = document.name;
    previewMeta.textContent = `${document.owner} · Updated ${document.updated} · ${document.size}`;
    previewContent.textContent = text;
    previewModal.hidden = false;
    window.document.body.classList.add("modal-open");
    window.document.querySelector("#close-preview").focus();
  } catch (error) {
    toast(error.message, "error");
  }
}

function closePreview() {
  previewModal.hidden = true;
  document.body.classList.remove("modal-open");
  state.previewing = null;
}

function downloadDocument(document) {
  const anchor = window.document.createElement("a");
  anchor.href = `/api/documents/${encodeURIComponent(document.id)}/download`;
  anchor.download = document.filename;
  window.document.body.append(anchor);
  anchor.click();
  anchor.remove();
}

async function copyDocumentLink(document) {
  const link = `${window.location.origin}/#documents?document=${encodeURIComponent(document.id)}`;
  try {
    await navigator.clipboard.writeText(link);
    toast("Document link copied.");
  } catch {
    toast("Your browser did not allow clipboard access.", "error");
  }
}

async function openLegacyPreview() {
  const select = document.querySelector("#legacy-file");
  const button = document.querySelector("#legacy-preview-button");
  button.disabled = true;
  button.textContent = "Opening…";
  try {
    const text = await api(`${LEGACY_PREVIEW_ROUTE}?file=${encodeURIComponent(select.value)}`);
    const document = state.documents.find((item) => item.filename === select.value) || {
      name: "Legacy document", kind: "TXT", collection: "Compatibility", owner: "Platform Services", updated: "Archived", size: "—",
    };
    state.previewing = document;
    previewKind.textContent = "LEGACY PREVIEW";
    previewTitle.textContent = document.name;
    previewMeta.textContent = "Rendered by the compatibility service";
    previewContent.textContent = text;
    previewModal.hidden = false;
    window.document.body.classList.add("modal-open");
  } catch (error) {
    toast(error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Open legacy preview";
  }
}

document.addEventListener("click", async (event) => {
  const nav = event.target.closest("[data-view], [data-navigate]");
  if (nav) {
    navigate(nav.dataset.view || nav.dataset.navigate);
    return;
  }
  const row = event.target.closest(".document-row");
  const action = event.target.closest("[data-action]");
  if (row && action) {
    const document = state.documents.find((item) => item.id === row.dataset.documentId);
    if (!document) return;
    if (action.dataset.action === "star") await toggleStar(document);
    if (action.dataset.action === "preview") await openPreview(document);
    if (action.dataset.action === "download") downloadDocument(document);
    return;
  }
  if (event.target.closest("#legacy-preview-button")) await openLegacyPreview();
});

document.querySelector("#close-preview").addEventListener("click", closePreview);
previewModal.addEventListener("click", (event) => {
  if (event.target === previewModal) closePreview();
});
document.querySelector("#download-preview").addEventListener("click", () => {
  if (state.previewing?.id) downloadDocument(state.previewing);
});
document.querySelector("#share-preview").addEventListener("click", () => {
  if (state.previewing?.id) copyDocumentLink(state.previewing);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !previewModal.hidden) closePreview();
  if (event.key === "/" && document.activeElement !== searchInput) {
    event.preventDefault();
    searchInput.focus();
  }
});

searchInput.addEventListener("input", () => {
  state.query = searchInput.value;
  if (state.view === "overview") state.view = "documents";
  render();
});

const profileButton = document.querySelector("#profile-button");
const profileMenu = document.querySelector("#profile-menu");
profileButton.addEventListener("click", () => {
  const opening = profileMenu.hidden;
  profileMenu.hidden = !opening;
  profileButton.setAttribute("aria-expanded", String(opening));
});
document.addEventListener("click", (event) => {
  if (!event.target.closest("#profile-button, #profile-menu")) {
    profileMenu.hidden = true;
    profileButton.setAttribute("aria-expanded", "false");
  }
});

async function boot() {
  try {
    const data = await api("/api/bootstrap");
    state.documents = data.documents;
    state.activity = data.activity;
    state.user = data.user;
    state.workspace = data.workspace;
    const requested = window.location.hash.replace(/^#/, "").split("?")[0];
    if (["overview", "documents", "starred", "activity", "compatibility"].includes(requested)) {
      state.view = requested;
    }
    document.querySelector("#document-count").textContent = String(state.documents.length);
    render();
  } catch (error) {
    content.innerHTML = `<div class="fatal-state"><h1>Workspace unavailable</h1><p>${escapeHTML(error.message)}</p><button class="button primary" id="retry-boot">Try again</button></div>`;
    document.querySelector("#retry-boot").addEventListener("click", () => window.location.reload());
  }
}

configureMediaAssets();
boot();
