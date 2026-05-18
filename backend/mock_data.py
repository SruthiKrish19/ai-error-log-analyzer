"""
Mock Grafana Data Provider
Generates realistic mock log data for development and demo purposes.
When USE_MOCK_DATA=true, this replaces live Grafana/Loki queries.
"""

import json
import random
import uuid
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass

# Sample application paths and modules
API_PATHS = [
    "/api/v1/auth/login", "/api/v1/auth/logout", "/api/v1/auth/refresh",
    "/api/v1/users/profile", "/api/v1/users/settings",
    "/api/v1/projects/list", "/api/v1/projects/create", "/api/v1/projects/update",
    "/api/v1/reports/generate", "/api/v1/reports/export",
    "/api/v1/data/upload", "/api/v1/data/validate", "/api/v1/data/transform",
    "/api/v1/analytics/dashboard", "/api/v1/analytics/metrics",
    "/api/v1/notifications/send", "/api/v1/notifications/preferences",
]

ERROR_MODULES = [
    "app.services.data_processor", "app.services.auth_handler",
    "app.models.user", "app.models.project", "app.controllers.api_controller",
    "app.utils.validators", "app.services.report_generator",
    "app.middleware.auth", "app.services.notification_service",
    "app.db.connection_pool",
]

ERROR_TEMPLATES = [
    {
        "category": "DB_ERROR",
        "messages": [
            'sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) connection to server at "db-primary.internal" port 5432 failed: Connection timed out',
            'sqlalchemy.exc.IntegrityError: (psycopg2.errors.UniqueViolation) duplicate key value violates unique constraint "users_email_key"',
            'sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) FATAL: too many connections for role "app_user"',
            'psycopg2.errors.DeadlockDetected: deadlock detected - Process 12345 waits for ShareLock on transaction 98765',
        ],
        "file_paths": ["app/db/connection_pool.py", "app/models/user.py", "app/services/data_processor.py"],
        "line_ranges": [(45, 120), (30, 90), (100, 250)],
    },
    {
        "category": "AUTH_ERROR",
        "messages": [
            'jwt.exceptions.ExpiredSignatureError: Signature has expired',
            'AuthenticationError: Invalid token - token has been revoked',
            'PermissionError: User 4521 does not have permission to access resource /api/v1/admin/settings',
            'AuthenticationError: Session expired for user_id=892, session_age=7201s exceeds max_age=7200s',
        ],
        "file_paths": ["app/middleware/auth.py", "app/services/auth_handler.py"],
        "line_ranges": [(20, 80), (50, 150)],
    },
    {
        "category": "CONNECTION_ERROR",
        "messages": [
            'requests.exceptions.ConnectionError: HTTPSConnectionPool(host="external-api.service.com", port=443): Max retries exceeded',
            'ConnectionRefusedError: [Errno 111] Connection refused - Redis server at redis-cache.internal:6379',
            'TimeoutError: Request to notification-service timed out after 30.0 seconds',
        ],
        "file_paths": ["app/services/notification_service.py", "app/utils/cache.py"],
        "line_ranges": [(40, 100), (25, 60)],
    },
    {
        "category": "VALIDATION_ERROR",
        "messages": [
            'ValidationError: field "email" - value is not a valid email address',
            'pydantic.ValidationError: 2 validation errors for ProjectCreateRequest - field "name" is required, field "type" must be one of [analytics, report, dashboard]',
            'ValueError: Invalid date format "2025-13-45" - expected YYYY-MM-DD',
        ],
        "file_paths": ["app/utils/validators.py", "app/controllers/api_controller.py"],
        "line_ranges": [(15, 60), (80, 200)],
    },
    {
        "category": "EXTERNAL_API_ERROR",
        "messages": [
            'ExternalAPIError: Upstream service returned 503 Service Unavailable - retry after 30s',
            'ExternalAPIError: Rate limit exceeded for analytics-engine API (429 Too Many Requests)',
        ],
        "file_paths": ["app/services/report_generator.py", "app/services/data_processor.py"],
        "line_ranges": [(60, 150), (120, 280)],
    },
]

ACCOUNTS = [
    ("1", "acme-corp"), ("2", "globex-inc"), ("3", "initech-llc"),
    ("4", "umbrella-co"), ("5", "stark-ind"),
]

USERS = ["101", "202", "303", "404", "505", "606", "707", "808"]

PROJECTS = [
    ("10", "Q1_Analytics_Dashboard"), ("20", "Sales_Report_2025"),
    ("30", "User_Migration_Pipeline"), ("40", "Data_Quality_Check"),
    ("50", "Performance_Benchmark"),
]

K8S_PODS = [
    "app-backend-7b8f9c4d5-abc12", "app-backend-7b8f9c4d5-def34",
    "app-backend-7b8f9c4d5-ghi56", "app-backend-7b8f9c4d5-jkl78",
]

K8S_NAMESPACE = "app-backend"
K8S_CLUSTER = "prod-cluster-01"


def _generate_request_id() -> str:
    trace_id = uuid.uuid4().hex
    span_id = str(uuid.uuid4())
    return f"{trace_id},{span_id}"


def _generate_timestamp(base_time: datetime, offset_minutes: int) -> Tuple[str, str]:
    ts = base_time + timedelta(minutes=offset_minutes)
    ts_ms = str(int(ts.timestamp() * 1000))
    ts_ns = str(int(ts.timestamp() * 1_000_000_000))
    return ts_ms, ts_ns


def _build_k8s_metadata() -> Dict:
    pod = random.choice(K8S_PODS)
    return {
        "kubernetes_namespace_name": K8S_NAMESPACE,
        "kubernetes_pod_name": pod,
        "kubernetes_container_name": "app-backend",
        "kubernetes_pod_id": str(uuid.uuid4()),
        "kubernetes_pod_ip": f"10.0.{random.randint(1,255)}.{random.randint(1,255)}",
        "kubernetes_host": f"node-{random.randint(1,5)}.internal",
        "kubernetes_container_image": "app-backend:v2.5.1",
        "pod_template_hash": "7b8f9c4d5",
        "cluster": K8S_CLUSTER,
        "app": "app-backend",
    }


def generate_mock_error_requests(num_requests: int = 15) -> Dict:
    """Generate mock Grafana response for error request extraction."""
    now = datetime.now(timezone.utc)
    base_time = now - timedelta(hours=24)

    labels_list = []
    timestamps_ms = []
    lines = []
    timestamps_ns = []

    for _ in range(num_requests):
        req_id = _generate_request_id()
        error_template = random.choice(ERROR_TEMPLATES)
        error_count = random.randint(1, 5)

        for j in range(error_count):
            offset = random.randint(0, 1440)
            ts_ms, ts_ns = _generate_timestamp(base_time, offset)
            k8s = _build_k8s_metadata()

            module = random.choice(ERROR_MODULES)
            line_num = random.randint(20, 300)
            error_msg = random.choice(error_template["messages"])

            log_line = (
                f'stream=stdout logtag=F log="{req_id} - '
                f'Acc : {random.choice(ACCOUNTS)[0]}-{random.choice(ACCOUNTS)[1]} - '
                f'User : {random.choice(USERS)} - '
                f'Project : {random.choice(PROJECTS)[0]}-{random.choice(PROJECTS)[1]} - '
                f'{module}:{line_num} - ERROR - {error_msg}"'
            )

            labels_list.append(k8s)
            timestamps_ms.append(int(ts_ms))
            lines.append(log_line)
            timestamps_ns.append(int(ts_ns))

    return {
        "results": {
            "A": {
                "frames": [
                    {
                        "data": {
                            "values": [labels_list, timestamps_ms, lines, timestamps_ns]
                        }
                    }
                ]
            }
        }
    }


def generate_mock_request_logs(num_logs: int = 200) -> Dict:
    """Generate mock Grafana response for request log extraction."""
    now = datetime.now(timezone.utc)

    labels_list = []
    timestamps_ms = []
    lines = []
    timestamps_ns = []

    for i in range(num_logs):
        req_id = _generate_request_id()

        # Week 2 (recent 7 days) gets more logs
        if i < num_logs * 0.6:
            offset_days = random.uniform(0, 7)
        else:
            offset_days = random.uniform(7, 14)

        ts = now - timedelta(days=offset_days)
        ts_ms_val = int(ts.timestamp() * 1000)
        ts_ns_val = int(ts.timestamp() * 1_000_000_000)

        k8s = _build_k8s_metadata()
        path = random.choice(API_PATHS)
        method = random.choice(["GET", "GET", "GET", "POST", "POST", "PUT", "DELETE"])
        status = random.choices([200, 201, 204, 400, 401, 403, 404, 500, 502, 503],
                                weights=[40, 10, 5, 8, 5, 3, 7, 10, 5, 7])[0]
        response_time = random.randint(10, 3000)
        account = random.choice(ACCOUNTS)
        user = random.choice(USERS)
        project = random.choice(PROJECTS)
        module = random.choice(ERROR_MODULES)
        line_num = random.randint(20, 300)

        path_parts = path.split("/")
        api_version = path_parts[2] if len(path_parts) > 2 else "v1"
        service = path_parts[3] if len(path_parts) > 3 else "unknown"
        action = path_parts[4] if len(path_parts) > 4 else "unknown"

        payload = {
            "method": method,
            "path": path,
            "status": status,
            "time (ms) ": response_time,
            "args": {},
        }

        log_line = (
            f'stream=stdout logtag=F log="{req_id} - '
            f'Acc : {account[0]}-{account[1]} - '
            f'User : {user} - '
            f'Project : {project[0]}-{project[1]} - '
            f'{module}:{line_num} - INFO - '
            f'-app.app.logging_after {json.dumps(payload)}"'
        )

        labels_list.append(k8s)
        timestamps_ms.append(ts_ms_val)
        lines.append(log_line)
        timestamps_ns.append(ts_ns_val)

    return {
        "results": {
            "A": {
                "frames": [
                    {
                        "data": {
                            "values": [labels_list, timestamps_ms, lines, timestamps_ns]
                        }
                    }
                ]
            }
        }
    }


def generate_mock_request_analysis(request_id: str) -> Dict:
    """Generate mock Grafana response for a specific request ID analysis."""
    now = datetime.now(timezone.utc)
    base_time = now - timedelta(hours=random.randint(1, 24))

    error_template = random.choice(ERROR_TEMPLATES)
    account = random.choice(ACCOUNTS)
    user = random.choice(USERS)
    project = random.choice(PROJECTS)
    path = random.choice(API_PATHS)
    module = random.choice(ERROR_MODULES)

    all_logs = []
    error_logs = []
    context_logs = []

    # Generate 5-15 normal logs
    for i in range(random.randint(5, 15)):
        offset = random.randint(-60, 60)
        ts_ms, ts_ns = _generate_timestamp(base_time, offset)

        method = random.choice(["GET", "POST", "PUT"])
        status = random.choices([200, 201, 400, 500], weights=[60, 15, 15, 10])[0]
        resp_time = random.randint(50, 2000)
        line_num = random.randint(20, 300)

        payload = {"method": method, "path": path, "status": status, "time (ms) ": resp_time, "args": {}}

        log_line = (
            f'stream=stdout logtag=F log="{request_id} - '
            f'Acc : {account[0]}-{account[1]} - '
            f'User : {user} - '
            f'Project : {project[0]}-{project[1]} - '
            f'{module}:{line_num} - INFO - '
            f'-app.app.logging_after {json.dumps(payload)}"'
        )

        all_logs.append({
            "line": log_line,
            "timestamp_ns": ts_ns,
            "timestamp_ms": ts_ms,
            "fields": _build_k8s_metadata(),
        })

    # Generate 2-5 error logs
    for i in range(random.randint(2, 5)):
        offset = random.randint(-10, 10)
        ts_ms, ts_ns = _generate_timestamp(base_time, offset)

        error_msg = random.choice(error_template["messages"])
        file_path = random.choice(error_template["file_paths"])
        line_range = random.choice(error_template["line_ranges"])
        line_num = random.randint(line_range[0], line_range[1])

        log_line = (
            f'stream=stdout logtag=F log="{request_id} - '
            f'Acc : {account[0]}-{account[1]} - '
            f'User : {user} - '
            f'Project : {project[0]}-{project[1]} - '
            f'{file_path.replace("/", ".")}:{line_num} - ERROR - {error_msg}"'
        )

        entry = {
            "line": log_line,
            "timestamp_ns": ts_ns,
            "timestamp_ms": ts_ms,
            "fields": _build_k8s_metadata(),
        }
        all_logs.append(entry)
        error_logs.append(entry)

    # Generate context logs (logs around error timestamps)
    for i in range(random.randint(10, 25)):
        offset = random.randint(-120, 120)
        ts_ms, ts_ns = _generate_timestamp(base_time, offset)
        ctx_module = random.choice(ERROR_MODULES)
        line_num = random.randint(10, 300)
        level = random.choice(["INFO", "DEBUG", "WARNING", "INFO", "INFO"])

        log_line = (
            f'stream=stdout logtag=F log="{request_id} - '
            f'{ctx_module}:{line_num} - {level} - '
            f'Processing request step {i+1} for endpoint {path}"'
        )

        context_logs.append({
            "line": log_line,
            "timestamp_ns": ts_ns,
            "timestamp_ms": ts_ms,
            "fields": _build_k8s_metadata(),
        })

    return {
        "all_logs": all_logs,
        "error_logs": error_logs,
        "context_logs": context_logs,
        "error_template": error_template,
        "account": account,
        "user": user,
        "project": project,
        "path": path,
    }


def seed_mock_databases(error_db_path: str = "error_requests.db", request_db_path: str = "request_logs.db"):
    """Seed both databases with mock data for immediate demo use."""
    import logging
    logger = logging.getLogger(__name__)

    # --- Seed error_requests.db ---
    now = datetime.now(timezone.utc)
    extraction_ts = now.isoformat()
    from_iso = (now - timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
    to_iso = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
    time_range = f"{from_iso} to {to_iso}"

    with sqlite3.connect(error_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS error_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL,
            error_count INTEGER NOT NULL, category TEXT DEFAULT 'UNKNOWN',
            extraction_timestamp TEXT NOT NULL, time_range TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(request_id, extraction_timestamp))''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS error_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL,
            error_message TEXT NOT NULL, category TEXT DEFAULT 'UNKNOWN',
            extraction_timestamp TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_request_id ON error_requests(request_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_error_logs_request_id ON error_logs(request_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_error_requests_category ON error_requests(category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_error_logs_category ON error_logs(category)')

        cursor.execute('DELETE FROM error_logs')
        cursor.execute('DELETE FROM error_requests')

        for _ in range(15):
            req_id = _generate_request_id()
            template = random.choice(ERROR_TEMPLATES)
            error_count = random.randint(1, 8)

            cursor.execute('INSERT INTO error_requests (request_id, error_count, category, extraction_timestamp, time_range) VALUES (?,?,?,?,?)',
                           (req_id, error_count, template["category"], extraction_ts, time_range))

            for _ in range(error_count):
                msg = random.choice(template["messages"])
                module = random.choice(ERROR_MODULES)
                line_num = random.randint(20, 300)
                full_msg = f'{req_id} - {module}:{line_num} - ERROR - {msg}'
                cursor.execute('INSERT INTO error_logs (request_id, error_message, category, extraction_timestamp) VALUES (?,?,?,?)',
                               (req_id, full_msg, template["category"], extraction_ts))

        conn.commit()
    logger.info(f"Seeded {error_db_path} with mock error data")

    # --- Seed request_logs.db ---
    with sqlite3.connect(request_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS request_logs')
        cursor.execute('''CREATE TABLE request_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, raw_log TEXT NOT NULL,
            request_id TEXT NOT NULL, trace_id TEXT, span_id TEXT,
            account_id TEXT, account_name TEXT, user_id TEXT,
            study_id TEXT, study_name TEXT, http_method TEXT, http_path TEXT,
            api_version TEXT, service TEXT, action TEXT,
            status_code INTEGER, status_text TEXT, success BOOLEAN,
            response_time_ms INTEGER, log_level TEXT, module TEXT,
            line_number INTEGER, function_name TEXT, code_location TEXT,
            kubernetes_namespace TEXT, kubernetes_pod TEXT, kubernetes_container TEXT,
            kubernetes_pod_id TEXT, kubernetes_pod_ip TEXT, kubernetes_host TEXT,
            kubernetes_container_image TEXT, pod_template_hash TEXT, cluster TEXT,
            request_args TEXT, request_timestamp TEXT, extraction_timestamp TEXT NOT NULL,
            time_range TEXT NOT NULL, week_number INTEGER,
            week_start_date TEXT, week_end_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_request_id ON request_logs(request_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_week_number ON request_logs(week_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_status_code ON request_logs(status_code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_response_time ON request_logs(response_time_ms)')

        week2_start = now - timedelta(days=7)
        week1_start = now - timedelta(days=14)

        for i in range(250):
            req_id = _generate_request_id()
            trace_id, span_id = req_id.split(",")

            if i < 150:
                days_ago = random.uniform(0, 7)
                week_num = 2
                w_start = week2_start.isoformat()
                w_end = now.isoformat()
            else:
                days_ago = random.uniform(7, 14)
                week_num = 1
                w_start = week1_start.isoformat()
                w_end = week2_start.isoformat()

            req_ts = (now - timedelta(days=days_ago)).isoformat()
            account = random.choice(ACCOUNTS)
            user = random.choice(USERS)
            project = random.choice(PROJECTS)
            path = random.choice(API_PATHS)
            method = random.choice(["GET", "GET", "GET", "POST", "POST", "PUT", "DELETE"])
            status = random.choices([200, 201, 204, 400, 401, 403, 404, 500, 502, 503],
                                    weights=[40, 10, 5, 8, 5, 3, 7, 10, 5, 7])[0]
            resp_time = random.randint(10, 3000)
            module = random.choice(ERROR_MODULES)
            line_num = random.randint(20, 300)
            k8s = _build_k8s_metadata()

            path_parts = path.split("/")
            api_ver = path_parts[2] if len(path_parts) > 2 else None
            svc = path_parts[3] if len(path_parts) > 3 else None
            act = path_parts[4] if len(path_parts) > 4 else None

            cursor.execute('''INSERT INTO request_logs (
                raw_log, request_id, trace_id, span_id, account_id, account_name,
                user_id, study_id, study_name, http_method, http_path, api_version,
                service, action, status_code, status_text, success, response_time_ms,
                log_level, module, line_number, function_name, code_location,
                kubernetes_namespace, kubernetes_pod, kubernetes_container,
                kubernetes_pod_id, kubernetes_pod_ip, kubernetes_host,
                kubernetes_container_image, pod_template_hash, cluster,
                request_args, request_timestamp, extraction_timestamp, time_range,
                week_number, week_start_date, week_end_date
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
                f"mock_log_{i}", req_id, trace_id, span_id,
                account[0], account[1], user, project[0], project[1],
                method, path, api_ver, svc, act, status,
                "OK" if 200 <= status < 300 else "Error",
                200 <= status < 300, resp_time, "INFO", module, line_num,
                module.split(".")[-1], f"{module}:{line_num}",
                k8s["kubernetes_namespace_name"], k8s["kubernetes_pod_name"],
                k8s["kubernetes_container_name"], k8s["kubernetes_pod_id"],
                k8s["kubernetes_pod_ip"], k8s["kubernetes_host"],
                k8s["kubernetes_container_image"], k8s["pod_template_hash"],
                k8s["cluster"], None, req_ts, extraction_ts, time_range,
                week_num, w_start, w_end,
            ))

        conn.commit()
    logger.info(f"Seeded {request_db_path} with mock request log data")
