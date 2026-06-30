import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from typing import List, Dict, Any

# ==========================================
# MODEL 1: Long Shelf-Life (Quantity Discounts)
# ==========================================
class QuantityDiscountEOQ:
    """
    Calculates the Economic Order Quantity (EOQ) factoring in supplier quantity discounts.
    Best suited for Long Shelf-Life items like detergents and soaps.
    """
    
    def __init__(self, annual_demand: int, ordering_cost: float, holding_cost_rate: float):
        if annual_demand <= 0 or ordering_cost < 0 or holding_cost_rate <= 0:
            raise ValueError("Demand, ordering cost, and holding cost rate must be positive.")
            
        self.D = annual_demand
        self.Co = ordering_cost
        self.i = holding_cost_rate

    def calculate_optimal_order(self, discount_tiers: List[Dict[str, float]]) -> Dict:
        """
        Calculates the optimal order quantity across multiple discount tiers.
        """
        best_qty = 0
        min_total_cost = float('inf')
        best_tier = None
        results_log = []

        for tier in discount_tiers:
            c_u = tier['price']
            min_q = tier['min_q']
            max_q = tier['max_q']
            
            # 1. Calculate holding cost for this price tier
            h = self.i * c_u
            
            # 2. Calculate theoretical EOQ
            theoretical_eoq = math.sqrt((2 * self.D * self.Co) / h)
            
            # 3. Adjust EOQ based on tier boundaries
            if theoretical_eoq < min_q:
                feasible_qty = min_q
            elif theoretical_eoq > max_q:
                feasible_qty = max_q
            else:
                feasible_qty = theoretical_eoq
                
            # 4. Calculate Total Annual Cost
            purchase_cost = self.D * c_u
            ordering_cost = (self.D / feasible_qty) * self.Co
            holding_cost = (feasible_qty / 2) * h
            total_cost = purchase_cost + ordering_cost + holding_cost
            
            results_log.append({
                'Tier Price': c_u,
                'Theoretical EOQ': round(theoretical_eoq, 2),
                'Feasible Qty': round(feasible_qty, 2),
                'Total Cost': round(total_cost, 2)
            })
            
            # 5. Update best option
            if total_cost < min_total_cost:
                min_total_cost = total_cost
                best_qty = feasible_qty
                best_tier = tier

        return {
            'optimal_quantity': round(best_qty),
            'minimum_total_cost': round(min_total_cost, 2),
            'unit_price': best_tier['price'],
            'annual_orders': round(self.D / best_qty, 1),
            'tier_analysis': pd.DataFrame(results_log)
        }


# ==========================================
# MODEL 2: Medium Shelf-Life (Constrained EOQ)
# ==========================================
class ConstrainedMultiItemEOQ:
    """
    Solves a multi-item EOQ problem subject to shared warehouse space and budget constraints.
    Best suited for Medium Shelf-Life items like cooking oils and beverages.
    """
    
    def __init__(self, items_df: pd.DataFrame, max_volume: float, max_budget: float):
        """
        items_df requires columns: ['sku', 'demand', 'order_cost', 'unit_cost', 'holding_rate', 'unit_volume']
        """
        self.items = items_df
        self.max_volume = max_volume
        self.max_budget = max_budget
        
        # Pre-calculate individual holding costs
        self.items['holding_cost'] = self.items['unit_cost'] * self.items['holding_rate']

    def unconstrained_eoq(self) -> np.ndarray:
        """Calculates the theoretical EOQ for each item ignoring constraints."""
        D = self.items['demand'].values
        Co = self.items['order_cost'].values
        h = self.items['holding_cost'].values
        return np.sqrt((2 * D * Co) / h)

    def total_cost(self, Q: np.ndarray) -> float:
        """Objective function: Sum of ordering and holding costs for all items."""
        D = self.items['demand'].values
        Co = self.items['order_cost'].values
        h = self.items['holding_cost'].values
        
        Q = np.maximum(Q, 1e-5) # Prevent division by zero
        
        annual_order_cost = (D / Q) * Co
        annual_holding_cost = (Q / 2) * h
        return np.sum(annual_order_cost + annual_holding_cost)

    def optimize(self) -> Dict[str, Any]:
        """Runs the SLSQP optimization to find constrained optimal order quantities."""
        unconstrained_q = self.unconstrained_eoq()
        
        v = self.items['unit_volume'].values
        c = self.items['unit_cost'].values
        
        current_vol = np.sum(unconstrained_q * v)
        current_budget = np.sum(unconstrained_q * c)
        
        # Check if unconstrained already satisfies constraints
        if current_vol <= self.max_volume and current_budget <= self.max_budget:
            return self._format_results(unconstrained_q, "Unconstrained (Constraints satisfied naturally)")

        # Setup constraints for SciPy SLSQP ('ineq' means function must be >= 0)
        constraints = [
            {'type': 'ineq', 'fun': lambda Q: self.max_volume - np.sum(Q * v)},
            {'type': 'ineq', 'fun': lambda Q: self.max_budget - np.sum(Q * c)}
        ]
        
        # Bounds: Order quantity must be at least 1 unit
        bounds = [(1, None) for _ in range(len(self.items))]
        
        # Run Optimization
        result = minimize(
            self.total_cost, 
            x0=unconstrained_q, 
            method='SLSQP', 
            bounds=bounds, 
            constraints=constraints,
            options={'disp': False}
        )
        
        if not result.success:
            raise ValueError(f"Optimization failed: {result.message}")
            
        return self._format_results(result.x, "Constrained Optimized")

    def _format_results(self, optimal_q: np.ndarray, status: str) -> Dict[str, Any]:
        """Helper to package the math output into a business-friendly format."""
        results_df = self.items.copy()
        results_df['optimal_order_qty'] = np.round(optimal_q).astype(int)
        
        results_df['alloc_volume'] = results_df['optimal_order_qty'] * results_df['unit_volume']
        results_df['alloc_budget'] = results_df['optimal_order_qty'] * results_df['unit_cost']
        results_df['item_total_cost'] = (
            (results_df['demand'] / results_df['optimal_order_qty']) * results_df['order_cost'] + 
            (results_df['optimal_order_qty'] / 2) * results_df['holding_cost']
        )
        
        total_volume = results_df['alloc_volume'].sum()
        total_capital = results_df['alloc_budget'].sum()
        total_cost = results_df['item_total_cost'].sum()
        
        return {
            'status': status,
            'total_annual_cost': total_cost,
            'capacity_used': total_volume,
            'capacity_utilization_pct': (total_volume / self.max_volume) * 100,
            'budget_used': total_capital,
            'budget_utilization_pct': (total_capital / self.max_budget) * 100,
            'item_breakdown': results_df[['sku', 'optimal_order_qty', 'alloc_volume', 'alloc_budget', 'item_total_cost']]
        }


# ==========================================
# EXECUTION BLOCK (For local testing)
# ==========================================
if __name__ == "__main__":
    print("=== TESTING QUANTITY DISCOUNT EOQ ===")
    discount_solver = QuantityDiscountEOQ(annual_demand=50000, ordering_cost=1200.0, holding_cost_rate=0.20)
    tiers = [
        {'min_q': 0, 'max_q': 999, 'price': 200.0},
        {'min_q': 1000, 'max_q': 2999, 'price': 190.0},
        {'min_q': 3000, 'max_q': float('inf'), 'price': 185.0}
    ]
    res_discount = discount_solver.calculate_optimal_order(tiers)
    print(f"Optimal Quantity: {res_discount['optimal_quantity']} | Total Cost: ₹{res_discount['minimum_total_cost']:,.2f}\n")

    print("=== TESTING CONSTRAINED MULTI-ITEM EOQ ===")
    data = {
        'sku': ['Sunflower_Oil_5L', 'Groundnut_Oil_5L', 'Mustard_Oil_5L'],
        'demand': [15000, 8000, 12000],
        'order_cost': [500, 500, 500],
        'unit_cost': [600, 850, 700],
        'holding_rate': [0.15, 0.15, 0.15],
        'unit_volume': [0.006, 0.006, 0.006]
    }
    df = pd.DataFrame(data)
    constrained_solver = ConstrainedMultiItemEOQ(df, max_volume=10.0, max_budget=1_000_000)
    res_constrained = constrained_solver.optimize()
    print(f"Status: {res_constrained['status']}")
    print(f"Volume Used: {res_constrained['capacity_used']:.2f}m3 ({res_constrained['capacity_utilization_pct']:.1f}%)")
    print(f"Capital Used: ₹{res_constrained['budget_used']:,.2f} ({res_constrained['budget_utilization_pct']:.1f}%)")