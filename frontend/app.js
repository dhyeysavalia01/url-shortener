const API_KEY_STORAGE = "sniplink_api_key";

const apiKeyInput = document.getElementById("apiKeyInput");
const toggleKeyBtn = document.getElementById("toggleKeyBtn");
const saveKeyBtn = document.getElementById("saveKeyBtn");
const keyStatusBadge = document.getElementById("keyStatusBadge");

const shortenForm = document.getElementById("shortenForm");
const originalUrlInput = document.getElementById("originalUrl");
const customCodeInput = document.getElementById("customCode");
const expiresAtInput = document.getElementById("expiresAt");
const clearExpiryBtn = document.getElementById("clearExpiryBtn");
const submitBtn = document.getElementById("submitBtn");
const hostPrefix = document.getElementById("hostPrefix");

const resultBanner = document.getElementById("resultBanner");
const resultLink = document.getElementById("resultLink");
const resultMeta = document.getElementById("resultMeta");
const copyResultBtn = document.getElementById("copyResultBtn");

const statTotalUrls = document.getElementById("statTotalUrls");
const statTotalClicks = document.getElementById("statTotalClicks");
const statActiveUrls = document.getElementById("statActiveUrls");
const statExpiredUrls = document.getElementById("statExpiredUrls");

const dailyStatsContainer = document.getElementById("dailyStatsContainer");
const topUrlsContainer = document.getElementById("topUrlsContainer");
const urlsTableBody = document.getElementById("urlsTableBody");
const searchInput = document.getElementById("searchInput");
const refreshBtn = document.getElementById("refreshBtn");
const toastContainer = document.getElementById("toastContainer");

let allUrls = [];

// Initialize host prefix & stored API key
hostPrefix.textContent = `${window.location.host}/`;
const savedKey = localStorage.getItem(API_KEY_STORAGE) || "";
if (savedKey) {
  apiKeyInput.value = savedKey;
}
updateKeyBadge();

function getApiKey() {
  return apiKeyInput.value.trim();
}

function updateKeyBadge() {
  if (getApiKey()) {
    keyStatusBadge.textContent = "Key Set";
    keyStatusBadge.className = "status-pill status-ok";
  } else {
    keyStatusBadge.textContent = "No API Key";
    keyStatusBadge.className = "status-pill status-warn";
  }
}

function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast ${type === "error" ? "toast-error" : type === "success" ? "toast-success" : ""}`;
  toast.textContent = message;
  toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), 3500);
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatLocalDatetimeInput(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    showToast("Copied to clipboard!", "success");
  } catch {
    showToast("Could not copy to clipboard", "error");
  }
}

// API Key Controls
toggleKeyBtn.addEventListener("click", () => {
  apiKeyInput.type = apiKeyInput.type === "password" ? "text" : "password";
});

saveKeyBtn.addEventListener("click", () => {
  const key = getApiKey();
  if (key) {
    localStorage.setItem(API_KEY_STORAGE, key);
    showToast("API key saved locally.", "success");
  } else {
    localStorage.removeItem(API_KEY_STORAGE);
    showToast("API key cleared.");
  }
  updateKeyBadge();
});

apiKeyInput.addEventListener("input", updateKeyBadge);

// Expiration quick presets
document.querySelectorAll(".chip[data-hours]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const hours = Number(btn.dataset.hours);
    const target = new Date(Date.now() + hours * 3600 * 1000);
    expiresAtInput.value = formatLocalDatetimeInput(target);
  });
});

clearExpiryBtn.addEventListener("click", () => {
  expiresAtInput.value = "";
});

// Create Short URL
shortenForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const apiKey = getApiKey();
  if (!apiKey) {
    showToast("Please enter and save your API key first.", "error");
    apiKeyInput.focus();
    return;
  }

  localStorage.setItem(API_KEY_STORAGE, apiKey);
  updateKeyBadge();

  const payload = {
    original_url: originalUrlInput.value.trim(),
  };

  const customCode = customCodeInput.value.trim();
  if (customCode) {
    payload.custom_code = customCode;
  }

  if (expiresAtInput.value) {
    payload.expires_at = expiresAtInput.value;
  }

  submitBtn.disabled = true;
  try {
    const res = await fetch("/shorten", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": apiKey,
      },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (!res.ok) {
      const detail = Array.isArray(data.detail)
        ? data.detail.map((d) => d.msg).join(", ")
        : data.detail || "Failed to shorten URL";
      showToast(detail, "error");
      return;
    }

    resultLink.href = data.short_url;
    resultLink.textContent = data.short_url;
    resultMeta.textContent = data.expires_at
      ? `Expires: ${formatDate(data.expires_at)}`
      : "Never expires";
    resultBanner.classList.remove("hidden");

    originalUrlInput.value = "";
    customCodeInput.value = "";
    expiresAtInput.value = "";

    showToast("Short link created!", "success");
    await loadDashboard();
  } catch (err) {
    showToast("Network error while creating link.", "error");
  } finally {
    submitBtn.disabled = false;
  }
});

copyResultBtn.addEventListener("click", () => {
  if (resultLink.textContent) {
    copyText(resultLink.textContent);
  }
});

// Delete URL
async function deleteUrl(shortCode) {
  const apiKey = getApiKey();
  if (!apiKey) {
    showToast("Enter your API key in the top bar to delete links.", "error");
    apiKeyInput.focus();
    return;
  }

  try {
    const res = await fetch(`/urls/${encodeURIComponent(shortCode)}`, {
      method: "DELETE",
      headers: {
        "X-API-Key": apiKey,
      },
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.detail || "Failed to delete link", "error");
      return;
    }
    showToast(`Deleted /${shortCode}`, "success");
    await loadDashboard();
  } catch {
    showToast("Network error while deleting link.", "error");
  }
}

// Render Table
function renderUrlsTable() {
  const query = searchInput.value.trim().toLowerCase();
  const filtered = allUrls.filter(
    (item) =>
      item.short_code.toLowerCase().includes(query) ||
      item.original_url.toLowerCase().includes(query)
  );

  if (filtered.length === 0) {
    urlsTableBody.innerHTML = `<tr><td colspan="8" class="empty-state">No matching links found.</td></tr>`;
    return;
  }

  urlsTableBody.innerHTML = filtered
    .map((item) => {
      const shortHref = `${window.location.origin}/${encodeURIComponent(item.short_code)}`;
      const isExpired = Boolean(item.is_expired);
      const statusBadge = isExpired
        ? `<span class="status-pill status-expired">Expired</span>`
        : `<span class="status-pill status-ok">Active</span>`;

      return `
        <tr>
          <td>
            <div class="short-link-cell">
              <a href="${shortHref}" target="_blank" rel="noopener noreferrer">/${escapeHtml(item.short_code)}</a>
            </div>
          </td>
          <td class="dest-cell" title="${escapeHtml(item.original_url)}">${escapeHtml(item.original_url)}</td>
          <td>${statusBadge}</td>
          <td class="mono">${Number(item.clicks || 0)}</td>
          <td class="small muted">${formatDate(item.created_at)}</td>
          <td class="small muted">${formatDate(item.last_accessed_at)}</td>
          <td class="small muted">${item.expires_at ? formatDate(item.expires_at) : "Never"}</td>
          <td class="actions-col">
            <div class="row-actions">
              <button type="button" class="btn btn-secondary btn-sm copy-row-btn" data-url="${escapeHtml(shortHref)}">Copy</button>
              <button type="button" class="btn btn-danger delete-row-btn" data-code="${escapeHtml(item.short_code)}">Delete</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");

  urlsTableBody.querySelectorAll(".copy-row-btn").forEach((btn) => {
    btn.addEventListener("click", () => copyText(btn.dataset.url));
  });

  urlsTableBody.querySelectorAll(".delete-row-btn").forEach((btn) => {
    btn.addEventListener("click", () => deleteUrl(btn.dataset.code));
  });
}

// Render Analytics
function renderAnalytics(data) {
  const summary = data.summary || {};
  statTotalUrls.textContent = summary.total_urls ?? 0;
  statTotalClicks.textContent = summary.total_clicks ?? 0;
  statActiveUrls.textContent = summary.active_urls ?? 0;
  statExpiredUrls.textContent = summary.expired_urls ?? 0;

  const daily = data.daily_stats || [];
  if (daily.length === 0) {
    dailyStatsContainer.innerHTML = `<p class="empty-state">No activity recorded yet.</p>`;
  } else {
    const maxClicks = Math.max(1, ...daily.map((d) => Number(d.total_clicks || 0)));
    dailyStatsContainer.innerHTML = daily
      .map((d) => {
        const clicks = Number(d.total_clicks || 0);
        const pct = Math.max(6, Math.round((clicks / maxClicks) * 100));
        return `
          <div class="daily-item">
            <span class="daily-date">${escapeHtml(d.date)}</span>
            <div class="bar-track">
              <div class="bar-fill" style="width: ${pct}%"></div>
            </div>
            <span class="daily-counts">${d.urls_created} links · ${clicks} clicks</span>
          </div>
        `;
      })
      .join("");
  }

  const top = data.top_urls || [];
  if (top.length === 0) {
    topUrlsContainer.innerHTML = `<p class="empty-state">No links yet.</p>`;
  } else {
    topUrlsContainer.innerHTML = top
      .map((item) => {
        const href = `${window.location.origin}/${encodeURIComponent(item.short_code)}`;
        return `
          <div class="top-item">
            <div class="top-item-left">
              <a class="top-code" href="${href}" target="_blank" rel="noopener noreferrer">/${escapeHtml(item.short_code)}</a>
              <span class="top-url" title="${escapeHtml(item.original_url)}">${escapeHtml(item.original_url)}</span>
            </div>
            <span class="top-clicks">${Number(item.clicks || 0)} clicks</span>
          </div>
        `;
      })
      .join("");
  }
}

async function loadDashboard() {
  try {
    const [urlsRes, analyticsRes] = await Promise.all([
      fetch("/urls"),
      fetch("/analytics"),
    ]);

    if (urlsRes.ok) {
      allUrls = await urlsRes.json();
      renderUrlsTable();
    }

    if (analyticsRes.ok) {
      const analyticsData = await analyticsRes.json();
      renderAnalytics(analyticsData);
    }
  } catch {
    showToast("Failed to load dashboard data.", "error");
  }
}

searchInput.addEventListener("input", renderUrlsTable);
refreshBtn.addEventListener("click", loadDashboard);

loadDashboard();
