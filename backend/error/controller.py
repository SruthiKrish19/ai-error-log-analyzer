from error.service import error_details_service, suggestion_details_service, error_requests_list_service, error_logs_by_request_service, refresh_error_logs_service, code_solutions_service, error_categories_stats_service
import traceback
from flask import jsonify

def error_details():
    try:
        return error_details_service()
    except Exception as e:
        return {"error": str(e)}, 500

def suggestion_details():
    try:
        return suggestion_details_service()
    except Exception as e:
        return {"error": str(e)}, 500

def error_requests_list():
    try:
        return error_requests_list_service()
    except Exception as e:
        return {"error": str(e)}, 500

def error_logs_by_request():
    try:
        return error_logs_by_request_service()
    except Exception as e:
        return {"error": str(e)}, 500


def refresh_error_logs():
    try:
        return refresh_error_logs_service()
    except Exception as e:
        return {"error": str(e)}, 500

def code_solutions():
    try:
        return code_solutions_service()
    except Exception as e:
        return {"error": str(e)}, 500

def error_categories_stats():
    try:
        return error_categories_stats_service()
    except Exception as e:
        return {"error": str(e)}, 500
