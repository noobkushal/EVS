/* Interactive Product Life-Cycle Analyzer & Break-Even Controller */

(function () {
  const state = {
    products: [],
    category: "shopping_bags",
    singleUseId: null,
    reusableId: null,
    activeBreakEvenMetric: "carbon",
    lastResult: null,
    debounceTimer: null,
  };

  function el(id) {
    return document.getElementById(id);
  }

  function getProductsForCategory(cat) {
    return state.products.filter((p) => p.category === cat);
  }

  function getSelectedPair() {
    const su = state.products.find((p) => p.id === Number(state.singleUseId));
    const re = state.products.find((p) => p.id === Number(state.reusableId));
    return { su, re };
  }

  function populateProductSelectors(applyDefaults = true) {
    const catProducts = getProductsForCategory(state.category);
    const singleUseOptions = catProducts.filter((p) => p.product_type === "single_use");
    const reusableOptions = catProducts.filter((p) => p.product_type === "reusable");

    const suSelect = el("single-use-select");
    const reSelect = el("reusable-select");

    if (suSelect) {
      suSelect.innerHTML = singleUseOptions
        .map((p) => `<option value="${p.id}">${p.name} (${p.material})</option>`)
        .join("");
      if (singleUseOptions.length) {
        state.singleUseId = singleUseOptions[0].id;
        suSelect.value = state.singleUseId;
      }
    }

    if (reSelect) {
      reSelect.innerHTML = reusableOptions
        .map((p) => `<option value="${p.id}">${p.name} (${p.material})</option>`)
        .join("");
      if (reusableOptions.length) {
        state.reusableId = reusableOptions[0].id;
        reSelect.value = state.reusableId;
      }
    }

    renderProductMetaCards();
    if (applyDefaults) {
      applyProductDefaults();
    }
  }

  function renderProductMetaCards() {
    const { su, re } = getSelectedPair();
    const suMeta = el("single-use-meta");
    const reMeta = el("reusable-meta");
    if (suMeta && su) {
      suMeta.innerHTML = `
        <div style="font-size:0.82rem; font-weight:600; color:var(--deep-green);">${su.name}</div>
        <div class="text-muted" style="font-size:0.77rem; margin:4px 0;">${su.description}</div>
        <div style="font-size:0.75rem; color:var(--secondary-green);">Material: ${su.material} • Baseline Price: ₹${su.purchase_cost.toFixed(2)}</div>
      `;
    }
    if (reMeta && re) {
      reMeta.innerHTML = `
        <div style="font-size:0.82rem; font-weight:600; color:var(--deep-green);">${re.name}</div>
        <div class="text-muted" style="font-size:0.77rem; margin:4px 0;">${re.description}</div>
        <div style="font-size:0.75rem; color:var(--secondary-green);">Material: ${re.material} • Baseline Price: ₹${re.purchase_cost.toFixed(2)}</div>
      `;
    }
  }

  function applyProductDefaults() {
    const { su, re } = getSelectedPair();
    if (!su || !re) return;
    const def = re.default_assumptions || {};

    el("input-uses-range").value = def.expected_uses || 100;
    el("input-uses-num").value = def.expected_uses || 100;
    el("input-lifetime").value = def.reusable_lifetime || 150;
    el("input-wash-freq").value = def.washing_frequency ?? 0.5;
    el("input-wash-method").value = def.washing_method || "hand";
    el("input-water-wash").value = def.water_per_wash ?? 1.0;
    el("input-energy-wash").value = def.energy_per_wash ?? 0.1;
    el("input-cost-wash").value = def.cost_per_wash ?? 0.5;
    el("input-disposal").value = def.disposal_method || "landfill";
    el("input-litter-range").value = su.default_assumptions?.litter_leakage_pct ?? 5;
    el("input-litter-num").value = su.default_assumptions?.litter_leakage_pct ?? 5;
    el("input-su-cost").value = su.purchase_cost ?? 2;
    el("input-re-cost").value = re.purchase_cost ?? 120;
    el("input-scenario-tier").value = "typical";

    const washToggle = el("input-wash-enabled");
    if (washToggle) washToggle.checked = (def.washing_method || "hand") !== "none";
    syncWashingDisability();
  }

  function applyAssumptionsToForm(a) {
    if (!a) return;
    if (a.expected_uses !== undefined) {
      el("input-uses-num").value = a.expected_uses;
      el("input-uses-range").value = Math.min(1000, Math.max(1, Number(a.expected_uses)));
    }
    if (a.reusable_lifetime !== undefined) el("input-lifetime").value = a.reusable_lifetime;
    if (a.scenario_tier) el("input-scenario-tier").value = a.scenario_tier;
    if (a.washing_method) el("input-wash-method").value = a.washing_method;
    if (a.washing_frequency !== undefined) el("input-wash-freq").value = a.washing_frequency;
    if (a.water_per_wash !== undefined) el("input-water-wash").value = a.water_per_wash;
    if (a.energy_per_wash !== undefined) el("input-energy-wash").value = a.energy_per_wash;
    if (a.cost_per_wash !== undefined) el("input-cost-wash").value = a.cost_per_wash;
    if (a.disposal_method) el("input-disposal").value = a.disposal_method;
    if (a.litter_leakage_pct !== undefined) {
      el("input-litter-num").value = a.litter_leakage_pct;
      el("input-litter-range").value = a.litter_leakage_pct;
    }
    if (a.single_use_cost !== undefined) el("input-su-cost").value = a.single_use_cost;
    if (a.reusable_cost !== undefined) el("input-re-cost").value = a.reusable_cost;

    const washToggle = el("input-wash-enabled");
    if (washToggle) {
      washToggle.checked = a.washing_enabled !== false && el("input-wash-method").value !== "none";
    }
    syncWashingDisability();
  }

  function syncWashingDisability() {
    const method = el("input-wash-method").value;
    const washToggle = el("input-wash-enabled");
    const enabled = method !== "none" && (!washToggle || washToggle.checked);
    if (washToggle) washToggle.checked = enabled;
    const disabled = !enabled;
    ["input-wash-freq", "input-water-wash", "input-energy-wash", "input-cost-wash"].forEach(
      (id) => {
        const node = el(id);
        if (node) node.disabled = disabled;
      }
    );
  }

  function gatherAssumptions() {
    const washToggle = el("input-wash-enabled");
    const enabled = !washToggle || washToggle.checked;
    const method = enabled ? el("input-wash-method").value : "none";
    return {
      expected_uses: Number(el("input-uses-num").value),
      reusable_lifetime: Number(el("input-lifetime").value),
      washing_enabled: method !== "none",
      washing_method: method,
      washing_frequency: method === "none" ? 0 : Number(el("input-wash-freq").value),
      water_per_wash: method === "none" ? 0 : Number(el("input-water-wash").value),
      energy_per_wash: method === "none" ? 0 : Number(el("input-energy-wash").value),
      cost_per_wash: method === "none" ? 0 : Number(el("input-cost-wash").value),
      disposal_method: el("input-disposal").value,
      litter_leakage_pct: Number(el("input-litter-num").value),
      single_use_cost: Number(el("input-su-cost").value),
      reusable_cost: Number(el("input-re-cost").value),
      scenario_tier: el("input-scenario-tier").value,
    };
  }

  function hasValidTransientInputs() {
    const requiredIds = [
      "input-uses-num",
      "input-lifetime",
      "input-wash-freq",
      "input-water-wash",
      "input-energy-wash",
      "input-cost-wash",
      "input-litter-num",
      "input-su-cost",
      "input-re-cost",
    ];
    return requiredIds.every((id) => {
      const node = el(id);
      if (!node || node.disabled) return true;
      return node.value !== "" && !Number.isNaN(Number(node.value));
    });
  }

  function scheduleLivePreview() {
    clearTimeout(state.debounceTimer);
    if (!hasValidTransientInputs()) return;
    state.debounceTimer = setTimeout(() => {
      runCalculation(false);
    }, 260);
  }

  function setCalculating(active) {
    const btn = el("calculate-btn");
    const status = el("calc-status");
    if (btn) btn.disabled = active;
    if (status) status.style.display = active ? "inline-flex" : "none";
  }

  async function runCalculation(saveToDb = false) {
    if (!state.singleUseId || !state.reusableId) return;
    const errorBox = el("analyzer-error");
    if (errorBox) errorBox.style.display = "none";

    setCalculating(true);
    try {
      const payload = {
        category: state.category,
        single_use_product_id: Number(state.singleUseId),
        reusable_product_id: Number(state.reusableId),
        assumptions: gatherAssumptions(),
        save: saveToDb,
      };
      const result = await EcoLoop.apiRequest("/api/analyze", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      state.lastResult = result;
      renderResults(result);
      if (saveToDb) {
        EcoLoop.showToast("Environmental impact calculated and saved to history.");
      }
    } catch (err) {
      if (errorBox) {
        errorBox.textContent = err.message;
        errorBox.style.display = "block";
      }
      EcoLoop.showToast(err.message, "error");
    } finally {
      setCalculating(false);
    }
  }

  function renderResults(res) {
    const resultsWrap = el("results-section");
    if (resultsWrap) resultsWrap.style.display = "block";

    // A. Comparison Breakdown Cards
    const breakdownGrid = el("results-breakdown-grid");
    if (breakdownGrid) {
      const metricCards = ["carbon", "energy", "water"].map((key) => {
        const m = res.metrics[key];
        const su = m.single_use;
        const re = m.reusable;
        const pos = m.savings > 0;
        const badgeCls = pos ? "badge-positive" : m.savings === 0 ? "badge-neutral" : "badge-warning";
        const diffLabel = pos
          ? `Saves ${m.savings.toFixed(2)} ${m.unit} (${m.savings_percentage.toFixed(1)}%)`
          : `Reusable higher by ${Math.abs(m.savings).toFixed(2)} ${m.unit}`;

        return `
          <div class="metric-compare-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <h3 style="margin:0; font-size:1.05rem;">${m.label}</h3>
              <span class="badge ${badgeCls}">${diffLabel}</span>
            </div>
            <div class="stage-row"><span class="text-muted">Manufacturing</span><span>SU: <strong>${su.manufacturing.toFixed(3)}</strong> | RE: <strong>${re.manufacturing.toFixed(3)}</strong> ${m.unit}</span></div>
            <div class="stage-row"><span class="text-muted">Transportation</span><span>SU: <strong>${su.transportation.toFixed(3)}</strong> | RE: <strong>${re.transportation.toFixed(3)}</strong> ${m.unit}</span></div>
            <div class="stage-row"><span class="text-muted">Usage & Washing</span><span>SU: <strong>0.000</strong> | RE: <strong>${re.washing.toFixed(3)}</strong> ${m.unit}</span></div>
            <div class="stage-row"><span class="text-muted">End of Life</span><span>SU: <strong>${su.end_of_life.toFixed(3)}</strong> | RE: <strong>${re.end_of_life.toFixed(3)}</strong> ${m.unit}</span></div>
            <div class="stage-row" style="border-top:1px solid var(--soft-grey); margin-top:4px; padding-top:8px;">
              <strong>Total (${res.assumptions.expected_uses} uses)</strong>
              <span>SU: <strong>${su.total.toFixed(3)}</strong> | RE: <strong>${re.total.toFixed(3)}</strong> ${m.unit}</span>
            </div>
            <div class="stage-row">
              <span class="text-muted">Impact per Use</span>
              <span>SU: <strong>${su.per_use.toFixed(4)}</strong> | RE: <strong>${re.per_use.toFixed(4)}</strong> ${m.unit}/use</span>
            </div>
          </div>
        `;
      });

      const cost = res.cost;
      const costPos = cost.cost_savings > 0;
      const costCard = `
        <div class="metric-compare-card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <h3 style="margin:0; font-size:1.05rem;">Estimated Cost (INR)</h3>
            <span class="badge ${costPos ? "badge-positive" : "badge-warning"}">${costPos ? `Saves ₹${cost.cost_savings.toFixed(2)}` : `Extra ₹${Math.abs(cost.cost_savings).toFixed(2)}`}</span>
          </div>
          <div class="stage-row"><span class="text-muted">Single-Use Purchase (${res.assumptions.expected_uses}x)</span><strong>₹${cost.single_use_total.toFixed(2)}</strong></div>
          <div class="stage-row"><span class="text-muted">Reusable Purchase (${res.reusable_units_required} unit)</span><strong>₹${cost.reusable_purchase_total.toFixed(2)}</strong></div>
          <div class="stage-row"><span class="text-muted">Reusable Washing Cost</span><strong>₹${cost.reusable_washing_total.toFixed(2)}</strong></div>
          <div class="stage-row" style="border-top:1px solid var(--soft-grey); margin-top:4px; padding-top:8px;">
            <strong>Total Modeled Cost</strong>
            <span>SU: <strong>₹${cost.single_use_total.toFixed(2)}</strong> | RE: <strong>₹${cost.reusable_total.toFixed(2)}</strong></span>
          </div>
          <div class="stage-row"><span class="text-muted">Cost per Use</span><span>SU: <strong>₹${cost.single_use_per_use.toFixed(2)}</strong> | RE: <strong>₹${cost.reusable_per_use.toFixed(2)}</strong></span></div>
          <div class="stage-row"><span class="text-muted">Economic Break-Even</span><strong>${cost.economic_break_even_uses ? cost.economic_break_even_uses + " uses" : "Not achieved"}</strong></div>
        </div>
      `;

      breakdownGrid.innerHTML = metricCards.join("") + costCard;
    }

    // B. Break-Even Visualization
    renderBreakEvenSection(res);

    // C. Environmental Savings Cards (No green badges for negative savings!)
    const savingsGrid = el("savings-cards-grid");
    if (savingsGrid) {
      const items = [
        {
          label: "Carbon Emissions Avoided",
          val: res.metrics.carbon.savings,
          pct: res.metrics.carbon.savings_percentage,
          unit: "kg CO₂e",
        },
        {
          label: "Energy Saved",
          val: res.metrics.energy.savings,
          pct: res.metrics.energy.savings_percentage,
          unit: "MJ",
        },
        {
          label: "Water Saved",
          val: res.metrics.water.savings,
          pct: res.metrics.water.savings_percentage,
          unit: "Litres",
        },
        {
          label: "Single-Use Items Avoided",
          val: res.single_use_items_avoided,
          pct: null,
          unit: "items",
          alwaysNeutralInfo: true,
        },
      ];

      savingsGrid.innerHTML = items
        .map((item) => {
          const isPositive = item.val > 0;
          const badgeClass = item.alwaysNeutralInfo
            ? "badge-positive"
            : isPositive
            ? "badge-positive"
            : "badge-warning";
          const prefix = item.alwaysNeutralInfo ? "" : isPositive ? "+" : "";
          const statusText = item.alwaysNeutralInfo
            ? "Replaced by reusable unit"
            : isPositive
            ? `${item.pct.toFixed(1)}% reduction vs single-use`
            : "Reusable impact exceeds single-use here";

          return `
            <div class="kpi-card">
              <div class="kpi-label">${item.label}</div>
              <div class="kpi-value" style="color:${!item.alwaysNeutralInfo && !isPositive ? "var(--warning-text)" : "var(--deep-green)"};">
                ${prefix}${Number(item.val).toFixed(item.alwaysNeutralInfo ? 0 : 2)} ${item.unit}
              </div>
              <div><span class="badge ${badgeClass}">${statusText}</span></div>
            </div>
          `;
        })
        .join("");
    }

    // D. Deterministic Recommendation
    const rec = res.recommendation;
    el("rec-headline").textContent = rec.headline;
    el("rec-summary").textContent = rec.summary;
    const recBadge = el("rec-badge");
    if (recBadge) {
      recBadge.className = `badge badge-${rec.badge}`;
      recBadge.textContent =
        rec.badge === "positive"
          ? "Recommended Choice"
          : rec.badge === "warning"
          ? "Washing / Parameter Warning"
          : "Increase Reuse Frequency";
    }
  }

  function renderBreakEvenSection(res) {
    const metricKey = state.activeBreakEvenMetric;
    const beObj =
      metricKey === "cost"
        ? res.cost.economic_break_even
        : res.break_even[metricKey];
    const headlineEl = el("breakeven-headline");
    const descEl = el("breakeven-explanation");
    const bannerEl = el("breakeven-banner");

    if (beObj.break_even_uses !== null && beObj.break_even_uses !== undefined) {
      if (beObj.achievable_within_lifetime || metricKey === "cost") {
        headlineEl.textContent = `Reusable products become environmentally preferable after ${beObj.break_even_uses} uses (${beObj.metric}).`;
        bannerEl.classList.remove("warning");
      } else {
        headlineEl.textContent = `Break-even (${beObj.break_even_uses} uses) exceeds the modeled ${res.assumptions.reusable_lifetime}-use lifetime.`;
        bannerEl.classList.add("warning");
      }
    } else {
      headlineEl.textContent = `Break-even is not achieved for ${beObj.metric} under current assumptions.`;
      bannerEl.classList.add("warning");
    }
    descEl.textContent = beObj.explanation;

    EcoLoopCharts.renderBreakEvenLineChart(
      "analyzer-breakeven-chart",
      beObj,
      beObj.metric,
      res.single_use_product.name,
      res.reusable_product.name
    );
  }

  function triggerExport(type) {
    if (!state.singleUseId || !state.reusableId) return;
    const assump = gatherAssumptions();
    const params = new URLSearchParams({
      category: state.category,
      single_use_product_id: state.singleUseId,
      reusable_product_id: state.reusableId,
      ...Object.fromEntries(Object.entries(assump).map(([k, v]) => [k, String(v)])),
    });
    window.location.href = `/api/export/${type}?${params.toString()}`;
    EcoLoop.showToast(`Preparing ${type.toUpperCase()} download...`);
  }

  async function handleSaveScenario(evt) {
    evt.preventDefault();
    const name = el("save-scenario-name").value.trim();
    const desc = el("save-scenario-desc").value.trim();
    if (!name) {
      EcoLoop.showToast("Please provide a scenario name.", "error");
      return;
    }

    try {
      await EcoLoop.apiRequest("/api/scenarios", {
        method: "POST",
        body: JSON.stringify({
          name,
          description: desc,
          category: state.category,
          product_id: Number(state.reusableId),
          assumptions: gatherAssumptions(),
        }),
      });
      el("save-scenario-modal").classList.remove("open");
      el("save-scenario-name").value = "";
      el("save-scenario-desc").value = "";
      EcoLoop.showToast(`Scenario "${name}" saved to SQLite.`);
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  async function handleCustomProductSubmit(evt) {
    evt.preventDefault();
    const category = el("cp-category").value;
    const productType = el("cp-type").value;
    const mfgC = Number(el("cp-mfg-carbon").value);
    const mfgE = Number(el("cp-mfg-energy").value);
    const mfgW = Number(el("cp-mfg-water").value);

    const payload = {
      name: el("cp-name").value.trim(),
      material: el("cp-material").value.trim(),
      category,
      product_type: productType,
      purchase_cost: Number(el("cp-cost").value),
      description: el("cp-desc").value.trim() || `User-defined ${el("cp-material").value.trim()} alternative.`,
      manufacturing_data: {
        carbon: mfgC,
        energy: mfgE,
        water: mfgW,
        low: { carbon: mfgC * 0.75, energy: mfgE * 0.75, water: mfgW * 0.75 },
        typical: { carbon: mfgC, energy: mfgE, water: mfgW },
        high: { carbon: mfgC * 1.35, energy: mfgE * 1.35, water: mfgW * 1.35 },
      },
      transportation_data: { carbon: 0.08, energy: 1.0, water: 0.3 },
      disposal_data: {
        landfill: { carbon: 0.03, energy: 0.1, water: 0.2 },
        recycling: { carbon: -0.05, energy: -0.8, water: -1.0 },
        incineration: { carbon: 0.08, energy: -0.4, water: 0.1 },
        composting: { carbon: 0.02, energy: 0.05, water: 0.1 },
        litter_penalty: { carbon: 0.04, energy: 0.15, water: 0.2 },
      },
    };

    try {
      const res = await EcoLoop.apiRequest("/api/products", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      const created = res.product;
      state.products.push(created);
      el("custom-product-modal").classList.remove("open");
      el("custom-product-form").reset();

      if (state.category !== created.category) {
        state.category = created.category;
        document.querySelectorAll("[data-category-card]").forEach((c) => {
          c.classList.toggle("selected", c.dataset.categoryCard === state.category);
        });
        populateProductSelectors(false);
      } else {
        populateProductSelectors(false);
      }

      if (created.product_type === "single_use") {
        state.singleUseId = created.id;
        el("single-use-select").value = created.id;
        el("input-su-cost").value = created.purchase_cost;
      } else {
        state.reusableId = created.id;
        el("reusable-select").value = created.id;
        el("input-re-cost").value = created.purchase_cost;
      }
      renderProductMetaCards();
      await runCalculation(false);
      EcoLoop.showToast(`Added "${created.name}" and selected for comparison.`);
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  function bindEvents() {
    document.querySelectorAll("[data-category-card]").forEach((card) => {
      card.addEventListener("click", () => {
        document
          .querySelectorAll("[data-category-card]")
          .forEach((c) => c.classList.remove("selected"));
        card.classList.add("selected");
        state.category = card.dataset.categoryCard;
        populateProductSelectors(true);
        runCalculation(false);
      });
    });

    el("single-use-select")?.addEventListener("change", (e) => {
      state.singleUseId = Number(e.target.value);
      const { su } = getSelectedPair();
      if (su) el("input-su-cost").value = su.purchase_cost;
      renderProductMetaCards();
      runCalculation(false);
    });

    el("reusable-select")?.addEventListener("change", (e) => {
      state.reusableId = Number(e.target.value);
      renderProductMetaCards();
      applyProductDefaults();
      runCalculation(false);
    });

    // Sync sliders and numerical inputs
    const usesRange = el("input-uses-range");
    const usesNum = el("input-uses-num");
    usesRange?.addEventListener("input", () => {
      usesNum.value = usesRange.value;
      scheduleLivePreview();
    });
    usesNum?.addEventListener("input", () => {
      if (Number(usesNum.value) >= 1 && Number(usesNum.value) <= 1000) {
        usesRange.value = usesNum.value;
      }
      scheduleLivePreview();
    });

    const litterRange = el("input-litter-range");
    const litterNum = el("input-litter-num");
    litterRange?.addEventListener("input", () => {
      litterNum.value = litterRange.value;
      scheduleLivePreview();
    });
    litterNum?.addEventListener("input", () => {
      if (litterNum.value !== "" && Number(litterNum.value) >= 0 && Number(litterNum.value) <= 100) {
        litterRange.value = litterNum.value;
      }
      scheduleLivePreview();
    });

    el("input-wash-enabled")?.addEventListener("change", (e) => {
      if (e.target.checked && el("input-wash-method").value === "none") {
        el("input-wash-method").value = "hand";
      } else if (!e.target.checked) {
        el("input-wash-method").value = "none";
      }
      syncWashingDisability();
      scheduleLivePreview();
    });

    el("input-wash-method")?.addEventListener("change", (e) => {
      const val = e.target.value;
      const toggle = el("input-wash-enabled");
      if (val === "none") {
        if (toggle) toggle.checked = false;
      } else {
        if (toggle) toggle.checked = true;
        if (val === "machine") {
          el("input-water-wash").value = 1.8;
          el("input-energy-wash").value = 0.22;
          el("input-cost-wash").value = 1.2;
        } else if (val === "hand") {
          el("input-water-wash").value = 0.75;
          el("input-energy-wash").value = 0.05;
          el("input-cost-wash").value = 0.4;
        }
      }
      syncWashingDisability();
      scheduleLivePreview();
    });

    [
      "input-lifetime",
      "input-wash-freq",
      "input-water-wash",
      "input-energy-wash",
      "input-cost-wash",
      "input-disposal",
      "input-su-cost",
      "input-re-cost",
      "input-scenario-tier",
    ].forEach((id) => {
      el(id)?.addEventListener("input", scheduleLivePreview);
      el(id)?.addEventListener("change", scheduleLivePreview);
    });

    el("calculate-btn")?.addEventListener("click", () => runCalculation(true));
    el("reset-defaults-btn")?.addEventListener("click", () => {
      applyProductDefaults();
      runCalculation(false);
      EcoLoop.showToast("Assumptions reset to product defaults.");
    });

    document.querySelectorAll("[data-be-metric]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document
          .querySelectorAll("[data-be-metric]")
          .forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.activeBreakEvenMetric = btn.dataset.beMetric;
        if (state.lastResult) renderBreakEvenSection(state.lastResult);
      });
    });

    el("export-csv-btn")?.addEventListener("click", () => triggerExport("csv"));
    el("export-pdf-btn")?.addEventListener("click", () => triggerExport("pdf"));
    el("open-save-scenario-btn")?.addEventListener("click", () => {
      el("save-scenario-modal").classList.add("open");
    });
    el("close-save-scenario-btn")?.addEventListener("click", () => {
      el("save-scenario-modal").classList.remove("open");
    });
    el("save-scenario-form")?.addEventListener("submit", handleSaveScenario);

    el("open-custom-product-btn")?.addEventListener("click", () => {
      el("cp-category").value = state.category;
      el("custom-product-modal").classList.add("open");
    });
    el("close-custom-product-btn")?.addEventListener("click", () => {
      el("custom-product-modal").classList.remove("open");
    });
    el("custom-product-form")?.addEventListener("submit", handleCustomProductSubmit);

    el("compare-another-btn")?.addEventListener("click", () => {
      const nextCat =
        state.category === "shopping_bags" ? "drinking_bottles" : "shopping_bags";
      const targetCard = document.querySelector(`[data-category-card="${nextCat}"]`);
      if (targetCard) targetCard.click();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  async function hydrateFromQuery() {
    const params = new URLSearchParams(window.location.search);
    const catParam = params.get("category");
    const scenarioId = params.get("scenario_id");
    const analysisId = params.get("analysis_id");

    if (catParam && (catParam === "shopping_bags" || catParam === "drinking_bottles")) {
      state.category = catParam;
      document.querySelectorAll("[data-category-card]").forEach((c) => {
        c.classList.toggle("selected", c.dataset.categoryCard === state.category);
      });
      populateProductSelectors(true);
    }

    if (scenarioId) {
      const scRes = await EcoLoop.apiRequest(`/api/scenarios/${scenarioId}`);
      const sc = scRes.scenario;
      if (sc) {
        state.category = sc.category;
        document.querySelectorAll("[data-category-card]").forEach((c) => {
          c.classList.toggle("selected", c.dataset.categoryCard === state.category);
        });
        populateProductSelectors(false);
        if (sc.product_id) {
          state.reusableId = sc.product_id;
          el("reusable-select").value = sc.product_id;
          renderProductMetaCards();
        }
        applyAssumptionsToForm(sc.assumptions);
        EcoLoop.showToast(`Loaded scenario "${sc.name}".`);
      }
    } else if (analysisId) {
      const anRes = await EcoLoop.apiRequest(`/api/analyses/${analysisId}`);
      const an = anRes.analysis;
      if (an) {
        state.category = an.product_category;
        document.querySelectorAll("[data-category-card]").forEach((c) => {
          c.classList.toggle("selected", c.dataset.categoryCard === state.category);
        });
        populateProductSelectors(false);
        state.singleUseId = an.single_use_product_id;
        state.reusableId = an.reusable_product_id;
        el("single-use-select").value = an.single_use_product_id;
        el("reusable-select").value = an.reusable_product_id;
        renderProductMetaCards();
        applyAssumptionsToForm(an.assumptions);
        EcoLoop.showToast("Loaded historical comparison.");
      }
    }
  }

  async function init() {
    bindEvents();
    try {
      const data = await EcoLoop.apiRequest("/api/products");
      state.products = data.products || [];
      populateProductSelectors(true);
      await hydrateFromQuery();
      await runCalculation(false);

      if (window.location.hash === "#break-even-section") {
        el("break-even-section")?.scrollIntoView({ behavior: "smooth" });
      }
    } catch (err) {
      EcoLoop.showToast("Could not load product datasets: " + err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
