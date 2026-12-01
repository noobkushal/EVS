/* Evidence Library Controller (Search, Filters, CRUD, CSV Import, References) */

(function () {
  const state = {
    datasets: [],
    references: [],
    products: [],
    editingId: null,
  };

  function el(id) {
    return document.getElementById(id);
  }

  async function loadProducts() {
    const res = await EcoLoop.apiRequest("/api/products");
    state.products = res.products || [];
    const prodSelect = el("ev-product-id");
    if (prodSelect) {
      prodSelect.innerHTML = state.products
        .map((p) => `<option value="${p.id}">${p.name} (${p.material})</option>`)
        .join("");
    }
  }

  async function loadEvidence() {
    const params = new URLSearchParams();
    const cat = el("filter-category")?.value || "";
    const mat = el("filter-material")?.value.trim() || "";
    const ind = el("filter-indicator")?.value || "";
    const src = el("filter-source")?.value.trim() || "";
    const q = el("filter-search")?.value.trim() || "";

    if (cat) params.set("category", cat);
    if (mat) params.set("material", mat);
    if (ind) params.set("impact_category", ind);
    if (src) params.set("source", src);
    if (q) params.set("search", q);

    try {
      const res = await EcoLoop.apiRequest(`/api/evidence?${params.toString()}`);
      let items = res.datasets || [];
      const qualityFilter = el("filter-quality")?.value || "";
      if (qualityFilter === "illustrative") {
        items = items.filter((d) => d.is_illustrative);
      } else if (qualityFilter === "verified") {
        items = items.filter((d) => !d.is_illustrative);
      }
      state.datasets = items;
      state.references = res.references || [];
      renderTable();
      renderReferences();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  function renderTable() {
    const tbody = el("evidence-table-body");
    if (!tbody) return;

    if (!state.datasets.length) {
      tbody.innerHTML =
        '<tr><td colspan="10" class="text-muted" style="text-align:center; padding:24px;">No environmental datasets match your filters.</td></tr>';
      return;
    }

    tbody.innerHTML = state.datasets
      .map((ds) => {
        const qualityBadge = ds.is_illustrative
          ? '<span class="badge badge-warning">Illustrative Sample</span>'
          : '<span class="badge badge-positive">Verified / Custom</span>';
        return `
          <tr>
            <td><strong>${ds.product_name || "—"}</strong><br><span class="text-muted" style="font-size:0.75rem;">${ds.material || ""}</span></td>
            <td style="text-transform:capitalize;">${ds.impact_category}</td>
            <td class="num">${Number(ds.typical_value).toFixed(3)} <span class="text-muted" style="font-weight:400;">${ds.unit}</span></td>
            <td class="num">${Number(ds.low_value).toFixed(3)} – ${Number(ds.high_value).toFixed(3)}</td>
            <td style="max-width:220px; font-size:0.8rem;">${ds.source_name}</td>
            <td class="num">${ds.publication_year || "—"}</td>
            <td>${ds.geographic_context || "—"}</td>
            <td>${ds.page_number || "N/A"}</td>
            <td>${qualityBadge}</td>
            <td>
              <div style="display:flex; gap:5px; flex-wrap:wrap;">
                <button class="btn btn-ghost btn-sm" data-view-ds="${ds.id}">View</button>
                <button class="btn btn-ghost btn-sm" data-edit-ds="${ds.id}">Edit</button>
                <button class="btn btn-danger btn-sm" data-del-ds="${ds.id}">Delete</button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");

    tbody.querySelectorAll("[data-view-ds]").forEach((b) =>
      b.addEventListener("click", () => openDetailModal(Number(b.dataset.viewDs)))
    );
    tbody.querySelectorAll("[data-edit-ds]").forEach((b) =>
      b.addEventListener("click", () => openDatasetModal(Number(b.dataset.editDs)))
    );
    tbody.querySelectorAll("[data-del-ds]").forEach((b) =>
      b.addEventListener("click", () => deleteDataset(Number(b.dataset.delDs)))
    );
  }

  function renderReferences() {
    const wrap = el("references-list");
    if (!wrap) return;
    wrap.innerHTML = state.references
      .map(
        (ref) => `
        <div class="card" style="padding:16px 18px;">
          <div style="display:flex; justify-content:space-between; gap:10px; align-items:flex-start;">
            <strong style="font-size:0.93rem;">${ref.citation}</strong>
            <span class="badge badge-neutral">${ref.publication_year}</span>
          </div>
          <p class="text-muted" style="font-size:0.82rem; margin:6px 0 8px;">${ref.notes || ""}</p>
          <a href="${ref.url}" target="_blank" rel="noopener noreferrer" style="font-size:0.8rem; font-weight:500;">Open Source Publication &rarr;</a>
        </div>
      `
      )
      .join("");
  }

  function openDetailModal(id) {
    const ds = state.datasets.find((d) => d.id === id);
    if (!ds) return;
    const body = el("dataset-detail-body");
    body.innerHTML = `
      <div class="stage-row"><strong>Dataset ID</strong><span class="num">ECO-DS-${ds.id}</span></div>
      <div class="stage-row"><strong>Product & Material</strong><span>${ds.product_name} (${ds.material})</span></div>
      <div class="stage-row"><strong>Impact Indicator</strong><span style="text-transform:capitalize;">${ds.impact_category} (${ds.unit})</span></div>
      <div class="stage-row"><strong>Low / Typical / High</strong><span class="num">${ds.low_value} / ${ds.typical_value} / ${ds.high_value}</span></div>
      <div class="stage-row"><strong>Source Name</strong><span>${ds.source_name}</span></div>
      <div class="stage-row"><strong>Publication Year</strong><span>${ds.publication_year || "N/A"}</span></div>
      <div class="stage-row"><strong>Verified Page Number</strong><span>${ds.page_number || "Not applicable / unverified"}</span></div>
      <div class="stage-row"><strong>Geographic Context</strong><span>${ds.geographic_context || "Unspecified"}</span></div>
      <div class="stage-row"><strong>Source URL</strong><span>${ds.source_url ? `<a href="${ds.source_url}" target="_blank" rel="noopener">${ds.source_url}</a>` : "N/A"}</span></div>
      <div style="margin-top:12px; padding:12px; background:var(--pale-sage); border-radius:6px; font-size:0.84rem;">
        <strong>Assumptions:</strong><br>${ds.assumptions || "None specified."}
      </div>
      <div style="margin-top:10px; padding:12px; background:${ds.is_illustrative ? "var(--warning-bg)" : "var(--pale-sage)"}; border-radius:6px; font-size:0.84rem;">
        <strong>Data Quality Notice:</strong><br>${ds.data_quality}
      </div>
    `;
    el("dataset-detail-modal").classList.add("open");
  }

  function openDatasetModal(id = null) {
    state.editingId = id;
    const title = el("dataset-modal-title");
    if (id) {
      const ds = state.datasets.find((d) => d.id === id);
      if (!ds) return;
      title.textContent = `Edit Dataset #${ds.id}`;
      el("ev-product-id").value = ds.product_id;
      el("ev-impact-cat").value = ds.impact_category;
      el("ev-low").value = ds.low_value;
      el("ev-typical").value = ds.typical_value;
      el("ev-high").value = ds.high_value;
      el("ev-unit").value = ds.unit;
      el("ev-source-name").value = ds.source_name;
      el("ev-source-url").value = ds.source_url || "";
      el("ev-pub-year").value = ds.publication_year || "";
      el("ev-page").value = ds.page_number || "";
      el("ev-geo").value = ds.geographic_context || "";
      el("ev-assumptions").value = ds.assumptions || "";
      el("ev-quality").value = ds.data_quality;
      el("ev-illustrative").checked = Boolean(ds.is_illustrative);
    } else {
      title.textContent = "Add Environmental Dataset";
      el("ev-impact-cat").value = "carbon";
      el("ev-low").value = "";
      el("ev-typical").value = "";
      el("ev-high").value = "";
      el("ev-unit").value = "kg CO2e / item";
      el("ev-source-name").value = "";
      el("ev-source-url").value = "";
      el("ev-pub-year").value = "2024";
      el("ev-page").value = "";
      el("ev-geo").value = "India";
      el("ev-assumptions").value = "";
      el("ev-quality").value = "User-defined dataset";
      el("ev-illustrative").checked = false;
    }
    el("dataset-modal").classList.add("open");
  }

  async function saveDatasetForm(evt) {
    evt.preventDefault();
    const payload = {
      product_id: Number(el("ev-product-id").value),
      impact_category: el("ev-impact-cat").value,
      low_value: Number(el("ev-low").value),
      typical_value: Number(el("ev-typical").value),
      high_value: Number(el("ev-high").value),
      unit: el("ev-unit").value.trim(),
      source_name: el("ev-source-name").value.trim(),
      source_url: el("ev-source-url").value.trim(),
      publication_year: el("ev-pub-year").value ? Number(el("ev-pub-year").value) : null,
      page_number: el("ev-page").value.trim(),
      geographic_context: el("ev-geo").value.trim(),
      assumptions: el("ev-assumptions").value.trim(),
      data_quality: el("ev-quality").value.trim(),
      is_illustrative: el("ev-illustrative").checked,
    };

    try {
      if (state.editingId) {
        await EcoLoop.apiRequest(`/api/evidence/${state.editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        EcoLoop.showToast("Dataset updated.");
      } else {
        await EcoLoop.apiRequest("/api/evidence", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        EcoLoop.showToast("New dataset added to Evidence Library.");
      }
      el("dataset-modal").classList.remove("open");
      await loadEvidence();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  async function deleteDataset(id) {
    try {
      await EcoLoop.apiRequest(`/api/evidence/${id}`, { method: "DELETE" });
      EcoLoop.showToast("Dataset deleted.");
      await loadEvidence();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  async function handleCsvImport(evt) {
    evt.preventDefault();
    const fileInput = el("csv-file-input");
    const textInput = el("csv-text-input").value.trim();

    try {
      let res;
      if (fileInput && fileInput.files.length) {
        const fd = new FormData();
        fd.append("file", fileInput.files[0]);
        res = await EcoLoop.apiRequest("/api/evidence/import", {
          method: "POST",
          body: fd,
        });
      } else if (textInput) {
        res = await EcoLoop.apiRequest("/api/evidence/import", {
          method: "POST",
          body: JSON.stringify({ csv_text: textInput }),
        });
      } else {
        EcoLoop.showToast("Provide a CSV file or paste CSV rows.", "error");
        return;
      }

      EcoLoop.showToast(`Imported ${res.imported_count} dataset row(s).`);
      el("csv-import-modal").classList.remove("open");
      await loadEvidence();
    } catch (err) {
      EcoLoop.showToast(err.message, "error");
    }
  }

  function exportFilteredCsv() {
    if (!state.datasets.length) {
      EcoLoop.showToast("No datasets to export.", "error");
      return;
    }
    const headers = [
      "id",
      "product_name",
      "material",
      "impact_category",
      "low_value",
      "typical_value",
      "high_value",
      "unit",
      "source_name",
      "publication_year",
      "geographic_context",
      "page_number",
      "is_illustrative",
      "data_quality",
    ];
    const escape = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = [
      headers.join(","),
      ...state.datasets.map((d) => headers.map((h) => escape(d[h])).join(",")),
    ];
    const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "ecoloop_evidence_library.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    EcoLoop.showToast(`Exported ${state.datasets.length} evidence row(s) to CSV.`);
  }

  function bindEvents() {
    ["filter-category", "filter-indicator", "filter-quality"].forEach((id) =>
      el(id)?.addEventListener("change", loadEvidence)
    );
    ["filter-material", "filter-source", "filter-search"].forEach((id) =>
      el(id)?.addEventListener("input", () => {
        clearTimeout(window._evTimer);
        window._evTimer = setTimeout(loadEvidence, 220);
      })
    );

    el("clear-filters-btn")?.addEventListener("click", () => {
      ["filter-search", "filter-material", "filter-source"].forEach((id) => {
        if (el(id)) el(id).value = "";
      });
      ["filter-category", "filter-indicator", "filter-quality"].forEach((id) => {
        if (el(id)) el(id).value = "";
      });
      loadEvidence();
      EcoLoop.showToast("Evidence filters cleared.");
    });

    el("export-evidence-csv-btn")?.addEventListener("click", exportFilteredCsv);

    el("add-dataset-btn")?.addEventListener("click", () => openDatasetModal(null));
    el("close-dataset-modal")?.addEventListener("click", () =>
      el("dataset-modal").classList.remove("open")
    );
    el("dataset-form")?.addEventListener("submit", saveDatasetForm);

    el("close-detail-modal")?.addEventListener("click", () =>
      el("dataset-detail-modal").classList.remove("open")
    );

    el("open-import-btn")?.addEventListener("click", () =>
      el("csv-import-modal").classList.add("open")
    );
    el("close-import-modal")?.addEventListener("click", () =>
      el("csv-import-modal").classList.remove("open")
    );
    el("csv-import-form")?.addEventListener("submit", handleCsvImport);
    el("fill-sample-csv-btn")?.addEventListener("click", () => {
      el("csv-text-input").value =
        "product_name,impact_category,low_value,typical_value,high_value,unit,source_name,publication_year,geographic_context,assumptions,is_illustrative\n" +
        "Reusable Cotton Bag,carbon,1.50,2.20,3.30,kg CO2e / bag,User Regional Textile Benchmark,2025,Karnataka India,Grid electricity mix adapted for local weaving,true";
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    bindEvents();
    await loadProducts();
    await loadEvidence();
  });
})();
