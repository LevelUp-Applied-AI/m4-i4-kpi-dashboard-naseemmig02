"""Tier 1 — Interactive Plotly Dashboard
Converts all 5 KPI charts to interactive Plotly visualizations
and saves a standalone HTML file to output/dashboard.html.
Usage:
    python dashboard.py
"""
import os
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from analysis import connect_db, extract_data, compute_kpis, run_statistical_tests


def build_dashboard(kpi_results, stat_results):
    """Build a multi-section interactive HTML dashboard for all 5 KPIs."""

    monthly   = kpi_results["monthly_revenue"].copy()
    mom       = kpi_results["mom_growth"].copy()
    city_df   = kpi_results["revenue_by_city"].copy()
    aov_df    = kpi_results["aov_by_category"].copy()
    cat_df    = kpi_results["category_revenue_share"].sort_values("share_pct", ascending=False).copy()

    monthly["month_str"] = monthly["month"].astype(str)
    mom["month_str"]     = mom["month"].astype(str)

    # ── Chart 1: Monthly Revenue Trend (line) ────────────────────────────────
    fig1 = px.bar(
        monthly,
        x="month_str",
        y="total_revenue",
        title="KPI 1 — Monthly Revenue Shows Consistent Growth Across the Year",
        labels={"month_str": "Month", "total_revenue": "Total Revenue (JOD)"},
        color="total_revenue",
        color_continuous_scale="Blues",
    )
    fig1.update_layout(
        xaxis_tickangle=-45,
        coloraxis_showscale=False,
        hovermode="x unified",
    )
    fig1.update_traces(
        hovertemplate="<b>%{x}</b><br>Revenue: %{y:,.2f} JOD<extra></extra>"
    )

    # ── Chart 2: MoM Growth Rate (bar with color) ────────────────────────────
    mom["color"] = mom["mom_growth"].apply(lambda v: "Positive" if v >= 0 else "Negative")
    fig2 = px.bar(
        mom,
        x="month_str",
        y="mom_growth",
        color="color",
        color_discrete_map={"Positive": "#2196F3", "Negative": "#F44336"},
        title="KPI 2 — Month-over-Month Revenue Growth Rate",
        labels={"month_str": "Month", "mom_growth": "MoM Growth (%)", "color": "Direction"},
    )
    fig2.add_hline(y=0, line_dash="dash", line_color="black", line_width=1)
    fig2.update_layout(xaxis_tickangle=-45, hovermode="x unified")
    fig2.update_traces(
        hovertemplate="<b>%{x}</b><br>Growth: %{y:.1f}%<extra></extra>"
    )

    # ── Chart 3: Revenue by City ─────────────────────────────────────────────
    fig3 = px.bar(
        city_df,
        x="city",
        y="total_revenue",
        title="KPI 3 — Amman Dominates Revenue; Other Cities Show Untapped Potential",
        labels={"city": "City", "total_revenue": "Total Revenue (JOD)"},
        color="total_revenue",
        color_continuous_scale="Teal",
        text="total_revenue",
    )
    fig3.update_traces(
        texttemplate="%{text:,.0f} JOD",
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Revenue: %{y:,.2f} JOD<extra></extra>",
    )
    fig3.update_layout(coloraxis_showscale=False)

    p_val_ttest = stat_results["amman_vs_irbid_ttest"]["p_value"]
    fig3.add_annotation(
        text=f"Amman vs Irbid t-test: p={p_val_ttest} (not significant)",
        xref="paper", yref="paper", x=0.98, y=0.95,
        showarrow=False, font=dict(size=11, color="gray"), align="right",
    )

    # ── Chart 4: AOV by Category ─────────────────────────────────────────────
    fig4 = px.bar(
        aov_df,
        x="category",
        y="avg_order_value",
        title="KPI 4 — Books & Electronics Drive the Highest Average Order Values",
        labels={"category": "Product Category", "avg_order_value": "Avg Order Value (JOD)"},
        color="avg_order_value",
        color_continuous_scale="Oranges",
        text="avg_order_value",
    )
    fig4.update_traces(
        texttemplate="%{text:.2f} JOD",
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>AOV: %{y:.2f} JOD<extra></extra>",
    )
    p_val_anova = stat_results["aov_by_category_anova"]["p_value"]
    fig4.update_layout(coloraxis_showscale=False)
    fig4.add_annotation(
        text=f"ANOVA: F=56.79, p={p_val_anova} — differences are significant",
        xref="paper", yref="paper", x=0.98, y=0.95,
        showarrow=False, font=dict(size=11, color="gray"), align="right",
    )

    # ── Chart 5: Category Revenue Share (pie) ────────────────────────────────
    fig5 = px.pie(
        cat_df,
        names="category",
        values="share_pct",
        title="KPI 5 — Books Leads Category Revenue Share at 23.1%",
        hole=0.35,
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig5.update_traces(
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>Share: %{value:.1f}%<br>Revenue: %{customdata:,.0f} JOD<extra></extra>",
        customdata=cat_df["total_revenue"],
    )

    # ── Assemble into a single HTML file ─────────────────────────────────────
    os.makedirs("output", exist_ok=True)

    html_parts = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Amman Digital Market — KPI Dashboard</title>
<style>
  body { font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }
  h1   { text-align: center; color: #333; margin-bottom: 4px; }
  p.subtitle { text-align: center; color: #666; margin-top: 0; margin-bottom: 30px; }
  .chart-wrapper { background: white; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.1);
                   margin-bottom: 24px; padding: 16px; }
</style>
</head>
<body>
<h1>Amman Digital Market — KPI Dashboard</h1>
<p class="subtitle">Descriptive Analytics Report &nbsp;|&nbsp; Module 4 Integration</p>
"""]

    for fig in [fig1, fig2, fig3, fig4, fig5]:
        fig.update_layout(
            paper_bgcolor="white",
            plot_bgcolor="#fafafa",
            font=dict(family="Arial", size=13),
            title_font_size=15,
            margin=dict(t=60, b=60, l=60, r=40),
            height=450,
        )
        inner_html = fig.to_html(full_html=False, include_plotlyjs="cdn")
        html_parts.append(f'<div class="chart-wrapper">{inner_html}</div>\n')

    html_parts.append("</body></html>")

    output_path = "output/dashboard.html"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(html_parts))

    print(f"Dashboard saved to {output_path}")


def main():
    print("Connecting to database...")
    engine = connect_db()

    print("Extracting data...")
    data = extract_data(engine)

    print("Computing KPIs...")
    kpi_results = compute_kpis(data)

    print("Running statistical tests...")
    stat_results = run_statistical_tests(data)

    print("Building interactive dashboard...")
    build_dashboard(kpi_results, stat_results)


if __name__ == "__main__":
    main()