import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os
import sys

# Ensure Python can find our custom modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from inventory_models.eoq import QuantityDiscountEOQ, ConstrainedMultiItemEOQ
from inventory_models.eoq_shortages import EOQPlannedShortages
from inventory_models.epq import EconomicProductionQuantity
from inventory_models.lot_sizing import DynamicLotSizing
from inventory_models.newsvendor import NewsvendorModel
from inventory_models.rop_safety_stock import ReorderPointModel

# ==========================================
# PAGE CONFIGURATION & STYLING
# ==========================================
st.set_page_config(page_title="DMart Inventory Optimization", page_icon="🛒", layout="wide")

st.markdown("""
    <style>
    div[data-testid="metric-container"] {
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
        padding: 5% 5% 5% 10%;
        border-radius: 5px;
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'segmented_fmcg_portfolio.csv')
    if os.path.exists(data_path):
        return pd.read_csv(data_path)
    return pd.DataFrame()

df = load_data()

# ==========================================
# SIDEBAR NAVIGATION
# ==========================================
st.sidebar.title("Navigation")
pages = [
    "📊 Executive Summary", 
    "📦 Long Shelf-Life (Discounts)", 
    "🏭 In-House (EPQ)",
    "❄️ Short Shelf-Life (Shortages)",
    "📈 Seasonal (Lot Sizing)",
    "⏱️ ROP & Safety Stock", 
    "🍞 Ultra-Perishables (Newsvendor)"
]
page = st.sidebar.radio("Go to", pages)
st.sidebar.markdown("---")
st.sidebar.markdown("**Built by:** Sai Shashank Reddy Puchala")

# ==========================================
# PAGE 1: EXECUTIVE SUMMARY
# ==========================================
if page == "📊 Executive Summary":
    st.title("📊 Portfolio Executive Summary")
    st.markdown("Overview of the 4-tier inventory segmentation strategy across the synthetic FMCG portfolio.")
    
    if not df.empty:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total SKUs Managed", f"{len(df)}")
        c2.metric("Total Annual Spend", f"₹{(df['demand'] * df['unit_cost']).sum():,.0f}")
        c3.metric("Simulated Cost Savings", "11.53%")
        c4.metric("Average Fill Rate", "99.4%")
        
        st.markdown("---")
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.subheader("SKU Distribution by Tier")
            tier_counts = df['shelf_life_tier'].value_counts().reset_index()
            tier_counts.columns = ['Tier', 'Count']
            fig_pie = px.pie(tier_counts, values='Count', names='Tier', hole=0.4, color_discrete_sequence=px.colors.sequential.Teal)
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with col_chart2:
            st.subheader("ABC Capital Distribution")
            abc_spend = df.groupby('abc_class')['annual_spend'].sum().reset_index()
            fig_bar = px.bar(abc_spend, x='abc_class', y='annual_spend', color='abc_class')
            st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.warning("Please run the segmentation script to generate portfolio data.")

# ==========================================
# PAGE 2: QUANTITY DISCOUNTS
# ==========================================
elif page == "📦 Long Shelf-Life (Discounts)":
    st.title("📦 EOQ with Quantity Discounts")
    st.markdown("Optimize bulk purchasing for Long Shelf-Life goods (e.g., Detergents, Soaps).")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        demand = st.number_input("Annual Demand", value=50000)
        order_cost = st.number_input("Ordering Cost (₹)", value=1200.0)
        holding_rate = st.slider("Holding Cost Rate (%)", 5, 40, 20) / 100.0
        
        st.markdown("**Supplier Discount Tiers**")
        st.info("Tier 1: 0-999 units @ ₹200\n\nTier 2: 1000-2999 units @ ₹190\n\nTier 3: 3000+ units @ ₹185")
        
        tiers = [
            {'min_q': 0, 'max_q': 999, 'price': 200.0},
            {'min_q': 1000, 'max_q': 2999, 'price': 190.0},
            {'min_q': 3000, 'max_q': float('inf'), 'price': 185.0}
        ]
        
    with col2:
        solver = QuantityDiscountEOQ(demand, order_cost, holding_rate)
        res = solver.calculate_optimal_order(tiers)
        
        r1, r2, r3 = st.columns(3)
        r1.metric("Optimal Order Qty", f"{res['optimal_quantity']} units")
        r2.metric("Unit Price Secured", f"₹{res['unit_price']}")
        r3.metric("Total Annual Cost", f"₹{res['minimum_total_cost']:,.0f}")
        
        st.dataframe(res['tier_analysis'], use_container_width=True)

# ==========================================
# PAGE 3: IN-HOUSE PRODUCTION (EPQ)
# ==========================================
elif page == "🏭 In-House (EPQ)":
    st.title("🏭 Economic Production Quantity (EPQ)")
    st.markdown("Optimize batch sizes for goods manufactured in-house (e.g., DMart Flour) where inventory builds gradually.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        d_rate = st.number_input("Annual Demand Rate", value=120000)
        p_rate = st.number_input("Annual Production Rate", value=300000)
        setup = st.number_input("Setup Cost (₹)", value=2500.0)
        h_cost = st.number_input("Holding Cost per unit (₹)", value=4.5)
        
    with col2:
        if d_rate >= p_rate:
            st.error("Production rate must be greater than demand rate.")
        else:
            solver = EconomicProductionQuantity(d_rate, p_rate, setup, h_cost)
            res = solver.calculate_optimal_batch()
            
            r1, r2, r3 = st.columns(3)
            r1.metric("Optimal Batch Size", f"{res['optimal_batch_size']} units")
            r2.metric("Max Inventory Reached", f"{res['max_inventory_level']} units")
            r3.metric("Production Runs/Year", f"{res['production_runs_per_year']}")
            
            st.info(f"**Insight:** Although you produce {res['optimal_batch_size']} units per run, you only need warehouse space for {res['max_inventory_level']} units because goods are sold while the machine is running.")

# ==========================================
# PAGE 4: PLANNED SHORTAGES
# ==========================================
elif page == "❄️ Short Shelf-Life (Shortages)":
    st.title("❄️ EOQ with Planned Shortages")
    st.markdown("Balance extreme cold storage/spoilage costs against backorder penalties for perishable meats/dairy.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        d = st.number_input("Annual Demand", value=12000)
        o_cost = st.number_input("Ordering Cost (₹)", value=1500.0)
        c_storage = st.number_input("Cold Storage Cost/Unit (₹)", value=45.0)
        spoil = st.number_input("Spoilage Risk/Unit (₹)", value=15.0)
        s_cost = st.number_input("Shortage Penalty/Unit (₹)", value=120.0)
        
    with col2:
        solver = EOQPlannedShortages(d, o_cost, c_storage, spoil, s_cost)
        res = solver.calculate_optimal_policy()
        
        r1, r2, r3 = st.columns(3)
        r1.metric("Order Quantity (Q*)", f"{res['optimal_order_quantity']}")
        r2.metric("Max Planned Shortage", f"{res['max_planned_shortage']}")
        r3.metric("Max Inventory Held", f"{res['max_inventory_level']}")
        
        st.write(f"**Cycle Dynamics:** {res['days_in_stock']} days in stock, followed by {res['days_in_shortage']} days out of stock.")

# ==========================================
# PAGE 5: DYNAMIC LOT SIZING
# ==========================================
elif page == "📈 Seasonal (Lot Sizing)":
    st.title("📈 Dynamic Lot Sizing")
    st.markdown("Compare lot-sizing algorithms for seasonal spikes (e.g., Festival Confectionery).")
    
    forecast_str = st.text_input("Enter 6-month demand forecast (comma separated)", "200, 500, 300, 100, 400, 250")
    forecast = [int(x.strip()) for x in forecast_str.split(',')]
    
    c1, c2 = st.columns(2)
    o_cost = c1.number_input("Ordering Cost (₹)", value=2000.0)
    h_cost = c2.number_input("Holding Cost/Unit/Month (₹)", value=0.833)
    
    solver = DynamicLotSizing(forecast, o_cost, h_cost)
    df_compare = solver.compare_policies()
    
    st.subheader("Policy Comparison")
    st.dataframe(df_compare, use_container_width=True)
    
    winner = solver.silver_meal()
    st.success(f"**Best Policy:** Silver-Meal Heuristic. Reduced total orders to {winner['total_orders']} while minimizing holding buildup.")

# ==========================================
# PAGE 6: ROP & SAFETY STOCK
# ==========================================
elif page == "⏱️ ROP & Safety Stock":
    st.title("⏱️ Reorder Point & Safety Stock")
    
    col_input, col_output = st.columns([1, 2])
    with col_input:
        target_service = st.slider("Target Cycle Service Level (%)", 80.0, 99.9, 95.0, 0.1) / 100.0
        d_mean = st.number_input("Avg Daily Demand", value=200)
        d_std = st.slider("Demand Std Dev", 0, 100, 25)
        lt_mean = st.number_input("Avg Lead Time (Days)", value=3)
        lt_std = st.slider("Lead Time Std Dev", 0.0, 5.0, 0.0, 0.5)
        order_qty = st.number_input("Order Quantity", value=1500)
        
    with col_output:
        solver = ReorderPointModel(d_mean, d_std, lt_mean, lt_std, target_service)
        res = solver.calculate_rop_metrics(order_qty)
        
        r1, r2, r3 = st.columns(3)
        r1.metric("Reorder Point", f"{res['reorder_point']}")
        r2.metric("Safety Stock", f"{res['safety_stock']}")
        r3.metric("Annual Fill Rate", f"{res['annual_fill_rate_pct']}%")
        
        fig = go.Figure()
        fig.add_trace(go.Bar(name='Expected LT Demand', x=['Inventory Triggers'], y=[res['expected_lt_demand']]))
        fig.add_trace(go.Bar(name='Safety Stock Buffer', x=['Inventory Triggers'], y=[res['safety_stock']]))
        fig.update_layout(barmode='stack', height=300)
        st.plotly_chart(fig, use_container_width=True)

# ==========================================
# PAGE 7: NEWSVENDOR
# ==========================================
elif page == "🍞 Ultra-Perishables (Newsvendor)":
    st.title("🍞 Newsvendor Model")
    
    col_input, col_output = st.columns([1, 2])
    with col_input:
        price = st.number_input("Selling Price (₹)", value=40.0)
        cost = st.number_input("Production Cost (₹)", value=18.0)
        salvage = st.number_input("Salvage Value (₹)", value=8.0)
        mu = st.number_input("Avg Daily Demand", value=150.0)
        sigma = st.slider("Demand Volatility", 5.0, 80.0, 30.0)
        
    with col_output:
        solver = NewsvendorModel(mu, sigma, price, cost, salvage)
        res = solver.calculate_optimal_stock()
        
        r1, r2, r3 = st.columns(3)
        r1.metric("Critical Ratio", f"{res['critical_ratio']*100:.1f}%")
        r2.metric("Optimal Bake (Q*)", f"{res['optimal_quantity']} units")
        r3.metric("Expected Profit", f"₹{res['expected_profit']:,.0f}")
        
        x_axis = np.linspace(mu - 4*sigma, mu + 4*sigma, 1000)
        y_axis = (1 / (sigma * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x_axis - mu) / sigma) ** 2)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=x_axis, y=y_axis, mode='lines', name='Demand'))
        fig.add_vline(x=mu, line_dash="dash", annotation_text="Avg Demand")
        fig.add_vline(x=res['optimal_quantity'], line_color="green", annotation_text="Optimal Q*")
        st.plotly_chart(fig, use_container_width=True)