
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

st.set_page_config(
    page_title="Customer Orders Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------
# Helpers
# -----------------------------
DEFAULT_CUSTOMERS = "customers.csv"
DEFAULT_ORDERS = "orders.csv"

@st.cache_data(show_spinner=False)
def load_csv(uploaded_file, fallback_path):
    if uploaded_file is not None:
        return pd.read_csv(uploaded_file)
    return pd.read_csv(fallback_path)

def find_category_column(df):
    candidates = [
        "Category",
        "Product Category",
        "category",
        "product_category",
        "Segment",   # fallback if no true category exists
    ]
    for col in candidates:
        if col in df.columns:
            return col
    return None

@st.cache_data(show_spinner=False)
def prepare_data(customers_df, orders_df):
    customers = customers_df.copy()
    orders = orders_df.copy()

    customers.columns = [c.strip() for c in customers.columns]
    orders.columns = [c.strip() for c in orders.columns]

    if "Customer ID" in customers.columns:
        customers["Customer ID"] = customers["Customer ID"].astype(str).str.strip()
    if "Customer ID" in orders.columns:
        orders["Customer ID"] = orders["Customer ID"].astype(str).str.strip()

    # Parse common order date fields
    for col in ["Order Date", "Ship Date", "Date"]:
        if col in orders.columns:
            orders[col] = pd.to_datetime(orders[col], errors="coerce")

    # Numeric cleanup
    for col in ["Sales", "Profit", "Discount", "Quantity"]:
        if col in orders.columns:
            orders[col] = pd.to_numeric(orders[col], errors="coerce")

    # Deduplicate customers to one row per Customer ID
    if "Customer ID" in customers.columns:
        customers_dedup = customers.drop_duplicates(subset=["Customer ID"], keep="first").copy()
    else:
        customers_dedup = customers.copy()

    # Merge
    if "Customer ID" in customers_dedup.columns and "Customer ID" in orders.columns:
        merged = orders.merge(
            customers_dedup,
            on="Customer ID",
            how="left",
            suffixes=("", "_customer"),
            indicator=True,
        )
    else:
        merged = orders.copy()
        merged["_merge"] = "left_only"

    # Standardized analysis columns
    date_col = "Order Date" if "Order Date" in merged.columns else ("Date" if "Date" in merged.columns else None)
    if date_col:
        merged["Analysis Date"] = merged[date_col]
        merged["Year-Month"] = merged["Analysis Date"].dt.to_period("M").astype(str)

    category_col = find_category_column(merged)
    if category_col:
        merged["Dashboard Category"] = merged[category_col].astype(str)

    if "Region" in merged.columns:
        merged["Region"] = merged["Region"].astype(str)

    return merged, date_col, category_col

def safe_currency(x):
    if pd.isna(x):
        return "—"
    return f"${x:,.0f}"

def safe_pct(x):
    if pd.isna(x):
        return "—"
    return f"{x:.1%}"

# -----------------------------
# Load data
# -----------------------------
st.title("📊 Customer Orders Dashboard")
st.caption("Streamlit app with Plotly charts and sidebar filters for region, category, and date range.")

with st.sidebar:
    st.header("Data")
    uploaded_customers = st.file_uploader("Upload customers.csv", type=["csv"])
    uploaded_orders = st.file_uploader("Upload orders.csv", type=["csv"])

try:
    customers_df = load_csv(uploaded_customers, DEFAULT_CUSTOMERS)
    orders_df = load_csv(uploaded_orders, DEFAULT_ORDERS)
except FileNotFoundError:
    st.error("Could not find customers.csv and orders.csv. Please upload both files in the sidebar.")
    st.stop()

merged, date_col, category_col = prepare_data(customers_df, orders_df)

# -----------------------------
# Sidebar filters
# -----------------------------
with st.sidebar:
    st.header("Filters")

    # Region filter
    if "Region" in merged.columns:
        region_options = sorted(merged["Region"].dropna().unique().tolist())
        selected_regions = st.multiselect("Region", region_options, default=region_options)
    else:
        selected_regions = None
        st.info("No Region column found.")

    # Category filter
    if category_col:
        category_options = sorted(merged["Dashboard Category"].dropna().unique().tolist())
        selected_categories = st.multiselect(
            f"Category ({category_col})",
            category_options,
            default=category_options
        )
    else:
        selected_categories = None
        st.info("No category-like column found. If you add a Category column, it will appear here automatically.")

    # Date filter
    if date_col:
        min_date = merged["Analysis Date"].min()
        max_date = merged["Analysis Date"].max()

        if pd.notna(min_date) and pd.notna(max_date):
            selected_dates = st.date_input(
                "Date range",
                value=(min_date.date(), max_date.date()),
                min_value=min_date.date(),
                max_value=max_date.date(),
            )
            if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
                start_date = pd.Timestamp(selected_dates[0])
                end_date = pd.Timestamp(selected_dates[1])
            else:
                start_date = min_date
                end_date = max_date
        else:
            start_date = None
            end_date = None
            st.info("Date column exists but could not be parsed.")
    else:
        start_date = None
        end_date = None
        st.info("No date column found.")

# Apply filters
filtered = merged.copy()

if selected_regions is not None and "Region" in filtered.columns:
    filtered = filtered[filtered["Region"].isin(selected_regions)]

if selected_categories is not None and "Dashboard Category" in filtered.columns:
    filtered = filtered[filtered["Dashboard Category"].isin(selected_categories)]

if start_date is not None and end_date is not None and "Analysis Date" in filtered.columns:
    filtered = filtered[
        (filtered["Analysis Date"] >= start_date) &
        (filtered["Analysis Date"] <= end_date)
    ]

if filtered.empty:
    st.warning("No records match the current filters.")
    st.stop()

# -----------------------------
# KPIs
# -----------------------------
sales_total = filtered["Sales"].sum() if "Sales" in filtered.columns else np.nan
profit_total = filtered["Profit"].sum() if "Profit" in filtered.columns else np.nan
orders_total = filtered["Order ID"].nunique() if "Order ID" in filtered.columns else len(filtered)
customers_total = filtered["Customer ID"].nunique() if "Customer ID" in filtered.columns else np.nan
profit_margin = profit_total / sales_total if pd.notna(sales_total) and sales_total != 0 else np.nan

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sales", safe_currency(sales_total))
c2.metric("Profit", safe_currency(profit_total))
c3.metric("Orders", f"{orders_total:,}")
c4.metric("Customers", f"{customers_total:,}" if pd.notna(customers_total) else "—")

st.markdown("---")

# -----------------------------
# Charts
# -----------------------------
row1_col1, row1_col2 = st.columns(2)

with row1_col1:
    st.subheader("Sales Trend")
    if "Year-Month" in filtered.columns and "Sales" in filtered.columns:
        monthly = (
            filtered.groupby("Year-Month", as_index=False)["Sales"]
            .sum()
            .sort_values("Year-Month")
        )
        fig = px.line(
            monthly,
            x="Year-Month",
            y="Sales",
            markers=True,
            title="Monthly Sales"
        )
        fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Need a date column and Sales column to draw the trend.")

with row1_col2:
    st.subheader("Sales by Region")
    if "Region" in filtered.columns and "Sales" in filtered.columns:
        region_sales = (
            filtered.groupby("Region", as_index=False)["Sales"]
            .sum()
            .sort_values("Sales", ascending=False)
        )
        fig = px.bar(
            region_sales,
            x="Region",
            y="Sales",
            title="Sales by Region"
        )
        fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Need Region and Sales columns.")

row2_col1, row2_col2 = st.columns(2)

with row2_col1:
    st.subheader("Sales by Category")
    if "Dashboard Category" in filtered.columns and "Sales" in filtered.columns:
        cat_sales = (
            filtered.groupby("Dashboard Category", as_index=False)["Sales"]
            .sum()
            .sort_values("Sales", ascending=False)
        )
        fig = px.bar(
            cat_sales,
            x="Dashboard Category",
            y="Sales",
            title=f"Sales by {category_col}",
        )
        fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No category-like column available.")

with row2_col2:
    st.subheader("Profit vs Discount")
    if {"Profit", "Discount", "Sales"}.issubset(filtered.columns):
        plot_df = filtered.dropna(subset=["Profit", "Discount", "Sales"]).copy()
        fig = px.scatter(
            plot_df,
            x="Discount",
            y="Profit",
            size="Sales",
            hover_data=["Order ID", "Customer ID"] if {"Order ID", "Customer ID"}.issubset(plot_df.columns) else None,
            title="Profit vs Discount"
        )
        fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Need Profit, Discount, and Sales columns.")

# -----------------------------
# Detail tables
# -----------------------------
st.markdown("---")
tab1, tab2, tab3 = st.tabs(["Filtered Data", "Summary Tables", "Data Quality"])

with tab1:
    st.subheader("Filtered Records")
    st.dataframe(filtered, use_container_width=True, hide_index=True)

with tab2:
    left, right = st.columns(2)

    with left:
        st.subheader("Top Customers by Sales")
        if {"Customer ID", "Sales"}.issubset(filtered.columns):
            top_customers = (
                filtered.groupby("Customer ID", as_index=False)
                .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum") if "Profit" in filtered.columns else ("Sales", "size"))
                .sort_values("Sales", ascending=False)
                .head(15)
            )
            st.dataframe(top_customers, use_container_width=True, hide_index=True)

    with right:
        st.subheader("Region Summary")
        if "Region" in filtered.columns:
            region_summary = (
                filtered.groupby("Region", as_index=False)
                .agg(
                    Sales=("Sales", "sum") if "Sales" in filtered.columns else ("Region", "size"),
                    Profit=("Profit", "sum") if "Profit" in filtered.columns else ("Region", "size"),
                    Orders=("Order ID", "nunique") if "Order ID" in filtered.columns else ("Region", "size"),
                )
                .sort_values("Sales", ascending=False)
            )
            st.dataframe(region_summary, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Merge Quality")
    if "_merge" in merged.columns:
        unmatched = merged[merged["_merge"] != "both"]
        st.write(f"Orders without a matching customer record: **{len(unmatched):,}**")
        if not unmatched.empty:
            st.dataframe(unmatched, use_container_width=True, hide_index=True)
    else:
        st.info("Merge indicator not available.")

    if "Customer ID" in customers_df.columns:
        dup_count = customers_df["Customer ID"].duplicated().sum()
        st.write(f"Duplicate customer rows in customers.csv by Customer ID: **{dup_count:,}**")

# -----------------------------
# Downloads
# -----------------------------
st.markdown("---")
st.download_button(
    "Download filtered dataset as CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="filtered_dashboard_data.csv",
    mime="text/csv",
)
