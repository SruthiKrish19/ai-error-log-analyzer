#!/usr/bin/env python3
"""
LangGraph AI Request Log Analyzer
Analyzes request logs to extract API details using Claude AI.
"""

import os
import sys
import json
import traceback
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage
from typing_extensions import TypedDict
from typing import Annotated
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RequestAnalysisState(TypedDict):
    messages: Annotated[list, add_messages]
    request_id: str
    request_logs: str
    analysis_result: Optional[Dict]


class RequestAnalyzerAI:
    """AI-powered request log analyzer using LangGraph"""

    def __init__(self):
        self.model = ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
            anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
            max_tokens=4096,
        )
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(RequestAnalysisState)
        builder.add_node("load_request_logs", self._load_request_logs_node)
        builder.add_node("analyze_requests", self._analyze_requests_node)
        builder.add_node("format_results", self._format_results_node)
        builder.add_edge(START, "load_request_logs")
        builder.add_edge("load_request_logs", "analyze_requests")
        builder.add_edge("analyze_requests", "format_results")
        builder.add_edge("format_results", END)
        return builder.compile()

    def _load_request_logs_node(self, state):
        request_id = state["request_id"]
        logs_folder = f"logs_{request_id}"
        if not os.path.exists(logs_folder):
            return {**state, "messages": [HumanMessage(content=f"Error: Logs folder '{logs_folder}' not found")], "request_logs": ""}
        request_logs_path = os.path.join(logs_folder, "request_logs.txt")
        request_logs = ""
        if os.path.exists(request_logs_path):
            with open(request_logs_path, 'r', encoding='utf-8') as f:
                request_logs = f.read()
        return {**state, "request_logs": request_logs, "messages": [HumanMessage(content=f"Loaded request logs for: {request_id}")]}

    def _analyze_requests_node(self, state):
        request_logs = state["request_logs"]
        if not request_logs:
            return {**state, "messages": state["messages"] + [AIMessage(content="No request logs found")]}

        prompt = f"""You are an expert API log analyzer. Analyze the following request logs to extract detailed information.

REQUEST LOGS:
{request_logs}

PARSING CONTEXT:
- "Acc : 1-acme-corp" -> account_id: "1", account_name: "acme-corp"
- "User : 101" -> user_id: "101"
- "Project : 10-Q1_Analytics_Dashboard" -> study_id: "10", study_name: "Q1_Analytics_Dashboard"

Provide analysis in JSON format:
{{
    "api_details": {{"method": "HTTP method", "path": "endpoint", "status_code": "status", "response_time_ms": 0, "timestamp": "..."}},
    "request_payload": {{"headers": {{}}, "body": {{}}, "query_parameters": {{}}}},
    "account_info": {{"account_id": "...", "account_name": "...", "organization": "..."}},
    "study_info": {{"study_id": "...", "study_name": "...", "study_type": "..."}},
    "user_info": {{"user_id": "...", "username": "...", "email": "..."}},
    "additional_details": {{"ip_address": "...", "user_agent": "...", "session_id": "...", "correlation_id": "...", "platform": "...", "api_version": "..."}}
}}

Extract actual values from logs. Use null for unavailable fields."""

        messages = [HumanMessage(content=prompt)]
        response = self.model.invoke(messages)

        try:
            response_text = response.content
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            else:
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                json_text = response_text[json_start:json_end]
            analysis_result = json.loads(json_text)
        except (json.JSONDecodeError, ValueError):
            analysis_result = {
                "api_details": {"method": "N/A", "path": "N/A", "status_code": "N/A", "response_time_ms": "N/A", "timestamp": "N/A"},
                "request_payload": {"headers": {}, "body": {}, "query_parameters": {}},
                "account_info": {"account_id": "N/A", "account_name": "N/A", "organization": "N/A"},
                "study_info": {"study_id": "N/A", "study_name": "N/A", "study_type": "N/A"},
                "user_info": {"user_id": "N/A", "username": "N/A", "email": "N/A"},
                "additional_details": {"ip_address": "N/A", "user_agent": "N/A", "session_id": "N/A", "correlation_id": "N/A", "platform": "N/A", "api_version": "N/A"}
            }

        return {**state, "analysis_result": analysis_result, "messages": state["messages"] + [AIMessage(content="Analysis completed")]}

    def _format_results_node(self, state):
        analysis = state.get("analysis_result", {})
        request_id = state["request_id"]
        logs_folder = f"logs_{request_id}"

        formatted_output = json.dumps(analysis, indent=2) if analysis else "No results"

        if os.path.exists(logs_folder) and analysis:
            with open(os.path.join(logs_folder, "request_analysis.txt"), 'w', encoding='utf-8') as f:
                f.write(formatted_output)
            with open(os.path.join(logs_folder, "request_analysis.json"), 'w', encoding='utf-8') as f:
                json.dump(analysis, f, indent=2, ensure_ascii=False)

        return {**state, "messages": state["messages"] + [AIMessage(content=formatted_output)]}

    def analyze_request_logs(self, request_id: str) -> str:
        logger.info(f"Analyzing request logs for: {request_id}")
        try:
            initial_state = {"messages": [], "request_id": request_id, "request_logs": "", "analysis_result": None}
            result = self.graph.invoke(initial_state)
            return result["messages"][-1].content
        except Exception as e:
            logger.error(f"Error: {str(e)}")
            traceback.print_exc()
            return f"Error during analysis: {str(e)}"


def main():
    if len(sys.argv) != 2:
        print("Usage: python request_analyzer_ai.py <request_id>")
        sys.exit(1)
    try:
        analyzer = RequestAnalyzerAI()
        print(analyzer.analyze_request_logs(sys.argv[1]))
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
