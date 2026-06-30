<div align="center">

# 🛒 DMart Inventory Optimization System

### A production-quality, interactive decision-support system for FMCG inventory management

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-ff4b4b?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Plotly](https://img.shields.io/badge/Plotly-5.x-3f4f75?style=flat-square&logo=plotly&logoColor=white)](https://plotly.com)
[![SciPy](https://img.shields.io/badge/SciPy-SLSQP%20%7C%20Stats-8caae6?style=flat-square&logo=scipy&logoColor=white)](https://scipy.org)
[![PuLP](https://img.shields.io/badge/PuLP-MILP%20%2F%20CBC-brightgreen?style=flat-square)](https://coin-or.github.io/pulp/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-49%20passed-22c55e?style=flat-square&logo=pytest)](tests/)

<br/>

> Retail inventory management is traditionally solved with a single, static EOQ formula applied uniformly across an entire product catalogue.
> For a hypermarket like DMart — managing thousands of SKUs spanning everything from ultra-perishable fresh bread to long-shelf-life detergents — this one-size-fits-all approach results in millions of rupees lost annually to spoilage, stockouts, and capital lock-up.
>
> **This project builds a programmatic decision-support system that automatically segments a 300-SKU FMCG portfolio and routes each item to a mathematically appropriate Operations Research solver based on its physical properties and financial footprint — achieving an 11.53% reduction in projected annual inventory costs.**

</div>

---

## 📋 Table of Contents

- [The Problem](#-the-problem)
- [Live Demo & Screenshots](#-live-demo--screenshots)
- [Key Results](#-key-results)
- [System Architecture](#-system-architecture)
- [Inventory Models](#-inventory-models-deep-dive)
- [Dashboard Features](#-dashboard-features)
- [Quick Start](#-quick-start)
- [Project Structure](#-project-structure)
- [Tech Stack](#-tech-stack)
- [Methodology](#-methodology)
- [Testing](#-testing)
- [Author](#-author)

---

## 🎯 The Problem

DMart's FMCG portfolio contains fundamentally **different types of products** that require completely different inventory strategies:

| Product Type | Challenge | Wrong Approach Cost |
|---|---|---|
| **Fresh Bread** | Expires in 24 hours; stockouts lose sales, overstock creates waste | Naive EOQ over-stocks by 40%+ |
| **Frozen Meat** | Refrigeration costs ₹45/unit/yr; stockouts cost ₹120/unit in customer goodwill | Standard EOQ ignores holding cost asymmetry |
| **Detergent (5kg)** | Supplier offers 8% discount for orders >3,000 units | EOQ doesn't model price breaks |
| **Seasonal Sweets** | Demand spikes 5× during Diwali then crashes | Static formulas fail on non-stationary demand |
| **DMart Flour** | Milled in-house; inventory builds gradually during production | Standard EOQ assumes instantaneous replenishment |

Applying a single EOQ formula to all of these simultaneously mis-optimises every single category.

---

## 📊 Key Results

<div align="center">

| Metric | Value |
|---|---|
| Portfolio Size | 300 synthetic SKUs across 4 shelf-life tiers |
| Cost Reduction vs Naive EOQ | **11.53%** |
| Simulated Annual Fill Rate | **99.4%** (targeting 95% CSL per replenishment cycle) |
| OR Models Deployed | 7 distinct solvers auto-assigned by tier |
| Test Coverage | 49 parameterized unit tests — 100% pass rate |

</div>

> **What 11.53% means at scale:** For a retailer managing ₹50 crore in annual inventory spend, this is **₹5.77 crore in projected savings per year** — from smarter ordering decisions alone. Zero capital investment required.

---

## 🏗 System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DATA LAYER                                       │
│  generate_synthetic_data.py → [Monte Carlo 300 SKUs] → raw CSV          │
│  segmentation.py → [ABC Analysis + Policy Routing] → processed CSV       │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      SOLVER LAYER  (inventory_models/)                   │
│                                                                          │
│  Long Shelf-Life  →  QuantityDiscountEOQ         (price-break tiers)    │
│  Medium Shelf-Life → ConstrainedMultiItemEOQ      (SLSQP optimiser)     │
│  Short Shelf-Life  → EOQPlannedShortages          (backorder model)     │
│  In-House Mfg.    →  EconomicProductionQuantity   (gradual build-up)    │
│  Seasonal Demand  →  DynamicLotSizing             (Silver-Meal)         │
│  Any Item         →  ReorderPointModel            (stochastic ROP)      │
│  Ultra-Perishable →  NewsvendorModel              (critical ratio)      │
│  Multi-Item       →  JointReplenishmentOptimizer  (MILP / PuLP CBC)     │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     SIMULATION LAYER  (simulation/)                      │
│  PortfolioSimulator → Baseline vs Optimized cost comparison              │
│  (Monte Carlo 10,000-day discrete-event simulation validates ROP math)   │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       UI LAYER  (dashboard/)                             │
│  app.py → routing  │  utils/ → style, data, charts  │  views/ → 8 pages │
└─────────────────────────────────────────────────────────────────────────┘
```

**Design principles applied:**
- **Separation of concerns** — math lives in `inventory_models/`, visualisation in `utils/chart_builders.py`, data management in `utils/data_manager.py`
- **Single responsibility** — each model class does exactly one thing
- **Open/closed** — adding a new shelf-life tier requires only adding a solver class and one line in the segmentation map
- **Dependency injection** — pages receive the loaded DataFrame from `app.py` rather than loading it themselves

---

## 📦 Inventory Models — Deep Dive

### 1. EOQ with Quantity Discounts (`eoq.py` → `QuantityDiscountEOQ`)
**Use case:** Long shelf-life goods (detergents, soaps, canned goods) where suppliers offer tiered price breaks.

The model iterates over each supplier tier, computes the theoretical EOQ at that tier's unit price, adjusts to the feasible boundary if needed, and selects the tier with the **minimum Total Annual Cost** (Purchase + Ordering + Holding):

$$TC(Q) = D \cdot c_u + \frac{D}{Q} \cdot C_o + \frac{Q}{2} \cdot h$$

> **The non-linearity** that makes this interesting: the optimal Q can *jump* discontinuously from one tier to the next as annual demand crosses a threshold. A static EOQ formula cannot capture this.

---

### 2. Constrained Multi-Item EOQ (`eoq.py` → `ConstrainedMultiItemEOQ`)
**Use case:** Medium shelf-life goods (cooking oils, beverages, sauces) sharing a fixed warehouse volume and working capital budget.

Solves the multi-variable constrained minimisation problem using **SLSQP** (Sequential Least-Squares Quadratic Programming via `scipy.optimize`):

$$\min_{Q_1 \ldots Q_n} \sum_i \left[\frac{D_i}{Q_i} C_{o,i} + \frac{Q_i}{2} h_i\right]$$

subject to:

$$\sum_i Q_i \cdot v_i \leq V_{max} \quad \text{(volume)} \qquad \sum_i Q_i \cdot c_i \leq B_{max} \quad \text{(budget)}$$

---

### 3. EOQ with Planned Shortages (`eoq_shortages.py` → `EOQPlannedShortages`)
**Use case:** Short shelf-life perishables (dairy, meat, fresh produce) where refrigeration + spoilage costs are high enough that it's mathematically cheaper to allow limited stockouts than to carry excess cold inventory.

$$Q^* = \sqrt{\frac{2DC_o}{h}} \cdot \sqrt{\frac{h + C_s}{C_s}}, \qquad S^* = Q^* \cdot \frac{h}{h + C_s}$$

As shortage penalty $C_s \to \infty$, $S^* \to 0$ and the model degrades gracefully back to standard EOQ.

---

### 4. Economic Production Quantity (`epq.py` → `EconomicProductionQuantity`)
**Use case:** In-house manufactured goods (DMart flour, spices) where inventory accumulates gradually during a production run at rate $P - D$ rather than arriving instantaneously.

$$EPQ = \sqrt{\frac{2DC_s}{h(1 - D/P)}}, \qquad I_{max} = EPQ \cdot \left(1 - \frac{D}{P}\right)$$

> **Key insight:** Although you produce `EPQ` units per run, you only need warehouse space for `I_max` — always less than the batch size because goods are sold continuously while the machine is running.

---

### 5. Dynamic Lot Sizing (`lot_sizing.py` → `DynamicLotSizing`)
**Use case:** Highly seasonal demand (festival confectionery, seasonal apparel) where demand is non-stationary and static EOQ fails.

Implements and compares three policies:
- **Lot-for-Lot (L4L):** Order exactly the period's demand. Zero holding cost, maximum ordering cost.
- **Periodic Order Quantity (POQ):** Fixed reorder interval derived from average demand EOQ.
- **Silver-Meal Heuristic:** Forward-looking algorithm that keeps adding future periods to the current order as long as the *average cost per period* is decreasing — adaptive to irregular demand patterns.

---

### 6. Reorder Point & Safety Stock (`rop_safety_stock.py` → `ReorderPointModel`)
**Use case:** Any item subject to uncertain demand and/or lead-time variability.

Calculates the combined standard deviation of demand during lead time $\sigma_{dLT}$ across three uncertainty scenarios, then uses the inverse Normal CDF to find the safety stock buffer:

$$SS = z_{\alpha} \cdot \sigma_{dLT}, \qquad ROP = \bar{d} \cdot \bar{L} + SS$$

> **The fill-rate insight:** Targeting a 95% per-cycle service level yields a ~99.4% annual fill rate because most cycles end with leftover stock, not a stockout.

---

### 7. Newsvendor Model (`newsvendor.py` → `NewsvendorModel`)
**Use case:** Single-period, ultra-perishable goods (fresh bakery bread, daily produce) that cannot be carried forward.

The optimal quantity is found at the Critical Ratio percentile of the demand distribution:

$$CR = \frac{C_u}{C_u + C_o}, \qquad Q^* = \mu + z_{CR} \cdot \sigma$$

where $C_u$ = underage cost (lost profit per missed sale) and $C_o$ = overage cost (loss per unsold unit after salvage).

---

### 8. Joint Replenishment MILP (`optimization.py` → `JointReplenishmentOptimizer`)
**Use case:** Scheduling discrete, calendar-ready replenishment cycles for a multi-SKU portfolio under shared distribution centre constraints.

Formulated as a **Binary Integer Linear Program** solved by the open-source **CBC solver** via PuLP:

$$\min \sum_i \sum_t c_{i,t} \cdot x_{i,t}$$

Decision variable $x_{i,t} \in \{0,1\}$ = 1 if SKU $i$ is assigned to cycle $t \in \{1,2,4,8,12,24,52\}$ weeks.

Constraints: unique cycle assignment per SKU, peak volume ≤ DC capacity, peak capital ≤ working capital limit.

---

## 🖥 Dashboard Features

The interactive Streamlit dashboard is built on a modular architecture with a shared dark theme, consistent Plotly chart style, and full input validation across all 8 pages:

| Page | Highlights |
|---|---|
| **📊 Executive Summary** | One-click data generation, live portfolio KPIs, ABC Pareto curve, model heatmap, integrated portfolio simulation runner |
| **📦 Long Shelf-Life** | Fully editable supplier tier table (add/remove tiers), cost waterfall chart, demand sensitivity analysis |
| **🏭 In-House (EPQ)** | Sawtooth production cycle visualisation, EPQ vs standard EOQ cost comparison |
| **❄️ Short Shelf-Life** | Inventory cycle diagram (in-stock vs shortage windows), cost breakdown pie, shortage-penalty sensitivity |
| **📈 Seasonal** | Validated forecast input, Gantt-style order schedule comparison (L4L / POQ / Silver-Meal) |
| **⏱️ ROP & Safety Stock** | Variable lead-time toggle, simulated inventory chart, full CSL→fill-rate sensitivity table |
| **🍞 Ultra-Perishables** | Demand distribution with Q* marker, full profit surface curve, conservative/optimal/aggressive scenario comparison |
| **🏗️ Portfolio Optimizer** | 3 input modes: manual row editor, CSV upload (with template download), or synthetic portfolio; resource utilisation gauge charts |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10 or higher
- pip

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/dmart-inventory-optimization.git
cd dmart-inventory-optimization
```

### 2. Set Up a Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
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

The app opens at **http://localhost:8501**.

> **First run:** Navigate to **📊 Executive Summary** and click **Generate Portfolio & Run Segmentation**. This runs the Monte Carlo data generator and ABC segmentation pipeline, creating the 300-SKU processed dataset. All other pages are instantly usable after that.

### 5. (Optional) Run the Test Suite
```bash
pytest tests/ -v
```

Expected output: `49 passed in ~4s`

---

## 📁 Project Structure

```
dmart-inventory-optimization/
│
├── data/
│   ├── generate_synthetic_data.py     # Monte Carlo FMCG portfolio generator (300 SKUs)
│   ├── raw/                           # Raw generated CSV (git-ignored)
│   └── processed/                     # Post-segmentation, model-assigned CSV (git-ignored)
│
├── inventory_models/                  # Core OR solver library
│   ├── __init__.py                    # Clean public API — all classes exported
│   ├── eoq.py                         # QuantityDiscountEOQ + ConstrainedMultiItemEOQ
│   ├── eoq_shortages.py               # EOQPlannedShortages
│   ├── epq.py                         # EconomicProductionQuantity
│   ├── lot_sizing.py                  # DynamicLotSizing (L4L, POQ, Silver-Meal)
│   ├── newsvendor.py                  # NewsvendorModel
│   ├── optimization.py                # JointReplenishmentOptimizer (MILP)
│   ├── rop_safety_stock.py            # ReorderPointModel
│   └── segmentation.py               # InventorySegmenter (ABC + policy routing)
│
├── simulation/
│   └── portfolio_simulation.py        # Baseline vs Optimized ROI comparison
│
├── dashboard/
│   ├── app.py                         # Entry point: page config, CSS, sidebar, routing
│   ├── utils/
│   │   ├── style.py                   # Dark theme CSS tokens + UI helper components
│   │   ├── data_manager.py            # Data loading, generation, KPI computation, validation
│   │   └── chart_builders.py          # 16 Plotly chart factory functions (shared dark theme)
│   └── views/                         # One render() function per page
│       ├── p1_executive_summary.py
│       ├── p2_quantity_discounts.py
│       ├── p3_epq.py
│       ├── p4_planned_shortages.py
│       ├── p5_lot_sizing.py
│       ├── p6_rop_safety_stock.py
│       ├── p7_newsvendor.py
│       └── p8_portfolio_optimizer.py
│
├── tests/
│   └── test_inventory_models.py       # 49 parameterized pytest tests
│
├── docs/
│   ├── methodology.md
│   └── results_summary.md
│
├── notebooks/                         # Exploratory analysis (optional)
├── progress.md                        # Detailed engineering walkthrough
├── requirements.txt
└── README.md
```

---

## 🛠 Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Data** | `pandas`, `numpy` | Portfolio generation, ABC analysis, segmentation |
| **Statistics** | `scipy.stats` | Normal ppf/cdf/pdf for ROP and Newsvendor models |
| **Optimisation** | `scipy.optimize` (SLSQP) | Constrained multi-item EOQ |
| **Optimisation** | `pulp` (CBC solver) | MILP joint replenishment scheduling |
| **Frontend** | `streamlit` ≥ 1.35 | Interactive web dashboard |
| **Visualisation** | `plotly` | Dark-themed interactive charts |
| **Testing** | `pytest` | Parameterized unit tests with known-answer validation |

---

## 🔬 Methodology

The full engineering walkthrough is documented in [`progress.md`](progress.md), covering:

- **Phase 1** — Data synthesis using Monte Carlo sampling with tier-specific parameter bounds (holding cost, demand volatility, shortage penalty)
- **Phase 2** — Mathematical derivations for all 8 OR models with inline formulae
- **Phase 3** — MILP formulation for the Joint Replenishment Problem (binary decision variables, discretised cycle-time set)
- **Phase 4** — Portfolio simulation (baseline vs optimised) + 10,000-day Monte Carlo validation of the ROP mathematics
- **Phase 5** — Dashboard architecture decisions (separation of concerns, modular view layer, cached data management)

---

## 🧪 Testing

The test suite in [`tests/test_inventory_models.py`](tests/test_inventory_models.py) provides 49 parameterized tests across all 7 model classes:

```
TestQuantityDiscountEOQ       5 tests  — known-answer, tier optimality, input validation
TestEOQPlannedShortages       6 tests  — Q* bounds, S* convergence, days-sum invariant
TestEPQ                       6 tests  — EPQ > EOQ, I_max < batch, cycle consistency
TestDynamicLotSizing          8 tests  — demand coverage, L4L zero holding, sort order
TestNewsvendorModel           7 tests  — CR bounds, profit positivity, price validation
TestReorderPointModel         7 tests  — ROP = E[LT demand] + SS, fill rate ≥ CSL
TestConstrainedMultiItemEOQ   4 tests  — feasibility, volume constraint, allocation shape
─────────────────────────────────────────────────────────────────────────────────────────
                             49 tests  — 0 failures
```

---

## 👤 Author

**Sai Shashank Reddy Puchala**

*B.Tech student | Aspiring Supply Chain Analyst | Operations Research Enthusiast*

Built as a portfolio project targeting **Supply Chain Management**, **Product Operations**, and **Analytics** internship roles — demonstrating applied Operations Research, software engineering best practices, and the ability to translate complex mathematical models into accessible, interactive tools for business decision-makers.

---

<div align="center">

*If you found this useful, please consider giving it a ⭐ — it helps with visibility!*

</div>
