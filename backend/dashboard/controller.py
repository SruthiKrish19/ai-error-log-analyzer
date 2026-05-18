from dashboard.service import (
    all_raw_data_service, 
    dashboard_metrics_service, 
    refresh_data_service,
    week_comparison_service
)
import traceback
from flask import jsonify


def all_raw_data():
    """Get all raw data from the database as-is."""
    try:
        return all_raw_data_service()
    except Exception as e:
        return {"error": str(e)}, 500


def dashboard_metrics():
    """Get comprehensive dashboard metrics."""
    try:
        return dashboard_metrics_service()
    except Exception as e:
        return {"error": str(e)}, 500


def refresh_data():
    try:
        return refresh_data_service()
    except Exception as e:
        return {"error": str(e)}, 500


def week_comparison():
    """Get week-over-week comparison data."""
    try:
        return week_comparison_service()
    except Exception as e:
        return {"error": str(e)}, 500
