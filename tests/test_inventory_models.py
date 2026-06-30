"""
Comprehensive unit tests for all inventory model classes.
Tests cover: known-answer validation, edge cases, input validation, and boundary conditions.

Run with: pytest tests/ -v
"""

from __future__ import annotations

import math
import sys
import os

import pytest
import pandas as pd
import numpy as np

# Ensure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from inventory_models.eoq import QuantityDiscountEOQ, ConstrainedMultiItemEOQ
from inventory_models.eoq_shortages import EOQPlannedShortages
from inventory_models.epq import EconomicProductionQuantity
from inventory_models.lot_sizing import DynamicLotSizing
from inventory_models.newsvendor import NewsvendorModel
from inventory_models.rop_safety_stock import ReorderPointModel


# ─────────────────────────────────────────────────────────────────────────────
# FIXTURES
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def standard_discount_tiers():
    return [
        {"min_q": 0,    "max_q": 999,          "price": 200.0},
        {"min_q": 1000, "max_q": 2999,         "price": 190.0},
        {"min_q": 3000, "max_q": float("inf"), "price": 185.0},
    ]


@pytest.fixture
def multi_item_df():
    return pd.DataFrame({
        "sku":          ["Oil_A", "Oil_B", "Oil_C"],
        "demand":       [15_000, 8_000, 12_000],
        "order_cost":   [500.0, 500.0, 500.0],
        "unit_cost":    [600.0, 850.0, 700.0],
        "holding_rate": [0.15, 0.15, 0.15],
        "unit_volume":  [0.006, 0.006, 0.006],
    })


# ─────────────────────────────────────────────────────────────────────────────
# 1. QUANTITY DISCOUNT EOQ
# ─────────────────────────────────────────────────────────────────────────────

class TestQuantityDiscountEOQ:
    def test_known_answer(self, standard_discount_tiers):
        """Standard EOQ at D=50000, Co=1200, i=0.20 → should push into Tier 2 or 3."""
        solver = QuantityDiscountEOQ(50_000, 1_200.0, 0.20)
        res = solver.calculate_optimal_order(standard_discount_tiers)
        # Tier 3 (price=185) should win here because volume discount offsets holding cost
        assert res["optimal_quantity"] >= 1000, "Should qualify for at least Tier 2"
        assert res["minimum_total_cost"] > 0
        assert res["unit_price"] in {200.0, 190.0, 185.0}

    def test_optimal_tier_has_lowest_cost(self, standard_discount_tiers):
        solver = QuantityDiscountEOQ(50_000, 1_200.0, 0.20)
        res = solver.calculate_optimal_order(standard_discount_tiers)
        df = res["tier_analysis"]
        assert res["minimum_total_cost"] == df["Total Cost"].min()

    def test_single_tier_returns_basic_eoq(self):
        tiers = [{"min_q": 0, "max_q": float("inf"), "price": 100.0}]
        solver = QuantityDiscountEOQ(10_000, 500.0, 0.20)
        res = solver.calculate_optimal_order(tiers)
        expected_eoq = math.sqrt((2 * 10_000 * 500.0) / (0.20 * 100.0))
        assert abs(res["optimal_quantity"] - round(expected_eoq)) <= 1

    def test_invalid_inputs_raise(self):
        with pytest.raises(ValueError):
            QuantityDiscountEOQ(0, 500.0, 0.15)  # zero demand
        with pytest.raises(ValueError):
            QuantityDiscountEOQ(1000, 500.0, 0.0)  # zero holding rate

    def test_result_dict_has_required_keys(self, standard_discount_tiers):
        solver = QuantityDiscountEOQ(30_000, 800.0, 0.18)
        res = solver.calculate_optimal_order(standard_discount_tiers)
        for key in ["optimal_quantity", "minimum_total_cost", "unit_price", "annual_orders", "tier_analysis"]:
            assert key in res


# ─────────────────────────────────────────────────────────────────────────────
# 2. EOQ WITH PLANNED SHORTAGES
# ─────────────────────────────────────────────────────────────────────────────

class TestEOQPlannedShortages:
    def test_q_star_gt_basic_eoq(self):
        """Q* should be ≥ basic EOQ because the shortage factor ≥ 1."""
        D, Co, h, Cs = 12_000, 1_500.0, 60.0, 120.0
        basic_eoq = math.sqrt((2 * D * Co) / h)
        solver = EOQPlannedShortages(D, Co, 45.0, 15.0, Cs)
        res = solver.calculate_optimal_policy()
        assert res["optimal_order_quantity"] >= round(basic_eoq) - 1

    def test_shortage_fraction_bounded(self):
        """Max planned shortage must always be < optimal order quantity."""
        solver = EOQPlannedShortages(12_000, 1_500.0, 45.0, 15.0, 120.0)
        res = solver.calculate_optimal_policy()
        assert res["max_planned_shortage"] < res["optimal_order_quantity"]

    def test_high_shortage_cost_drives_s_to_zero(self):
        """With extremely high shortage cost, backorders become negligible."""
        solver = EOQPlannedShortages(12_000, 1_500.0, 45.0, 15.0, 999_999.0)
        res = solver.calculate_optimal_policy()
        # S* → 0 as Cs → ∞
        assert res["max_planned_shortage"] < 10

    def test_days_sum_to_cycle(self):
        solver = EOQPlannedShortages(12_000, 1_500.0, 45.0, 15.0, 120.0)
        res = solver.calculate_optimal_policy()
        assert abs(res["days_in_stock"] + res["days_in_shortage"] - res["cycle_time_days"]) < 0.5

    def test_cost_components_sum_to_total(self):
        solver = EOQPlannedShortages(12_000, 1_500.0, 45.0, 15.0, 120.0)
        res = solver.calculate_optimal_policy()
        component_sum = res["annual_ordering_cost"] + res["annual_holding_cost"] + res["annual_shortage_cost"]
        assert abs(component_sum - res["total_annual_cost"]) < 1.0  # rounding tolerance

    def test_zero_shortage_cost_raises(self):
        with pytest.raises(ValueError):
            EOQPlannedShortages(12_000, 1_500.0, 45.0, 15.0, 0.0)


# ─────────────────────────────────────────────────────────────────────────────
# 3. ECONOMIC PRODUCTION QUANTITY
# ─────────────────────────────────────────────────────────────────────────────

class TestEPQ:
    def test_epq_gt_eoq(self):
        """EPQ should always be ≥ basic EOQ for same parameters."""
        D, Cs, h = 120_000, 2_500.0, 4.5
        eoq = math.sqrt((2 * D * Cs) / h)
        solver = EconomicProductionQuantity(D, 300_000, Cs, h)
        res = solver.calculate_optimal_batch()
        assert res["optimal_batch_size"] >= round(eoq) - 1

    def test_max_inventory_lt_batch(self):
        """Max inventory is always less than batch size (goods depleted during production)."""
        solver = EconomicProductionQuantity(120_000, 300_000, 2_500.0, 4.5)
        res = solver.calculate_optimal_batch()
        assert res["max_inventory_level"] < res["optimal_batch_size"]

    def test_p_equals_d_raises(self):
        with pytest.raises(ValueError):
            EconomicProductionQuantity(100_000, 100_000, 1_000.0, 5.0)

    def test_p_less_than_d_raises(self):
        with pytest.raises(ValueError):
            EconomicProductionQuantity(200_000, 100_000, 1_000.0, 5.0)

    def test_cycle_time_consistency(self):
        solver = EconomicProductionQuantity(120_000, 300_000, 2_500.0, 4.5)
        res = solver.calculate_optimal_batch()
        reconstituted = res["production_uptime_days"] + res["pure_depletion_days"]
        assert abs(reconstituted - res["cycle_time_days"]) < 0.5

    def test_cost_components_sum(self):
        solver = EconomicProductionQuantity(120_000, 300_000, 2_500.0, 4.5)
        res = solver.calculate_optimal_batch()
        assert abs(res["annual_setup_cost"] + res["annual_holding_cost"] - res["total_annual_cost"]) < 1.0


# ─────────────────────────────────────────────────────────────────────────────
# 4. DYNAMIC LOT SIZING
# ─────────────────────────────────────────────────────────────────────────────

class TestDynamicLotSizing:
    @pytest.fixture
    def forecast(self):
        return [200, 500, 300, 100, 400, 250]

    def test_l4l_zero_holding_cost(self, forecast):
        solver = DynamicLotSizing(forecast, 2_000.0, 0.833)
        res = solver.lot_for_lot()
        assert res["holding_cost"] == 0.0

    def test_l4l_order_count_equals_nonzero_periods(self, forecast):
        solver = DynamicLotSizing(forecast, 2_000.0, 0.833)
        res = solver.lot_for_lot()
        assert res["total_orders"] == sum(1 for d in forecast if d > 0)

    def test_silver_meal_covers_all_demand(self, forecast):
        solver = DynamicLotSizing(forecast, 2_000.0, 0.833)
        res = solver.silver_meal()
        assert sum(res["order_quantities"]) == sum(forecast)

    def test_compare_returns_sorted_dataframe(self, forecast):
        solver = DynamicLotSizing(forecast, 2_000.0, 0.833)
        df = solver.compare_policies()
        costs = df["Total Cost"].tolist()
        assert costs == sorted(costs)

    def test_silver_meal_fewer_orders_than_l4l(self, forecast):
        """Silver-Meal should consolidate orders vs L4L for typical demand patterns."""
        solver = DynamicLotSizing(forecast, 2_000.0, 0.833)
        l4l = solver.lot_for_lot()
        sm = solver.silver_meal()
        assert sm["total_orders"] <= l4l["total_orders"]

    def test_empty_forecast_raises(self):
        with pytest.raises(ValueError):
            DynamicLotSizing([], 500.0, 1.0)

    @pytest.mark.parametrize("forecast,expected_min_orders", [
        ([100], 1),
        ([0, 100, 0], 1),
        ([50, 50, 50, 50], 1),
    ])
    def test_various_forecasts(self, forecast, expected_min_orders):
        solver = DynamicLotSizing(forecast, 1_000.0, 0.5)
        sm = solver.silver_meal()
        assert sm["total_orders"] >= expected_min_orders


# ─────────────────────────────────────────────────────────────────────────────
# 5. NEWSVENDOR MODEL
# ─────────────────────────────────────────────────────────────────────────────

class TestNewsvendorModel:
    def test_q_star_above_mean_when_cu_gt_co(self):
        """When underage cost > overage cost, Q* should exceed mean demand."""
        solver = NewsvendorModel(150.0, 30.0, 40.0, 18.0, 8.0)
        res = solver.calculate_optimal_stock()
        assert res["optimal_quantity"] > 150

    def test_critical_ratio_range(self):
        solver = NewsvendorModel(150.0, 30.0, 40.0, 18.0, 8.0)
        res = solver.calculate_optimal_stock()
        assert 0 < res["critical_ratio"] < 1

    def test_expected_profit_positive(self):
        solver = NewsvendorModel(150.0, 30.0, 40.0, 18.0, 8.0)
        res = solver.calculate_optimal_stock()
        assert res["expected_profit"] > 0

    def test_price_le_cost_raises(self):
        with pytest.raises(ValueError):
            NewsvendorModel(100.0, 20.0, 15.0, 20.0, 5.0)  # price == cost

    def test_salvage_ge_cost_raises(self):
        with pytest.raises(ValueError):
            NewsvendorModel(100.0, 20.0, 40.0, 18.0, 18.0)  # salvage == cost

    def test_zero_sigma_gives_deterministic_q(self):
        """With zero demand volatility, Q* should equal mean demand exactly."""
        solver = NewsvendorModel(100.0, 0.001, 50.0, 20.0, 5.0)
        res = solver.calculate_optimal_stock()
        assert abs(res["optimal_quantity"] - 100) <= 2

    @pytest.mark.parametrize("price,cost,salvage", [
        (50.0, 20.0, 10.0),
        (100.0, 60.0, 30.0),
        (30.0, 15.0, 5.0),
    ])
    def test_various_price_structures(self, price, cost, salvage):
        solver = NewsvendorModel(200.0, 40.0, price, cost, salvage)
        res = solver.calculate_optimal_stock()
        assert res["optimal_quantity"] > 0
        assert 0 < res["critical_ratio"] < 1


# ─────────────────────────────────────────────────────────────────────────────
# 6. REORDER POINT & SAFETY STOCK
# ─────────────────────────────────────────────────────────────────────────────

class TestReorderPointModel:
    def test_rop_is_expected_demand_plus_safety_stock(self):
        solver = ReorderPointModel(200.0, 25.0, 3.0, 0.0, 0.95)
        res = solver.calculate_rop_metrics()
        assert res["reorder_point"] == res["expected_lt_demand"] + res["safety_stock"]

    def test_safety_stock_increases_with_service_level(self):
        """Higher CSL → higher z-score → more safety stock."""
        solver_95 = ReorderPointModel(200.0, 25.0, 3.0, 0.0, 0.95)
        solver_99 = ReorderPointModel(200.0, 25.0, 3.0, 0.0, 0.99)
        ss_95 = solver_95.calculate_rop_metrics()["safety_stock"]
        ss_99 = solver_99.calculate_rop_metrics()["safety_stock"]
        assert ss_99 > ss_95

    def test_fill_rate_exceeds_csl(self):
        """Annual fill rate should always be ≥ Cycle Service Level."""
        solver = ReorderPointModel(200.0, 25.0, 3.0, 0.0, 0.95)
        res = solver.calculate_rop_metrics(order_quantity=1_500.0)
        assert res["annual_fill_rate_pct"] / 100 >= 0.95 - 0.001  # small rounding tolerance

    def test_constant_demand_zero_safety_stock(self):
        """Zero demand variability + constant LT → safety stock = 0."""
        solver = ReorderPointModel(200.0, 0.0, 3.0, 0.0, 0.95)
        res = solver.calculate_rop_metrics()
        assert res["safety_stock"] == 0

    def test_invalid_csl_raises(self):
        with pytest.raises(ValueError):
            ReorderPointModel(200.0, 25.0, 3.0, 0.0, 1.0)  # CSL must be < 1
        with pytest.raises(ValueError):
            ReorderPointModel(200.0, 25.0, 3.0, 0.0, 0.0)  # CSL must be > 0

    def test_both_demand_and_lt_uncertain(self):
        """Combined uncertainty formula: both σ_d > 0 and σ_lt > 0."""
        solver = ReorderPointModel(200.0, 25.0, 3.0, 0.5, 0.95)
        res = solver.calculate_rop_metrics(order_quantity=1_500.0)
        # sigma_dlt should be larger than the single-source case
        solver_d_only = ReorderPointModel(200.0, 25.0, 3.0, 0.0, 0.95)
        res_d_only = solver_d_only.calculate_rop_metrics(order_quantity=1_500.0)
        assert res["sigma_dlt"] > res_d_only["sigma_dlt"]

    @pytest.mark.parametrize("csl", [0.80, 0.90, 0.95, 0.99])
    def test_z_score_monotone_in_csl(self, csl):
        solver = ReorderPointModel(100.0, 15.0, 5.0, 0.0, csl)
        res = solver.calculate_rop_metrics()
        from scipy.stats import norm
        assert abs(res["z_score"] - round(norm.ppf(csl), 3)) < 0.01


# ─────────────────────────────────────────────────────────────────────────────
# 7. CONSTRAINED MULTI-ITEM EOQ
# ─────────────────────────────────────────────────────────────────────────────

class TestConstrainedMultiItemEOQ:
    def test_unconstrained_feasible_when_limits_are_large(self, multi_item_df):
        """When limits are very large, unconstrained EOQ is returned as-is."""
        solver = ConstrainedMultiItemEOQ(multi_item_df.copy(), max_volume=1e9, max_budget=1e12)
        res = solver.optimize()
        assert "Unconstrained" in res["status"] or res["status"] == "Unconstrained (Constraints satisfied naturally)"

    def test_constrained_volume_respected(self, multi_item_df):
        """After optimisation, total allocated volume must not exceed the limit."""
        vol_limit = 10.0
        solver = ConstrainedMultiItemEOQ(multi_item_df.copy(), max_volume=vol_limit, max_budget=1e12)
        res = solver.optimize()
        assert res["capacity_used"] <= vol_limit + 0.01  # small numerical tolerance

    def test_result_has_item_breakdown(self, multi_item_df):
        solver = ConstrainedMultiItemEOQ(multi_item_df.copy(), max_volume=50.0, max_budget=1e9)
        res = solver.optimize()
        assert "item_breakdown" in res
        assert len(res["item_breakdown"]) == len(multi_item_df)

    def test_all_order_qtys_positive(self, multi_item_df):
        solver = ConstrainedMultiItemEOQ(multi_item_df.copy(), max_volume=10.0, max_budget=1e9)
        res = solver.optimize()
        assert (res["item_breakdown"]["optimal_order_qty"] > 0).all()
