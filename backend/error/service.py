import traceback
from flask import request
from grafana_log_analyzer import grafana_log_analyzer
from request_analyzer_ai import RequestAnalyzerAI
from code_solution_generator_ai import CodeSolutionGeneratorAI
from log_analyzer_ai import LogAnalyzerAI
import json
import pathlib
import sqlite3
import os


def error_details_service():
    try:
        request_id = request.args.get('req_id')
        if not pathlib.Path(f"logs_{request_id}").exists():
            analyzer = grafana_log_analyzer()
            analyzer.save_results(analyzer.analyze_request_logs(request_id))

        if not pathlib.Path(f"logs_{request_id}/request_analysis.json").exists():
            RequestAnalyzerAI().analyze_request_logs(request_id)

        with open(f"logs_{request_id}/request_analysis.json") as f:
            result = json.loads(f.read())

        response = {}
        for key in result:
            response |= result[key]

        response["url"] = response.get("path", "")
        response["time_taken"] = isinstance(response.get("response_time_ms", 0), int) and response["response_time_ms"] / 1000

        def clean_log_lines(filepath, req_id):
            with open(filepath) as f:
                data = f.readlines()
            cleaned = []
            for line in data:
                line = line.replace("stream=stdout logtag=F log=", "")
                line = line.replace(req_id, "")
                line = line.strip('"').strip('\n')
                cleaned.append(line)
            return "\n".join(cleaned)

        response["content"] = clean_log_lines(f"logs_{request_id}/request_logs.txt", request_id)
        response["error_content"] = clean_log_lines(f"logs_{request_id}/error_logs.txt", request_id)

        context_path = f"logs_{request_id}/context_logs.txt"
        if os.path.exists(context_path):
            response["context_content"] = clean_log_lines(context_path, request_id)
        else:
            response["context_content"] = ""

        return {"status": "success", "data": response}
    except Exception as e:
        traceback.print_exc()
        return {"error": str(e)}, 500


def suggestion_details_service():
    try:
        request_id = request.args.get('req_id')
        if not pathlib.Path(f"logs_{request_id}/ai_analysis.json").exists():
            analyzer = LogAnalyzerAI()
            analyzer.analyze_request_logs(request_id)

        with open(f"logs_{request_id}/ai_analysis.json") as f:
            result = json.loads(f.read())

        code_context = {}
        source_path = os.getenv("SOURCE_PATH", "")

        for obj in result.get("file_locations", []):
            obj["file_path"] = obj["file_path"].replace("app/", "")
            obj["path_with_line_number"] = f"{obj['file_path']}:{obj['line_number']}"

            if source_path:
                full_path = os.path.join(source_path, obj["file_path"])
                if pathlib.Path(full_path).exists():
                    with open(full_path) as f:
                        lines = f.readlines()
                    start = max(0, obj["line_number"] - 5)
                    end = min(len(lines), obj["line_number"] + 5)
                    context_key = f"{obj['file_path']}:{obj['line_number']}"
                    code_context[context_key] = [
                        f"{i + start + 1} {lines[i + start]}" for i in range(end - start)
                    ]

        result["code_context"] = code_context
        return {"status": "success", "data": result}
    except Exception as e:
        traceback.print_exc()
        return {"error": str(e)}, 500


def code_solutions_service():
    try:
        request_id = request.args.get('req_id')
        solutions_path = f"logs_{request_id}/code_solutions.json"
        if not os.path.exists(solutions_path):
            generator = CodeSolutionGeneratorAI()
            generator.generate_code_solutions(request_id)
        if os.path.exists(solutions_path):
            with open(solutions_path, 'r') as f:
                solutions_data = json.load(f)
            return {"status": "success", "data": {"solutions": solutions_data.get("solutions", [])}}
        return {"error": "Failed to generate code solutions"}, 500
    except Exception as e:
        traceback.print_exc()
        return {"error": str(e)}, 500


def error_requests_list_service():
    try:
        db_path = "error_requests.db"
        if not os.path.exists(db_path):
            return {"status": "error", "message": "Error database not found. Click Refresh to generate mock data."}, 404

        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT er.request_id, er.error_count, er.category, er.extraction_timestamp, er.time_range, er.created_at,
                       GROUP_CONCAT(el.error_message, '|||') as error_messages
                FROM error_requests er
                LEFT JOIN error_logs el ON er.request_id = el.request_id
                GROUP BY er.request_id, er.error_count, er.category, er.extraction_timestamp, er.time_range, er.created_at
                ORDER BY er.error_count DESC, er.request_id
            ''')
            rows = cursor.fetchall()

            error_requests = []
            for row in rows:
                error_messages = row[6].split('|||') if row[6] else []
                error_requests.append({
                    "request_id": row[0], "error_count": row[1], "category": row[2],
                    "extraction_timestamp": row[3], "time_range": row[4], "created_at": row[5],
                    "error_messages": error_messages
                })

            cursor.execute('SELECT COUNT(*) FROM error_requests')
            total_requests = cursor.fetchone()[0]
            cursor.execute('SELECT SUM(error_count) FROM error_requests')
            total_errors = cursor.fetchone()[0] or 0
            cursor.execute('SELECT extraction_timestamp FROM error_requests LIMIT 1')
            last_extraction = cursor.fetchone()

            cursor.execute('''
                SELECT category, COUNT(*) as count, SUM(error_count) as total_errors
                FROM error_requests GROUP BY category ORDER BY total_errors DESC
            ''')
            categories = [{"category": r[0], "request_count": r[1], "error_count": r[2]} for r in cursor.fetchall()]

            return {
                "status": "success",
                "data": {
                    "summary": {
                        "total_request_ids": total_requests,
                        "total_error_logs": total_errors,
                        "last_extraction": last_extraction[0] if last_extraction else None,
                        "categories": categories
                    },
                    "error_requests": error_requests
                }
            }
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500


def error_logs_by_request_service():
    try:
        request_id = request.args.get('request_id')
        if not request_id:
            return {"status": "error", "message": "request_id parameter is required"}, 400

        db_path = "error_requests.db"
        if not os.path.exists(db_path):
            return {"status": "error", "message": "Error database not found."}, 404

        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT error_count, category FROM error_requests WHERE request_id = ?', (request_id,))
            request_info = cursor.fetchone()
            if not request_info:
                return {"status": "error", "message": f"Request ID {request_id} not found"}, 404

            cursor.execute('SELECT error_message, category, extraction_timestamp, created_at FROM error_logs WHERE request_id = ? ORDER BY created_at DESC', (request_id,))
            error_logs = [{"error_message": r[0], "category": r[1], "extraction_timestamp": r[2], "created_at": r[3]} for r in cursor.fetchall()]

            return {"status": "success", "data": {"request_id": request_id, "error_count": request_info[0], "category": request_info[1], "error_logs": error_logs}}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500


def error_categories_stats_service():
    try:
        db_path = "error_requests.db"
        if not os.path.exists(db_path):
            return {"status": "error", "message": "Error database not found."}, 404

        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT category, COUNT(*), SUM(error_count), AVG(error_count), MIN(error_count), MAX(error_count)
                FROM error_requests GROUP BY category ORDER BY SUM(error_count) DESC
            ''')
            categories = [{"category": r[0], "request_count": r[1], "total_errors": r[2], "avg_errors_per_request": round(r[3], 2), "min_errors": r[4], "max_errors": r[5]} for r in cursor.fetchall()]

            cursor.execute('SELECT COUNT(*), SUM(error_count) FROM error_requests')
            overall = cursor.fetchone()

            return {"status": "success", "data": {"overall": {"total_request_ids": overall[0], "total_errors": overall[1]}, "categories": categories}}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500


def refresh_error_logs_service():
    try:
        use_mock = os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'
        if use_mock:
            from mock_data import seed_mock_databases
            seed_mock_databases(error_db_path="error_requests.db")
            return {"status": "success", "message": "Mock error logs generated successfully"}
        else:
            from error_request_extractor import create_error_extractor
            extractor = create_error_extractor()
            extractor.save_results(extractor.extract_error_request_ids(int(request.args.get('hours', 24))))
            return {"status": "success", "message": "Error logs refreshed successfully"}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}, 500
