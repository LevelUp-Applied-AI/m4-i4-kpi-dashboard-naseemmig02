"""Tier 2 — Automated KPI Monitoring Script
Connects to the database, computes KPIs, compares against thresholds
from config.json, outputs green/yellow/red status per KPI, and
generates a Plotly gauge dashboard with dropdown filters.
Usage:
    python kpi_monitor.py
"""
import json
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from analysis import connect_db, extract_data, compute_kpis


# ── Threshold Logic ──────────────────────────────────────────────────────────

def load_config(path="config.json"):
    """Load KPI thresholds from a JSON config file.
    Args:
        path: path to the config file
    Returns:
        dict: threshold configuration
    """
    with open(path) as f:
        return json.load(f)


def evaluate_kpi_status(value, target, warning_below):
    """Return green / yellow / red status based on threshold comparison.
    Args:
        value:         current KPI value
        target:        target threshold (green if value >= target)
        warning_below: warning threshold (red if value < warning_below)
    Returns:
        str: "green", "yellow", or "red"
    """
    if value >= target:
        return "green"
    elif value >= warning_below:
        return "yellow"
    else:
        return "red"


def compute_monitor_values(kpi_results):
    """Extract the single scalar values used for threshold monitoring.
    Args:
        kpi_results: dict from compute_kpis()
    Returns:
        dict: KPI name → current scalar value
    """
    monthly    = kpi_results["monthly_revenue"]
    mom        = kpi_results["mom_growth"]
    city_df    = kpi_results["revenue_by_city"]
    aov_df     = kpi_results["aov_by_category"]
    cat_df     = kpi_results["category_revenue_share"]

    amman_row  = city_df[city_df["city"] == "Amman"]
    amman_rev  = float(amman_row["total_revenue"].values[0]) if len(amman_row) else 0.0

    return {
        "monthly_revenue":    round(float(monthly["total_revenue"].mean()), 2),
        "avg_mom_growth":     round(float(mom["mom_growth"].mean()), 2),
        "amman_revenue":      round(amman_rev, 2),
        "top_category_aov":   round(float(aov_df["avg_order_value"].max()), 2),
        "top_category_share": round(float(cat_df["share_pct"].max()), 2),
    }


def run_monitor(config, kpi_values):
    """Compare KPI values against thresholds and print status report.
    Args:
        config:     dict loaded from config.json
        kpi_values: dict of current KPI scalar values
    Returns:
        dict: KPI name → {value, target, warning_below, status, label, unit}
    """
    thresholds = config["kpi_thresholds"]
    results    = {}
    status_icon = {"green": "✅", "yellow": "⚠️ ", "red": "❌"}

    print("\n── KPI Monitor Report ───────────────────────────────────────")
    for kpi_name, cfg in thresholds.items():
        value  = kpi_values[kpi_name]
        status = evaluate_kpi_status(value, cfg["target"], cfg["warning_below"])
        icon   = status_icon[status]
        print(
            f"  {icon}  {cfg['label']:<45} "
            f"Current: {value:>8.2f} {cfg['unit']}  |  "
            f"Target: {cfg['target']} {cfg['unit']}  |  "
            f"Status: {status.upper()}"
        )
        results[kpi_name] = {
            "label":         cfg["label"],
            "value":         value,
            "target":        cfg["target"],
            "warning_below": cfg["warning_below"],
            "unit":          cfg["unit"],
            "status":        status,
        }
    print("─────────────────────────────────────────────────────────────\n")
    return results


# ── Plotly Gauge + Dropdown Dashboard ───────────────────────────────────────

STATUS_COLORS = {"green": "#4CAF50", "yellow": "#FF9800", "red": "#F44336"}


def build_gauge_dashboard(monitor_results, kpi_results):
    """Build a Plotly gauge dashboard with dropdown filters.
    Args:
        monitor_results: dict from run_monitor()
        kpi_results:     dict from compute_kpis()
    Returns:
        None — saves output/kpi_monitor.html
    """
    kpi_names = list(monitor_results.keys())
    n         = len(kpi_names)

    # ── Section 1: Gauge indicators ─────────────────────────────────────────
    fig_gauges = make_subplots(
        rows=1, cols=n,
        specs=[[{"type": "indicator"}] * n],
    )

    for i, kpi_name in enumerate(kpi_names, start=1):
        r      = monitor_results[kpi_name]
        color  = STATUS_COLORS[r["status"]]
        max_val = r["target"] * 1.5

        fig_gauges.add_trace(
            go.Indicator(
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
                    "threshold": {
                        "line": {"color": "black", "width": 3},
                        "thickness": 0.75,
                        "value": r["target"],
                    },
                },
            ),
            row=1, col=i,
        )

    fig_gauges.update_layout(
        title_text="KPI Monitoring — Gauge Overview (vs. Target)",
        title_font_size=16,
        height=320,
        margin=dict(t=60, b=20, l=20, r=20),
        paper_bgcolor="white",
    )

    # ── Section 2: Revenue by City bar with city dropdown ───────────────────
    city_df    = kpi_results["revenue_by_city"].copy()
    cities     = ["All"] + sorted(city_df["city"].tolist())
    monthly    = kpi_results["monthly_revenue"].copy()
    monthly["month_str"] = monthly["month"].astype(str)
    aov_df     = kpi_results["aov_by_category"].copy()

    # Build traces: one per city filter (only one visible at a time)
    city_traces = []
    for city in cities:
        if city == "All":
            df = city_df
        else:
            df = city_df[city_df["city"] == city]
        city_traces.append(
            go.Bar(
                x=df["city"],
                y=df["total_revenue"],
                name=city,
                visible=(city == "All"),
                marker_color="#2196F3",
                hovertemplate="<b>%{x}</b><br>Revenue: %{y:,.2f} JOD<extra></extra>",
            )
        )

    # Dropdown buttons
    buttons = []
    for idx, city in enumerate(cities):
        visibility = [i == idx for i in range(len(cities))]
        buttons.append(
            dict(
                label=city,
                method="update",
                args=[{"visible": visibility},
                      {"title": f"Revenue by City — Filter: {city}"}],
            )
        )

    fig_city = go.Figure(data=city_traces)
    fig_city.update_layout(
        title="Revenue by City (use dropdown to filter)",
        xaxis_title="City",
        yaxis_title="Total Revenue (JOD)",
        height=400,
        paper_bgcolor="white",
        plot_bgcolor="#fafafa",
        updatemenus=[
            dict(
                buttons=buttons,
                direction="down",
                showactive=True,
                x=0.01, xanchor="left",
                y=1.15, yanchor="top",
                bgcolor="white",
                bordercolor="#ccc",
            )
        ],
    )

    # ── Section 3: AOV by Category with category dropdown ───────────────────
    categories    = ["All"] + sorted(aov_df["category"].tolist())
    cat_traces    = []
    for cat in categories:
        if cat == "All":
            df = aov_df
        else:
            df = aov_df[aov_df["category"] == cat]
        cat_traces.append(
            go.Bar(
                x=df["category"],
                y=df["avg_order_value"],
                name=cat,
                visible=(cat == "All"),
                marker_color="#FF9800",
                hovertemplate="<b>%{x}</b><br>AOV: %{y:.2f} JOD<extra></extra>",
            )
        )

    cat_buttons = []
    for idx, cat in enumerate(categories):
        visibility = [i == idx for i in range(len(categories))]
        cat_buttons.append(
            dict(
                label=cat,
                method="update",
                args=[{"visible": visibility},
                      {"title": f"Average Order Value by Category — Filter: {cat}"}],
            )
        )

    fig_aov = go.Figure(data=cat_traces)
    fig_aov.update_layout(
        title="Average Order Value by Category (use dropdown to filter)",
        xaxis_title="Category",
        yaxis_title="Avg Order Value (JOD)",
        height=400,
        paper_bgcolor="white",
        plot_bgcolor="#fafafa",
        updatemenus=[
            dict(
                buttons=cat_buttons,
                direction="down",
                showactive=True,
                x=0.01, xanchor="left",
                y=1.15, yanchor="top",
                bgcolor="white",
                bordercolor="#ccc",
            )
        ],
    )

    # ── Assemble HTML ────────────────────────────────────────────────────────
    os.makedirs("output", exist_ok=True)

    status_rows = ""
    for r in monitor_results.values():
        color = STATUS_COLORS[r["status"]]
        status_rows += (
            f"<tr>"
            f"<td>{r['label']}</td>"
            f"<td style='text-align:right'>{r['value']:,.2f} {r['unit']}</td>"
            f"<td style='text-align:right'>{r['target']} {r['unit']}</td>"
            f"<td style='text-align:center;color:{color};font-weight:bold'>"
            f"{r['status'].upper()}</td>"
            f"</tr>\n"
        )

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>KPI Monitor — Amman Digital Market</title>
<style>
  body  {{ font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }}
  h1    {{ text-align: center; color: #333; }}
  p.sub {{ text-align: center; color: #666; margin-top: 0; margin-bottom: 30px; }}
  .card {{ background: white; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,.1);
           margin-bottom: 24px; padding: 16px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ padding: 10px 14px; border-bottom: 1px solid #eee; text-align: left; }}
  th    {{ background: #f0f0f0; font-weight: bold; }}
</style>
</head>
<body>
<h1>KPI Monitor — Amman Digital Market</h1>
<p class="sub">Automated threshold monitoring &nbsp;|&nbsp; Tier 2 Challenge</p>

<div class="card">
  <h2>Status Summary</h2>
  <table>
    <tr><th>KPI</th><th style="text-align:right">Current</th>
        <th style="text-align:right">Target</th>
        <th style="text-align:center">Status</th></tr>
    {status_rows}
  </table>
</div>

<div class="card">
{fig_gauges.to_html(full_html=False, include_plotlyjs="cdn")}
</div>

<div class="card">
{fig_city.to_html(full_html=False, include_plotlyjs=False)}
</div>

<div class="card">
{fig_aov.to_html(full_html=False, include_plotlyjs=False)}
</div>

</body>
</html>"""

    output_path = "output/kpi_monitor.html"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Monitor dashboard saved to {output_path}")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("Connecting to database...")
    engine = connect_db()

    print("Extracting data...")
    data = extract_data(engine)

    print("Computing KPIs...")
    kpi_results = compute_kpis(data)

    print("Loading config...")
    config = load_config()

    print("Computing monitor values...")
    kpi_values = compute_monitor_values(kpi_results)

    print("Running monitor...")
    monitor_results = run_monitor(config, kpi_values)

    print("Building gauge dashboard...")
    build_gauge_dashboard(monitor_results, kpi_results)


if __name__ == "__main__":
    main()