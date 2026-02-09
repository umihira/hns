import streamlit as st
import pandas as pd
import json
import os

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Vietnam Hotel Search",
    page_icon="🏨",
    layout="wide"
)

# --- 1. LOAD DATA ---
@st.cache_data # Caches data so it doesn't reload on every click
def load_data():
    file_path = 'clean_hotels_db.json'
    
    if not os.path.exists(file_path):
        st.error(f"File '{file_path}' not found! Please run the processing script first.")
        return pd.DataFrame()

    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Flatten data for easier display
    # We want one row per HOTEL, with a calculated price range
    processed_rows = []
    
    for hotel in data:
        # Calculate Price Range for the whole hotel
        prices = []
        for room in hotel.get('rooms', []):
            if room.get('min_price'): prices.append(room['min_price'])
            if room.get('max_price'): prices.append(room['max_price'])
        
        # Determine Min/Max for the hotel
        min_p = min(prices) if prices else 0
        max_p = max(prices) if prices else 0
        
        processed_rows.append({
            "Hotel Name": hotel['name'],
            "Star": hotel['star'],
            "Address": hotel['address'],
            "Province": hotel['province'],
            "Min Price": min_p,
            "Max Price": max_p,
            "Price Display": f"{min_p:,.0f} - {max_p:,.0f}" if min_p > 0 else "Contact for Price"
        })
        
    return pd.DataFrame(processed_rows)

df = load_data()

# --- 2. SIDEBAR FILTERS ---
st.sidebar.header("🔍 Search Filters")

# Filter: Province
if not df.empty:
    provinces = sorted(df['Province'].unique().tolist())
    selected_province = st.sidebar.selectbox("Select Province", ["All"] + provinces)
else:
    selected_province = "All"

# Filter: Star Rating
# Extract unique stars and sort them
if not df.empty:
    unique_stars = sorted(df['Star'].astype(str).unique().tolist())
    selected_stars = st.sidebar.multiselect("Star Rating", unique_stars, default=unique_stars)

# Filter: Price Range
min_val = 0
max_val = 10000000 # Default max 10 million
if not df.empty:
    max_val = int(df['Max Price'].max())

price_range = st.sidebar.slider(
    "Price Range (VND)",
    min_value=0,
    max_value=max_val,
    value=(0, 5000000), # Default selection 0 to 5 mil
    step=100000,
    format="%d"
)

# --- 3. FILTER LOGIC ---
if not df.empty:
    # A. Filter Province
    if selected_province != "All":
        df_filtered = df[df['Province'] == selected_province]
    else:
        df_filtered = df

    # B. Filter Stars
    df_filtered = df_filtered[df_filtered['Star'].astype(str).isin(selected_stars)]

    # C. Filter Price
    # Logic: Show hotel if its price range OVERLAPS with user's selection
    # (User Min <= Hotel Max) AND (User Max >= Hotel Min)
    user_min, user_max = price_range
    df_filtered = df_filtered[
        (df_filtered['Max Price'] >= user_min) & 
        (df_filtered['Min Price'] <= user_max) &
        (df_filtered['Min Price'] > 0) # Exclude hotels with no price data
    ]

    # --- 4. DISPLAY RESULTS ---
    st.title(f"🏨 Hotels in {selected_province if selected_province != 'All' else 'Vietnam'}")
    st.write(f"Found **{len(df_filtered)}** hotels matching your criteria.")

    # Custom Column Configuration for prettier display
    st.dataframe(
        df_filtered[[
            "Hotel Name", 
            "Star", 
            "Address", 
            "Price Display"
        ]],
        column_config={
            "Hotel Name": st.column_config.TextColumn("Hotel Name", width="medium"),
            "Star": st.column_config.TextColumn("Star", width="small"),
            "Address": st.column_config.TextColumn("Address", width="large"),
            "Price Display": st.column_config.TextColumn("Price Range (VND)", width="medium"),
        },
        hide_index=True,
        width="stretch"
    )
    
else:
    st.warning("No data found. Please run the Python processing script to generate 'clean_hotels_db.json'.")

# --- 5. FOOTER ---
st.markdown("---")
st.caption("Data source: Local Excel Files | Built with Streamlit")