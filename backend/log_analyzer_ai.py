#!/usr/bin/env python3
"""
LangGraph AI Log Analyzer
Analyzes error logs and context logs to provide insights using Claude AI.
"""

import os
import sys
import json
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


@dataclass
class LogAnalysisResult:
    error_type: str
    root_cause: str
    possible_solutions: List[str]
    action_items: List[str]
    severity: str
    summary: str


class AnalysisState(TypedDict):
    messages: Annotated[list, add_messages]
    request_id: str
    error_logs: str
    context_logs: str
    analysis_result: Optional[Dict]


class LogAnalyzerAI:
    """AI-powered log analyzer using LangGraph and Claude"""

    def __init__(self):
        self.model = ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
            anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
            max_tokens=4096,
        )
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        builder = StateGraph(AnalysisState)
        builder.add_node("load_logs", self._load_logs_node)
        builder.add_node("analyze_logs", self._analyze_logs_node)
        builder.add_node("format_results", self._format_results_node)
        builder.add_edge(START, "load_logs")
        builder.add_edge("load_logs", "analyze_logs")
        builder.add_edge("analyze_logs", "format_results")
        builder.add_edge("format_results", END)
        return builder.compile()

    def _load_logs_node(self, state: AnalysisState) -> AnalysisState:
        request_id = state["request_id"]
        logs_folder = f"logs_{request_id}"

        if not os.path.exists(logs_folder):
            return {**state, "messages": [HumanMessage(content=f"Error: Logs folder '{logs_folder}' not found")], "error_logs": "", "context_logs": ""}

        error_logs = ""
        error_logs_path = os.path.join(logs_folder, "error_logs.txt")
        if os.path.exists(error_logs_path):
            with open(error_logs_path, 'r', encoding='utf-8') as f:
                error_logs = f.read()

        context_logs = ""
        context_logs_path = os.path.join(logs_folder, "context_logs.txt")
        if os.path.exists(context_logs_path):
            with open(context_logs_path, 'r', encoding='utf-8') as f:
                context_logs = f.read(5000)

        return {**state, "error_logs": error_logs, "context_logs": context_logs, "messages": [HumanMessage(content=f"Loaded logs for request ID: {request_id}")]}

    def _analyze_logs_node(self, state: AnalysisState) -> AnalysisState:
        error_logs = state["error_logs"]
        context_logs = state["context_logs"]

        if not error_logs:
            return {**state, "messages": state["messages"] + [AIMessage(content="No error logs found to analyze")]}

        prompt = f"""You are an expert log analyzer. Analyze the following error logs and context logs to provide detailed insights.

ERROR LOGS:
{error_logs}

CONTEXT LOGS (first 5000 chars):
{context_logs}

Please provide a comprehensive analysis in JSON format with the following structure:
{{
    "error_type": "Brief classification of the error",
    "root_cause": "Detailed explanation of what caused the error",
    "file_locations": [
        {{"file_path": "relative/path/to/file.py", "line_number": 123, "function_name": "function_name"}}
    ],
    "possible_solutions": ["List of potential solutions"],
    "action_items": ["Specific action items"],
    "severity": "HIGH/MEDIUM/LOW",
    "summary": "Brief 2-3 sentence summary"
}}

IMPORTANT: For file_locations, use relative paths, integer line numbers, and exact function names.
Extract location information from stack traces or error messages."""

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
        except (json.JSONDecodeError, ValueError) as e:
            analysis_result = {
                "error_type": "Analysis Error", "root_cause": "Failed to parse AI response",
                "possible_solutions": ["Review logs manually"], "action_items": ["Retry analysis"],
                "severity": "MEDIUM", "summary": f"AI analysis completed but JSON parsing failed: {str(e)}"
            }

        return {**state, "analysis_result": analysis_result, "messages": state["messages"] + [AIMessage(content="Log analysis completed")]}

    def _format_results_node(self, state: AnalysisState) -> AnalysisState:
        analysis = state.get("analysis_result", {})
        request_id = state["request_id"]
        logs_folder = f"logs_{request_id}"

        if not analysis:
            formatted_output = "No analysis results available"
        else:
            formatted_output = f"LOG ANALYSIS RESULTS\n{'='*50}\n"
            formatted_output += f"ERROR TYPE: {analysis.get('error_type', 'Unknown')}\n"
            formatted_output += f"ROOT CAUSE: {analysis.get('root_cause', 'Not identified')}\n"
            formatted_output += f"SEVERITY: {analysis.get('severity', 'Unknown')}\n"
            formatted_output += f"SUMMARY: {analysis.get('summary', 'No summary')}\n"

        if os.path.exists(logs_folder) and analysis:
            with open(os.path.join(logs_folder, "ai_analysis.txt"), 'w', encoding='utf-8') as f:
                f.write(formatted_output)
            with open(os.path.join(logs_folder, "ai_analysis.json"), 'w', encoding='utf-8') as f:
                json.dump(analysis, f, indent=2, ensure_ascii=False)

        return {**state, "messages": state["messages"] + [AIMessage(content=formatted_output)]}

    def analyze_request_logs(self, request_id: str) -> str:
        print(f"Analyzing logs for request ID: {request_id}")
        initial_state = {"messages": [], "request_id": request_id, "error_logs": "", "context_logs": "", "analysis_result": None}
        result = self.graph.invoke(initial_state)
        return result["messages"][-1].content


def main():
    if len(sys.argv) != 2:
        print("Usage: python log_analyzer_ai.py <request_id>")
        sys.exit(1)
    try:
        analyzer = LogAnalyzerAI()
        print(analyzer.analyze_request_logs(sys.argv[1]))
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
