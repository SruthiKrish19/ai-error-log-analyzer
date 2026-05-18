import traceback
from flask import request
import sqlite3
import os
import json
from datetime import datetime, timedelta
from .comparison_service import WeekOverWeekComparison


def all_raw_data_service():
    try:
        db_path = "request_logs.db"
        if not os.path.exists(db_path):
            return {"status": "error", "message": "Request logs database not found. Click Refresh to generate data."}, 404

        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(request_logs)")
            columns = [col[1] for col in cursor.fetchall()]
            cursor.execute("SELECT * FROM request_logs ORDER BY created_at DESC")
            rows = cursor.fetchall()

            all_data = []
            for row in rows:
                row_dict = dict(zip(columns, row))
                if row_dict.get('request_args'):
                    try:
                        row_dict['request_args'] = json.loads(row_dict['request_args'])
                    except json.JSONDecodeError:
                        pass
                all_data.append(row_dict)

            return {"status": "success", "data": {"total_records": len(all_data), "columns": columns, "records": all_data}}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500


def dashboard_metrics_service():
    try:
        db_path = "request_logs.db"
        if not os.path.exists(db_path):
            return {"status": "error", "message": "Request logs database not found. Click Refresh to generate data."}, 404

        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM request_logs WHERE week_number = 2")
            total_requests = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(DISTINCT user_id) FROM request_logs WHERE user_id IS NOT NULL AND week_number = 2")
            total_users = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(DISTINCT account_id) FROM request_logs WHERE account_id IS NOT NULL AND week_number = 2")
            total_accounts = cursor.fetchone()[0]
            cursor.execute("SELECT AVG(response_time_ms), MIN(response_time_ms), MAX(response_time_ms) FROM request_logs WHERE week_number = 2")
            avg_response, min_response, max_response = cursor.fetchone()
            cursor.execute("SELECT COUNT(*) * 100.0 / (SELECT COUNT(*) FROM request_logs WHERE week_number = 2) FROM request_logs WHERE success = 1 AND week_number = 2")
            success_rate = cursor.fetchone()[0]

            cursor.execute("SELECT http_path, COUNT(*) as count, AVG(response_time_ms) as avg_time FROM request_logs WHERE week_number = 2 GROUP BY http_path ORDER BY count DESC LIMIT 10")
            top_endpoints = [{"path": r[0], "count": r[1], "avg_time": round(r[2], 2)} for r in cursor.fetchall()]

            cursor.execute("SELECT http_method, COUNT(*) FROM request_logs WHERE week_number = 2 GROUP BY http_method ORDER BY COUNT(*) DESC")
            http_methods = [{"method": r[0], "count": r[1]} for r in cursor.fetchall()]

            cursor.execute("SELECT status_code, COUNT(*) FROM request_logs WHERE week_number = 2 GROUP BY status_code ORDER BY COUNT(*) DESC")
            status_codes = [{"code": r[0], "count": r[1]} for r in cursor.fetchall()]

            cursor.execute("SELECT service, COUNT(*), AVG(response_time_ms) FROM request_logs WHERE service IS NOT NULL AND week_number = 2 GROUP BY service ORDER BY COUNT(*) DESC")
            services = [{"service": r[0], "count": r[1], "avg_time": round(r[2], 2)} for r in cursor.fetchall()]

            cursor.execute("SELECT user_id, COUNT(*) FROM request_logs WHERE user_id IS NOT NULL AND week_number = 2 GROUP BY user_id ORDER BY COUNT(*) DESC LIMIT 10")
            top_users = [{"user_id": r[0], "count": r[1]} for r in cursor.fetchall()]

            cursor.execute("SELECT account_name, COUNT(*) FROM request_logs WHERE account_name IS NOT NULL AND week_number = 2 GROUP BY account_name ORDER BY COUNT(*) DESC LIMIT 10")
            top_accounts = [{"account": r[0], "count": r[1]} for r in cursor.fetchall()]

            cursor.execute("SELECT kubernetes_pod, COUNT(*), AVG(response_time_ms) FROM request_logs WHERE kubernetes_pod IS NOT NULL AND week_number = 2 GROUP BY kubernetes_pod ORDER BY COUNT(*) DESC")
            pods = [{"pod": r[0], "count": r[1], "avg_time": round(r[2], 2)} for r in cursor.fetchall()]

            cursor.execute("SELECT response_time_ms FROM request_logs WHERE week_number = 2 ORDER BY response_time_ms")
            response_times = [r[0] for r in cursor.fetchall()]
            percentiles = {}
            if response_times:
                percentiles = {"p50": response_times[int(len(response_times) * 0.5)], "p95": response_times[int(len(response_times) * 0.95)], "p99": response_times[int(len(response_times) * 0.99)]}

            return {
                "total_requests": total_requests, "success_rate": round(success_rate, 2) if success_rate else 0,
                "avg_response_time": round(avg_response, 2) if avg_response else 0, "percentiles": percentiles,
                "top_endpoints": top_endpoints, "http_methods": http_methods, "status_codes": status_codes,
                "services": services, "top_users": top_users, "top_accounts": top_accounts, "pods": pods
            }
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500


def refresh_data_service():
    try:
        use_mock = os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'
        if use_mock:
            from mock_data import seed_mock_databases
            seed_mock_databases(request_db_path="request_logs.db")
            return {"status": "success", "message": "Mock dashboard data generated successfully"}
        else:
            from request_log_extractor import create_request_log_extractor
            extractor = create_request_log_extractor()
            extractor.save_results(extractor.extract_request_logs(int(request.args.get('hours', 336))))
            return {"status": "success", "message": "Data refreshed successfully"}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500


def week_comparison_service():
    try:
        db_path = "request_logs.db"
        if not os.path.exists(db_path):
            return {"status": "error", "message": "Request logs database not found."}, 404

        comparison_service = WeekOverWeekComparison(db_path)
        comparison_data = comparison_service.get_week_comparison_data()

        if "error" in comparison_data:
            return {"status": "error", "message": comparison_data["error"]}, 500

        return {"status": "success", "data": comparison_data}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500
