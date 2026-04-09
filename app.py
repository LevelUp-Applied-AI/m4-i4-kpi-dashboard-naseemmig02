"""Tier 3 — Multi-Page Analytical Report with Plotly Dash
Three pages with cross-filtering callbacks:
  Page 1: KPI overview with gauge indicators
  Page 2: Time-series deep dive with date range selector
  Page 3: Cohort comparison with drill-down capability
Usage:
    python app.py
Then open http://127.0.0.1:8050 in your browser.
"""
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, callback, page_container
import dash

from analysis import connect_db, extract_data, compute_kpis, run_statistical_tests
from kpi_monitor import load_config, compute_monitor_values, run_monitor, STATUS_COLORS

# ── Load data once at startup ────────────────────────────────────────────────
print("Loading data...")
_engine      = connect_db()
_data        = extract_data(_engine)
_kpi_results = compute_kpis(_data)
_stat_results = run_statistical_tests(_data)
_config      = load_config()
_kpi_values  = compute_monitor_values(_kpi_results)
_monitor     = run_monitor(_config, _kpi_values)

# Convenience references
MONTHLY  = _kpi_results["monthly_revenue"].copy()
MONTHLY["month_str"] = MONTHLY["month"].astype(str)
MOM      = _kpi_results["mom_growth"].copy()
MOM["month_str"] = MOM["month"].astype(str)
CITY_DF  = _kpi_results["revenue_by_city"].copy()
AOV_DF   = _kpi_results["aov_by_category"].copy()
CAT_DF   = _kpi_results["category_revenue_share"].copy()

# Full line-item fact table for drill-down
ITEMS = (
    _data["order_items"]
    .merge(_data["products"][["product_id", "unit_price", "category"]], on="product_id")
    .merge(_data["orders"][["order_id", "order_date", "customer_id"]], on="order_id")
    .merge(_data["customers"][["customer_id", "city"]], on="customer_id")
)
ITEMS["revenue"] = ITEMS["quantity"] * ITEMS["unit_price"]
ITEMS["month"]   = ITEMS["order_date"].dt.to_period("M").astype(str)

CITIES     = sorted(CITY_DF["city"].dropna().tolist())
CATEGORIES = sorted(AOV_DF["category"].tolist())
MONTHS     = sorted(MONTHLY["month_str"].tolist())

# ── App setup ────────────────────────────────────────────────────────────────
app = Dash(
    __name__,
    use_pages=False,        # manual routing for simplicity
    suppress_callback_exceptions=True,
)
app.title = "Amman Digital Market — Analytics"

# ── Shared style ─────────────────────────────────────────────────────────────
CARD  = {"background": "white", "borderRadius": "8px",
         "boxShadow": "0 2px 6px rgba(0,0,0,.1)", "padding": "20px", "marginBottom": "24px"}
PAGE  = {"fontFamily": "Arial, sans-serif", "background": "#f5f5f5",
         "minHeight": "100vh", "padding": "20px"}
NAV_LINK = {"marginRight": "20px", "padding": "8px 18px", "borderRadius": "6px",
             "textDecoration": "none", "fontWeight": "bold",
             "background": "#1976D2", "color": "white"}

def nav_bar():
    return html.Div([
        html.Span("Amman Digital Market", style={"fontWeight": "bold", "fontSize": "18px",
                                                  "color": "#333", "marginRight": "30px"}),
        dcc.Link("📊 KPI Overview",    href="/",         style=NAV_LINK),
        dcc.Link("📈 Time Series",     href="/timeseries", style=NAV_LINK),
        dcc.Link("🗂 Cohort Analysis", href="/cohort",    style=NAV_LINK),
    ], style={"background": "white", "padding": "14px 20px",
              "boxShadow": "0 2px 4px rgba(0,0,0,.08)", "marginBottom": "24px",
              "borderRadius": "8px", "display": "flex", "alignItems": "center"})


# ── PAGE 1: KPI Overview with Gauges ────────────────────────────────────────
def page_overview():
    kpi_names = list(_monitor.keys())

    gauge_traces = []
    for kpi_name in kpi_names:
        r       = _monitor[kpi_name]
        color   = STATUS_COLORS[r["status"]]
        max_val = r["target"] * 1.5
        gauge_traces.append(go.Indicator(
            mode="gauge+number+delta",
            value=r["value"],
            delta={"reference": r["target"], "valueformat": ".1f"},
            title={"text": r["label"], "font": {"size": 11}},
            gauge={
                "axis": {"range": [0, max_val]},
                "bar":  {"color": color},
                "steps": [
                    {"range": [0, r["warning_below"]], "color": "#ffcccc"},
                    {"range": [r["warning_below"], r["target"]], "color": "#fff3cc"},
                    {"range": [r["target"], max_val], "color": "#ccffcc"},
                ],
                "threshold": {"line": {"color": "black", "width": 3},
                              "thickness": 0.75, "value": r["target"]},
            },
            domain={"column": kpi_names.index(kpi_name)},
        ))

    fig_gauge = go.Figure(gauge_traces)
    fig_gauge.update_layout(
        grid={"rows": 1, "columns": len(kpi_names)},
        height=280, margin=dict(t=40, b=10, l=10, r=10),
        paper_bgcolor="white",
        title_text="KPI Gauges — Current vs. Target",
    )

    # Status table rows
    status_rows = []
    for r in _monitor.values():
        color = STATUS_COLORS[r["status"]]
        status_rows.append(html.Tr([
            html.Td(r["label"]),
            html.Td(f"{r['value']:,.2f} {r['unit']}", style={"textAlign": "right"}),
            html.Td(f"{r['target']} {r['unit']}",    style={"textAlign": "right"}),
            html.Td(r["status"].upper(),
                    style={"textAlign": "center", "color": color, "fontWeight": "bold"}),
        ]))

    fig_city = px.bar(CITY_DF, x="city", y="total_revenue",
                      title="Revenue by City",
                      labels={"city": "City", "total_revenue": "Revenue (JOD)"},
                      color="total_revenue", color_continuous_scale="Blues")
    fig_city.update_layout(height=350, coloraxis_showscale=False, paper_bgcolor="white")

    fig_share = px.pie(CAT_DF, names="category", values="share_pct",
                       title="Category Revenue Share",
                       hole=0.35, color_discrete_sequence=px.colors.qualitative.Safe)
    fig_share.update_layout(height=350, paper_bgcolor="white")

    return html.Div([
        nav_bar(),
        html.H2("📊 KPI Overview", style={"color": "#333"}),

        html.Div([dcc.Graph(figure=fig_gauge)], style=CARD),

        html.Div([
            html.H3("Status Summary"),
            html.Table([
                html.Thead(html.Tr([
                    html.Th("KPI"), html.Th("Current", style={"textAlign": "right"}),
                    html.Th("Target", style={"textAlign": "right"}),
                    html.Th("Status", style={"textAlign": "center"}),
                ])),
                html.Tbody(status_rows),
            ], style={"width": "100%", "borderCollapse": "collapse"}),
        ], style=CARD),

        html.Div([
            html.Div([dcc.Graph(figure=fig_city)],  style={"width": "50%", "display": "inline-block"}),
            html.Div([dcc.Graph(figure=fig_share)], style={"width": "50%", "display": "inline-block"}),
        ], style={**CARD, "padding": "10px"}),

    ], style=PAGE)


# ── PAGE 2: Time Series with date range + cross-filter ───────────────────────
def page_timeseries():
    return html.Div([
        nav_bar(),
        html.H2("📈 Time-Series Deep Dive", style={"color": "#333"}),

        html.Div([
            html.Label("Filter by City:", style={"fontWeight": "bold"}),
            dcc.Dropdown(
                id="ts-city-filter",
                options=[{"label": "All Cities", "value": "ALL"}] +
                        [{"label": c, "value": c} for c in CITIES],
                value="ALL",
                clearable=False,
                style={"width": "280px"},
            ),
            html.Br(),
            html.Label("Select Month Range:", style={"fontWeight": "bold"}),
            dcc.RangeSlider(
                id="ts-month-range",
                min=0, max=len(MONTHS) - 1,
                value=[0, len(MONTHS) - 1],
                marks={i: m for i, m in enumerate(MONTHS) if i % 3 == 0},
                tooltip={"placement": "bottom", "always_visible": False},
            ),
        ], style=CARD),

        html.Div([dcc.Graph(id="ts-revenue-chart")], style=CARD),
        html.Div([dcc.Graph(id="ts-mom-chart")],     style=CARD),

    ], style=PAGE)


@app.callback(
    Output("ts-revenue-chart", "figure"),
    Output("ts-mom-chart",     "figure"),
    Input("ts-city-filter",   "value"),
    Input("ts-month-range",   "value"),
)
def update_timeseries(city, month_range):
    start_m = MONTHS[month_range[0]]
    end_m   = MONTHS[month_range[1]]

    if city == "ALL":
        df = ITEMS.copy()
    else:
        df = ITEMS[ITEMS["city"] == city].copy()

    monthly = (
        df[df["month"].between(start_m, end_m)]
        .groupby("month")["revenue"].sum()
        .reset_index()
        .rename(columns={"revenue": "total_revenue"})
        .sort_values("month")
    )
    monthly["mom_growth"] = monthly["total_revenue"].pct_change() * 100

    title_suffix = f" — {city}" if city != "ALL" else " — All Cities"

    fig1 = px.bar(monthly, x="month", y="total_revenue",
                  title=f"Monthly Revenue{title_suffix}",
                  labels={"month": "Month", "total_revenue": "Revenue (JOD)"},
                  color="total_revenue", color_continuous_scale="Blues")
    fig1.update_layout(height=380, coloraxis_showscale=False,
                       paper_bgcolor="white", plot_bgcolor="#fafafa",
                       xaxis_tickangle=-45)

    mom = monthly.dropna(subset=["mom_growth"])
    colors = ["#F44336" if v < 0 else "#2196F3" for v in mom["mom_growth"]]
    fig2 = go.Figure(go.Bar(x=mom["month"], y=mom["mom_growth"],
                             marker_color=colors,
                             hovertemplate="<b>%{x}</b><br>%{y:.1f}%<extra></extra>"))
    fig2.add_hline(y=0, line_dash="dash", line_color="black")
    fig2.update_layout(title=f"Month-over-Month Growth (%){title_suffix}",
                       xaxis_title="Month", yaxis_title="MoM Growth (%)",
                       height=350, paper_bgcolor="white", plot_bgcolor="#fafafa",
                       xaxis_tickangle=-45)
    return fig1, fig2


# ── PAGE 3: Cohort Comparison with drill-down ────────────────────────────────
def page_cohort():
    return html.Div([
        nav_bar(),
        html.H2("🗂 Cohort Analysis", style={"color": "#333"}),

        html.Div([
            html.Label("Select City (cross-filters all charts):",
                       style={"fontWeight": "bold"}),
            dcc.Dropdown(
                id="cohort-city-filter",
                options=[{"label": "All Cities", "value": "ALL"}] +
                        [{"label": c, "value": c} for c in CITIES],
                value="ALL",
                clearable=False,
                style={"width": "300px"},
            ),
        ], style=CARD),

        html.Div([
            html.Div([dcc.Graph(id="cohort-aov-chart")],
                     style={"width": "50%", "display": "inline-block"}),
            html.Div([dcc.Graph(id="cohort-share-chart")],
                     style={"width": "50%", "display": "inline-block"}),
        ], style={**CARD, "padding": "10px"}),

        html.Div([dcc.Graph(id="cohort-category-trend")], style=CARD),

    ], style=PAGE)


@app.callback(
    Output("cohort-aov-chart",       "figure"),
    Output("cohort-share-chart",     "figure"),
    Output("cohort-category-trend",  "figure"),
    Input("cohort-city-filter",      "value"),
)
def update_cohort(city):
    if city == "ALL":
        df = ITEMS.copy()
    else:
        df = ITEMS[ITEMS["city"] == city].copy()

    suffix = f" — {city}" if city != "ALL" else " — All Cities"

    # AOV by category
    order_rev = df.groupby(["order_id", "category"])["revenue"].sum().reset_index()
    aov = (order_rev.groupby("category")["revenue"].mean()
           .reset_index().rename(columns={"revenue": "avg_order_value"})
           .sort_values("avg_order_value", ascending=False))
    fig_aov = px.bar(aov, x="category", y="avg_order_value",
                     title=f"AOV by Category{suffix}",
                     labels={"category": "Category", "avg_order_value": "AOV (JOD)"},
                     color="avg_order_value", color_continuous_scale="Oranges")
    fig_aov.update_layout(height=370, coloraxis_showscale=False,
                          paper_bgcolor="white", plot_bgcolor="#fafafa",
                          xaxis_tickangle=-20)

    # Category share
    cat_rev = df.groupby("category")["revenue"].sum().reset_index()
    cat_rev["share_pct"] = cat_rev["revenue"] / cat_rev["revenue"].sum() * 100
    fig_share = px.pie(cat_rev, names="category", values="share_pct",
                       title=f"Category Revenue Share{suffix}",
                       hole=0.35, color_discrete_sequence=px.colors.qualitative.Safe)
    fig_share.update_layout(height=370, paper_bgcolor="white")

    # Category revenue over time (drill-down)
    cat_monthly = (df.groupby(["month", "category"])["revenue"].sum()
                   .reset_index().sort_values("month"))
    fig_trend = px.line(cat_monthly, x="month", y="revenue", color="category",
                        title=f"Category Revenue Trend Over Time{suffix}",
                        labels={"month": "Month", "revenue": "Revenue (JOD)",
                                "category": "Category"},
                        markers=True)
    fig_trend.update_layout(height=420, paper_bgcolor="white", plot_bgcolor="#fafafa",
                             xaxis_tickangle=-45)
    return fig_aov, fig_share, fig_trend


# ── URL routing ──────────────────────────────────────────────────────────────
app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    html.Div(id="page-content"),
])


@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    if pathname == "/timeseries":
        return page_timeseries()
    elif pathname == "/cohort":
        return page_cohort()
    else:
        return page_overview()


if __name__ == "__main__":
    app.run(debug=True, port=8050)