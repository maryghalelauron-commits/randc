# ============================================================
# CS103 DELIVERABLE 3 - INTERACTIVE OPPORTUNITY DASHBOARD
# Google Colab | Plotly + Dash
# Uses the cleaned CSV uploaded for this activity.
# ============================================================

import pandas as pd
import numpy as np
import os
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output

# 1. LOAD DATA
# Load the CSV stored in the same GitHub repository folder as app.py.
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "Opportunity_Data_Cleaned.csv"
df = pd.read_csv(CSV_PATH)

# Keep one row per unique opportunity ID (the uploaded data has unique IDs).
df = df.drop_duplicates(subset="opportunity_id").copy()

# 2. PREPARE FIELDS
df["created_date"] = pd.to_datetime(
    df["created_at_approx"].astype(str).str.strip(),
    errors="coerce"
)
df["year"] = df["created_date"].dt.year
df["category"] = df["category"].fillna("Unspecified").astype(str).str.strip()
df["currency_type"] = df["currency_type"].fillna("Not specified").astype(str).str.upper()
df["microscholarship"] = pd.to_numeric(df["microscholarship"], errors="coerce")
df["duration"] = pd.to_numeric(df["duration"], errors="coerce")
df["is_auto_approve"] = df["is_auto_approve"].map(
    {True: True, False: False, "True": True, "False": False, 1: True, 0: False}
)

# Standardize duration into days for fair comparison across units.
duration_to_days = {
    "minute": 1 / 1440,
    "hour": 1 / 24,
    "day": 1,
    "week": 7,
    "month": 30.4375,
    "year": 365.25
}
df["duration_type"] = df["duration_type"].astype(str).str.lower().str.strip()
df["duration_days"] = df["duration"] * df["duration_type"].map(duration_to_days)

# Delivery classification: only the two requested remote modes count as virtual/remote.
location_clean = df["location"].fillna("").astype(str).str.strip().str.lower()
df["delivery_mode"] = np.select(
    [
        location_clean.eq("virtual"),
        location_clean.eq("work from home"),
        location_clean.eq("")
    ],
    ["Virtual", "Work From Home", "Not specified"],
    default="Other / On-site or other"
)

# 3. DATASET CHECK
print("Rows after unique opportunity ID check:", len(df))
print("Unique opportunity IDs:", df["opportunity_id"].nunique())
print("Categories:", sorted(df["category"].unique()))
print("Created-date range:", df["created_date"].min(), "to", df["created_date"].max())
print("Currency types:", sorted(df["currency_type"].unique()))

# 4. DASHBOARD
app = Dash(__name__)
app.title = "Opportunity Prioritization Dashboard"

categories = sorted(df["category"].dropna().unique())
currencies = sorted(df["currency_type"].dropna().unique())
date_min = df["created_date"].min()
date_max = df["created_date"].max()

app.layout = html.Div(
    style={"fontFamily": "Arial", "backgroundColor": "#f5f6fa",
           "padding": "22px", "color": "#172554"},
    children=[
        html.H1(
            "Opportunity Prioritization Dashboard",
            style={"textAlign": "center", "color": "#191970", "marginBottom": "6px"}
        ),
        html.H3(
            "Which opportunity categories should the platform prioritize, based on growth, "
            "delivery mode, approval effort, duration, and scholarship support?",
            style={"textAlign": "center", "fontWeight": "normal", "fontSize": "18px"}
        ),
        html.P(
            "Explore opportunity trends and characteristics using the filters below.",
            style={"textAlign": "center", "color": "#555"}
        ),

        # FILTERS
        html.Div(style={
            "display": "grid", "gridTemplateColumns": "repeat(4, minmax(180px, 1fr))",
            "gap": "14px", "backgroundColor": "white", "padding": "16px",
            "borderRadius": "10px", "marginBottom": "14px"
        }, children=[
            html.Div([
                html.Label("Category filter"),
                dcc.Dropdown(
                    id="category-filter",
                    options=[{"label": c, "value": c} for c in categories],
                    value=categories, multi=True, placeholder="Select categories"
                )
            ]),
            html.Div([
                html.Label("Created date range"),
                dcc.DatePickerRange(
                    id="date-filter",
                    min_date_allowed=date_min.date(),
                    max_date_allowed=date_max.date(),
                    start_date=None,
                    end_date=None,
                    display_format="YYYY-MM"
                )
            ]),
            html.Div([
                html.Label("Delivery mode filter"),
                dcc.Dropdown(
                    id="delivery-filter",
                    options=[{"label": x, "value": x} for x in
                             ["Virtual", "Work From Home", "Not specified", "Other / On-site or other"]],
                    value=["Virtual", "Work From Home", "Not specified", "Other / On-site or other"],
                    multi=True
                )
            ]),
            html.Div([
                html.Label("Scholarship currency"),
                dcc.Dropdown(
                    id="currency-filter",
                    options=[{"label": c, "value": c} for c in currencies],
                    value="USD",
                    clearable=False
                )
            ])
        ]),
        html.Div(id="active-filters", style={
            "backgroundColor": "#e8eaf6", "padding": "10px 14px",
            "borderRadius": "8px", "marginBottom": "14px", "fontWeight": "bold"
        }),

        # KPI CARDS
        html.Div(id="kpi-cards", style={
            "display": "grid", "gridTemplateColumns": "repeat(3, minmax(180px, 1fr))",
            "gap": "14px", "marginBottom": "16px"
        }),

        # CHARTS
        html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(2, minmax(300px, 1fr))",
                        "gap": "16px"}, children=[
            html.Div([dcc.Graph(id="yearly-chart")], style={"backgroundColor": "white", "padding": "8px", "borderRadius": "10px"}),
            html.Div([dcc.Graph(id="delivery-chart")], style={"backgroundColor": "white", "padding": "8px", "borderRadius": "10px"}),
            html.Div([dcc.Graph(id="duration-chart")], style={"backgroundColor": "white", "padding": "8px", "borderRadius": "10px"}),
            html.Div([dcc.Graph(id="approval-chart")], style={"backgroundColor": "white", "padding": "8px", "borderRadius": "10px"}),
            html.Div([dcc.Graph(id="scholarship-dist-chart")], style={"backgroundColor": "white", "padding": "8px", "borderRadius": "10px"}),
            html.Div([dcc.Graph(id="scholarship-category-chart")], style={"backgroundColor": "white", "padding": "8px", "borderRadius": "10px"})
        ]),
        html.P(
            "Data notes: 2026 is partial through the latest date in the dataset. Duration is converted "
            "to days for comparison. Scholarship amounts are not converted between currencies; use the "
            "currency filter before interpreting the median or category totals. Missing values are excluded "
            "from the relevant chart calculations.",
            style={"fontSize": "13px", "color": "#555", "marginTop": "18px"}
        )
    ]
)

def empty_figure(title, message="No records match the selected filters."):
    fig = go.Figure()
    fig.update_layout(title=title, annotations=[{
        "text": message, "xref": "paper", "yref": "paper",
        "x": 0.5, "y": 0.5, "showarrow": False
    }], template="plotly_white")
    return fig

@app.callback(
    Output("active-filters", "children"),
    Output("kpi-cards", "children"),
    Output("yearly-chart", "figure"),
    Output("delivery-chart", "figure"),
    Output("duration-chart", "figure"),
    Output("approval-chart", "figure"),
    Output("scholarship-dist-chart", "figure"),
    Output("scholarship-category-chart", "figure"),
    Input("category-filter", "value"),
    Input("date-filter", "start_date"),
    Input("date-filter", "end_date"),
    Input("delivery-filter", "value"),
    Input("currency-filter", "value")
)
def update_dashboard(selected_categories, start_date, end_date, selected_delivery, selected_currency):
    filtered = df.copy()

    if selected_categories:
        filtered = filtered[filtered["category"].isin(selected_categories)]
    else:
        filtered = filtered.iloc[0:0]

    if start_date:
        filtered = filtered[filtered["created_date"] >= pd.to_datetime(start_date)]
    if end_date:
        filtered = filtered[filtered["created_date"] <= pd.to_datetime(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)]

    if selected_delivery:
        filtered = filtered[filtered["delivery_mode"].isin(selected_delivery)]
    else:
        filtered = filtered.iloc[0:0]

    currency_data = filtered[filtered["currency_type"] == selected_currency] if selected_currency else filtered.iloc[0:0]

    active_text = (
        f"Active filters — Categories: {', '.join(selected_categories) if selected_categories else 'None'} | "
        f"Created: {start_date or 'Any'} to {end_date or 'Any'} | "
        f"Delivery: {', '.join(selected_delivery) if selected_delivery else 'None'} | "
        f"Scholarship currency: {selected_currency or 'None'}"
    )

    total_unique = filtered["opportunity_id"].nunique()
    median_scholarship = currency_data["microscholarship"].median()
    auto_known = filtered["is_auto_approve"].dropna()
    auto_rate = (auto_known.mean() * 100) if len(auto_known) else np.nan

    def kpi(title, value, unit):
        return html.Div([
            html.Div(title, style={"fontSize": "14px", "color": "#555"}),
            html.Div(value, style={"fontSize": "27px", "fontWeight": "bold", "color": "#191970", "marginTop": "5px"}),
            html.Div(unit, style={"fontSize": "12px", "color": "#777"})
        ], style={"backgroundColor": "white", "padding": "17px", "borderRadius": "10px",
                  "boxShadow": "0 1px 4px #ddd"})

    kpis = [
        kpi("Total unique opportunities", f"{total_unique:,}", "opportunities"),
        kpi("Median scholarship amount", f"{median_scholarship:,.2f}" if pd.notna(median_scholarship) else "N/A",
            f"{selected_currency or 'Selected currency'} per opportunity; numeric records only"),
        kpi("Auto-approval rate", f"{auto_rate:.1f}%" if pd.notna(auto_rate) else "N/A",
            "percent of records with a known approval setting")
    ]

    # 1. Yearly trend (overall and category breakdown)
    yearly = filtered.dropna(subset=["year"]).groupby(["year", "category"]).size().reset_index(name="Opportunities")
    if not yearly.empty:
        yearly["year"] = yearly["year"].astype(int).astype(str)
        fig_year = px.line(yearly, x="year", y="Opportunities", color="category", markers=True,
                           title="1. Opportunities Created per Year by Category")
        fig_year.update_layout(template="plotly_white", xaxis_title="Created year", yaxis_title="Number of opportunities")
    else:
        fig_year = empty_figure("1. Opportunities Created per Year by Category")

    # 2. Delivery mode: counts by category and mode
    delivery = filtered.groupby(["category", "delivery_mode"]).size().reset_index(name="Opportunities")
    if not delivery.empty:
        fig_delivery = px.bar(delivery, x="category", y="Opportunities", color="delivery_mode",
                              barmode="stack", title="2. Delivery Mode by Category")
        fig_delivery.update_layout(template="plotly_white", xaxis_title="Opportunity category", yaxis_title="Number of opportunities")
    else:
        fig_delivery = empty_figure("2. Delivery Mode by Category")

    # 3. Duration spread, standardized to days
    duration = filtered.dropna(subset=["duration_days"])
    duration = duration[duration["duration_days"] >= 0]
    if not duration.empty:
        fig_duration = px.box(duration, x="category", y="duration_days", points="outliers",
                               title="3. Opportunity Duration by Category")
        fig_duration.update_layout(template="plotly_white", xaxis_title="Opportunity category", yaxis_title="Duration (days)")
    else:
        fig_duration = empty_figure("3. Opportunity Duration by Category")

    # 4. Auto-approval rate by category; unknown settings are excluded from denominator.
    approval = filtered.dropna(subset=["is_auto_approve"]).groupby("category")["is_auto_approve"].agg(["mean", "count"]).reset_index()
    if not approval.empty:
        approval["Approval rate (%)"] = approval["mean"] * 100
        fig_approval = px.bar(approval.sort_values("Approval rate (%)"), x="Approval rate (%)", y="category",
                              orientation="h", text="Approval rate (%)",
                              hover_data={"count": True, "mean": False},
                              title="4. Auto-Approval Rate by Category")
        fig_approval.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_approval.update_layout(template="plotly_white", xaxis_title="Auto-approval rate (%)", yaxis_title="Opportunity category")
    else:
        fig_approval = empty_figure("4. Auto-Approval Rate by Category")

    # 5. Scholarship amount distribution for the selected currency.
    scholarship = currency_data.dropna(subset=["microscholarship"])
    scholarship = scholarship[scholarship["microscholarship"] >= 0]
    if not scholarship.empty:
        fig_scholar = px.histogram(scholarship, x="microscholarship", nbins=40,
                                   title=f"5. Scholarship Amount Distribution ({selected_currency})")
        fig_scholar.update_layout(template="plotly_white", xaxis_title=f"Scholarship amount ({selected_currency})",
                                  yaxis_title="Number of opportunities")
    else:
        fig_scholar = empty_figure("5. Scholarship Amount Distribution")

    # 6. Scholarship frequency and allocated total, separated by currency.
    sch_cat = currency_data.dropna(subset=["microscholarship"]).copy()
    sch_cat = sch_cat[sch_cat["microscholarship"] > 0]
    if not sch_cat.empty:
        sch_cat = sch_cat.groupby("category").agg(
            Scholarship_opportunities=("opportunity_id", "nunique"),
            Total_scholarship_value=("microscholarship", "sum")
        ).reset_index()
        fig_sch_cat = go.Figure()
        fig_sch_cat.add_trace(go.Bar(x=sch_cat["category"], y=sch_cat["Scholarship_opportunities"],
                                     name="Scholarship opportunities", yaxis="y"))
        fig_sch_cat.add_trace(go.Scatter(x=sch_cat["category"], y=sch_cat["Total_scholarship_value"],
                                         name=f"Total value ({selected_currency})", yaxis="y2", mode="lines+markers"))
        fig_sch_cat.update_layout(
            title=f"6. Scholarship Frequency and Total Value by Category ({selected_currency})",
            template="plotly_white", xaxis_title="Opportunity category",
            yaxis={"title": "Number of scholarship opportunities"},
            yaxis2={"title": f"Total scholarship value ({selected_currency})", "overlaying": "y", "side": "right"}
        )
    else:
        fig_sch_cat = empty_figure("6. Scholarship Frequency and Total Value by Category")

    for fig in [fig_year, fig_delivery, fig_duration, fig_approval, fig_scholar, fig_sch_cat]:
        fig.update_layout(legend_title_text="Category / delivery mode", margin={"l": 45, "r": 35, "t": 65, "b": 70})

    return active_text, kpis, fig_year, fig_delivery, fig_duration, fig_approval, fig_scholar, fig_sch_cat

# Expose the underlying Flask server for Gunicorn on Render.
server = app.server

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port, debug=False)
