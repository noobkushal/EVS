/* Shared utilities, navigation, API client, and micro-interactions for EcoLoop */

window.EcoLoop = window.EcoLoop || {};

EcoLoop.apiRequest = async function (url, options = {}) {
  const config = {
    headers: {
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(options.headers || {}),
    },
    ...options,
  };

  const response = await fetch(url, config);
  const contentType = response.headers.get("content-type") || "";
  let data = null;

  if (contentType.includes("application/json")) {
    data = await response.json();
  } else {
    data = await response.text();
  }

  if (!response.ok) {
    const message =
      (data && data.error) || `Request failed (${response.status})`;
    throw new Error(message);
  }
  return data;
};

EcoLoop.showToast = function (message, type = "success") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  toast.className = `toast ${type === "error" ? "toast-error" : ""}`;
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transition = "opacity 200ms ease";
    setTimeout(() => toast.remove(), 220);
  }, 3400);
};

EcoLoop.animateNumber = function (el, targetValue, decimals = 2, suffix = "") {
  if (!el) return;
  const target = Number(targetValue);
  if (Number.isNaN(target)) {
    el.textContent = "—";
    return;
  }

  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (prefersReduced) {
    el.textContent = `${target.toFixed(decimals)}${suffix}`;
    return;
  }

  const start = Number(el.dataset.currentVal || 0);
  const duration = 420;
  const startTime = performance.now();

  function step(now) {
    const progress = Math.min((now - startTime) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    const val = start + (target - start) * eased;
    el.textContent = `${val.toFixed(decimals)}${suffix}`;
    if (progress < 1) {
      requestAnimationFrame(step);
    } else {
      el.dataset.currentVal = target;
      el.textContent = `${target.toFixed(decimals)}${suffix}`;
    }
  }
  requestAnimationFrame(step);
};

EcoLoop.formatDate = function () {
  const dateEls = document.querySelectorAll("[data-current-date]");
  if (!dateEls.length) return;
  const formatted = new Date().toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
  dateEls.forEach((el) => {
    el.textContent = formatted;
  });
};

EcoLoop.initNavigation = function () {
  const navToggle = document.getElementById("public-nav-toggle");
  const navLinks = document.getElementById("public-nav-links");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  const sidebarToggle = document.getElementById("sidebar-toggle-btn");
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("open");
  }

  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      if (backdrop) backdrop.classList.toggle("open");
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }
};

document.addEventListener("DOMContentLoaded", () => {
  EcoLoop.formatDate();
  EcoLoop.initNavigation();
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }

  // Close open modals on backdrop click or Escape key
  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) {
        backdrop.classList.remove("open");
      }
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document
        .querySelectorAll(".modal-backdrop.open")
        .forEach((m) => m.classList.remove("open"));
    }
  });
});
