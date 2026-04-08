"""Integration 4 — KPI Dashboard: Amman Digital Market Analytics
Extract data from PostgreSQL, compute KPIs, run statistical tests,
and create visualizations for the executive summary.
Usage:
    python analysis.py
"""
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from sqlalchemy import create_engine


def connect_db():
    """Create a SQLAlchemy engine connected to the amman_market database.
    Returns:
        engine: SQLAlchemy engine instance
    Notes:
        Use DATABASE_URL environment variable if set, otherwise default to:
        "postgresql+psycopg2://postgres:postgres@127.0.0.1:5433/amman_market"
    """
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@127.0.0.1:5433/amman_market"
    )
    return create_engine(url)


def extract_data(engine):
    """Extract all required tables from the database into DataFrames.
    Args:
        engine: SQLAlchemy engine connected to amman_market
    Returns:
        dict: mapping of table names to DataFrames
              (e.g., {"customers": df, "products": df, "orders": df, "order_items": df})
    """
    customers   = pd.read_sql("SELECT * FROM customers", engine)
    products    = pd.read_sql("SELECT * FROM products", engine)

    # Exclude cancelled orders
    orders      = pd.read_sql(
        "SELECT * FROM orders WHERE status != 'cancelled'", engine
    )

    # Exclude suspicious quantities (> 100)
    order_items = pd.read_sql(
        "SELECT * FROM order_items WHERE quantity <= 100", engine
    )

    # Parse dates
    customers["registration_date"] = pd.to_datetime(customers["registration_date"])
    orders["order_date"]           = pd.to_datetime(orders["order_date"])

    return {
        "customers":   customers,
        "products":    products,
        "orders":      orders,
        "order_items": order_items,
    }


def compute_kpis(data_dict):
    """Compute the 5 KPIs defined in kpi_framework.md.
    Args:
        data_dict: dict of DataFrames from extract_data()
    Returns:
        dict: mapping of KPI names to their computed values (or DataFrames
              for time-series / cohort KPIs)
    Notes:
        At least 2 KPIs should be time-based and 1 should be cohort-based.
    """
    customers   = data_dict["customers"]
    products    = data_dict["products"]
    orders      = data_dict["orders"]
    order_items = data_dict["order_items"]

    # Base fact table: line-item revenue
    items = (
        order_items
        .merge(products[["product_id", "unit_price", "category"]], on="product_id")
        .merge(orders[["order_id", "order_date", "customer_id"]], on="order_id")
        .merge(customers[["customer_id", "city"]], on="customer_id")
    )
    items["revenue"] = items["quantity"] * items["unit_price"]

    # ── KPI 1: Monthly Revenue Trend ────────────────────────────────────────
    items["month"] = items["order_date"].dt.to_period("M")
    monthly_revenue = (
        items.groupby("month")["revenue"]
        .sum()
        .reset_index()
        .rename(columns={"revenue": "total_revenue"})
        .sort_values("month")
    )

    # ── KPI 2: Month-over-Month Revenue Growth Rate ──────────────────────────
    monthly_revenue["mom_growth"] = monthly_revenue["total_revenue"].pct_change() * 100

    # ── KPI 3: Revenue by City (cohort) ─────────────────────────────────────
    revenue_by_city = (
        items.dropna(subset=["city"])
        .groupby("city")["revenue"]
        .sum()
        .reset_index()
        .rename(columns={"revenue": "total_revenue"})
        .sort_values("total_revenue", ascending=False)
    )

    # ── KPI 4: Average Order Value by Product Category ───────────────────────
    order_revenue = items.groupby(["order_id", "category"])["revenue"].sum().reset_index()
    aov_by_category = (
        order_revenue.groupby("category")["revenue"]
        .mean()
        .reset_index()
        .rename(columns={"revenue": "avg_order_value"})
        .sort_values("avg_order_value", ascending=False)
    )

    # ── KPI 5: Category Revenue Share ───────────────────────────────────────
    category_revenue = (
        items.groupby("category")["revenue"]
        .sum()
        .reset_index()
        .rename(columns={"revenue": "total_revenue"})
    )
    category_revenue["share_pct"] = (
        category_revenue["total_revenue"] / category_revenue["total_revenue"].sum() * 100
    )

    return {
        "monthly_revenue":    monthly_revenue,
        "mom_growth":         monthly_revenue[["month", "mom_growth"]].dropna(),
        "revenue_by_city":    revenue_by_city,
        "aov_by_category":    aov_by_category,
        "category_revenue_share": category_revenue,
    }


def run_statistical_tests(data_dict):
    """Run hypothesis tests to validate patterns in the data.
    Args:
        data_dict: dict of DataFrames from extract_data()
    Returns:
        dict: mapping of test names to results (test statistic, p-value,
              interpretation)
    """
    customers   = data_dict["customers"]
    products    = data_dict["products"]
    orders      = data_dict["orders"]
    order_items = data_dict["order_items"]

    items = (
        order_items
        .merge(products[["product_id", "unit_price", "category"]], on="product_id")
        .merge(orders[["order_id", "order_date", "customer_id"]], on="order_id")
        .merge(customers[["customer_id", "city"]], on="customer_id")
    )
    items["revenue"] = items["quantity"] * items["unit_price"]

    results = {}

    # ── Test 1: Independent t-test — Amman vs Irbid order value ─────────────
    order_totals = items.groupby(["order_id", "city"])["revenue"].sum().reset_index()
    amman = order_totals[order_totals["city"] == "Amman"]["revenue"].dropna()
    irbid = order_totals[order_totals["city"] == "Irbid"]["revenue"].dropna()

    t_stat, p_val = stats.ttest_ind(amman, irbid, equal_var=False)

    # Cohen's d
    pooled_std = np.sqrt((amman.std()**2 + irbid.std()**2) / 2)
    cohens_d   = (amman.mean() - irbid.mean()) / pooled_std if pooled_std > 0 else 0

    results["amman_vs_irbid_ttest"] = {
        "h0": "Mean order value is equal for Amman and Irbid customers",
        "h1": "Mean order value differs between Amman and Irbid customers",
        "test": "Welch's independent t-test",
        "statistic": round(t_stat, 4),
        "p_value": round(p_val, 4),
        "cohens_d": round(cohens_d, 4),
        "amman_mean": round(amman.mean(), 2),
        "irbid_mean": round(irbid.mean(), 2),
        "interpretation": (
            f"With p={p_val:.4f}, we {'reject' if p_val < 0.05 else 'fail to reject'} H₀. "
            f"Amman mean order value ({amman.mean():.2f} JOD) "
            f"{'significantly differs from' if p_val < 0.05 else 'does not significantly differ from'} "
            f"Irbid ({irbid.mean():.2f} JOD). Cohen's d = {cohens_d:.3f}."
        ),
    }

    # ── Test 2: One-way ANOVA — AOV across product categories ───────────────
    order_cat = items.groupby(["order_id", "category"])["revenue"].sum().reset_index()
    groups    = [g["revenue"].values for _, g in order_cat.groupby("category")]

    f_stat, p_val_anova = stats.f_oneway(*groups)

    results["aov_by_category_anova"] = {
        "h0": "Mean order value is equal across all product categories",
        "h1": "At least one product category has a different mean order value",
        "test": "One-way ANOVA",
        "statistic": round(f_stat, 4),
        "p_value": round(p_val_anova, 4),
        "interpretation": (
            f"With p={p_val_anova:.4f}, we {'reject' if p_val_anova < 0.05 else 'fail to reject'} H₀. "
            f"Average order value {'does' if p_val_anova < 0.05 else 'does not'} differ "
            f"significantly across product categories."
        ),
    }

    return results


def create_visualizations(kpi_results, stat_results):
    """Create publication-quality charts for all 5 KPIs.
    Args:
        kpi_results: dict from compute_kpis()
        stat_results: dict from run_statistical_tests()
    Returns:
        None
    Side effects:
        Saves PNG files to the output/ directory.
    """
    sns.set_palette("colorblind")
    sns.set_style("whitegrid")

    # ── Chart 1 & 2: Monthly Revenue Trend + MoM Growth (multi-panel) ───────
    monthly = kpi_results["monthly_revenue"].copy()
    monthly["month_str"] = monthly["month"].astype(str)

    fig, axes = plt.subplots(2, 1, figsize=(12, 9))

    # Panel 1 — Monthly Revenue
    axes[0].bar(monthly["month_str"], monthly["total_revenue"], color=sns.color_palette("colorblind")[0])
    axes[0].set_title("Monthly Revenue Shows Consistent Growth Across the Year", fontsize=13, fontweight="bold")
    axes[0].set_xlabel("Month")
    axes[0].set_ylabel("Total Revenue (JOD)")
    axes[0].tick_params(axis="x", rotation=45)

    # Panel 2 — MoM Growth Rate
    mom = kpi_results["mom_growth"].copy()
    mom["month_str"] = mom["month"].astype(str)
    colors = ["#d73027" if v < 0 else sns.color_palette("colorblind")[2] for v in mom["mom_growth"]]
    axes[1].bar(mom["month_str"], mom["mom_growth"], color=colors)
    axes[1].axhline(0, color="black", linewidth=0.8, linestyle="--")
    axes[1].set_title("Month-over-Month Growth Rate — Most Months Show Positive Momentum", fontsize=13, fontweight="bold")
    axes[1].set_xlabel("Month")
    axes[1].set_ylabel("MoM Growth (%)")
    axes[1].tick_params(axis="x", rotation=45)

    plt.tight_layout()
    plt.savefig("output/kpi1_2_revenue_trend.png", dpi=150, bbox_inches="tight")
    plt.close()

    # ── Chart 3: Revenue by City ─────────────────────────────────────────────
    city_df = kpi_results["revenue_by_city"]
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=city_df, x="city", y="total_revenue", hue="city", legend=False, palette="colorblind", ax=ax)
    ax.set_title("Amman Dominates Revenue — Other Cities Show Untapped Potential", fontsize=13, fontweight="bold")
    ax.set_xlabel("City")
    ax.set_ylabel("Total Revenue (JOD)")

    # Annotate bars
    for p in ax.patches:
        ax.annotate(f"{p.get_height():,.0f}",
                    (p.get_x() + p.get_width() / 2, p.get_height()),
                    ha="center", va="bottom", fontsize=9)

    plt.tight_layout()
    plt.savefig("output/kpi3_revenue_by_city.png", dpi=150, bbox_inches="tight")
    plt.close()

    # ── Chart 4: AOV by Category (Seaborn boxplot) ───────────────────────────
    # Need per-order per-category values for the boxplot
    fig, ax = plt.subplots(figsize=(10, 6))
    aov_df = kpi_results["aov_by_category"]
    sns.barplot(data=aov_df, x="category", y="avg_order_value", hue="category", legend=False, palette="colorblind", ax=ax)
    ax.set_title("Electronics & Clothing Drive the Highest Average Order Values", fontsize=13, fontweight="bold")
    ax.set_xlabel("Product Category")
    ax.set_ylabel("Average Order Value (JOD)")
    ax.tick_params(axis="x", rotation=30)

    p_val = stat_results["aov_by_category_anova"]["p_value"]
    ax.annotate(f"ANOVA p={p_val}", xy=(0.98, 0.95), xycoords="axes fraction",
                ha="right", fontsize=9, color="dimgray")

    plt.tight_layout()
    plt.savefig("output/kpi4_aov_by_category.png", dpi=150, bbox_inches="tight")
    plt.close()

    # ── Chart 5: Category Revenue Share (pie/heatmap) ────────────────────────
    cat_df = kpi_results["category_revenue_share"].sort_values("share_pct", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 8))
    wedge_colors = sns.color_palette("colorblind", n_colors=len(cat_df))
    ax.pie(
        cat_df["share_pct"],
        labels=cat_df["category"],
        autopct="%1.1f%%",
        colors=wedge_colors,
        startangle=140,
    )
    ax.set_title("Electronics Leads Category Revenue Share — Books Trails Behind", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig("output/kpi5_category_share.png", dpi=150, bbox_inches="tight")
    plt.close()


def main():
    """Orchestrate the full analysis pipeline."""
    os.makedirs("output", exist_ok=True)

    print("Connecting to database...")
    engine = connect_db()

    print("Extracting data...")
    data = extract_data(engine)
    for name, df in data.items():
        print(f"  {name}: {len(df)} rows")

    print("\nComputing KPIs...")
    kpi_results = compute_kpis(data)

    print("\nRunning statistical tests...")
    stat_results = run_statistical_tests(data)
    for test_name, res in stat_results.items():
        print(f"\n  [{test_name}]")
        print(f"  {res['interpretation']}")

    print("\nCreating visualizations...")
    create_visualizations(kpi_results, stat_results)
    print("  Charts saved to output/")

    print("\n── KPI Summary ──────────────────────────────────────────")
    monthly = kpi_results["monthly_revenue"]
    print(f"  Total revenue:        {monthly['total_revenue'].sum():,.2f} JOD")
    print(f"  Avg MoM growth:       {kpi_results['mom_growth']['mom_growth'].mean():.1f}%")

    top_city = kpi_results["revenue_by_city"].iloc[0]
    print(f"  Top city:             {top_city['city']} ({top_city['total_revenue']:,.2f} JOD)")

    top_cat = kpi_results["aov_by_category"].iloc[0]
    print(f"  Highest AOV category: {top_cat['category']} ({top_cat['avg_order_value']:,.2f} JOD)")

    top_share = kpi_results["category_revenue_share"].sort_values("share_pct", ascending=False).iloc[0]
    print(f"  Top revenue category: {top_share['category']} ({top_share['share_pct']:.1f}%)")


if __name__ == "__main__":
    main()