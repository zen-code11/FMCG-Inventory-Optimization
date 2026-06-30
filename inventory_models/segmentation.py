"""SKU segmentation and ABC analysis."""
import pandas as pd
import numpy as np
import os
from typing import Dict

class InventorySegmenter:
    """
    Categorizes a portfolio of SKUs using ABC Analysis (Annual Spend) 
    and assigns the appropriate Operations Research model based on shelf-life tier.
    """
    
    def __init__(self, raw_data_path: str):
        if not os.path.exists(raw_data_path):
            raise FileNotFoundError(f"Cannot find data at {raw_data_path}")
        self.df = pd.read_csv(raw_data_path)

    def apply_abc_analysis(self) -> pd.DataFrame:
        """
        Classifies inventory into A, B, and C categories based on Annual Spend volume.
        A: Top 80% | B: Next 15% | C: Bottom 5%
        """
        # Calculate Annual Spend (Capital tied up in purchasing)
        self.df['annual_spend'] = self.df['demand'] * self.df['unit_cost']
        
        # Sort by highest spend first
        self.df = self.df.sort_values(by='annual_spend', ascending=False).reset_index(drop=True)
        
        # Calculate cumulative percentage of total spend
        total_spend = self.df['annual_spend'].sum()
        self.df['cum_spend_pct'] = self.df['annual_spend'].cumsum() / total_spend
        
        # Assign ABC Categories
        conditions = [
            (self.df['cum_spend_pct'] <= 0.80),
            (self.df['cum_spend_pct'] > 0.80) & (self.df['cum_spend_pct'] <= 0.95),
            (self.df['cum_spend_pct'] > 0.95)
        ]
        choices = ['A', 'B', 'C']
        self.df['abc_class'] = np.select(conditions, choices, default='C')
        
        return self.df

    def assign_inventory_models(self) -> pd.DataFrame:
        """
        Maps the assigned shelf-life tier from the data generator to the 
        specific Python inventory models we built.
        """
        # Define the policy mapping based on the case study framework
        policy_map = {
            'Long_Shelf_Life': 'QuantityDiscountEOQ',
            'Medium_Shelf_Life': 'ConstrainedMultiItemEOQ',
            'Short_Shelf_Life': 'EOQPlannedShortages',
            'In_House_Manufactured': 'EconomicProductionQuantity'
        }
        
        self.df['assigned_model'] = self.df['shelf_life_tier'].map(policy_map)
        
        # Override rules for 'C' class items (Low Spend)
        # In the real world, you don't waste complex dynamic lot-sizing algorithms on 
        # C-class items (e.g., paperclips, cheap cleaning rags). You just use basic EOQ.
        mask_c_class = self.df['abc_class'] == 'C'
        
        # If it's a C-class item AND it has a long/medium shelf life, downgrade to Basic EOQ
        mask_downgrade = mask_c_class & self.df['shelf_life_tier'].isin(['Long_Shelf_Life', 'Medium_Shelf_Life'])
        self.df.loc[mask_downgrade, 'assigned_model'] = 'Basic_EOQ'
        
        return self.df

    def process_and_save(self, output_dir: str = 'data/processed') -> pd.DataFrame:
        """
        Runs the full segmentation pipeline and saves the ready-to-simulate dataset.
        """
        self.apply_abc_analysis()
        self.assign_inventory_models()
        
        os.makedirs(output_dir, exist_ok=True)
        file_path = os.path.join(output_dir, 'segmented_fmcg_portfolio.csv')
        self.df.to_csv(file_path, index=False)
        
        return self.df

# ==========================================
# 3. Usage Example & Business Validation
# ==========================================
if __name__ == "__main__":
    # Adjust this path if you are running from a different directory level
    raw_path = 'data/raw/synthetic_fmcg_portfolio.csv'
    
    segmenter = InventorySegmenter(raw_data_path=raw_path)
    processed_df = segmenter.process_and_save(output_dir='data/processed')
    
    print("=== BUSINESS OUTPUT: ABC & SHELF-LIFE SEGMENTATION ===")
    
    # 1. ABC Analysis Summary
    print("\n--- ABC Capital Distribution ---")
    abc_summary = processed_df.groupby('abc_class').agg(
        SKU_Count=('sku_id', 'count'),
        Total_Spend=('annual_spend', 'sum')
    )
    abc_summary['Spend_Pct'] = (abc_summary['Total_Spend'] / abc_summary['Total_Spend'].sum() * 100).round(1)
    print(abc_summary)
    
    # 2. Model Assignment Summary
    print("\n--- Inventory Policy Assignment ---")
    policy_summary = processed_df['assigned_model'].value_counts().reset_index()
    policy_summary.columns = ['Assigned Target Model', 'Number of SKUs']
    print(policy_summary.to_string(index=False))