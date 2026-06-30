"""Portfolio-level inventory simulation results."""
import os
import sys
import math
import pandas as pd
import numpy as np

# Ensure Python can find our custom modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from inventory_models.eoq import QuantityDiscountEOQ, ConstrainedMultiItemEOQ
from inventory_models.eoq_shortages import EOQPlannedShortages
from inventory_models.epq import EconomicProductionQuantity

class PortfolioSimulator:
    """
    Simulates total portfolio inventory costs by comparing a naive "one-size-fits-all" 
    EOQ baseline against the segmented, tier-specific optimization framework.
    """
    
    def __init__(self, processed_data_path: str):
        if not os.path.exists(processed_data_path):
            raise FileNotFoundError(f"Cannot find processed data at {processed_data_path}. Run segmentation.py first.")
        
        self.df = pd.read_csv(processed_data_path)
        self.results = []
        self.total_baseline_cost = 0.0
        self.total_optimized_cost = 0.0

    def calculate_basic_eoq_cost(self, row: pd.Series) -> float:
        """Calculates the standard EOQ baseline cost for a single item."""
        D = row['demand']
        Co = row['order_cost']
        h = row['unit_cost'] * row['holding_rate']
        
        # Textbook EOQ
        q_star = math.sqrt((2 * D * Co) / h)
        
        annual_order_cost = (D / q_star) * Co
        annual_holding_cost = (q_star / 2) * h
        # Baseline must also include purchase cost for a fair comparison against discount models
        annual_purchase_cost = D * row['unit_cost'] 
        
        return annual_purchase_cost + annual_order_cost + annual_holding_cost

    def run_simulation(self):
        """Runs the entire portfolio through both the baseline and optimized models."""
        print("Initializing Portfolio Simulation...\n")
        
        # 1. Process Individual Models (Long, Short, In-House, Basic)
        for idx, row in self.df.iterrows():
            model_type = row['assigned_model']
            
            # Calculate Baseline (Naive EOQ)
            baseline_cost = self.calculate_basic_eoq_cost(row)
            self.total_baseline_cost += baseline_cost
            
            opt_cost = baseline_cost # Default fallback
            
            if model_type == 'QuantityDiscountEOQ':
                # Synthesize supplier discount tiers for simulation
                base_price = row['unit_cost']
                eoq_est = math.sqrt((2 * row['demand'] * row['order_cost']) / (base_price * row['holding_rate']))
                
                tiers = [
                    {'min_q': 0, 'max_q': int(eoq_est * 1.5), 'price': base_price},
                    {'min_q': int(eoq_est * 1.5) + 1, 'max_q': int(eoq_est * 3), 'price': base_price * 0.96}, # 4% discount
                    {'min_q': int(eoq_est * 3) + 1, 'max_q': float('inf'), 'price': base_price * 0.92}        # 8% discount
                ]
                solver = QuantityDiscountEOQ(row['demand'], row['order_cost'], row['holding_rate'])
                res = solver.calculate_optimal_order(tiers)
                opt_cost = res['minimum_total_cost']
                
            elif model_type == 'EOQPlannedShortages':
                solver = EOQPlannedShortages(
                    annual_demand=row['demand'],
                    ordering_cost=row['order_cost'],
                    cold_storage_cost=row['cold_storage_cost'],
                    spoilage_rate=row['spoilage_rate'],
                    shortage_cost=row['shortage_cost']
                )
                res = solver.calculate_optimal_policy()
                # Must add purchase cost to match baseline scope
                opt_cost = res['total_annual_cost'] + (row['demand'] * row['unit_cost'])
                
            elif model_type == 'EconomicProductionQuantity':
                # Synthesize a production rate higher than demand
                prod_rate = row['demand'] * np.random.uniform(1.5, 3.0) 
                setup_cost = row['order_cost'] * 1.2 # Setup usually slightly higher than ordering
                h_cost = row['unit_cost'] * row['holding_rate']
                
                solver = EconomicProductionQuantity(row['demand'], prod_rate, setup_cost, h_cost)
                res = solver.calculate_optimal_batch()
                opt_cost = res['total_annual_cost'] + (row['demand'] * row['unit_cost'])
                
            elif model_type == 'Basic_EOQ':
                opt_cost = baseline_cost
            
            # Note: Medium Shelf Life is handled as a batch below
            if model_type != 'ConstrainedMultiItemEOQ':
                self.total_optimized_cost += opt_cost

        # 2. Process Multi-Item Constrained Models (Medium Shelf Life)
        medium_items = self.df[self.df['assigned_model'] == 'ConstrainedMultiItemEOQ'].copy()
        if not medium_items.empty:
            print(f"Running Constrained Optimization on {len(medium_items)} Medium Shelf-Life SKUs...")
            # Calculate Baseline for this batch
            batch_baseline = medium_items.apply(self.calculate_basic_eoq_cost, axis=1).sum()
            
            # Apply constraints (e.g., total volume limit is 80% of what unconstrained would want)
            # This forces the optimizer to make smart trade-offs
            est_unconstrained_vol = sum(
                math.sqrt((2 * r['demand'] * r['order_cost']) / (r['unit_cost'] * r['holding_rate'])) * r['unit_volume']
                for _, r in medium_items.iterrows()
            )
            vol_limit = est_unconstrained_vol * 0.85 
            budget_limit = float('inf') # Only constrain volume for this simulation
            
            solver = ConstrainedMultiItemEOQ(medium_items, max_volume=vol_limit, max_budget=budget_limit)
            res = solver.optimize()
            
            # Add purchase costs to the optimizer's holding+ordering cost output
            batch_opt = res['total_annual_cost'] + (medium_items['demand'] * medium_items['unit_cost']).sum()
            
            self.total_optimized_cost += batch_opt

    def print_executive_summary(self):
        """Generates the final ROI metrics for the portfolio."""
        savings = self.total_baseline_cost - self.total_optimized_cost
        savings_pct = (savings / self.total_baseline_cost) * 100
        
        print("\n" + "="*50)
        print(" PORTFOLIO SIMULATION: EXECUTIVE SUMMARY")
        print("="*50)
        print(f"Total SKUs Analyzed:      {len(self.df)}")
        print(f"Naive Baseline Cost:      ₹{self.total_baseline_cost:,.2f}")
        print(f"Optimized Framework Cost: ₹{self.total_optimized_cost:,.2f}")
        print("-" * 50)
        print(f"TOTAL ANNUAL SAVINGS:     ₹{savings:,.2f}")
        print(f"PERCENTAGE REDUCTION:     {savings_pct:.2f}%")
        print("="*50)
        print("Ready for Resume Integration.")

# ==========================================
# EXECUTION BLOCK
# ==========================================
if __name__ == "__main__":
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'segmented_fmcg_portfolio.csv')
    
    sim = PortfolioSimulator(processed_data_path=data_path)
    sim.run_simulation()
    sim.print_executive_summary()