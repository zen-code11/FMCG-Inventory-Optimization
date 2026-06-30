"""EOQ variants with shortages."""
import math
import pandas as pd
from typing import Dict, Any

class EOQPlannedShortages:
    """
    Calculates Economic Order Quantity for perishable goods where planned shortages 
    (backordering) are permitted to offset high holding and spoilage costs.
    Best suited for Short Shelf-Life items like meat and dairy.
    """
    
    def __init__(self, annual_demand: float, ordering_cost: float, 
                 cold_storage_cost: float, spoilage_rate: float, 
                 shortage_cost: float):
        
        if any(v <= 0 for v in [annual_demand, ordering_cost, shortage_cost]):
            raise ValueError("Demand, ordering, and shortage costs must be strictly > 0.")
            
        self.D = annual_demand
        self.Co = ordering_cost
        # Total holding cost incorporates both physical cold storage and decay risk
        self.h = cold_storage_cost + spoilage_rate 
        self.Cs = shortage_cost

    def calculate_optimal_policy(self) -> Dict[str, Any]:
        """
        Computes the optimal order quantity, shortage level, and associated annual costs.
        """
        # 1. Optimal Order Quantity (Q*)
        # Base EOQ multiplied by the shortage allowance factor
        base_eoq = math.sqrt((2 * self.D * self.Co) / self.h)
        shortage_factor = math.sqrt((self.h + self.Cs) / self.Cs)
        q_star = base_eoq * shortage_factor
        
        # 2. Maximum Planned Shortage (S*)
        s_star = q_star * (self.h / (self.h + self.Cs))
        
        # 3. Maximum Positive Inventory (I_max)
        i_max = q_star - s_star
        
        # 4. Cycle Times (t = total cycle, t1 = time with stock, t2 = time in shortage)
        cycle_time_years = q_star / self.D
        t1_years = i_max / self.D
        t2_years = s_star / self.D
        
        # 5. Annual Costs
        annual_ordering_cost = (self.D / q_star) * self.Co
        
        # Holding cost is only applied to maximum inventory over the time it exists
        annual_holding_cost = (math.pow(i_max, 2) * self.h) / (2 * q_star)
        
        # Shortage cost is applied to maximum shortage over the time it exists
        annual_shortage_cost = (math.pow(s_star, 2) * self.Cs) / (2 * q_star)
        
        total_cost = annual_ordering_cost + annual_holding_cost + annual_shortage_cost
        
        return {
            'optimal_order_quantity': round(q_star),
            'max_planned_shortage': round(s_star),
            'max_inventory_level': round(i_max),
            'total_annual_cost': round(total_cost, 2),
            'annual_ordering_cost': round(annual_ordering_cost, 2),
            'annual_holding_cost': round(annual_holding_cost, 2),
            'annual_shortage_cost': round(annual_shortage_cost, 2),
            'cycle_time_days': round(cycle_time_years * 365, 1),
            'days_in_stock': round(t1_years * 365, 1),
            'days_in_shortage': round(t2_years * 365, 1)
        }


# ==========================================
# EXECUTION BLOCK (For local testing)
# ==========================================
if __name__ == "__main__":
    # Synthetic Data representing Premium Frozen Meat (Short Shelf-Life)
    demand = 12000              # Annual demand (units)
    order_cost = 1500.0         # High transport cost for refrigerated trucks
    
    # Breaking down the holding cost based on the case study metrics
    cold_storage = 45.0         # Energy/space cost per unit per year
    decay_risk = 15.0           # Financial risk of freezer burn/spoilage per unit
    
    # Backorder cost (customer goodwill loss + admin cost of tracking backorders)
    shortage_penalty = 120.0    
    
    solver = EOQPlannedShortages(
        annual_demand=demand,
        ordering_cost=order_cost,
        cold_storage_cost=cold_storage,
        spoilage_rate=decay_risk,
        shortage_cost=shortage_penalty
    )
    
    results = solver.calculate_optimal_policy()
    
    print("=== BUSINESS OUTPUT: EOQ WITH PLANNED SHORTAGES ===")
    print(f"Optimal Order Quantity (Q*): {results['optimal_order_quantity']} units")
    print(f"Maximum Inventory Reached:   {results['max_inventory_level']} units")
    print(f"Maximum Backorders (S*):     {results['max_planned_shortage']} units\n")
    
    print("=== CYCLE DYNAMICS ===")
    print(f"Total Cycle Length:          {results['cycle_time_days']} days")
    print(f"Days in Stock per cycle:     {results['days_in_stock']} days")
    print(f"Days Out of Stock per cycle: {results['days_in_shortage']} days\n")
    
    print("=== COST BREAKDOWN ===")
    print(f"Ordering Cost: ₹{results['annual_ordering_cost']:,.2f}")
    print(f"Holding Cost:  ₹{results['annual_holding_cost']:,.2f}")
    print(f"Shortage Cost: ₹{results['annual_shortage_cost']:,.2f}")
    print(f"TOTAL COST:    ₹{results['total_annual_cost']:,.2f}")