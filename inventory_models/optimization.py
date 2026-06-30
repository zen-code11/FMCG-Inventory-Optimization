"""Joint replenishment and optimization routines."""
import pandas as pd
import pulp
from typing import Dict, Any

class JointReplenishmentOptimizer:
    """
    Uses Mixed-Integer Linear Programming (MILP) to solve the Joint Replenishment Problem.
    Assigns discrete optimal order frequencies to a portfolio of SKUs subject to 
    shared warehouse volume and working capital constraints.
    """
    
    def __init__(self, items_df: pd.DataFrame, max_volume: float, max_budget: float):
        """
        items_df requires: ['sku_id', 'demand', 'order_cost', 'unit_cost', 'holding_rate', 'unit_volume']
        """
        self.items = items_df.copy()
        self.max_volume = max_volume
        self.max_budget = max_budget
        
        # Calculate absolute annual holding cost per unit
        self.items['holding_cost'] = self.items['unit_cost'] * self.items['holding_rate']
        
        # Standard industry replenishment cycles (in weeks)
        # 1 wk, 2 wks, 4 wks (monthly), 8 wks (bi-monthly), 12 wks (quarterly), 24 wks (semi-annual), 52 wks (annual)
        self.allowable_cycles_weeks = [1, 2, 4, 8, 12, 24, 52]

    def optimize(self) -> Dict[str, Any]:
        """
        Builds and solves the PuLP MILP model.
        """
        # 1. Initialize the LP Problem
        model = pulp.LpProblem("DMart_Joint_Replenishment_Optimization", pulp.LpMinimize)
        
        # 2. Create Decision Variables & Cost Matrices
        # x[i][t] = 1 if SKU 'i' is assigned to cycle 't', else 0
        x = {}
        cost_matrix = {}
        volume_matrix = {}
        budget_matrix = {}
        
        for idx, row in self.items.iterrows():
            sku = row['sku_id']
            x[sku] = {}
            cost_matrix[sku] = {}
            volume_matrix[sku] = {}
            budget_matrix[sku] = {}
            
            for t_weeks in self.allowable_cycles_weeks:
                # Convert weeks to fraction of a year
                t_years = t_weeks / 52.0
                
                # Create binary variable for this SKU-Cycle combination
                x[sku][t_weeks] = pulp.LpVariable(f"assign_{sku}_{t_weeks}w", cat='Binary')
                
                # Order quantity if ordered every t_years
                q = row['demand'] * t_years
                
                # Matrix calculations
                cost_matrix[sku][t_weeks] = (row['order_cost'] / t_years) + ((q / 2) * row['holding_cost'])
                volume_matrix[sku][t_weeks] = q * row['unit_volume']
                budget_matrix[sku][t_weeks] = q * row['unit_cost']
                
        # 3. Objective Function: Minimize total sum of selected costs
        model += pulp.lpSum(
            cost_matrix[sku][t] * x[sku][t] 
            for sku in self.items['sku_id'] 
            for t in self.allowable_cycles_weeks
        ), "Total_Annual_Cost"
        
        # 4. Constraints
        # A. Unique Assignment: Every SKU must be assigned exactly ONE cycle
        for sku in self.items['sku_id']:
            model += pulp.lpSum(x[sku][t] for t in self.allowable_cycles_weeks) == 1, f"One_Cycle_Per_{sku}"
            
        # B. Volume Constraint (Worst-case peak where all deliveries coincide)
        model += pulp.lpSum(
            volume_matrix[sku][t] * x[sku][t] 
            for sku in self.items['sku_id'] 
            for t in self.allowable_cycles_weeks
        ) <= self.max_volume, "Max_Warehouse_Volume"
        
        # C. Budget Constraint (Worst-case peak capital requirement)
        model += pulp.lpSum(
            budget_matrix[sku][t] * x[sku][t] 
            for sku in self.items['sku_id'] 
            for t in self.allowable_cycles_weeks
        ) <= self.max_budget, "Max_Working_Capital"
        
        # 5. Solve the model
        solver = pulp.PULP_CBC_CMD(msg=False) # Open-source solver packaged with PuLP
        model.solve(solver)
        
        status = pulp.LpStatus[model.status]
        if status != 'Optimal':
            return {'status': status, 'message': 'Could not find a feasible optimal solution within constraints.'}
            
        # 6. Extract Results
        results = []
        total_cost = pulp.value(model.objective)
        total_vol = 0
        total_bud = 0
        
        for sku in self.items['sku_id']:
            for t in self.allowable_cycles_weeks:
                if pulp.value(x[sku][t]) == 1:
                    row_data = self.items[self.items['sku_id'] == sku].iloc[0]
                    q = row_data['demand'] * (t / 52.0)
                    vol = volume_matrix[sku][t]
                    bud = budget_matrix[sku][t]
                    cst = cost_matrix[sku][t]
                    
                    total_vol += vol
                    total_bud += bud
                    
                    results.append({
                        'sku_id': sku,
                        'optimal_cycle_weeks': t,
                        'orders_per_year': round(52.0 / t, 1),
                        'order_quantity': round(q),
                        'item_cost': round(cst, 2),
                        'peak_volume': round(vol, 3),
                        'peak_budget': round(bud, 2)
                    })
                    break
                    
        results_df = pd.DataFrame(results)
        
        return {
            'status': status,
            'total_annual_cost': round(total_cost, 2),
            'peak_volume_used': round(total_vol, 2),
            'volume_utilization_pct': round((total_vol / self.max_volume) * 100, 2),
            'peak_budget_used': round(total_bud, 2),
            'budget_utilization_pct': round((total_bud / self.max_budget) * 100, 2),
            'allocations': results_df
        }

# ==========================================
# 4. Usage Example & Business Validation
# ==========================================
if __name__ == "__main__":
    # Synthetic Data representing a mixed portfolio
    data = {
        'sku_id': ['Rice_25kg', 'Shampoo_500ml', 'Biscuits_FamilyPack', 'Cooking_Oil_5L'],
        'demand': [10000, 45000, 80000, 15000],
        'order_cost': [2000, 500, 800, 1200],
        'unit_cost': [1200, 250, 80, 850],
        'holding_rate': [0.12, 0.20, 0.15, 0.18],
        'unit_volume': [0.03, 0.001, 0.002, 0.006]
    }
    df = pd.DataFrame(data)
    
    # Strict limits for the regional DC
    MAX_VOL = 60.0        # cubic meters
    MAX_BUDG = 1_500_000  # Rupees
    
    optimizer = JointReplenishmentOptimizer(df, MAX_VOL, MAX_BUDG)
    res = optimizer.optimize()
    
    print("=== BUSINESS OUTPUT: MILP JOINT REPLENISHMENT ===")
    print(f"Status: {res['status']}")
    print(f"Total Optimized Portfolio Cost: ₹{res['total_annual_cost']:,.2f}")
    
    print(f"\n--- RESOURCE UTILIZATION (WORST-CASE PEAK) ---")
    print(f"Volume Used: {res['peak_volume_used']} m3 ({res['volume_utilization_pct']}%) -> Limit: {MAX_VOL}")
    print(f"Capital Used: ₹{res['peak_budget_used']:,.2f} ({res['budget_utilization_pct']}%) -> Limit: ₹{MAX_BUDG:,.2f}")
    
    print("\n--- SKU ASSIGNMENTS ---")
    display_df = res['allocations'][['sku_id', 'optimal_cycle_weeks', 'orders_per_year', 'order_quantity']]
    print(display_df.to_string(index=False))