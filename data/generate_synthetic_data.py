import pandas as pd
import numpy as np
import os

def generate_fmcg_portfolio(num_skus: int = 300, random_seed: int = 42) -> pd.DataFrame:
    """
    Generates a synthetic FMCG dataset mimicking a supermarket's inventory profile.
    Aligns with the 4-tier shelf-life segmentation model from the DMart case study.
    """
    np.random.seed(random_seed)
    
    # 1. Define Categories and their base characteristics based on operational realities
    categories = {
        'Long_Shelf_Life': {
            'types': ['Detergent', 'Soap', 'Cleaning_Supplies', 'Canned_Goods'],
            'holding_rate_bounds': (0.10, 0.15), # Low risk, cheap storage
            'cost_bounds': (50, 400),
            'demand_bounds': (10000, 50000)
        },
        'Medium_Shelf_Life': {
            'types': ['Cooking_Oil', 'Soft_Drinks', 'Packaged_Snacks', 'Sauces'],
            'holding_rate_bounds': (0.15, 0.20), # Moderate risk
            'cost_bounds': (100, 800),
            'demand_bounds': (5000, 30000)
        },
        'Short_Shelf_Life': {
            'types': ['Dairy', 'Meat', 'Fresh_Produce', 'Bakery'],
            'holding_rate_bounds': (0.25, 0.40), # High risk, requires refrigeration
            'cost_bounds': (30, 500),
            'demand_bounds': (15000, 60000)
        },
        'In_House_Manufactured': {
            'types': ['DMart_Flour', 'DMart_Spices', 'DMart_Footwear', 'DMart_Water'],
            'holding_rate_bounds': (0.12, 0.18),
            'cost_bounds': (20, 300),
            'demand_bounds': (8000, 40000)
        }
    }

    data = []
    
    for i in range(1, num_skus + 1):
        # Randomly assign a tier (weighted towards medium/long shelf life for standard supermarkets)
        tier = np.random.choice(
            list(categories.keys()), 
            p=[0.35, 0.35, 0.20, 0.10]
        )
        
        cat_info = categories[tier]
        product_type = np.random.choice(cat_info['types'])
        
        # Generate core parameters based on tier bounds
        unit_cost = round(np.random.uniform(*cat_info['cost_bounds']), 2)
        annual_demand = int(np.random.uniform(*cat_info['demand_bounds']))
        holding_rate = round(np.random.uniform(*cat_info['holding_rate_bounds']), 3)
        
        # Add realistic noise/variance
        order_cost = round(np.random.uniform(500, 2500), 2) # Logistics cost
        lead_time_days = max(1, int(np.random.normal(loc=5, scale=1.5)))
        
        # Demand variability for Reorder Point (ROP) calculations
        variance_factor = np.random.uniform(0.1, 0.3) if tier != 'Short_Shelf_Life' else np.random.uniform(0.25, 0.5)
        demand_std_dev = int((annual_demand / 365) * variance_factor)

        # Volume (Cubic meters) - bulky items cost more to store
        unit_volume = round(np.random.uniform(0.001, 0.015), 4)
        
        # --- Tier-Specific Specialty Metrics ---
        # Short shelf-life items need specific metrics for the Planned Shortages model
        if tier == 'Short_Shelf_Life':
            # Split the base holding cost into cold storage and decay risk
            base_holding_cost = unit_cost * holding_rate
            cold_storage_cost = round(base_holding_cost * 0.6, 2)
            spoilage_rate = round(base_holding_cost * 0.4, 2)
            # Shortage cost: Assume high penalty for missing fresh food sales (customer dissatisfaction)
            shortage_cost = round(unit_cost * np.random.uniform(1.5, 3.0), 2)
        else:
            cold_storage_cost = 0.0
            spoilage_rate = 0.0
            shortage_cost = 0.0
        
        sku = f"SKU_{product_type[:3].upper()}_{str(i).zfill(4)}"
        
        data.append({
            'sku_id': sku,
            'category': product_type,
            'shelf_life_tier': tier,
            'demand': annual_demand,
            'daily_demand_std': demand_std_dev,
            'order_cost': order_cost,
            'unit_cost': unit_cost,
            'holding_rate': holding_rate,
            'cold_storage_cost': cold_storage_cost,
            'spoilage_rate': spoilage_rate,
            'shortage_cost': shortage_cost,
            'lead_time_days': lead_time_days,
            'unit_volume': unit_volume
        })

    df = pd.DataFrame(data)
    
    # Ensure the target directory exists based on the new project structure
    target_dir = os.path.join(os.path.dirname(__file__), 'raw')
    os.makedirs(target_dir, exist_ok=True)
    
    # Save to CSV
    file_path = os.path.join(target_dir, 'synthetic_fmcg_portfolio.csv')
    df.to_csv(file_path, index=False)
    
    print(f"Successfully generated {num_skus} SKUs.")
    print(f"Data saved to {file_path}")
    print("\nSample Data (First 3 Rows):")
    print(df.head(3).to_string())
    
    return df

if __name__ == "__main__":
    # When run directly, generate 300 SKUs
    generate_fmcg_portfolio(300)