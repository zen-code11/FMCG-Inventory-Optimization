"""Economic production quantity model helpers."""
import math
import pandas as pd
from typing import Dict, Any

class EconomicProductionQuantity:
    """
    Calculates the Economic Production Quantity (EPQ) for in-house manufactured goods.
    Accounts for gradual inventory build-up during production runs.
    """
    
    def __init__(self, annual_demand: float, annual_production: float, 
                 setup_cost: float, holding_cost: float):
        
        if any(v <= 0 for v in [annual_demand, annual_production, setup_cost, holding_cost]):
            raise ValueError("All parameters (demand, production, setup, holding) must be > 0.")
            
        if annual_demand >= annual_production:
            raise ValueError("Production rate must be strictly greater than demand rate.")
            
        self.D = annual_demand
        self.P = annual_production
        self.Cs = setup_cost
        self.h = holding_cost

    def calculate_optimal_batch(self) -> Dict[str, Any]:
        """
        Computes the optimal production batch size, max inventory, and cycle times.
        """
        # 1. Optimal Production Quantity (EPQ)
        build_up_rate = 1 - (self.D / self.P)
        numerator = 2 * self.D * self.Cs
        denominator = self.h * build_up_rate
        
        epq = math.sqrt(numerator / denominator)
        
        # 2. Maximum Inventory Level (I_max)
        i_max = epq * build_up_rate
        
        # 3. Cycle Times (Years converted to Days)
        # Total time between the start of one production run and the next
        cycle_time_years = epq / self.D
        # Time spent actively producing the batch
        production_time_years = epq / self.P
        # Time spent just depleting inventory (machines idle or making other products)
        depletion_time_years = cycle_time_years - production_time_years
        
        # 4. Annual Costs
        annual_setup_cost = (self.D / epq) * self.Cs
        # Holding cost is based on average inventory, which is I_max / 2
        annual_holding_cost = (i_max / 2) * self.h
        total_cost = annual_setup_cost + annual_holding_cost
        
        return {
            'optimal_batch_size': round(epq),
            'max_inventory_level': round(i_max),
            'total_annual_cost': round(total_cost, 2),
            'annual_setup_cost': round(annual_setup_cost, 2),
            'annual_holding_cost': round(annual_holding_cost, 2),
            'production_runs_per_year': round(self.D / epq, 1),
            'cycle_time_days': round(cycle_time_years * 365, 1),
            'production_uptime_days': round(production_time_years * 365, 1),
            'pure_depletion_days': round(depletion_time_years * 365, 1)
        }

# ==========================================
# 4. Usage Example & Business Validation
# ==========================================
if __name__ == "__main__":
    # Synthetic Data representing DMart In-House Flour (5kg bags)
    demand_rate = 120_000         # Annual demand (units)
    production_rate = 300_000     # Maximum annual factory output if running 24/7
    setup = 2500.0                # Cost to clean/calibrate milling machines per run
    holding = 4.5                 # Storage cost per unit per year
    
    solver = EconomicProductionQuantity(
        annual_demand=demand_rate,
        annual_production=production_rate,
        setup_cost=setup,
        holding_cost=holding
    )
    
    results = solver.calculate_optimal_batch()
    
    print("--- BUSINESS OUTPUT: ECONOMIC PRODUCTION QUANTITY (EPQ) ---")
    print(f"Optimal Batch Size:       {results['optimal_batch_size']} units per run")
    print(f"Max Warehouse Space Need: {results['max_inventory_level']} units\n")
    
    print("--- FACTORY SCHEDULING ---")
    print(f"Production Runs/Year:     {results['production_runs_per_year']}")
    print(f"Total Cycle Length:       {results['cycle_time_days']} days")
    print(f"  -> Active Production:   {results['production_uptime_days']} days (Machine ON)")
    print(f"  -> Pure Depletion:      {results['pure_depletion_days']} days (Machine OFF/Switched)\n")
    
    print("--- COST BREAKDOWN ---")
    print(f"Annual Setup Cost:   ₹{results['annual_setup_cost']:,.2f}")
    print(f"Annual Holding Cost: ₹{results['annual_holding_cost']:,.2f}")
    print(f"TOTAL ANNUAL COST:   ₹{results['total_annual_cost']:,.2f}")