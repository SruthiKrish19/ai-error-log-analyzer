import requests
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Tuple, Optional
import re
import logging
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

USE_MOCK_DATA = os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'


@dataclass
class LogEntry:
    """Represents a single log entry with timestamps and metadata."""
    line: str
    timestamp_ns: str  # nanosecond timestamp
    timestamp_ms: str  # millisecond timestamp
    fields: Dict


@dataclass
class AnalysisResult:
    """Contains the complete analysis results for a request ID."""
    request_id: str
    total_logs: int
    error_logs_count: int
    all_logs: List[LogEntry]
    error_logs: List[LogEntry]
    context_logs: List[LogEntry]
    api_requests: List[Dict]


class GrafanaLogAnalyzer:
    """Analyzes Grafana/Loki logs for specific request IDs and extracts error context."""

    CONTEXT_WINDOW_MS = 7200000  # 2 hours in milliseconds

    def __init__(self, grafana_url: str = None, session_cookie: str = None):
        self.grafana_url = grafana_url or os.getenv('GRAFANA_URL', '')
        self.session_cookie = session_cookie or ''
        self.logger = self._setup_logging()
        self.datasource_uid = os.getenv('DATASOURCE_UID', '250')
        self.namespace = os.getenv('NAMESPACE', 'app-backend')
        self.app_name = os.getenv('APP_NAME', 'app-backend')
        self.cluster_name = os.getenv('CLUSTER_NAME', 'prod-cluster-01')
        if not USE_MOCK_DATA:
            self.headers = self._build_headers(self.session_cookie)

    def _setup_logging(self) -> logging.Logger:
        logger = logging.getLogger(__name__)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def _build_headers(self, session_cookie: str) -> Dict[str, str]:
        return {
            'User-Agent': 'Mozilla/5.0',
            'Accept': 'application/json, text/plain, */*',
            'Connection': 'keep-alive',
            'Cookie': f'grafana_session={session_cookie}',
            'content-type': 'application/json',
            'x-datasource-uid': self.datasource_uid,
            'x-grafana-org-id': '1',
            'x-plugin-id': 'loki',
        }

    def _get_time_range(self, hours_back: int = None) -> Tuple[str, str, str, str]:
        if hours_back is None:
            hours_back = int(os.getenv('LOG_TIME_RANGE_HOURS', 72))

        now = datetime.now(timezone.utc)
        past_time = now - timedelta(hours=hours_back)

        from_iso = past_time.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        to_iso = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'

        from_timestamp = str(int(past_time.timestamp() * 1000))
        to_timestamp = str(int(now.timestamp() * 1000))

        return from_iso, to_iso, from_timestamp, to_timestamp

    def _build_log_query_payload(self, request_id: str, from_iso: str, to_iso: str,
                                from_timestamp: str, to_timestamp: str) -> Dict:
        return {
            "queries": [
                {
                    "refId": "A",
                    "datasource": {"type": "loki", "uid": self.datasource_uid},
                    "editorMode": "builder",
                    "expr": f'{{kubernetes_namespace_name="{self.namespace}", app="{self.app_name}"}} |= `{request_id}`',
                    "queryType": "range",
                    "maxLines": 5000,
                    "resolution": 1,
                    "legendFormat": "",
                    "datasourceId": 250,
                    "intervalMs": 60000,
                    "maxDataPoints": 1527
                }
            ],
            "range": {"from": from_iso, "to": to_iso, "raw": {"from": from_iso, "to": to_iso}},
            "from": from_timestamp,
            "to": to_timestamp
        }

    def filter_logs_by_request_id(self, request_id: str) -> Dict:
        from_iso, to_iso, from_timestamp, to_timestamp = self._get_time_range()
        payload = self._build_log_query_payload(request_id, from_iso, to_iso, from_timestamp, to_timestamp)

        try:
            response = requests.post(self.grafana_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch logs for request ID {request_id}: {e}")
            raise

    def convert_to_download_format(self, grafana_response: Dict) -> List[LogEntry]:
        log_entries = []
        try:
            results = grafana_response.get('results', {})
            for ref_id in ['A', 'log-row-context-query-A', 'log-row-context-query-backward', 'log-row-context-query-forward']:
                if ref_id in results and results[ref_id].get('frames'):
                    frame = results[ref_id]['frames'][0]
                    data_values = frame['data']['values']
                    if len(data_values) >= 3:
                        labels_list = data_values[0]
                        timestamps_ms = data_values[1]
                        lines = data_values[2]
                        timestamps_ns = data_values[3] if len(data_values) >= 4 else None
                        for i in range(len(timestamps_ms)):
                            timestamp_ms = str(timestamps_ms[i])
                            timestamp_ns = str(timestamps_ns[i]) if timestamps_ns else timestamp_ms
                            entry = LogEntry(line=lines[i], timestamp_ns=timestamp_ns, timestamp_ms=timestamp_ms, fields=labels_list[i])
                            log_entries.append(entry)
                    if ref_id == 'A':
                        break
        except (KeyError, IndexError) as e:
            self.logger.error(f"Error converting response: {e}")
        return log_entries

    def extract_error_logs(self, logs: List[LogEntry]) -> List[LogEntry]:
        error_logs = []
        for log in logs:
            if re.search('- ERROR -', log.line, re.IGNORECASE):
                error_logs.append(log)
        return error_logs

    def _build_context_query_payload(self, direction: str, max_lines: int,
                                   from_ts_ms: int, to_ts_ms: int) -> Dict:
        from_iso = datetime.fromtimestamp(from_ts_ms / 1000).strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        to_iso = datetime.fromtimestamp(to_ts_ms / 1000).strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-3] + 'Z'
        return {
            "queries": [
                {
                    "expr": f'{{app="{self.app_name}",cluster="{self.cluster_name}"}}',
                    "queryType": "range",
                    "refId": f"log-row-context-query-{direction}",
                    "maxLines": max_lines,
                    "direction": direction,
                    "legendFormat": "",
                    "datasource": {"type": "loki", "uid": self.datasource_uid},
                    "datasourceId": 250,
                    "intervalMs": self.CONTEXT_WINDOW_MS
                }
            ],
            "range": {"from": from_iso, "to": to_iso, "raw": {"from": from_iso, "to": to_iso}},
            "from": str(from_ts_ms),
            "to": str(to_ts_ms)
        }

    def get_context_around_error(self, error_timestamp_ms: str, lines_before: int = 100, lines_after: int = 100) -> Dict:
        error_ts_ms = int(error_timestamp_ms)
        backward_ts_ms = error_ts_ms - self.CONTEXT_WINDOW_MS
        forward_ts_ms = error_ts_ms + self.CONTEXT_WINDOW_MS

        backward_payload = self._build_context_query_payload("backward", lines_before, backward_ts_ms, error_ts_ms)
        forward_payload = self._build_context_query_payload("forward", lines_after, error_ts_ms, forward_ts_ms)

        try:
            backward_response = requests.post(self.grafana_url, headers=self.headers, json=backward_payload, timeout=30)
            backward_response.raise_for_status()
            backward_data = backward_response.json()

            forward_response = requests.post(self.grafana_url, headers=self.headers, json=forward_payload, timeout=30)
            forward_response.raise_for_status()
            forward_data = forward_response.json()

            return {
                "results": {
                    "log-row-context-query-backward": backward_data.get("results", {}).get("log-row-context-query-backward", {}),
                    "log-row-context-query-forward": forward_data.get("results", {}).get("log-row-context-query-forward", {})
                }
            }
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch context for timestamp {error_timestamp_ms}: {e}")
            return {"results": {}}

    def analyze_request_logs(self, request_id: str) -> AnalysisResult:
        """Analyze logs for a specific request ID."""
        self.logger.info(f"Starting analysis for request ID: {request_id}")
        api_requests = []

        if USE_MOCK_DATA:
            from mock_data import generate_mock_request_analysis
            mock = generate_mock_request_analysis(request_id)
            all_logs = [LogEntry(**e) for e in mock["all_logs"]]
            error_logs = [LogEntry(**e) for e in mock["error_logs"]]
            context_logs = [LogEntry(**e) for e in mock["context_logs"]]
            self.logger.info(f"[MOCK] Generated {len(all_logs)} logs, {len(error_logs)} errors, {len(context_logs)} context")
        else:
            raw_response = self.filter_logs_by_request_id(request_id)
            all_logs = self.convert_to_download_format(raw_response)
            error_logs = self.extract_error_logs(all_logs)

            context_logs = []
            if error_logs:
                for i, error_log in enumerate(error_logs):
                    context_response = self.get_context_around_error(error_log.timestamp_ms)
                    if context_response:
                        context_logs.extend(self.convert_to_download_format(context_response))

        self.logger.info(f"Analysis complete: {len(all_logs)} total, {len(error_logs)} errors, {len(context_logs)} context")

        return AnalysisResult(
            request_id=request_id,
            total_logs=len(all_logs),
            error_logs_count=len(error_logs),
            all_logs=all_logs,
            error_logs=error_logs,
            context_logs=context_logs,
            api_requests=api_requests
        )

    def _create_output_folder(self, request_id: str) -> str:
        folder_name = f"logs_{request_id}"
        if os.path.exists(folder_name):
            return folder_name
        os.makedirs(folder_name)
        return folder_name

    def _save_logs_to_txt(self, logs: List[LogEntry], folder_path: str, filename: str) -> str:
        filepath = os.path.join(folder_path, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            for log in logs:
                f.write(log.line + '\n')
        return filepath

    def _convert_analysis_result_to_dict(self, result: AnalysisResult) -> Dict:
        return {
            "request_id": result.request_id,
            "total_logs": result.total_logs,
            "error_logs_count": result.error_logs_count,
            "all_logs": [{"line": log.line, "timestamp": log.timestamp_ns, "timestamp_ms": log.timestamp_ms, "fields": log.fields} for log in result.all_logs],
            "error_logs": [{"line": log.line, "timestamp": log.timestamp_ns, "timestamp_ms": log.timestamp_ms, "fields": log.fields} for log in result.error_logs],
            "context_logs": [{"line": log.line, "timestamp": log.timestamp_ns, "timestamp_ms": log.timestamp_ms, "fields": log.fields} for log in result.context_logs],
            "api_requests": result.api_requests
        }

    def save_results(self, results: AnalysisResult, folder_path: Optional[str] = None) -> str:
        if not folder_path:
            folder_path = self._create_output_folder(results.request_id)

        results_dict = self._convert_analysis_result_to_dict(results)

        json_file = os.path.join(folder_path, "analysis_results.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results_dict, f, indent=2)

        self._save_logs_to_txt(results.all_logs, folder_path, "request_logs.txt")
        self._save_logs_to_txt(results.error_logs, folder_path, "error_logs.txt")

        if results.context_logs:
            self._save_logs_to_txt(results.context_logs, folder_path, "context_logs.txt")

        api_requests_file = os.path.join(folder_path, "api_requests.json")
        with open(api_requests_file, 'w', encoding='utf-8') as f:
            json.dump(results.api_requests, f, indent=2)

        self.logger.info(f"Results saved to folder: {folder_path}")
        return folder_path


def grafana_log_analyzer():
    if USE_MOCK_DATA:
        return GrafanaLogAnalyzer()
    grafana_url = os.getenv('GRAFANA_URL')
    session_cookie = os.getenv('GRAFANA_SESSION_COOKIE')
    return GrafanaLogAnalyzer(grafana_url, session_cookie)
