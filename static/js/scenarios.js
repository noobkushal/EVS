/* Scenario Comparison & SQLite Management Controller */

(function () {
  const state = {
    category: "shopping_bags",
    metric: "carbon",
    standardizedUses: 100,
    scenarios: [],
    selectedIds: new Set(),
    comparison: null,
    editingId: null,
  };

  function el(id) {
    return document.getElementById(id);
  }

  async function loadAndCompare() {
    const loadingEl = el("scenarios-loading");
    if (loadingEl) loadingEl.style.display = "inline-flex";

    try {
      const listRes = await EcoLoop.apiRequest(
        `/api/scenarios?category=${encodeURIComponent(state.category)}`
      );
      state.scenarios = listRes.scenarios || [];
      state.selectedIds = new Set(state.scenarios.map((s) => s.id));
      const selectAll = el("sc-select-all");
      if (selectAll) selectAll.checked = state.scenarios.length > 0;

      if (state.scenarios.length) {
        await runCompareForSelected();
      } else {
        state.comparison = null;
        renderEmptyState();
      }
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    } finally {
      if (loadingEl) loadingEl.style.display = "none";
    }
  }

  async function runCompareForSelected() {
    const idsToCompare = state.scenarios
      .filter((s) => state.selectedIds.has(s.id))
      .map((s) => s.id);

    const chartTargetIds = idsToCompare.length
      ? idsToCompare
      : state.scenarios.map((s) => s.id);

    const cmpRes = await EcoLoop.apiRequest("/api/scenarios/compare", {
      method: "POST",
      body: JSON.stringify({
        category: state.category,
        standardized_uses: state.standardizedUses,
        scenario_ids: state.scenarios.map((s) => s.id),
      }),
    });
    state.comparison = cmpRes;
    renderComparison(cmpRes, chartTargetIds);
  }

  function renderEmptyState() {
    const tbody = el("scenarios-table-body");
    if (tbody) {
      tbody.innerHTML =
        '<tr><td colspan="9" class="text-muted" style="text-align:center; padding:24px;">No scenarios in this category yet. Click "+ New Custom Scenario" to create one.</td></tr>';
    }
    EcoLoopCharts.renderScenarioGroupChart("scenarios-group-chart", [], state.metric);
  }

  function renderComparison(cmp, chartTargetIds) {
    const chartScenarios = cmp.scenarios.filter((s) =>
      chartTargetIds.includes(s.id)
    );
    EcoLoopCharts.renderScenarioGroupChart(
      "scenarios-group-chart",
      chartScenarios,
      state.metric
    );

    const tbody = el("scenarios-table-body");
    if (!tbody) return;

    tbody.innerHTML = cmp.scenarios
      .map((sc) => {
        const checked = state.selectedIds.has(sc.id) ? "checked" : "";
        return `
          <tr>
            <td><input type="checkbox" class="sc-row-check" data-sc-check="${sc.id}" ${checked} aria-label="Include ${sc.name}" /></td>
            <td>
              <strong>${sc.name}</strong>
              <div class="text-muted" style="font-size:0.76rem;">${sc.description || "—"}</div>
            </td>
            <td class="num">${sc.carbon_reusable.toFixed(2)} kg<br><span class="text-muted" style="font-size:0.75rem;">SU: ${sc.carbon_single_use.toFixed(2)}</span></td>
            <td class="num">${sc.energy_reusable.toFixed(1)} MJ<br><span class="text-muted" style="font-size:0.75rem;">SU: ${sc.energy_single_use.toFixed(1)}</span></td>
            <td class="num">${sc.water_reusable.toFixed(1)} L<br><span class="text-muted" style="font-size:0.75rem;">SU: ${sc.water_single_use.toFixed(1)}</span></td>
            <td class="num">${sc.carbon_break_even ? sc.carbon_break_even + " uses" : "N/A"}</td>
            <td class="num">₹${sc.cost_reusable.toFixed(0)}<br><span class="text-muted" style="font-size:0.75rem;">SU: ₹${sc.cost_single_use.toFixed(0)}</span></td>
            <td><span class="badge ${sc.cost_savings >= 0 ? "badge-positive" : "badge-warning"}">${sc.recommendation}</span></td>
            <td>
              <div style="display:flex; gap:5px; flex-wrap:wrap;">
                <a href="/analyzer?scenario_id=${sc.id}" class="btn btn-secondary btn-sm">Analyze</a>
                <button class="btn btn-ghost btn-sm" data-rename-sc="${sc.id}">Rename</button>
                <button class="btn btn-ghost btn-sm" data-edit-sc="${sc.id}">Edit</button>
                <button class="btn btn-ghost btn-sm" data-dup-sc="${sc.id}">Duplicate</button>
                <button class="btn btn-danger btn-sm" data-del-sc="${sc.id}">Delete</button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");

    tbody.querySelectorAll("[data-sc-check]").forEach((cb) => {
      cb.addEventListener("change", () => {
        const id = Number(cb.dataset.scCheck);
        if (cb.checked) state.selectedIds.add(id);
        else state.selectedIds.delete(id);

        const selectAll = el("sc-select-all");
        if (selectAll) {
          selectAll.checked = state.selectedIds.size === state.scenarios.length;
        }
        const filtered = state.comparison.scenarios.filter((s) =>
          state.selectedIds.has(s.id)
        );
        EcoLoopCharts.renderScenarioGroupChart(
          "scenarios-group-chart",
          filtered.length ? filtered : state.comparison.scenarios,
          state.metric
        );
      });
    });

    tbody.querySelectorAll("[data-rename-sc]").forEach((btn) => {
      btn.addEventListener("click", () => renameScenario(Number(btn.dataset.renameSc)));
    });
    tbody.querySelectorAll("[data-edit-sc]").forEach((btn) => {
      btn.addEventListener("click", () => openScenarioModal(Number(btn.dataset.editSc)));
    });
    tbody.querySelectorAll("[data-dup-sc]").forEach((btn) => {
      btn.addEventListener("click", () => duplicateScenario(Number(btn.dataset.dupSc)));
    });
    tbody.querySelectorAll("[data-del-sc]").forEach((btn) => {
      btn.addEventListener("click", () => deleteScenario(Number(btn.dataset.delSc)));
    });
  }

  async function renameScenario(id) {
    const sc = state.scenarios.find((s) => s.id === id);
    if (!sc) return;
    const newName = window.prompt("Enter new scenario name:", sc.name);
    if (!newName || !newName.trim() || newName.trim() === sc.name) return;
    try {
      await EcoLoop.apiRequest(`/api/scenarios/${id}`, {
        method: "PUT",
        body: JSON.stringify({ name: newName.trim() }),
      });
      EcoLoop.showToast(`Renamed scenario to "${newName.trim()}".`);
      await loadAndCompare();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  function openScenarioModal(scenarioId = null) {
    state.editingId = scenarioId;
    const modal = el("scenario-modal");
    const title = el("scenario-modal-title");

    if (scenarioId) {
      const sc = state.scenarios.find((s) => s.id === scenarioId);
      if (!sc) return;
      title.textContent = `Edit Scenario: ${sc.name}`;
      el("sc-name").value = sc.name;
      el("sc-category").value = sc.category;
      el("sc-desc").value = sc.description || "";
      const a = sc.assumptions || {};
      el("sc-tier").value = a.scenario_tier || "typical";
      el("sc-uses").value = a.expected_uses || 100;
      el("sc-mfg-mult").value = a.manufacturing_multiplier ?? 1.0;
      el("sc-trans-mult").value = a.transportation_multiplier ?? 1.0;
      el("sc-wash-freq").value = a.washing_frequency ?? 0.2;
      el("sc-wash-water").value = a.water_per_wash ?? 1.5;
      el("sc-wash-energy").value = a.energy_per_wash ?? 0.18;
      el("sc-disposal").value = a.disposal_method || "landfill";
    } else {
      title.textContent = "Create Custom Scenario";
      el("sc-name").value = "";
      el("sc-category").value = state.category;
      el("sc-desc").value = "";
      el("sc-tier").value = "typical";
      el("sc-uses").value = state.standardizedUses;
      el("sc-mfg-mult").value = 1.0;
      el("sc-trans-mult").value = 1.0;
      el("sc-wash-freq").value = 0.25;
      el("sc-wash-water").value = 1.2;
      el("sc-wash-energy").value = 0.12;
      el("sc-disposal").value = "recycling";
    }

    modal.classList.add("open");
  }

  async function saveScenarioForm(evt) {
    evt.preventDefault();
    const targetCategory = el("sc-category").value;
    const payload = {
      name: el("sc-name").value.trim(),
      description: el("sc-desc").value.trim(),
      category: targetCategory,
      assumptions: {
        scenario_tier: el("sc-tier").value,
        expected_uses: Number(el("sc-uses").value),
        manufacturing_multiplier: Number(el("sc-mfg-mult").value),
        transportation_multiplier: Number(el("sc-trans-mult").value),
        washing_frequency: Number(el("sc-wash-freq").value),
        washing_method: Number(el("sc-wash-freq").value) > 0 ? "machine" : "none",
        water_per_wash: Number(el("sc-wash-water").value),
        energy_per_wash: Number(el("sc-wash-energy").value),
        disposal_method: el("sc-disposal").value,
      },
    };

    try {
      if (state.editingId) {
        await EcoLoop.apiRequest(`/api/scenarios/${state.editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        EcoLoop.showToast("Scenario updated and recalculated.");
      } else {
        await EcoLoop.apiRequest("/api/scenarios", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        EcoLoop.showToast("Custom scenario created.");
      }
      el("scenario-modal").classList.remove("open");
      if (targetCategory !== state.category) {
        state.category = targetCategory;
        document.querySelectorAll("[data-sc-category]").forEach((b) => {
          b.classList.toggle("active", b.dataset.scCategory === state.category);
        });
      }
      await loadAndCompare();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  async function duplicateScenario(id) {
    const sc = state.scenarios.find((s) => s.id === id);
    if (!sc) return;
    try {
      await EcoLoop.apiRequest("/api/scenarios", {
        method: "POST",
        body: JSON.stringify({
          name: `${sc.name} (Copy)`,
          description: sc.description,
          category: sc.category,
          product_id: sc.product_id,
          assumptions: sc.assumptions,
        }),
      });
      EcoLoop.showToast("Scenario duplicated.");
      await loadAndCompare();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  async function deleteScenario(id) {
    try {
      await EcoLoop.apiRequest(`/api/scenarios/${id}`, { method: "DELETE" });
      EcoLoop.showToast("Scenario removed from database.");
      await loadAndCompare();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  function bindEvents() {
    document.querySelectorAll("[data-sc-category]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document
          .querySelectorAll("[data-sc-category]")
          .forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.category = btn.dataset.scCategory;
        loadAndCompare();
      });
    });

    document.querySelectorAll("[data-sc-metric]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document
          .querySelectorAll("[data-sc-metric]")
          .forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.metric = btn.dataset.scMetric;
        if (state.comparison) {
          const filtered = state.comparison.scenarios.filter((s) =>
            state.selectedIds.has(s.id)
          );
          EcoLoopCharts.renderScenarioGroupChart(
            "scenarios-group-chart",
            filtered.length ? filtered : state.comparison.scenarios,
            state.metric
          );
        }
      });
    });

    el("sc-select-all")?.addEventListener("change", (e) => {
      const checked = e.target.checked;
      document.querySelectorAll("[data-sc-check]").forEach((cb) => {
        cb.checked = checked;
        const id = Number(cb.dataset.scCheck);
        if (checked) state.selectedIds.add(id);
        else state.selectedIds.delete(id);
      });
      if (state.comparison) {
        const filtered = state.comparison.scenarios.filter((s) =>
          state.selectedIds.has(s.id)
        );
        EcoLoopCharts.renderScenarioGroupChart(
          "scenarios-group-chart",
          filtered.length ? filtered : state.comparison.scenarios,
          state.metric
        );
      }
    });

    el("recalc-scenarios-btn")?.addEventListener("click", () => {
      const val = Number(el("standardized-uses-input").value);
      if (val >= 1) {
        state.standardizedUses = val;
        loadAndCompare();
      } else {
        EcoLoop.showToast("Standardized uses must be at least 1.", "error");
      }
    });

    el("new-scenario-btn")?.addEventListener("click", () => openScenarioModal(null));
    el("close-scenario-modal")?.addEventListener("click", () => {
      el("scenario-modal").classList.remove("open");
    });
    el("scenario-form")?.addEventListener("submit", saveScenarioForm);
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    loadAndCompare();
  });
})();
