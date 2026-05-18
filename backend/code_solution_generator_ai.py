#!/usr/bin/env python3
"""
LangGraph AI Code Solution Generator
Generates fixed code snippets with explanations using Claude AI.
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


class SolutionGeneratorState(TypedDict):
    messages: Annotated[list, add_messages]
    request_id: str
    ai_analysis: Optional[Dict]
    code_context: Optional[Dict]
    solutions: Optional[List[Dict]]


class CodeSolutionGeneratorAI:
    """AI-powered code solution generator using LangGraph"""

    def __init__(self):
        self.model = ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
            anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
            max_tokens=4096,
        )
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(SolutionGeneratorState)
        builder.add_node("load_context", self._load_context_node)
        builder.add_node("analyze_code", self._analyze_code_node)
        builder.add_node("generate_solutions", self._generate_solutions_node)
        builder.add_node("format_output", self._format_output_node)
        builder.add_edge(START, "load_context")
        builder.add_edge("load_context", "analyze_code")
        builder.add_edge("analyze_code", "generate_solutions")
        builder.add_edge("generate_solutions", "format_output")
        builder.add_edge("format_output", END)
        return builder.compile()

    def _load_context_node(self, state):
        request_id = state["request_id"]
        logs_folder = f"logs_{request_id}"
        if not os.path.exists(logs_folder):
            return {**state, "messages": [HumanMessage(content="Logs folder not found")], "ai_analysis": None, "code_context": None}

        ai_analysis = None
        ai_analysis_path = os.path.join(logs_folder, "ai_analysis.json")
        if os.path.exists(ai_analysis_path):
            try:
                with open(ai_analysis_path, 'r', encoding='utf-8') as f:
                    ai_analysis = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load AI analysis: {e}")

        return {**state, "ai_analysis": ai_analysis, "code_context": None, "messages": [HumanMessage(content=f"Loaded context for: {request_id}")]}

    def _analyze_code_node(self, state):
        ai_analysis = state["ai_analysis"]
        if not ai_analysis or not ai_analysis.get("file_locations"):
            return {**state, "messages": state["messages"] + [AIMessage(content="No file locations found")]}

        code_context = {}
        source_path = os.getenv("SOURCE_PATH", "")

        for location in ai_analysis.get("file_locations", []):
            file_path = location.get("file_path", "").replace("app/", "")
            line_number = location.get("line_number", 1)
            full_path = os.path.join(source_path, file_path) if source_path else ""

            if source_path and os.path.exists(full_path):
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    start_line = max(0, line_number - 6)
                    end_line = min(len(lines), line_number + 5)
                    context_lines = [{"line_number": j + 1, "content": lines[j].rstrip(), "is_error_line": (j + 1) == line_number} for j in range(start_line, end_line)]
                    code_context[f"{file_path}:{line_number}"] = {"file_path": file_path, "target_line": line_number, "function_name": location.get("function_name", ""), "lines": context_lines}
                except Exception as e:
                    logger.error(f"Failed to read {full_path}: {e}")

        if not code_context:
            return {**state, "code_context": code_context, "solutions": [], "messages": state["messages"] + [AIMessage(content="No code files found")]}

        return {**state, "code_context": code_context, "messages": state["messages"] + [AIMessage(content="Code context analyzed")]}

    def _generate_solutions_node(self, state):
        ai_analysis = state["ai_analysis"]
        code_context = state["code_context"]

        if not ai_analysis or not code_context:
            return {**state, "solutions": [], "messages": state["messages"] + [AIMessage(content="No context for solution generation")]}

        solutions = []
        for context_key, context_data in code_context.items():
            file_path = context_data["file_path"]
            target_line = context_data["target_line"]
            function_name = context_data["function_name"]
            lines = context_data["lines"]
            code_snippet = "\n".join([f"{line['line_number']:3d}: {line['content']}" for line in lines])

            prompt = f"""You are an expert Python developer. Analyze the problematic code and provide a solution.

CONTEXT:
- File: {file_path}
- Function: {function_name}
- Error Line: {target_line}
- Error Type: {ai_analysis.get('error_type', 'Unknown')}
- Root Cause: {ai_analysis.get('root_cause', 'Unknown')}

CODE:
{code_snippet}

Provide solution in JSON:
{{
    "original_code": "The problematic code",
    "fixed_code": "The corrected code",
    "explanation": "What was wrong and how it's fixed",
    "best_practices": ["Best practice tips"],
    "prevention_tips": ["Prevention tips"],
    "code_improvements": ["Additional improvements"]
}}"""

            try:
                response = self.model.invoke([HumanMessage(content=prompt)])
                response_text = response.content
                if "```json" in response_text:
                    json_start = response_text.find("```json") + 7
                    json_end = response_text.find("```", json_start)
                    json_text = response_text[json_start:json_end].strip()
                else:
                    json_start = response_text.find("{")
                    json_end = response_text.rfind("}") + 1
                    json_text = response_text[json_start:json_end]
                solution_data = json.loads(json_text)
                solution_data.update({"file_path": file_path, "line_number": target_line, "function_name": function_name})
                solutions.append(solution_data)
            except (json.JSONDecodeError, ValueError) as e:
                solutions.append({
                    "file_path": file_path, "line_number": target_line, "function_name": function_name,
                    "original_code": "Unable to extract", "fixed_code": "Unable to generate",
                    "explanation": f"Generation failed: {str(e)}", "best_practices": ["Review manually"],
                    "prevention_tips": ["Add error handling"], "code_improvements": ["Add tests"]
                })

        return {**state, "solutions": solutions, "messages": state["messages"] + [AIMessage(content=f"Generated {len(solutions)} solutions")]}

    def _format_output_node(self, state):
        solutions = state.get("solutions", [])
        request_id = state["request_id"]
        logs_folder = f"logs_{request_id}"

        formatted_output = json.dumps({"solutions": solutions}, indent=2) if solutions else "{}"

        if os.path.exists(logs_folder):
            with open(os.path.join(logs_folder, "code_solutions.json"), 'w', encoding='utf-8') as f:
                json.dump({"solutions": solutions}, f, indent=2, ensure_ascii=False)
            if solutions:
                with open(os.path.join(logs_folder, "code_solutions.txt"), 'w', encoding='utf-8') as f:
                    f.write(formatted_output)

        return {**state, "messages": state["messages"] + [AIMessage(content=formatted_output)]}

    def generate_code_solutions(self, request_id: str) -> str:
        logger.info(f"Generating solutions for: {request_id}")
        try:
            initial_state = {"messages": [], "request_id": request_id, "ai_analysis": None, "code_context": None, "solutions": None}
            result = self.graph.invoke(initial_state)
            return result["messages"][-1].content
        except Exception as e:
            logger.error(f"Error: {e}")
            traceback.print_exc()
            return f"Error: {str(e)}"


def main():
    if len(sys.argv) != 2:
        print("Usage: python code_solution_generator_ai.py <request_id>")
        sys.exit(1)
    try:
        generator = CodeSolutionGeneratorAI()
        print(generator.generate_code_solutions(sys.argv[1]))
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
