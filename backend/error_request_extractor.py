#!/usr/bin/env python3
"""
Error Request ID Extractor
Extracts all distinct request IDs that had errors from Grafana logs (or mock data).
"""

import requests
import json
import os
import re
import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

USE_MOCK_DATA = os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'


@dataclass
class ErrorRequestResult:
    total_error_logs: int
    distinct_request_ids: List[str]
    request_id_counts: Dict[str, int]
    time_range: str
    extraction_timestamp: str
    error_logs: List[str]


class ErrorRequestExtractor:
    """Extracts distinct request IDs that had errors from Grafana logs."""

    def __init__(self, grafana_url: str = None, session_cookie: str = None, db_path: str = "error_requests.db"):
        self.grafana_url = grafana_url or os.getenv('GRAFANA_URL', '')
        self.session_cookie = session_cookie or ''
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self.datasource_uid = os.getenv('DATASOURCE_UID', '250')
        self.namespace = os.getenv('NAMESPACE', 'app-backend')
        self.app_name = os.getenv('APP_NAME', 'app-backend')
        self.cluster_name = os.getenv('CLUSTER_NAME', 'prod-cluster-01')

        self._init_error_categories()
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

    def _init_error_categories(self):
        self.error_categories = {
            'DB_ERROR': [
                'sqlalchemy', 'psycopg', 'postgresql', 'database', 'connection pool',
                'sql', 'cursor', 'transaction', 'rollback', 'commit', 'deadlock',
                'constraint', 'foreign key', 'unique constraint', 'integrity error'
            ],
            'AUTH_ERROR': [
                'access denied', 'unauthorized', 'unauthorised', 'authentication',
                'permission', 'forbidden', 'invalid token', 'expired token',
                'login failed', 'invalid credentials', 'session expired',
            ],
            'CONNECTION_ERROR': [
                'connection pool', 'http connection', 'connection timeout',
                'connection refused', 'connection reset', 'network error',
                'timeout', 'socket error', 'connection failed', 'unreachable',
            ],
            'VALIDATION_ERROR': [
                'validation error', 'invalid input', 'bad request', 'malformed',
                'invalid format', 'schema validation', 'field required',
            ],
            'SESSION_ERROR': [
                'session', 'session expired', 'session invalid', 'session not found',
            ],
            'FILE_ERROR': [
                'file not found', 'permission denied', 'disk space', 'io error',
            ],
            'EXTERNAL_API_ERROR': [
                'api error', 'service unavailable', 'external service',
                'third party', 'upstream', 'gateway timeout',
            ],
            'MEMORY_ERROR': [
                'out of memory', 'memory error', 'allocation failed',
            ],
            'CONFIGURATION_ERROR': [
                'configuration', 'config error', 'missing property',
            ]
        }

    def _categorize_error(self, error_message: str) -> str:
        if not error_message:
            return 'UNKNOWN'
        error_lower = error_message.lower()
        for category, patterns in self.error_categories.items():
            for pattern in patterns:
                if pattern in error_lower:
                    return category
        return 'UNKNOWN'

    def _init_database(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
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
                conn.commit()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise

    def _get_time_range(self, hours_back: int = None) -> Tuple[str, str, str, str]:
        if hours_back is None:
            hours_back = int(os.getenv('LOG_TIME_RANGE_HOURS', 24))
        now = datetime.now(timezone.utc)
        past_time = now - timedelta(hours=hours_back)
        from_iso = past_time.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        to_iso = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        from_timestamp = str(int(past_time.timestamp() * 1000))
        to_timestamp = str(int(now.timestamp() * 1000))
        return from_iso, to_iso, from_timestamp, to_timestamp

    def _build_error_logs_query_payload(self, from_iso, to_iso, from_timestamp, to_timestamp):
        return {
            "queries": [{
                "refId": "A",
                "datasource": {"type": "loki", "uid": self.datasource_uid},
                "editorMode": "builder",
                "expr": f'{{kubernetes_namespace_name="{self.namespace}", app="{self.app_name}"}} |= `- ERROR -`',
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
        payload = self._build_error_logs_query_payload(from_iso, to_iso, from_timestamp, to_timestamp)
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

    def fetch_error_logs(self, hours_back=24, max_workers=20):
        if USE_MOCK_DATA:
            from mock_data import generate_mock_error_requests
            self.logger.info(f"[MOCK] Generating mock error logs for last {hours_back} hours")
            return generate_mock_error_requests(num_requests=15)

        start_time = time.time()
        self.logger.info(f"Fetching error logs from last {hours_back} hours")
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

    def extract_request_ids_and_logs(self, grafana_response):
        request_ids = set()
        all_error_logs = []
        if not grafana_response or 'results' not in grafana_response:
            return request_ids, all_error_logs
        results = grafana_response.get('results', {})
        if 'A' not in results or 'frames' not in results['A']:
            return request_ids, all_error_logs

        request_id_pattern = r'([a-f0-9]{32},[a-f0-9-]{36})'
        for frame in results['A']['frames']:
            if 'data' not in frame or 'values' not in frame['data']:
                continue
            values = frame['data']['values']
            if len(values) < 3:
                continue
            for log_message in values[2]:
                if isinstance(log_message, str):
                    all_error_logs.append(log_message)
                    matches = re.findall(request_id_pattern, log_message)
                    for match in matches:
                        request_ids.add(match)

        self.logger.info(f"Found {len(request_ids)} distinct request IDs from {len(all_error_logs)} error logs")
        return request_ids, all_error_logs

    def count_request_id_occurrences(self, grafana_response, request_ids):
        request_id_counts = {req_id: 0 for req_id in request_ids}
        if not grafana_response or 'results' not in grafana_response:
            return request_id_counts
        results = grafana_response.get('results', {})
        if 'A' not in results or 'frames' not in results['A']:
            return request_id_counts
        for frame in results['A']['frames']:
            if 'data' not in frame or 'values' not in frame['data']:
                continue
            values = frame['data']['values']
            if len(values) < 3:
                continue
            for log_message in values[2]:
                if isinstance(log_message, str):
                    for req_id in request_ids:
                        if req_id in log_message:
                            request_id_counts[req_id] += 1
        return request_id_counts

    def extract_error_request_ids(self, hours_back=24):
        grafana_response = self.fetch_error_logs(hours_back)
        request_ids, error_logs = self.extract_request_ids_and_logs(grafana_response)
        request_id_counts = self.count_request_id_occurrences(grafana_response, request_ids)
        total_error_logs = sum(request_id_counts.values())
        sorted_request_ids = sorted(request_ids, key=lambda x: request_id_counts[x], reverse=True)

        from_iso, to_iso, _, _ = self._get_time_range(hours_back)
        time_range = f"{from_iso} to {to_iso}"

        return ErrorRequestResult(
            total_error_logs=total_error_logs,
            distinct_request_ids=sorted_request_ids,
            request_id_counts=request_id_counts,
            time_range=time_range,
            extraction_timestamp=datetime.now(timezone.utc).isoformat(),
            error_logs=error_logs
        )

    def _save_to_database(self, result):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM error_logs')
                cursor.execute('DELETE FROM error_requests')

                request_categories = {}
                for req_id in result.distinct_request_ids:
                    req_error_logs = [log for log in result.error_logs if req_id in log]
                    categories = [self._categorize_error(log) for log in req_error_logs]
                    category = 'UNKNOWN'
                    for cat in categories:
                        if cat != 'UNKNOWN':
                            category = cat
                            break
                    request_categories[req_id] = category

                for req_id in result.distinct_request_ids:
                    cursor.execute('INSERT INTO error_requests (request_id, error_count, category, extraction_timestamp, time_range) VALUES (?, ?, ?, ?, ?)',
                        (req_id, result.request_id_counts[req_id], request_categories[req_id], result.extraction_timestamp, result.time_range))

                request_id_pattern = r'([a-f0-9]{32},[a-f0-9-]{36})'
                for error_log in result.error_logs:
                    category = self._categorize_error(error_log)
                    matches = re.findall(request_id_pattern, error_log)
                    for req_id in matches:
                        cursor.execute('INSERT INTO error_logs (request_id, error_message, category, extraction_timestamp) VALUES (?, ?, ?, ?)',
                            (req_id, error_log, category, result.extraction_timestamp))

                conn.commit()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to save to database: {e}")

    def save_results(self, result, output_file="error_request_ids.json"):
        output_data = {
            "extraction_timestamp": result.extraction_timestamp,
            "time_range": result.time_range,
            "summary": {"total_error_logs": result.total_error_logs, "distinct_request_ids_count": len(result.distinct_request_ids)},
            "request_ids": [{"request_id": req_id, "error_count": result.request_id_counts[req_id]} for req_id in result.distinct_request_ids],
            "error_logs": result.error_logs
        }
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        self._save_to_database(result)
        self.logger.info(f"Results saved to {output_file} and database {self.db_path}")
        return output_file


def create_error_extractor():
    if USE_MOCK_DATA:
        return ErrorRequestExtractor()
    grafana_url = os.getenv('GRAFANA_URL')
    session_cookie = os.getenv('GRAFANA_SESSION_COOKIE')
    return ErrorRequestExtractor(grafana_url, session_cookie)
