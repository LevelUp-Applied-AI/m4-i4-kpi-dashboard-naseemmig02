"""Tests for the KPI dashboard analysis.
Write at least 3 tests:
1. test_extraction_returns_dataframes — extract_data returns a dict of DataFrames
2. test_kpi_computation_returns_expected_keys — compute_kpis returns a dict with your 5 KPI names
3. test_statistical_test_returns_pvalue — run_statistical_tests returns results with p-values
"""
import pytest
import pandas as pd
from analysis import connect_db, extract_data, compute_kpis, run_statistical_tests


def test_extraction_returns_dataframes():
    """Connect to the database, extract data, and verify the result is a dict of DataFrames."""
    engine = connect_db()
    result = extract_data(engine)

    assert isinstance(result, dict), "extract_data should return a dict"

    expected_tables = {"customers", "products", "orders", "order_items"}
    assert expected_tables == set(result.keys()), (
        f"Expected tables {expected_tables}, got {set(result.keys())}"
    )

    for table_name, df in result.items():
        assert isinstance(df, pd.DataFrame), (
            f"Expected a DataFrame for '{table_name}', got {type(df)}"
        )
        assert len(df) > 0, f"DataFrame '{table_name}' should not be empty"


def test_kpi_computation_returns_expected_keys():
    """Compute KPIs and verify the result contains all expected KPI names."""
    engine = connect_db()
    data = extract_data(engine)
    result = compute_kpis(data)

    assert isinstance(result, dict), "compute_kpis should return a dict"

    expected_keys = {
        "monthly_revenue",
        "mom_growth",
        "revenue_by_city",
        "aov_by_category",
        "category_revenue_share",
    }
    assert expected_keys == set(result.keys()), (
        f"Expected KPI keys {expected_keys}, got {set(result.keys())}"
    )

    for key, value in result.items():
        assert isinstance(value, pd.DataFrame), (
            f"KPI '{key}' should be a DataFrame, got {type(value)}"
        )
        assert len(value) > 0, f"KPI '{key}' DataFrame should not be empty"


def test_statistical_test_returns_pvalue():
    """Run statistical tests and verify results include p-values."""
    engine = connect_db()
    data = extract_data(engine)
    result = run_statistical_tests(data)

    assert isinstance(result, dict), "run_statistical_tests should return a dict"
    assert len(result) >= 1, "At least one statistical test should be returned"

    for test_name, test_result in result.items():
        assert "p_value" in test_result, (
            f"Test '{test_name}' is missing a 'p_value' key"
        )
        p = test_result["p_value"]
        assert isinstance(p, float), (
            f"p_value for '{test_name}' should be a float, got {type(p)}"
        )
        assert 0.0 <= p <= 1.0, (
            f"p_value for '{test_name}' should be between 0 and 1, got {p}"
        )