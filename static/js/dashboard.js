/* Main Dashboard controller for EcoLoop */

(function () {
  const state = {
    category: "shopping_bags",
    metric: "carbon",
    tier: "typical",
    uses: "",
    summary: null,
  };

  function setLoading(isLoading) {
    const skeletonWrap = document.getElementById("dashboard-loading");
    const contentWrap = document.getElementById("dashboard-content");
    const errorWrap = document.getElementById("dashboard-error");
    if (errorWrap) errorWrap.style.display = "none";

    if (isLoading) {
      if (skeletonWrap) skeletonWrap.style.display = "block";
      if (contentWrap) contentWrap.style.opacity = "0.5";
    } else {
      if (skeletonWrap) skeletonWrap.style.display = "none";
      if (contentWrap) contentWrap.style.opacity = "1";
    }
  }

  function showError(msg) {
    const errorWrap = document.getElementById("dashboard-error");
    const errorMsg = document.getElementById("dashboard-error-msg");
    if (errorWrap && errorMsg) {
      errorMsg.textContent = msg;
      errorWrap.style.display = "block";
    }
  }

  function renderKPIs(data) {
    const k = data.kpis;
    EcoLoop.animateNumber(
      document.getElementById("kpi-carbon-val"),
      k.carbon_reusable_total,
      2,
      " kg"
    );
    document.getElementById("kpi-carbon-sub").textContent =
      `vs ${k.carbon_single_use_total.toFixed(2)} kg CO₂e single-use (${k.carbon_savings >= 0 ? "saves " : "adds "}${Math.abs(k.carbon_savings).toFixed(2)} kg)`;

    EcoLoop.animateNumber(
      document.getElementById("kpi-energy-val"),
      k.energy_reusable_total,
      1,
      " MJ"
    );
    document.getElementById("kpi-energy-sub").textContent =
      `vs ${k.energy_single_use_total.toFixed(1)} MJ single-use (${k.expected_uses} uses)`;

    EcoLoop.animateNumber(
      document.getElementById("kpi-water-val"),
      k.water_reusable_total,
      1,
      " L"
    );
    document.getElementById("kpi-water-sub").textContent =
      `vs ${k.water_single_use_total.toFixed(1)} L single-use`;

    const beEl = document.getElementById("kpi-breakeven-val");
    const beSub = document.getElementById("kpi-breakeven-sub");
    if (k.carbon_break_even_uses !== null && k.carbon_break_even_uses !== undefined) {
      EcoLoop.animateNumber(beEl, k.carbon_break_even_uses, 0, " uses");
      beSub.textContent = `Carbon break-even point (${data.active_analysis.reusable_product.name})`;
    } else {
      beEl.textContent = "Not reached";
      beSub.textContent = "Washing impact exceeds single-use per use";
    }
  }

  function renderCharts(data) {
    const metric = state.metric;
    const analysis = data.active_analysis;
    const activeMetricObj = analysis.metrics[metric];
    const activeBeObj = analysis.break_even[metric];

    EcoLoopCharts.renderComparisonBarChart(
      "dash-comparison-chart",
      data.comparison_bars,
      metric
    );

    EcoLoopCharts.renderBreakEvenLineChart(
      "dash-breakeven-chart",
      activeBeObj,
      activeMetricObj.label,
      analysis.single_use_product.name,
      analysis.reusable_product.name
    );

    EcoLoopCharts.renderDistributionDoughnutChart(
      "dash-distribution-chart",
      activeMetricObj.reusable,
      activeMetricObj.unit
    );

    EcoLoopCharts.renderScenarioOverviewChart(
      "dash-scenario-chart",
      data.scenario_overview,
      metric
    );
  }

  function renderRecommendation(data) {
    const rec = data.active_analysis.recommendation;
    const titleEl = document.getElementById("dash-rec-title");
    const bodyEl = document.getElementById("dash-rec-body");
    const badgeEl = document.getElementById("dash-rec-badge");

    if (titleEl) titleEl.textContent = rec.headline;
    if (bodyEl) bodyEl.textContent = rec.summary;
    if (badgeEl) {
      badgeEl.className = `badge badge-${rec.badge}`;
      badgeEl.textContent =
        rec.badge === "positive"
          ? "Sustainable Advantage"
          : rec.badge === "warning"
          ? "Assumption Sensitive"
          : "Threshold Alert";
    }
  }

  function renderLists(data) {
    const recentBody = document.getElementById("dash-recent-analyses");
    if (recentBody) {
      if (!data.recent_analyses || !data.recent_analyses.length) {
        recentBody.innerHTML =
          '<tr><td colspan="5" class="text-muted">No analyses saved yet. Launch the Product Analyzer to run one.</td></tr>';
      } else {
        recentBody.innerHTML = data.recent_analyses
          .map((item) => {
            const c = item.results?.metrics?.carbon;
            const be = item.results?.break_even?.carbon?.break_even_uses;
            const uses = item.assumptions?.expected_uses || "—";
            return `
              <tr style="cursor:pointer;" onclick="window.location.href='/analyzer?analysis_id=${item.id}'">
                <td><strong>${item.reusable_name || "Reusable"}</strong><br><span class="text-muted" style="font-size:0.78rem;">vs ${item.single_use_name || "Single-use"}</span></td>
                <td class="num">${uses}</td>
                <td class="num">${c ? c.reusable.total.toFixed(2) + " kg" : "—"}</td>
                <td class="num">${be ? be + " uses" : "N/A"}</td>
                <td><span class="badge ${c && c.savings > 0 ? "badge-positive" : "badge-warning"}">${c && c.savings > 0 ? "Saves " + c.savings.toFixed(2) + " kg" : "Higher CO₂e"}</span></td>
              </tr>
            `;
          })
          .join("");
      }
    }

    const scenariosWrap = document.getElementById("dash-saved-scenarios");
    if (scenariosWrap) {
      if (!data.saved_scenarios || !data.saved_scenarios.length) {
        scenariosWrap.innerHTML =
          '<div class="empty-state">No saved scenarios yet. Visit Scenarios to create one.</div>';
      } else {
        scenariosWrap.innerHTML = data.saved_scenarios
          .slice(0, 4)
          .map((sc) => {
            const be = sc.results?.break_even?.carbon?.break_even_uses;
            const co2 = sc.results?.metrics?.carbon?.reusable?.total;
            return `
              <a href="/analyzer?scenario_id=${sc.id}" class="card card-hover" style="padding:14px 16px; display:block; color:inherit;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
                  <strong style="font-size:0.9rem;">${sc.name}</strong>
                  <span class="badge badge-neutral">${sc.category === "shopping_bags" ? "Bags" : "Bottles"}</span>
                </div>
                <p class="text-muted" style="font-size:0.8rem; margin:6px 0 8px;">${sc.description || "Custom comparison scenario."}</p>
                <div style="display:flex; justify-content:space-between; font-size:0.78rem;">
                  <span>CO₂e: <strong class="num">${co2 !== undefined ? co2.toFixed(2) + " kg" : "—"}</strong></span>
                  <span>Break-Even: <strong class="num">${be ? be + " uses" : "N/A"}</strong></span>
                </div>
              </a>
            `;
          })
          .join("");
      }
    }
  }

  async function loadSummary() {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        category: state.category,
        metric: state.metric,
        tier: state.tier,
      });
      if (state.uses) params.set("uses", state.uses);
      const url = `/api/dashboard/summary?${params.toString()}`;
      const data = await EcoLoop.apiRequest(url);
      state.summary = data;
      renderKPIs(data);
      renderCharts(data);
      renderRecommendation(data);
      renderLists(data);
    } catch (err) {
      showError(err.message || "Failed to load dashboard summary.");
    } finally {
      setLoading(false);
    }
  }

  function bindControls() {
    document.querySelectorAll("[data-dash-category]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document
          .querySelectorAll("[data-dash-category]")
          .forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.category = btn.dataset.dashCategory;
        loadSummary();
      });
    });

    document.querySelectorAll("[data-dash-tier]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document
          .querySelectorAll("[data-dash-tier]")
          .forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.tier = btn.dataset.dashTier;
        loadSummary();
      });
    });

    document.querySelectorAll("[data-dash-metric]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document
          .querySelectorAll("[data-dash-metric]")
          .forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.metric = btn.dataset.dashMetric;
        if (state.summary) {
          renderCharts(state.summary);
        } else {
          loadSummary();
        }
      });
    });

    const usesSelect = document.getElementById("dash-uses-select");
    if (usesSelect) {
      usesSelect.addEventListener("change", () => {
        state.uses = usesSelect.value;
        loadSummary();
      });
    }

    const retryBtn = document.getElementById("dashboard-retry-btn");
    if (retryBtn) retryBtn.addEventListener("click", loadSummary);
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindControls();
    loadSummary();
  });
})();
