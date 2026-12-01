# EcoLoop — Sustainable Product Life-Cycle & Reuse Break-Even Analyzer

**An Interactive Life-Cycle and Reuse Break-Even Analyzer for Sustainable Product Choices**  
*College Environmental Studies (EVS) Mini Project — Department of Computer Science and Engineering, BMSIT&M, Bengaluru*

> *"Reusable is not automatically better. It becomes environmentally better only after being reused enough times."*

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Core Features](#core-features)
3. [Technology Stack](#technology-stack)
4. [System Architecture](#system-architecture)
5. [Database Schema](#database-schema)
6. [Calculation Methodology](#calculation-methodology)
7. [REST API Reference](#rest-api-reference)
8. [Installation & Running Locally](#installation--running-locally)
9. [Running Tests](#running-tests)
10. [Dataset Sources & Limitations](#dataset-sources--limitations)

---

## Project Overview

EcoLoop is a full-stack web application that evaluates and compares the complete cradle-to-grave environmental and economic impacts of single-use versus reusable everyday products. Rather than relying on vague sustainability claims or opaque AI scores, EcoLoop implements a **deterministic Python Life-Cycle Assessment (LCA) engine** aligned with ISO 14040/14044 principles.

### Supported Product Categories & Alternatives

1. **Shopping Bags**:
   - Single-Use: *Single-Use HDPE Plastic Bag*, *Single-Use Kraft Paper Bag*
   - Reusable: *Reusable Cotton Bag*, *Reusable Non-Woven PP Bag*
2. **Drinking Bottles**:
   - Single-Use: *Single-Use PET Plastic Bottle*, *Single-Use Aluminium Water Can*
   - Reusable: *Reusable Stainless Steel Bottle*, *Reusable Borosilicate Glass Bottle*
3. **Custom Products**: Users can add and compare custom single-use or reusable products directly via the Analyzer UI or `POST /api/products`.

### Evaluated Indicators (Reported Independently)
- **Carbon Emissions**: `kg CO₂e`
- **Cumulative Energy Demand**: `MJ`
- **Water Consumption**: `Litres`
- **Estimated Financial Cost**: `₹ (INR)` (strictly separated from environmental metrics)

---

## Core Features

- **Landing Page (`/`)**: Academic overview, hero formula banner (`Impact per use = Total life-cycle impact ÷ Number of uses`), and 5-stage ISO 14040/14044 product life-cycle breakdown.
- **Environmental Impact Overview Dashboard (`/dashboard`)**: Live SQLite-backed KPI cards with animated counters, 4 interactive Chart.js visualizations (4-product bar comparison, cumulative break-even curve, stage doughnut breakdown, and Low/Typical/High scenario overview), Uses Horizon selector, clickable Recent Analyses & Saved Scenarios, and deterministic recommendations.
- **Interactive Product Life-Cycle Analyzer (`/analyzer`)**: Category selection, multi-product comparison + custom product creation, live-debounced parameter controls (expected uses 1–1000, reusable lifetime, washing enable/disable toggle, washing method/frequency/water/energy, disposal pathway, litter leakage %, and INR costs), break-even visualization with animated vertical marker, rule-based recommendations, and CSV/PDF report exports.
- **Scenario Comparison (`/scenarios`)**: Standardized functional-unit comparison across Low-impact, Typical, High-impact, and custom scenarios with full SQLite CRUD (Create, Rename, Edit, Duplicate, Delete, selective checkbox chart filtering).
- **Evidence Library (`/evidence`)**: Searchable and filterable LCA inventory table with explicit quality tags distinguishing illustrative sample data from verified literature references, dataset detail inspection, CRUD, CSV import, and filtered CSV export.
- **Methodology (`/methodology`) & About (`/about`)**: Complete mathematical formulas, conversion constants, worked numerical example, and academic bibliography.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | HTML5, CSS3 (Forest-Green & Warm Off-White design system), Vanilla JavaScript, Chart.js 4, Lucide Icons |
| **Backend** | Python 3, Flask, Flask-CORS, Flask-SQLAlchemy |
| **Database** | SQLite + SQLAlchemy ORM (automatic initialization & seeding) |
| **Exports** | Python `csv` module & ReportLab PDF generation |
| **Testing** | Pytest (unit + API integration suite) |

---

## System Architecture

```text
ecoloop/
├── app.py                     # Flask application factory & JSON error handlers
├── config.py                  # Development & Testing configuration
├── requirements.txt           # Python dependencies
├── .env.example               # Environment configuration template
├── database/
│   ├── db.py                  # SQLAlchemy setup & auto-seeding entry point
│   ├── models.py              # Product, EnvironmentalDataset, Scenario, Analysis, Reference
│   └── seed.py                # Automatic initial seed loader
├── routes/
│   ├── dashboard.py           # HTML page routes, /api/health, /api/dashboard/summary
│   ├── products.py            # /api/products CRUD
│   ├── calculations.py        # /api/analyze, /api/break-even, /api/analyses/<id>, /api/export/csv & pdf
│   ├── scenarios.py           # /api/scenarios CRUD & /api/scenarios/compare
│   └── evidence.py            # /api/evidence CRUD & /api/evidence/import
├── services/
│   ├── calculation_engine.py  # Deterministic LCA stage & metric calculation engine
│   ├── break_even.py          # Linear & cumulative break-even solver
│   ├── recommendation.py      # Rule-based recommendation engine
│   ├── scenario_engine.py     # Standardized functional-unit scenario comparator
│   ├── export_service.py      # CSV & ReportLab PDF generator
│   └── validation.py          # Input & domain validation rules
├── data/
│   ├── products.json          # Seeded bag & bottle product definitions
│   ├── lca_datasets.json      # Seeded illustrative LCA dataset records
│   └── references.json        # Core academic LCA references
├── templates/                 # Jinja2 templates for all 7 pages
├── static/
│   ├── css/                   # style.css, dashboard.css, responsive.css
│   └── js/                    # main.js, charts.js, dashboard.js, analyzer.js, scenarios.js, evidence.js
└── tests/                     # Pytest suite (calculations, API, scenarios)
```

---

## Database Schema

1. **`products`**: `id`, `name`, `category`, `material`, `product_type`, `description`, `manufacturing_data` (JSON), `transportation_data` (JSON), `disposal_data` (JSON), `default_assumptions` (JSON), `purchase_cost`, `created_at`
2. **`environmental_datasets`**: `id`, `product_id` (FK), `impact_category`, `low_value`, `typical_value`, `high_value`, `unit`, `source_name`, `source_url`, `publication_year`, `page_number`, `geographic_context`, `assumptions`, `data_quality`, `is_illustrative`, `created_at`
3. **`scenarios`**: `id`, `name`, `description`, `category`, `product_id` (FK), `assumptions_json`, `results_json`, `created_at`, `updated_at`
4. **`analyses`**: `id`, `product_category`, `single_use_product_id` (FK), `reusable_product_id` (FK), `assumptions_json`, `results_json`, `created_at`
5. **`references`**: `id`, `title`, `authors`, `publication_year`, `publisher`, `url`, `citation`, `notes`

---

## Calculation Methodology

- **Functional Unit**: $N$ equivalent product-use services applied equally to both alternatives.
- **System Boundary**: `Material Extraction → Manufacturing → Transportation → Usage & Washing → End of Life`.
- **Single-Use Total Impact**:
  $$I_{\text{single}} = \text{Manufacturing} + \text{Transportation} + \text{EOL}, \quad \text{Total}_{\text{single}}(N) = N \times I_{\text{single}}$$
- **Reusable Total Impact**:
  $$\text{Units} = \left\lceil \frac{N}{\text{Lifetime}} \right\rceil, \quad \text{Total}_{\text{reusable}}(N) = \text{Units} \times (\text{Mfg} + \text{Trans} + \text{EOL}) + (N \times \text{Wash}_{\text{per use}})$$
  $$\text{Impact per use} = \frac{\text{Total}_{\text{reusable}}(N)}{N}$$
- **Break-Even Uses**:
  $$\text{Break-Even} = \left\lceil \frac{\text{Reusable Upfront + EOL}}{I_{\text{single}} - \text{Wash}_{\text{per use}}} \right\rceil \quad \text{when } I_{\text{single}} > \text{Wash}_{\text{per use}}$$
  If $I_{\text{single}} \le \text{Wash}_{\text{per use}}$, break-even cannot be achieved and the engine explicitly reports this condition.
- **Documented Use-Phase Constants**: Grid carbon factor `0.197 kg CO₂e/MJ`, water supply `0.0005 kg CO₂e/L`, detergent `0.005 kg CO₂e/hand wash` and `0.015 kg CO₂e/machine wash`.

---

## REST API Reference

| Method & Endpoint | Purpose |
| :--- | :--- |
| `GET /api/health` | Service health check and record counts |
| `GET /api/dashboard/summary` | Calculated KPIs, 4 chart datasets, recent analyses, saved scenarios |
| `GET / POST /api/products` | List or create products |
| `GET / PUT / DELETE /api/products/<id>` | Retrieve, update, or delete a product |
| `POST /api/analyze` | Run full deterministic LCA comparison (and optionally persist history) |
| `GET /api/analyses/<id>` | Retrieve a saved historical analysis |
| `POST /api/break-even` | Compute metric-wise break-even thresholds and cumulative series |
| `GET / POST /api/scenarios` | List or create saved scenarios |
| `GET / PUT / DELETE /api/scenarios/<id>` | Retrieve, update/recalculate, or delete a scenario |
| `POST /api/scenarios/compare` | Side-by-side scenario comparison under a standardized functional unit |
| `GET / POST /api/evidence` | Filter/search or create evidence datasets + references |
| `PUT / DELETE /api/evidence/<id>` | Update or delete an evidence dataset |
| `POST /api/evidence/import` | Bulk import validated CSV datasets |
| `GET / POST /api/export/csv` | Download full LCA comparison report as CSV |
| `GET / POST /api/export/pdf` | Download formatted ReportLab PDF report |

---

## Installation & Running Locally

```bash
pip install -r requirements.txt
python app.py
```

Open **`http://127.0.0.1:5000`** in your browser. The SQLite database (`instance/ecoloop.db`) initializes and seeds automatically on first run.

---

## Running Tests

```bash
pytest -v
```

---

## Dataset Sources & Limitations

1. Bisinella et al. (2018), Danish Environmental Protection Agency – *Life Cycle Assessment of Grocery Carrier Bags*.
2. Edwards and Fry (2011), UK Environment Agency – *Life Cycle Assessment of Supermarket Carrier Bags*.
3. ISO 14040:2006 – *Environmental Management: Life Cycle Assessment – Principles and Framework*.
4. ISO 14044:2006 – *Environmental Management: Life Cycle Assessment – Requirements and Guidelines*.
5. Summa et al. (2026) – *How Sustainable and Safe Is Drinking from Refill-and-Reuse Bottles?* (*Environmental Research*).

**Limitations**: Pre-loaded quantitative inventory numbers in `data/lca_datasets.json` are explicitly labeled *"Illustrative sample data – not a verified published LCA value"* for academic demonstration and interactive sensitivity modeling. Users can import or enter verified local LCA datasets directly via the Evidence Library.
