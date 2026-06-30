# 🛒 DMart Inventory Optimization

> A production-quality, interactive decision-support system that segments a 300-SKU FMCG portfolio and routes each item to the mathematically appropriate Operations Research solver — reducing projected annual inventory costs by **11.53%** through smarter ordering decisions alone.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-red)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 📐 Architecture Overview

```
dmart-inventory-optimization/
├── data/
│   ├── generate_synthetic_data.py   # Monte Carlo FMCG portfolio generator
│   ├── raw/                         # Raw generated CSVs
│   └── processed/                   # Post-segmentation, model-assigned CSVs
├── inventory_models/
│   ├── eoq.py                       # QuantityDiscountEOQ + ConstrainedMultiItemEOQ (SLSQP)
│   ├── eoq_shortages.py             # EOQPlannedShortages (perishables)
│   ├── epq.py                       # EconomicProductionQuantity (in-house mfg.)
│   ├── lot_sizing.py                # DynamicLotSizing (L4L, POQ, Silver-Meal)
│   ├── newsvendor.py                # NewsvendorModel (single-period, ultra-perishables)
│   ├── optimization.py              # JointReplenishmentOptimizer (MILP via PuLP)
│   ├── rop_safety_stock.py          # ReorderPointModel (demand + LT uncertainty)
│   └── segmentation.py             # InventorySegmenter (ABC + policy routing)
├── simulation/
│   └── portfolio_simulation.py      # ROI simulator: baseline EOQ vs optimized framework
├── dashboard/
│   ├── app.py                       # Entry point: config, sidebar, routing
│   ├── utils/
│   │   ├── style.py                 # Dark theme CSS + UI components
│   │   ├── data_manager.py          # Data loading, generation, KPI computation
│   │   └── chart_builders.py        # All Plotly figure factories
│   └── pages/
│       ├── p1_executive_summary.py  # Portfolio KPIs + simulation runner
│       ├── p2_quantity_discounts.py # Editable tier table + cost waterfall
│       ├── p3_epq.py                # Sawtooth chart + EOQ comparison
│       ├── p4_planned_shortages.py  # Cycle diagram + sensitivity analysis
│       ├── p5_lot_sizing.py         # Validated forecast + order schedule
│       ├── p6_rop_safety_stock.py   # ROP decomposition + CSL sensitivity
│       ├── p7_newsvendor.py         # Profit surface + 3-scenario comparison
│       └── p8_portfolio_optimizer.py # Manual/CSV/portfolio input + SLSQP
└── tests/
    └── test_inventory_models.py     # 35+ parameterized tests across all model classes
```

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/dmart-inventory-optimization.git
cd dmart-inventory-optimization
```

### 2. Create a Virtual Environment (recommended)
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Launch the Dashboard
```bash
streamlit run dashboard/app.py
```

The app opens at `http://localhost:8501`. On first launch, navigate to **📊 Executive Summary** and click **Generate Portfolio** to create the synthetic dataset.

### 5. (Optional) Run Tests
```bash
pytest tests/ -v
```

---

## 🧩 Inventory Models

| Page | Model | Use Case | Technique |
|------|-------|----------|-----------|
| 📦 Long Shelf-Life | `QuantityDiscountEOQ` | Detergents, soaps, canned goods | All-units discount tiers |
| 🏭 In-House (EPQ) | `EconomicProductionQuantity` | DMart flour, spices, water | Gradual inventory build-up |
| ❄️ Short Shelf-Life | `EOQPlannedShortages` | Dairy, meat, fresh produce | Planned backorder optimisation |
| 📈 Seasonal | `DynamicLotSizing` | Festival confectionery | Silver-Meal heuristic vs L4L/POQ |
| ⏱️ ROP & Safety Stock | `ReorderPointModel` | Any item with uncertain LT | σ_dlt → z-score → ROP |
| 🍞 Ultra-Perishables | `NewsvendorModel` | Fresh bakery goods | Critical ratio + Normal loss function |
| 🏗️ Portfolio Optimizer | `ConstrainedMultiItemEOQ` | Multi-SKU warehouse constraints | SLSQP (scipy.optimize) |

---

## 📊 Key Results

| Metric | Value |
|--------|-------|
| Portfolio SKUs | 300 (synthetic) |
| Inventory Tiers | 4 (Long / Medium / Short / In-House) |
| ABC Coverage | A: 80% spend · B: 15% · C: 5% |
| Cost Reduction vs Naive EOQ | **11.53%** |
| Simulated Annual Fill Rate | **99.4%** (targeting 95% CSL per cycle) |

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Data | `pandas`, `numpy` |
| Statistics | `scipy.stats` (normal ppf, cdf, pdf) |
| Optimisation | `scipy.optimize` SLSQP, `pulp` CBC MILP solver |
| Frontend | `streamlit` ≥ 1.35, `plotly` |
| Testing | `pytest` |

---

## 📖 Methodology

See [`progress.md`](progress.md) for a full engineering walkthrough covering:
- **Phase 1**: Data synthesis via Monte Carlo sampling with tier-specific parameter bounds
- **Phase 2**: Mathematical derivations for each OR model (with inline LaTeX)
- **Phase 3**: MILP formulation for the Joint Replenishment Problem
- **Phase 4**: Portfolio simulation & empirical validation (10,000-day discrete-event sim)
- **Phase 5**: Dashboard architecture decisions

---

## 👤 Author

**Sai Shashank Reddy Puchala** — Supply Chain · Operations Research · Analytics

*Portfolio project targeting Supply Chain, Product Management, and Operations internship applications.*
