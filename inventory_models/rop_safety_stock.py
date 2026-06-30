"""Reorder point and safety stock calculations."""
import math
import pandas as pd
from scipy.stats import norm
from typing import Dict, Any

class ReorderPointModel:
    """
    Calculates Reorder Point (ROP) and Safety Stock under demand and/or lead time uncertainty.
    Also computes the expected Annual Fill Rate.
    """
    
    def __init__(self, daily_demand_mean: float, daily_demand_std: float, 
                 lead_time_mean: float, lead_time_std: float, 
                 cycle_service_level: float = 0.95):
        
        if any(v < 0 for v in [daily_demand_mean, daily_demand_std, lead_time_mean, lead_time_std]):
            raise ValueError("Demand and Lead Time parameters cannot be negative.")
        if not (0 < cycle_service_level < 1):
            raise ValueError("Cycle Service Level must be strictly between 0 and 1 (e.g., 0.95).")
            
        self.d_mean = daily_demand_mean
        self.d_std = daily_demand_std
        self.lt_mean = lead_time_mean
        self.lt_std = lead_time_std
        self.csl = cycle_service_level
        
        # Calculate the z-score for the desired cycle service level
        self.z_score = norm.ppf(self.csl)

    def calculate_sigma_dlt(self) -> float:
        """
        Calculates the standard deviation of demand during lead time (sigma_dLT)
        based on which variables possess uncertainty.
        """
        if self.lt_std == 0 and self.d_std > 0:
            # Scenario 1: Constant Lead Time, Variable Demand
            return self.d_std * math.sqrt(self.lt_mean)
            
        elif self.d_std == 0 and self.lt_std > 0:
            # Scenario 2: Constant Demand, Variable Lead Time
            return self.d_mean * self.lt_std
            
        else:
            # Scenario 3: Both Demand and Lead Time are Variable
            term1 = self.lt_mean * (self.d_std ** 2)
            term2 = (self.d_mean ** 2) * (self.lt_std ** 2)
            return math.sqrt(term1 + term2)

    def calculate_rop_metrics(self, order_quantity: float = None) -> Dict[str, Any]:
        """
        Computes the Safety Stock, Reorder Point, and Expected Fill Rate.
        """
        sigma_dlt = self.calculate_sigma_dlt()
        
        # Expected demand during the lead time
        expected_lt_demand = self.d_mean * self.lt_mean
        
        # Safety Stock
        safety_stock = self.z_score * sigma_dlt
        
        # Reorder Point
        rop = expected_lt_demand + safety_stock
        
        results = {
            'z_score': round(self.z_score, 3),
            'sigma_dlt': round(sigma_dlt, 2),
            'expected_lt_demand': round(expected_lt_demand),
            'safety_stock': round(safety_stock),
            'reorder_point': round(rop)
        }
        
        # If an order quantity is provided, we can calculate the true Annual Fill Rate
        if order_quantity:
            # Standard Normal Loss Function: L(z) = pdf(z) - z * (1 - cdf(z))
            loss_func = norm.pdf(self.z_score) - self.z_score * (1 - norm.cdf(self.z_score))
            
            # Expected units short per replenishment cycle
            expected_short_per_cycle = loss_func * sigma_dlt
            
            # Annual Fill Rate: Proportion of total demand met immediately from stock
            fill_rate = 1 - (expected_short_per_cycle / order_quantity)
            
            results['expected_short_per_cycle'] = round(expected_short_per_cycle, 2)
            results['annual_fill_rate_pct'] = round(fill_rate * 100, 2)
            
        return results

# ==========================================
# 4. Usage Example & Business Validation
# ==========================================
if __name__ == "__main__":
    # Synthetic Data representing Packaged Milk at a DMart Store
    # Matches the exact data from your Case Study Annex
    d_mean = 200.0         # Average daily demand (packets)
    d_std = 25.0           # Daily demand standard deviation
    lt_mean = 3.0          # Average lead time (days)
    lt_std = 0.0           # Constant lead time (highly reliable local dairy supplier)
    
    target_csl = 0.95      # We want a 95% probability of NOT stocking out during the lead time
    eoq = 1500.0           # Assuming our EOQ dictates we order 1,500 packets at a time
    
    solver = ReorderPointModel(
        daily_demand_mean=d_mean,
        daily_demand_std=d_std,
        lead_time_mean=lt_mean,
        lead_time_std=lt_std,
        cycle_service_level=target_csl
    )
    
    results = solver.calculate_rop_metrics(order_quantity=eoq)
    
    print("=== BUSINESS OUTPUT: REORDER POINT & SAFETY STOCK ===")
    print(f"Target Cycle Service Level:  {target_csl * 100}% (z = {results['z_score']})")
    print(f"Demand Variance during LT:   {results['sigma_dlt']} packets")
    
    print("\n--- INVENTORY TRIGGERS ---")
    print(f"Expected Demand during wait: {results['expected_lt_demand']} packets")
    print(f"Required Safety Stock:       {results['safety_stock']} packets")
    print(f"REORDER POINT (ROP):         {results['reorder_point']} packets")
    print("   -> (Action: Place an order for 1,500 units when inventory hits 672)")
    
    print("\n--- SERVICE LEVEL VS. FILL RATE ---")
    print(f"Expected units short per cycle: {results['expected_short_per_cycle']} packets")
    print(f"ANNUAL FILL RATE:               {results['annual_fill_rate_pct']}%")
    print("   -> (Insight: A 95% per-cycle safety target yields a ~99.9% annual fill rate)")