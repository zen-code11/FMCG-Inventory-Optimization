"""Lot sizing heuristics and rules."""
import math
import pandas as pd
from typing import List, Dict, Any

class DynamicLotSizing:
    """
    Evaluates dynamic lot-sizing policies for non-stationary/seasonal demand.
    Compares Lot-for-Lot (L4L), Periodic Order Quantity (POQ), and the Silver-Meal heuristic.
    """
    
    def __init__(self, demand_forecast: List[int], ordering_cost: float, holding_cost_per_period: float):
        if not demand_forecast or ordering_cost < 0 or holding_cost_per_period < 0:
            raise ValueError("Invalid parameters. Demand must exist, costs must be >= 0.")
            
        self.demand = demand_forecast
        self.periods = len(demand_forecast)
        self.Co = ordering_cost
        self.h = holding_cost_per_period
        
    def lot_for_lot(self) -> Dict[str, Any]:
        """
        L4L Policy: Order exactly the demand for each period.
        Zero holding costs, but highest ordering costs.
        """
        # Order quantity exactly matches demand
        order_quantities = self.demand.copy()
        num_orders = sum(1 for d in self.demand if d > 0)
        
        total_ordering_cost = num_orders * self.Co
        total_holding_cost = 0.0 # By definition, L4L carries no inventory over
        total_cost = total_ordering_cost + total_holding_cost
        
        return {
            'policy': 'Lot-for-Lot (L4L)',
            'order_quantities': order_quantities,
            'total_orders': num_orders,
            'ordering_cost': total_ordering_cost,
            'holding_cost': total_holding_cost,
            'total_cost': total_cost
        }

    def periodic_order_quantity(self) -> Dict[str, Any]:
        """
        POQ Policy: Uses average demand to find an Economic Order Interval (EOI),
        then orders enough to cover that fixed interval.
        """
        avg_demand = sum(self.demand) / self.periods
        if avg_demand == 0:
            return self.lot_for_lot()
            
        # Calculate standard EOQ based on average demand
        eoq = math.sqrt((2 * avg_demand * self.Co) / self.h)
        # Calculate fixed interval (EOI) and round to nearest integer period
        interval = max(1, round(eoq / avg_demand))
        
        order_quantities = [0] * self.periods
        inventory = 0
        total_holding_cost = 0.0
        num_orders = 0
        
        # Simulate the periods
        for i in range(self.periods):
            if inventory < self.demand[i]:
                # We need to order. Look ahead by 'interval' periods
                end_idx = min(i + interval, self.periods)
                # Sum demand for the interval
                order_qty = sum(self.demand[i:end_idx])
                order_quantities[i] = order_qty
                inventory += order_qty
                num_orders += 1
                
            # Deplete inventory for this period's demand
            inventory -= self.demand[i]
            # Accumulate holding cost for inventory carried to the NEXT period
            total_holding_cost += inventory * self.h
            
        return {
            'policy': f'Periodic Order Qty (Interval: {interval})',
            'order_quantities': order_quantities,
            'total_orders': num_orders,
            'ordering_cost': num_orders * self.Co,
            'holding_cost': total_holding_cost,
            'total_cost': (num_orders * self.Co) + total_holding_cost
        }

    def silver_meal(self) -> Dict[str, Any]:
        """
        Silver-Meal Heuristic: Iteratively adds future periods to an order as long as
        the average total relevant cost per period is decreasing.
        """
        order_quantities = [0] * self.periods
        current_period = 0
        num_orders = 0
        
        while current_period < self.periods:
            best_t = 1
            min_trc_per_period = float('inf')
            
            # Look ahead to find the optimal span for the current order
            for t in range(1, self.periods - current_period + 1):
                # Calculate holding cost if we combine 't' periods into this order
                holding_cost = 0
                for k in range(t):
                    # Demand for future period 'k' is held for 'k' periods
                    holding_cost += k * self.demand[current_period + k] * self.h
                
                trc = self.Co + holding_cost
                trc_per_period = trc / t
                
                if trc_per_period <= min_trc_per_period:
                    min_trc_per_period = trc_per_period
                    best_t = t
                else:
                    # Cost increased, stop looking ahead. The previous 't' was optimal.
                    best_t = t - 1
                    break
            
            # Execute the order for 'best_t' periods
            order_qty = sum(self.demand[current_period : current_period + best_t])
            order_quantities[current_period] = order_qty
            num_orders += 1
            
            # Advance the timeline
            current_period += best_t
            
        # Recalculate exact holding costs to ensure parity in reporting
        inventory = 0
        total_holding_cost = 0.0
        for i in range(self.periods):
            inventory += order_quantities[i]
            inventory -= self.demand[i]
            total_holding_cost += inventory * self.h

        return {
            'policy': 'Silver-Meal Heuristic',
            'order_quantities': order_quantities,
            'total_orders': num_orders,
            'ordering_cost': num_orders * self.Co,
            'holding_cost': total_holding_cost,
            'total_cost': (num_orders * self.Co) + total_holding_cost
        }
        
    def compare_policies(self) -> pd.DataFrame:
        """Runs all policies and returns a comparative DataFrame."""
        l4l = self.lot_for_lot()
        poq = self.periodic_order_quantity()
        sm = self.silver_meal()
        
        data = [
            {
                'Policy': l4l['policy'], 
                'Total Cost': l4l['total_cost'],
                'Ordering Cost': l4l['ordering_cost'],
                'Holding Cost': l4l['holding_cost'],
                'Orders Placed': l4l['total_orders']
            },
            {
                'Policy': poq['policy'], 
                'Total Cost': poq['total_cost'],
                'Ordering Cost': poq['ordering_cost'],
                'Holding Cost': poq['holding_cost'],
                'Orders Placed': poq['total_orders']
            },
            {
                'Policy': sm['policy'], 
                'Total Cost': sm['total_cost'],
                'Ordering Cost': sm['ordering_cost'],
                'Holding Cost': sm['holding_cost'],
                'Orders Placed': sm['total_orders']
            }
        ]
        
        df = pd.DataFrame(data)
        # Sort by lowest total cost
        return df.sort_values(by='Total Cost').reset_index(drop=True)

# ==========================================
# 4. Usage Example & Business Validation
# ==========================================
if __name__ == "__main__":
    # Synthetic Data exactly matching the Case Study Annex example for Seasonal Snacks
    forecast = [200, 500, 300, 100, 400, 250]  # 6-month highly variable forecast
    order_cost = 2000.0                        # Cost per order
    holding_cost = 0.833                       # Holding cost per unit per month
    
    solver = DynamicLotSizing(
        demand_forecast=forecast,
        ordering_cost=order_cost,
        holding_cost_per_period=holding_cost
    )
    
    comparison_df = solver.compare_policies()
    
    print("=== BUSINESS OUTPUT: DYNAMIC LOT SIZING ===")
    print("Demand Forecast (Months 1-6):", forecast)
    print("\n--- POLICY COMPARISON ---")
    print(comparison_df.to_string(index=False))
    
    # Detailed look at the winner (Silver-Meal)
    sm_details = solver.silver_meal()
    print(f"\n--- WINNING POLICY: {sm_details['policy']} ---")
    print("Order Schedule:")
    for month, qty in enumerate(sm_details['order_quantities'], 1):
        if qty > 0:
            print(f"  Month {month}: Order {qty} units")
        else:
            print(f"  Month {month}: Use on-hand inventory")