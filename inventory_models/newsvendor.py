"""Newsvendor model helpers."""
import math
import pandas as pd
from scipy.stats import norm
from typing import Dict, Any

class NewsvendorModel:
    """
    Calculates the optimal stocking quantity for single-period, ultra-perishable 
    items (like fresh bakery goods or daily produce) under uncertain demand.
    """
    
    def __init__(self, mean_demand: float, std_demand: float, 
                 selling_price: float, unit_cost: float, salvage_value: float = 0.0):
        
        if any(v < 0 for v in [mean_demand, std_demand, selling_price, unit_cost, salvage_value]):
            raise ValueError("All financial and demand parameters must be non-negative.")
        if selling_price <= unit_cost:
            raise ValueError("Selling price must be greater than unit cost to be profitable.")
        if salvage_value >= unit_cost:
            raise ValueError("Salvage value must be less than unit cost (otherwise overage has no penalty).")
            
        self.mu = mean_demand
        self.sigma = std_demand
        self.p = selling_price
        self.c = unit_cost
        self.s = salvage_value
        
        # Calculate marginal costs
        self.Cu = self.p - self.c  # Underage cost: Lost profit per unit
        self.Co = self.c - self.s  # Overage cost: Loss taken on unsold units

    def calculate_optimal_stock(self) -> Dict[str, Any]:
        """
        Computes the optimal order quantity and expected business metrics.
        """
        # 1. Critical Ratio
        critical_ratio = self.Cu / (self.Cu + self.Co)
        
        # 2. Z-Score associated with the critical ratio
        # ppf = Percent Point Function (inverse of CDF)
        z_star = norm.ppf(critical_ratio)
        
        # 3. Optimal Stocking Quantity (Q*)
        q_star = self.mu + (z_star * self.sigma)
        
        # Ensure we don't order a negative amount
        q_star = max(0.0, q_star)
        
        # 4. Expected Performance Metrics (using standard normal loss function equations)
        # Expected Leftover Inventory
        expected_leftover = (q_star - self.mu) * norm.cdf(z_star) + self.sigma * norm.pdf(z_star)
        
        # Expected Sales (Units actually sold at full price)
        expected_sales = q_star - expected_leftover
        
        # Expected Profit
        expected_revenue = expected_sales * self.p
        expected_salvage = expected_leftover * self.s
        total_costs = q_star * self.c
        expected_profit = (expected_revenue + expected_salvage) - total_costs
        
        return {
            'underage_cost': round(self.Cu, 2),
            'overage_cost': round(self.Co, 2),
            'critical_ratio': round(critical_ratio, 4),
            'z_score': round(z_star, 3),
            'optimal_quantity': round(q_star),
            'expected_sales': round(expected_sales),
            'expected_leftovers': round(expected_leftover),
            'expected_profit': round(expected_profit, 2)
        }

# ==========================================
# 4. Usage Example & Business Validation
# ==========================================
if __name__ == "__main__":
    # Synthetic Data representing DMart In-Store Bakery Fresh Bread
    # Matches the exact example from your Case Study Annex
    mu = 150.0          # Average daily demand (loaves)
    sigma = 30.0        # Daily demand standard deviation
    price = 40.0        # Selling price per loaf
    cost = 18.0         # Production cost per loaf
    salvage = 8.0       # Salvage value (sold as day-old bread at discount)
    
    solver = NewsvendorModel(
        mean_demand=mu,
        std_demand=sigma,
        selling_price=price,
        unit_cost=cost,
        salvage_value=salvage
    )
    
    results = solver.calculate_optimal_stock()
    
    print("=== BUSINESS OUTPUT: NEWSVENDOR MODEL (ULTRA-PERISHABLES) ===")
    print(f"Lost Profit per missed sale (Cu): ₹{results['underage_cost']}")
    print(f"Loss per unsold loaf (Co):        ₹{results['overage_cost']}")
    print(f"Target Service Level (CR):        {results['critical_ratio']*100:.2f}%")
    
    print("\n--- OPTIMAL PRODUCTION ---")
    print(f"Average Demand:         {mu} loaves")
    print(f"Optimal Quantity (Q*):  {results['optimal_quantity']} loaves")
    
    print("\n--- EXPECTED DAILY FINANCIALS ---")
    print(f"Expected Full-Price Sales: {results['expected_sales']} loaves")
    print(f"Expected Day-Old Leftovers: {results['expected_leftovers']} loaves")
    print(f"Expected Daily Profit:     ₹{results['expected_profit']:,.2f}")