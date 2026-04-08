# Customer Orders Streamlit Dashboard

A production-ready Streamlit dashboard for analyzing customer and order data with Plotly charts and sidebar filters.

## Files

- `streamlit_plotly_dashboard.py` — main Streamlit app
- `requirements.txt` — Python dependencies
- `customers.csv` — customer dataset
- `orders.csv` — orders dataset

## Features

- Upload your own `customers.csv` and `orders.csv` from the sidebar
- Merge customer and order data on `Customer ID`
- Sidebar filters for:
  - Region
  - Category
  - Date range
- KPI cards for:
  - Sales
  - Profit
  - Orders
  - Customers
- Plotly charts for:
  - Sales trend over time
  - Sales by region
  - Sales by category
  - Profit vs. discount
- Summary tables and data quality checks
- Export filtered data as CSV

## Expected data structure

### customers.csv
The app expects a customer identifier column:

- `Customer ID`

Common customer columns that work well with the app:

- `Segment`
- `Country`
- `City`
- `State`
- `Postal Code`
- `Region`

### orders.csv
The app expects:

- `Customer ID`

Useful order columns include:

- `Order ID`
- `Order Date`
- `Ship Date`
- `Sales`
- `Profit`
- `Discount`
- `Quantity`

### Category column
The app supports a category filter if your data includes one of these columns:

- `Category`
- `Product Category`
- `category`
- `product_category`

If none of those exist, the app falls back to `Segment` when available.

## Installation

Create and activate a virtual environment if desired, then install dependencies:

```bash
pip install -r requirements.txt
```

## Run the app

```bash
streamlit run streamlit_plotly_dashboard.py
```

Then open the local URL shown in your terminal.

## Using the app

1. Start the app.
2. Upload `customers.csv` and `orders.csv` in the sidebar, or place them in the same folder as the app.
3. Adjust the sidebar filters for region, category, and date range.
4. Explore charts, tables, and data quality checks.
5. Export the filtered data if needed.

## Notes about your current data

- The app merges on `Customer ID`.
- The customer file may contain repeated customer IDs.
- The app deduplicates the customer table by keeping the first occurrence of each `Customer ID` before merging.
- If your orders file does not contain a true category column, the dashboard will use a fallback when possible.

## Output

The app provides:

- Interactive dashboard views
- Merge-quality checks
- Filtered tables
- Downloadable filtered CSV output

## Troubleshooting

### App cannot find CSV files
Upload both files in the sidebar, or place `customers.csv` and `orders.csv` in the same folder as the app script.

### No chart appears for date trend
Make sure your orders file contains a parseable date column such as `Order Date`.

### No category filter appears
Add a category column such as `Category` to your orders data.

## License

For your personal or project use.
