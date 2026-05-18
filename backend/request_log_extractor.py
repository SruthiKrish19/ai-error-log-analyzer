#!/usr/bin/env python3
"""
Request Log Extractor
Extracts API request logs from Grafana logs (or mock data).
"""

import requests
import json
import os
import re
import logging
import sqlite3
import ast
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

USE_MOCK_DATA = os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'


@dataclass
class RequestLogResult:
    total_request_logs: int
    distinct_request_ids: List[str]
    time_range: str
    extraction_timestamp: str
    request_logs: List[Dict]


class RequestLogExtractor:
    """Extracts API request logs from Grafana logs."""

    def __init__(self, grafana_url: str = None, session_cookie: str = None, db_path: str = "request_logs.db"):
        self.grafana_url = grafana_url or os.getenv('GRAFANA_URL', '')
        self.session_cookie = session_cookie or ''
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self.datasource_uid = os.getenv('DATASOURCE_UID', '250')
        self.namespace = os.getenv('NAMESPACE', 'app-backend')
        self.app_name = os.getenv('APP_NAME', 'app-backend')
        self.cluster_name = os.getenv('CLUSTER_NAME', 'prod-cluster-01')

        self._init_database()

        if not USE_MOCK_DATA:
            self.headers = {
                'Accept': 'application/json, text/plain, */*',
                'Connection': 'keep-alive',
                'Cookie': f'grafana_session={session_cookie}',
                'content-type': 'application/json',
                'x-datasource-uid': self.datasource_uid,
                'x-grafana-org-id': '1',
                'x-plugin-id': 'loki',
            }

    def _init_database(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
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
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_id ON request_logs(user_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_http_path ON request_logs(http_path)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_status_code ON request_logs(status_code)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_week_number ON request_logs(week_number)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_response_time ON request_logs(response_time_ms)')
                conn.commit()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise

    def _get_time_range(self, hours_back=None):
        if hours_back is None:
            hours_back = int(os.getenv('LOG_TIME_RANGE_HOURS', 24))
        now = datetime.now(timezone.utc)
        past_time = now - timedelta(hours=hours_back)
        from_iso = past_time.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        to_iso = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        return from_iso, to_iso, str(int(past_time.timestamp() * 1000)), str(int(now.timestamp() * 1000))

    def _build_request_logs_query_payload(self, from_iso, to_iso, from_timestamp, to_timestamp):
        return {
            "queries": [{
                "refId": "A",
                "datasource": {"type": "loki", "uid": self.datasource_uid},
                "editorMode": "builder",
                "expr": f'{{kubernetes_namespace_name="{self.namespace}", app="{self.app_name}"}} |= `-app.app.logging_after`',
                "queryType": "range", "maxLines": 5000, "resolution": 1,
                "legendFormat": "", "datasourceId": 250, "intervalMs": 60000, "maxDataPoints": 1527
            }],
            "range": {"from": from_iso, "to": to_iso, "raw": {"from": from_iso, "to": to_iso}},
            "from": from_timestamp, "to": to_timestamp
        }

    def _get_time_chunks(self, hours_back, chunk_minutes=30):
        now = datetime.now(timezone.utc)
        total_minutes = hours_back * 60
        chunks = []
        for i in range(0, total_minutes, chunk_minutes):
            chunk_start = now - timedelta(minutes=total_minutes - i)
            chunk_end = now - timedelta(minutes=max(0, total_minutes - i - chunk_minutes))
            from_iso = chunk_start.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
            to_iso = chunk_end.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
            chunks.append((from_iso, to_iso, str(int(chunk_start.timestamp() * 1000)), str(int(chunk_end.timestamp() * 1000))))
        return chunks

    def _fetch_single_chunk(self, from_iso, to_iso, from_timestamp, to_timestamp, chunk_num, total_chunks):
        payload = self._build_request_logs_query_payload(from_iso, to_iso, from_timestamp, to_timestamp)
        try:
            response = requests.post(self.grafana_url, headers=self.headers, json=payload, timeout=60)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch chunk {chunk_num}: {e}")
            return {}

    def _combine_responses(self, responses):
        valid_responses = [r for r in responses if r and 'results' in r]
        if not valid_responses:
            return {}
        combined = valid_responses[0].copy()
        if len(valid_responses) == 1:
            return combined
        combined_frames = []
        for response in valid_responses:
            if 'results' in response and 'A' in response['results'] and 'frames' in response['results']['A']:
                combined_frames.extend(response['results']['A']['frames'])
        if combined_frames:
            combined['results']['A']['frames'] = combined_frames
        return combined

    def fetch_request_logs(self, hours_back=24, max_workers=20):
        if USE_MOCK_DATA:
            from mock_data import generate_mock_request_logs
            self.logger.info(f"[MOCK] Generating mock request logs for last {hours_back} hours")
            return generate_mock_request_logs(num_logs=250)

        start_time = time.time()
        self.logger.info(f"Fetching request logs from last {hours_back} hours")
        chunks = self._get_time_chunks(hours_back, 30)
        responses = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_chunk = {
                executor.submit(self._fetch_single_chunk, *chunk, i, len(chunks)): i
                for i, chunk in enumerate(chunks, 1)
            }
            for future in as_completed(future_to_chunk):
                try:
                    result = future.result()
                    if result:
                        responses.append(result)
                except Exception as e:
                    self.logger.error(f"Chunk failed: {e}")
        return self._combine_responses(responses)

    def _parse_log_message(self, log_message):
        try:
            log_content_match = re.search(r'log="(.+)"$', log_message)
            if not log_content_match:
                return None
            log_content = log_content_match.group(1)

            request_id_match = re.search(r'([a-f0-9]{32},[a-f0-9-]{36})', log_content)
            if not request_id_match:
                return None
            request_id = request_id_match.group(1)
            trace_id, span_id = request_id.split(',')

            acc_match = re.search(r'Acc : (\S+)', log_content)
            user_match = re.search(r'User : (\S+)', log_content)
            project_match = re.search(r'Project : (\S+)', log_content)

            code_location_match = re.search(r'-([^-]+):(\d+) - (\w+) -', log_content)
            if not code_location_match:
                return None
            module = code_location_match.group(1)
            line_number = int(code_location_match.group(2))
            log_level = code_location_match.group(3)

            json_match = re.search(r"({.+})$", log_content)
            if not json_match:
                return None
            try:
                json_str = json_match.group(1).replace("'", '"')
                request_data = json.loads(json_str)
            except (json.JSONDecodeError, ValueError):
                try:
                    request_data = ast.literal_eval(json_match.group(1))
                except (ValueError, SyntaxError):
                    return None

            account_id, account_name = None, None
            if acc_match:
                acc_parts = acc_match.group(1).strip().split('-', 1)
                account_id = acc_parts[0]
                account_name = acc_parts[1] if len(acc_parts) >= 2 else None

            project_id, project_name = None, None
            if project_match:
                proj_info = project_match.group(1).strip()
                if proj_info != '---':
                    proj_parts = proj_info.split('-', 1)
                    project_id = proj_parts[0]
                    project_name = proj_parts[1] if len(proj_parts) >= 2 else None

            http_path = request_data.get('path', '')
            api_version, service, action = None, None, None
            if http_path.startswith('/api/'):
                parts = http_path.split('/')
                api_version = parts[2] if len(parts) >= 3 else None
                service = parts[3] if len(parts) >= 4 else None
                action = parts[4] if len(parts) >= 5 else None

            status_code = request_data.get('status', 0)
            success = 200 <= status_code < 300

            return {
                'raw_log': log_message, 'request_id': request_id,
                'trace_id': trace_id, 'span_id': span_id,
                'account_id': account_id, 'account_name': account_name,
                'user_id': user_match.group(1).strip() if user_match else None,
                'study_id': project_id, 'study_name': project_name,
                'http_method': request_data.get('method'),
                'http_path': http_path, 'api_version': api_version,
                'service': service, 'action': action,
                'status_code': status_code, 'status_text': "OK" if success else "Error",
                'success': success,
                'response_time_ms': request_data.get('time (ms) ', request_data.get('time (ms)', 0)),
                'log_level': log_level, 'module': module,
                'line_number': line_number,
                'function_name': module.split('.')[-1] if '.' in module else None,
                'code_location': f"{module}:{line_number}",
                'kubernetes_namespace': self.namespace,
                'kubernetes_pod': None, 'kubernetes_container': None,
                'request_args': json.dumps(request_data.get('args', {})) if request_data.get('args') else None
            }
        except Exception:
            return None

    def extract_request_logs_and_data(self, grafana_response):
        request_ids = set()
        all_request_logs = []
        if not grafana_response or 'results' not in grafana_response:
            return request_ids, all_request_logs
        results = grafana_response.get('results', {})
        if 'A' not in results or 'frames' not in results['A']:
            return request_ids, all_request_logs

        for frame in results['A']['frames']:
            if 'data' not in frame or 'values' not in frame['data']:
                continue
            values = frame['data']['values']
            if len(values) < 3:
                continue
            kubernetes_metadata = values[0]
            timestamps = values[1]
            log_messages = values[2]

            for i, log_message in enumerate(log_messages):
                if not isinstance(log_message, str):
                    continue
                parsed_data = self._parse_log_message(log_message)
                if not parsed_data:
                    continue
                if i < len(timestamps):
                    ts_val = timestamps[i]
                    if isinstance(ts_val, (int, float)):
                        if ts_val > 1e12:
                            ts_sec = ts_val / 1000
                        elif ts_val > 1e9:
                            ts_sec = ts_val
                        else:
                            ts_sec = ts_val / 1_000_000_000
                        parsed_data['request_timestamp'] = datetime.fromtimestamp(ts_sec, tz=timezone.utc).isoformat()
                if i < len(kubernetes_metadata) and isinstance(kubernetes_metadata[i], dict):
                    k8s = kubernetes_metadata[i]
                    parsed_data.update({
                        'kubernetes_pod': k8s.get('kubernetes_pod_name'),
                        'kubernetes_container': k8s.get('kubernetes_container_name'),
                        'kubernetes_pod_id': k8s.get('kubernetes_pod_id'),
                        'kubernetes_pod_ip': k8s.get('kubernetes_pod_ip'),
                        'kubernetes_host': k8s.get('kubernetes_host'),
                        'kubernetes_container_image': k8s.get('kubernetes_container_image'),
                        'pod_template_hash': k8s.get('pod_template_hash'),
                        'cluster': k8s.get('cluster'),
                    })
                all_request_logs.append(parsed_data)
                request_ids.add(parsed_data['request_id'])

        self.logger.info(f"Parsed {len(all_request_logs)} request logs, {len(request_ids)} distinct IDs")
        return request_ids, all_request_logs

    def _add_week_segmentation(self, request_logs, hours_back):
        now = datetime.now(timezone.utc)
        week2_start = now - timedelta(days=7)
        week1_start = now - timedelta(days=14)

        segmented = []
        for log in request_logs:
            log_copy = log.copy()
            ts = log.get('request_timestamp')
            if ts:
                try:
                    log_time = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    if log_time.tzinfo is None:
                        log_time = log_time.replace(tzinfo=timezone.utc)
                    if log_time >= week2_start:
                        log_copy['week_number'] = 2
                        log_copy['week_start_date'] = week2_start.isoformat()
                        log_copy['week_end_date'] = now.isoformat()
                    elif log_time >= week1_start:
                        log_copy['week_number'] = 1
                        log_copy['week_start_date'] = week1_start.isoformat()
                        log_copy['week_end_date'] = week2_start.isoformat()
                    else:
                        log_copy['week_number'] = 0
                        log_copy['week_start_date'] = None
                        log_copy['week_end_date'] = None
                except (ValueError, TypeError):
                    log_copy['week_number'] = 2
                    log_copy['week_start_date'] = week2_start.isoformat()
                    log_copy['week_end_date'] = now.isoformat()
            else:
                log_copy['week_number'] = 2
                log_copy['week_start_date'] = week2_start.isoformat()
                log_copy['week_end_date'] = now.isoformat()
            segmented.append(log_copy)
        return segmented

    def _save_to_database(self, result):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM request_logs')
                for log_data in result.request_logs:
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
                        log_data['raw_log'], log_data['request_id'], log_data['trace_id'],
                        log_data['span_id'], log_data['account_id'], log_data['account_name'],
                        log_data['user_id'], log_data['study_id'], log_data['study_name'],
                        log_data['http_method'], log_data['http_path'], log_data['api_version'],
                        log_data['service'], log_data['action'], log_data['status_code'],
                        log_data['status_text'], log_data['success'], log_data['response_time_ms'],
                        log_data['log_level'], log_data['module'], log_data['line_number'],
                        log_data['function_name'], log_data['code_location'],
                        log_data['kubernetes_namespace'], log_data['kubernetes_pod'],
                        log_data['kubernetes_container'], log_data.get('kubernetes_pod_id'),
                        log_data.get('kubernetes_pod_ip'), log_data.get('kubernetes_host'),
                        log_data.get('kubernetes_container_image'), log_data.get('pod_template_hash'),
                        log_data.get('cluster'), log_data['request_args'],
                        log_data.get('request_timestamp'), result.extraction_timestamp, result.time_range,
                        log_data.get('week_number'), log_data.get('week_start_date'), log_data.get('week_end_date')
                    ))
                conn.commit()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to save to database: {e}")

    def extract_request_logs(self, hours_back=336):
        grafana_response = self.fetch_request_logs(hours_back)
        request_ids, request_logs = self.extract_request_logs_and_data(grafana_response)
        request_logs_with_weeks = self._add_week_segmentation(request_logs, hours_back)

        from_iso, to_iso, _, _ = self._get_time_range(hours_back)
        time_range = f"{from_iso} to {to_iso}"

        return RequestLogResult(
            total_request_logs=len(request_logs_with_weeks),
            distinct_request_ids=list(request_ids),
            time_range=time_range,
            extraction_timestamp=datetime.now(timezone.utc).isoformat(),
            request_logs=request_logs_with_weeks
        )

    def save_results(self, result, output_file="request_logs.json"):
        output_data = {
            "extraction_timestamp": result.extraction_timestamp,
            "time_range": result.time_range,
            "summary": {"total_request_logs": result.total_request_logs, "distinct_request_ids_count": len(result.distinct_request_ids)},
            "request_logs": result.request_logs
        }
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        self._save_to_database(result)
        return output_file


def create_request_log_extractor():
    if USE_MOCK_DATA:
        return RequestLogExtractor()
    grafana_url = os.getenv('GRAFANA_URL')
    session_cookie = os.getenv('GRAFANA_SESSION_COOKIE')
    return RequestLogExtractor(grafana_url, session_cookie)
