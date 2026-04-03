const apiBase = "/api/v1";
const state = {
  token: localStorage.getItem("trilntel_token") || "",
  user: (() => {
    try {
      return JSON.parse(localStorage.getItem("trilntel_user") || "null");
    } catch {
      return null;
    }
  })(),
};

const sessionState = document.getElementById("sessionState");
const sessionHint = document.getElementById("sessionHint");
const toast = document.getElementById("toast");
const logoutButton = document.getElementById("logoutButton");

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.style.borderColor = isError ? "rgba(255, 120, 139, 0.42)" : "rgba(34, 231, 242, 0.35)";
  toast.classList.add("is-visible");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("is-visible"), 3200);
}

function setSession(user, token) {
  state.user = user || null;
  state.token = token || "";
  if (token) localStorage.setItem("trilntel_token", token);
  else localStorage.removeItem("trilntel_token");
  if (user) localStorage.setItem("trilntel_user", JSON.stringify(user));
  else localStorage.removeItem("trilntel_user");
  refreshSessionUI();
}

function refreshSessionUI() {
  if (state.user && state.token) {
    sessionState.textContent = `${state.user.name} is active`;
    sessionHint.textContent = `${state.user.email} is connected. All prediction modules are unlocked.`;
    logoutButton.classList.remove("hidden");
  } else {
    sessionState.textContent = "Guest mode";
    sessionHint.textContent = "Register or log in to unlock the prediction modules.";
    logoutButton.classList.add("hidden");
  }
}

function scrollToTarget(selector) {
  const el = document.querySelector(selector);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (state.token) headers.set("Authorization", `Bearer ${state.token}`);
  const response = await fetch(`${apiBase}${path}`, { ...options, headers });
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof payload === "string" ? payload : payload.detail || payload.message || "Request failed.";
    throw new Error(message);
  }
  return payload;
}

function formatCurrency(value) {
  const amount = Number(value || 0);
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(amount);
}

function formatPercent(value) {
  return `${Number(value || 0).toFixed(2)}%`;
}

function renderHouseResult(data) {
  const target = document.getElementById("houseResult");
  target.classList.remove("result-placeholder");
  target.innerHTML = `
    <div class="result-grid">
      <div class="metric-row">
        <div class="metric-box"><span>Predicted Price</span><strong>${formatCurrency(data.prediction.predicted_price)}</strong></div>
        <div class="metric-box"><span>Confidence</span><strong>${formatPercent(data.confidence_score * 100)}</strong></div>
        <div class="metric-box"><span>Geo Source</span><strong>${data.geocode_source}</strong></div>
      </div>
      <div class="metric-row">
        <div class="metric-box"><span>Brightness</span><strong>${data.image_insights.brightness}</strong></div>
        <div class="metric-box"><span>Edge Density</span><strong>${data.image_insights.edge_density}</strong></div>
        <div class="metric-box"><span>Curb Appeal</span><strong>${data.image_insights.curb_appeal_score}</strong></div>
      </div>
      <p><strong>Location:</strong> ${data.location_label}</p>
      <p><strong>Image URL:</strong> <a href="${data.prediction.image_url}" target="_blank" rel="noreferrer">${data.prediction.image_url}</a></p>
    </div>
  `;
}

function renderHealthResult(data) {
  const target = document.getElementById("healthResult");
  const riskClass = `risk-${String(data.risk_band).toLowerCase()}`;
  const probabilities = Object.entries(data.model_probabilities)
    .map(([label, value]) => `<div class="metric-box"><span>${label.replaceAll("_", " ")}</span><strong>${formatPercent(Number(value) * 100)}</strong></div>`)
    .join("");
  const visibleFlags = data.visible_flags.map((flag) => `<li>${flag}</li>`).join("");
  target.classList.remove("result-placeholder");
  target.innerHTML = `
    <div class="result-grid">
      <p><strong>Risk Band:</strong> <span class="${riskClass}">${data.risk_band}</span></p>
      <div class="metric-row">${probabilities}</div>
      <div><strong>Visible Flags</strong><ul class="list-block">${visibleFlags}</ul></div>
      <div><strong>Suggestions</strong><p>${data.response.replaceAll("\n", "<br>")}</p></div>
      <p><strong>Disclaimer:</strong> ${data.disclaimer}</p>
    </div>
  `;
}

function renderFinanceResult(data) {
  const target = document.getElementById("financeResult");
  const riskClass = `risk-${String(data.risk_level).toLowerCase()}`;
  target.classList.remove("result-placeholder");
  target.innerHTML = `
    <div class="result-grid">
      <div class="metric-row">
        <div class="metric-box"><span>ROI</span><strong>${formatPercent(data.roi)}</strong></div>
        <div class="metric-box"><span>Risk Level</span><strong class="${riskClass}">${data.risk_level}</strong></div>
        <div class="metric-box"><span>Confidence</span><strong>${formatPercent(Number(data.confidence_score) * 100)}</strong></div>
      </div>
      <p><strong>Financial Condition:</strong> ${data.profile.financial_condition}</p>
      <p><strong>Forecast Summary:</strong> ${data.prediction}</p>
      <div><strong>Business Plan</strong><p>${data.business_plan.replaceAll("\n", "<br>")}</p></div>
    </div>
  `;
}

function requireAuth() {
  if (!state.token) {
    showToast("Please log in first to use the prediction modules.", true);
    scrollToTarget(".auth-panel");
    throw new Error("Authentication required.");
  }
}

function bindTabButtons(containerSelector, buttonSelector, activeClass = "is-active") {
  const container = document.querySelector(containerSelector);
  if (!container) return;
  container.addEventListener("click", (event) => {
    const button = event.target.closest(buttonSelector);
    if (!button) return;
    const targetId = button.dataset.target;
    if (!targetId) return;
    container.querySelectorAll(buttonSelector).forEach((item) => item.classList.remove(activeClass));
    button.classList.add(activeClass);
    const panes = containerSelector === "#toolTabs" ? document.querySelectorAll(".tool-section") : document.querySelectorAll(".auth-pane");
    panes.forEach((pane) => pane.classList.remove(activeClass));
    document.getElementById(targetId)?.classList.add(activeClass);
  });
}

document.querySelectorAll("[data-scroll-target]").forEach((button) => {
  button.addEventListener("click", () => scrollToTarget(button.dataset.scrollTarget));
});

bindTabButtons("#authTabs", ".segment");
bindTabButtons("#toolTabs", ".tool-tab");

document.getElementById("loginForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const body = new URLSearchParams();
  body.set("username", form.get("email"));
  body.set("password", form.get("password"));
  try {
    const data = await fetch(`${apiBase}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    }).then(async (response) => {
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Login failed.");
      return payload;
    });
    setSession(data.user, data.access_token);
    showToast("Welcome back. Your premium workspace is ready.");
    event.currentTarget.reset();
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById("registerForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const payload = {
    name: form.get("name"),
    email: form.get("email"),
    password: form.get("password"),
    country: form.get("country") || null,
    age: form.get("age") ? Number(form.get("age")) : null,
    height: form.get("height") ? Number(form.get("height")) : null,
    weight: form.get("weight") ? Number(form.get("weight")) : null,
  };
  try {
    const data = await apiRequest("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setSession(data.user, data.access_token);
    showToast("Account created successfully. You can start using all modules.");
    event.currentTarget.reset();
  } catch (error) {
    showToast(error.message, true);
  }
});

logoutButton.addEventListener("click", () => {
  setSession(null, "");
  showToast("You have been logged out.");
});

document.getElementById("houseForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    requireAuth();
    const formData = new FormData(event.currentTarget);
    const data = await apiRequest("/house/predict", { method: "POST", body: formData });
    renderHouseResult(data);
    showToast("House price prediction completed.");
  } catch (error) {
    if (error.message !== "Authentication required.") showToast(error.message, true);
  }
});

document.getElementById("healthProfileForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    requireAuth();
    const form = new FormData(event.currentTarget);
    await apiRequest("/health/profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ issues: form.get("issues") || null }),
    });
    showToast("Health profile saved.");
  } catch (error) {
    if (error.message !== "Authentication required.") showToast(error.message, true);
  }
});

document.getElementById("healthChatForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    requireAuth();
    const formData = new FormData(event.currentTarget);
    const data = await apiRequest("/health/chat", { method: "POST", body: formData });
    renderHealthResult(data);
    showToast("Health guidance generated.");
  } catch (error) {
    if (error.message !== "Authentication required.") showToast(error.message, true);
  }
});

document.getElementById("financeProfileForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    requireAuth();
    const form = new FormData(event.currentTarget);
    await apiRequest("/finance/profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        job: form.get("job"),
        income: Number(form.get("income")),
        savings: Number(form.get("savings")),
        expenses: Number(form.get("expenses")),
      }),
    });
    showToast("Finance profile saved.");
  } catch (error) {
    if (error.message !== "Authentication required.") showToast(error.message, true);
  }
});

document.getElementById("financeForecastForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    requireAuth();
    const form = new FormData(event.currentTarget);
    const data = await apiRequest("/finance/forecast", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idea: form.get("idea") }),
    });
    renderFinanceResult(data);
    showToast("Finance forecast ready.");
  } catch (error) {
    if (error.message !== "Authentication required.") showToast(error.message, true);
  }
});

refreshSessionUI();
