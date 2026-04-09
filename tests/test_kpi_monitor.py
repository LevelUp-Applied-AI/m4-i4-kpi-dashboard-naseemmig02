"""Tests for kpi_monitor.py — Tier 2 Challenge
Tests cover:
1. Threshold logic (green/yellow/red)
2. Config loading
3. Monitor values output format
4. Mocked database connection
"""
import pytest
import json
from unittest.mock import patch, MagicMock
import pandas as pd
from kpi_monitor import evaluate_kpi_status, load_config, compute_monitor_values, run_monitor


# ── Test 1: Threshold logic ──────────────────────────────────────────────────

def test_evaluate_kpi_status_green():
    """Value at or above target → green."""
    assert evaluate_kpi_status(3000, target=2700, warning_below=2300) == "green"
    assert evaluate_kpi_status(2700, target=2700, warning_below=2300) == "green"


def test_evaluate_kpi_status_yellow():
    """Value between warning_below and target → yellow."""
    assert evaluate_kpi_status(2500, target=2700, warning_below=2300) == "yellow"
    assert evaluate_kpi_status(2300, target=2700, warning_below=2300) == "yellow"


def test_evaluate_kpi_status_red():
    """Value below warning_below → red."""
    assert evaluate_kpi_status(2000, target=2700, warning_below=2300) == "red"
    assert evaluate_kpi_status(0, target=2700, warning_below=2300) == "red"


# ── Test 2: Config loading ───────────────────────────────────────────────────

def test_load_config_returns_dict(tmp_path):
    """load_config reads a JSON file and returns a dict with kpi_thresholds."""
    config_data = {
        "kpi_thresholds": {
            "monthly_revenue": {
                "label": "Monthly Revenue",
                "target": 2700,
                "warning_below": 2300,
                "unit": "JOD"
            }
        }
    }
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(config_data))

    result = load_config(str(config_file))
    assert isinstance(result, dict)
    assert "kpi_thresholds" in result
    assert "monthly_revenue" in result["kpi_thresholds"]


# ── Test 3: Monitor values output format ─────────────────────────────────────

def test_compute_monitor_values_returns_expected_keys():
    """compute_monitor_values returns all 5 expected scalar keys."""
    monthly = pd.DataFrame({
        "month": ["2024-01", "2024-02"],
        "total_revenue": [2500.0, 2900.0],
        "mom_growth": [float("nan"), 16.0],
    })
    mom = pd.DataFrame({
        "month": ["2024-02"],
        "mom_growth": [16.0],
    })
    city_df = pd.DataFrame({
        "city": ["Amman", "Irbid"],
        "total_revenue": [15000.0, 7000.0],
    })
    aov_df = pd.DataFrame({
        "category": ["Books", "Electronics"],
        "avg_order_value": [70.0, 52.0],
    })
    cat_df = pd.DataFrame({
        "category": ["Books", "Electronics"],
        "total_revenue": [11000.0, 10000.0],
        "share_pct": [23.0, 21.0],
    })

    kpi_results = {
        "monthly_revenue":        monthly,
        "mom_growth":             mom,
        "revenue_by_city":        city_df,
        "aov_by_category":        aov_df,
        "category_revenue_share": cat_df,
    }

    result = compute_monitor_values(kpi_results)
    expected_keys = {
        "monthly_revenue", "avg_mom_growth", "amman_revenue",
        "top_category_aov", "top_category_share"
    }
    assert set(result.keys()) == expected_keys
    for key, val in result.items():
        assert isinstance(val, float), f"{key} should be a float"


# ── Test 4: run_monitor output format ────────────────────────────────────────

def test_run_monitor_returns_status_per_kpi():
    """run_monitor returns a dict with status for each KPI."""
    config = {
        "kpi_thresholds": {
            "monthly_revenue": {
                "label": "Monthly Revenue",
                "target": 2700,
                "warning_below": 2300,
                "unit": "JOD"
            },
            "avg_mom_growth": {
                "label": "MoM Growth",
                "target": 5.0,
                "warning_below": 0.0,
                "unit": "%"
            }
        }
    }
    kpi_values = {
        "monthly_revenue": 2800.0,
        "avg_mom_growth": 9.3,
    }

    result = run_monitor(config, kpi_values)

    assert "monthly_revenue" in result
    assert "avg_mom_growth" in result
    assert result["monthly_revenue"]["status"] == "green"
    assert result["avg_mom_growth"]["status"] == "green"
    for kpi_name, res in result.items():
        assert "status" in res
        assert res["status"] in {"green", "yellow", "red"}
        assert "value" in res
        assert "p_value" not in res  # not a stat test result


# ── Test 5: Mocked database connection ───────────────────────────────────────

def test_mocked_db_connection():
    """connect_db can be mocked — extract_data is never called with a real engine."""
    mock_engine = MagicMock()
    mock_df     = pd.DataFrame({"customer_id": [1, 2], "city": ["Amman", "Irbid"],
                                 "registration_date": ["2024-01-01", "2024-02-01"]})

    with patch("analysis.create_engine", return_value=mock_engine):
        from analysis import connect_db
        engine = connect_db()
        assert engine is not None