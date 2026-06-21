from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

from app.local_llm import generate_with_ollama
from app.prompts import ANSWER_PROMPT, SYSTEM_PROMPT
from mcp_server.tools.driver_registry import DRIVER_ALIASES, DRIVER_NAMES, display_name_for_alias
from mcp_server.tools.gp_registry import extract_gp_name
from rag.retrieve import RetrievedChunk, retrieve_context


DEFAULT_YEAR = 2024
DEFAULT_GP = "Monaco"

@dataclass
class ToolCallResult:
    name: str
    arguments: Dict[str, Any]
    result: Dict[str, Any] | None = None
    error: str | None = None


@dataclass
class AgentResponse:
    answer: str
    route: str
    assumptions: List[str] = field(default_factory=list)
    retrieved: List[RetrievedChunk] = field(default_factory=list)
    tool_calls: List[ToolCallResult] = field(default_factory=list)


def classify_question(question: str) -> str:
    lower = question.lower()
    knowledge_terms = [
        "what is",
        "define",
        "explain",
        "regulation",
        "rule",
        "undercut",
        "overcut",
        "degradation",
        "safety car",
        "pit stop",
    ]
    data_terms = [
        "compare",
        "pace",
        "stint",
        "lap",
        "result",
        "won",
        "pitted",
        "strategy",
        "could",
        "if",
        "simulate",
        "earlier",
        "later",
    ]
    wants_knowledge = any(term in lower for term in knowledge_terms)
    wants_data = (
        any(term in lower for term in data_terms)
        or any(re.search(rf"\b{re.escape(name.lower())}\b", lower) for name in DRIVER_NAMES)
        or any(re.search(rf"\b{re.escape(alias)}\b", lower) for alias in DRIVER_ALIASES)
    )
    if wants_knowledge and wants_data:
        return "hybrid"
    if wants_data:
        return "mcp"
    return "rag"


def extract_year(question: str) -> int:
    match = re.search(r"\b(20\d{2}|19\d{2})\b", question)
    return int(match.group(1)) if match else DEFAULT_YEAR


def extract_gp(question: str) -> str:
    return extract_gp_name(question) or DEFAULT_GP


def extract_drivers(question: str) -> List[str]:
    lower = question.lower()
    drivers = [name for name in DRIVER_NAMES if re.search(rf"\b{re.escape(name.lower())}\b", lower)]
    for alias in DRIVER_ALIASES:
        if re.search(rf"\b{re.escape(alias)}\b", lower):
            display_name = display_name_for_alias(alias)
            if display_name and display_name not in drivers:
                drivers.append(display_name)
    if "ferrari" in lower and "Leclerc" not in drivers:
        drivers.insert(0, "Leclerc")
    return drivers


def extract_pit_shift(question: str) -> int | None:
    lower = question.lower()
    match = re.search(r"(\d+)\s+laps?\s+(earlier|later)", lower)
    if not match:
        return None
    amount = int(match.group(1))
    return -amount if match.group(2) == "earlier" else amount


def _safe_tool_call(name: str, func, **kwargs) -> ToolCallResult:
    call = ToolCallResult(name=name, arguments=kwargs)
    try:
        call.result = func(**kwargs)
    except Exception as exc:
        call.error = str(exc)
    return call


def run_tools(question: str, year: int, gp: str, drivers: List[str]) -> List[ToolCallResult]:
    try:
        from mcp_server.tools.comparison import compare_drivers
        from mcp_server.tools.race_results import get_race_results
        from mcp_server.tools.strategy import analyze_strategy, simulate_strategy
    except ImportError as exc:
        return [
            ToolCallResult(
                name="mcp_tool_import",
                arguments={"year": year, "gp": gp, "drivers": drivers},
                error=f"{exc}. Install project dependencies with `pip install -r requirements.txt`.",
            )
        ]

    lower = question.lower()
    calls: List[ToolCallResult] = []

    if "result" in lower or "finish" in lower:
        calls.append(_safe_tool_call("get_race_results", get_race_results, year=year, gp=gp))

    if "compare" in lower or "pace" in lower:
        first = drivers[0] if drivers else "Norris"
        second = drivers[1] if len(drivers) > 1 else "Leclerc"
        calls.append(
            _safe_tool_call(
                "compare_drivers",
                compare_drivers,
                year=year,
                gp=gp,
                driver1=first,
                driver2=second,
            )
        )

    if "stint" in lower or "pitted" in lower or "pit" in lower or "strategy" in lower or "undercut" in lower:
        driver = drivers[0] if drivers else "Leclerc"
        calls.append(
            _safe_tool_call(
                "analyze_strategy",
                analyze_strategy,
                year=year,
                gp=gp,
                driver=driver,
            )
        )

    shift = extract_pit_shift(question)
    if "simulate" in lower or "could" in lower or shift is not None:
        driver = drivers[0] if drivers else "Leclerc"
        strategy_call = next((call for call in calls if call.name == "analyze_strategy" and call.result), None)
        actual_pit_lap = None
        if strategy_call and strategy_call.result:
            pit_laps = strategy_call.result.get("pit_laps") or []
            actual_pit_lap = pit_laps[0] if pit_laps else None
        pit_lap = int(actual_pit_lap + shift) if actual_pit_lap and shift is not None else 20
        calls.append(
            _safe_tool_call(
                "simulate_strategy",
                simulate_strategy,
                year=year,
                gp=gp,
                driver=driver,
                pit_lap=pit_lap,
            )
        )

    return calls


def format_rag_context(chunks: List[RetrievedChunk]) -> str:
    if not chunks:
        return "No retrieved context."
    return "\n\n".join(f"[{chunk.source}]\n{chunk.content}" for chunk in chunks)


def format_tool_results(calls: List[ToolCallResult]) -> str:
    if not calls:
        return "No tool calls."
    return "\n\n".join(
        json.dumps(
            {
                "tool": call.name,
                "arguments": call.arguments,
                "result": call.result,
                "error": call.error,
            },
            indent=2,
            default=str,
        )
        for call in calls
    )


def synthesize_with_local_llm(
    question: str,
    assumptions: List[str],
    chunks: List[RetrievedChunk],
    calls: List[ToolCallResult],
) -> str | None:
    prompt = ANSWER_PROMPT.format(
        question=question,
        assumptions="\n".join(assumptions) or "None",
        rag_context=format_rag_context(chunks),
        tool_results=format_tool_results(calls),
    )
    return generate_with_ollama(prompt=prompt, system_prompt=SYSTEM_PROMPT)


def fallback_answer(question: str, route: str, assumptions: List[str], chunks: List[RetrievedChunk], calls: List[ToolCallResult]) -> str:
    lines = [f"Route used: {route.upper()}."]
    if assumptions:
        lines.append("Assumptions: " + " ".join(assumptions))

    successful_calls = [call for call in calls if call.result]
    failed_calls = [call for call in calls if call.error]

    if chunks:
        lines.append("Relevant knowledge:")
        for chunk in chunks[:2]:
            preview = chunk.content[:500].strip()
            lines.append(f"- {preview} (source: {chunk.source})")

    for call in successful_calls:
        if call.name == "compare_drivers":
            lines.append(call.result.get("interpretation", "Driver comparison completed."))
        elif call.name == "simulate_strategy":
            lines.append(call.result.get("interpretation", "Strategy simulation completed."))
            if call.result.get("model_note"):
                lines.append(call.result["model_note"])
        elif call.name == "analyze_strategy":
            stints = call.result.get("strategy", [])
            lines.append(f"{call.result.get('driver')} strategy used {len(stints)} stint(s):")
            for stint in stints:
                lines.append(
                    f"- {stint.get('compound')} from lap {stint.get('start_lap')} to {stint.get('end_lap')}: "
                    f"{stint.get('degradation_indicator')}."
                )
        elif call.name == "get_race_results":
            podium = call.result.get("results", [])[:3]
            lines.append("Top three: " + ", ".join(row.get("driver", row.get("driver_code")) for row in podium))

    if failed_calls:
        lines.append("Some live data tools could not complete. FastF1 may need network access or cached data:")
        for call in failed_calls:
            lines.append(f"- {call.name}: {call.error}")

    if not chunks and not successful_calls and not failed_calls:
        lines.append("I could not find local knowledge or live race data for that query yet. Add documents under data/ and run `python -m rag.ingest`.")

    sources = sorted({chunk.source for chunk in chunks})
    if sources:
        lines.append("Sources: " + ", ".join(sources))
    return "\n\n".join(lines)


def answer_question(question: str) -> AgentResponse:
    route = classify_question(question)
    year = extract_year(question)
    gp = extract_gp(question)
    drivers = extract_drivers(question)
    assumptions = []
    if route in {"mcp", "hybrid"} and not re.search(r"\b(20\d{2}|19\d{2})\b", question):
        assumptions.append(f"No year was specified, so I used {year}.")
    if route in {"mcp", "hybrid"} and gp == DEFAULT_GP and "monaco" not in question.lower():
        assumptions.append(f"No Grand Prix was specified, so I used {gp}.")

    retrieved = retrieve_context(question) if route in {"rag", "hybrid"} else []
    tool_calls = run_tools(question, year, gp, drivers) if route in {"mcp", "hybrid"} else []

    answer = synthesize_with_local_llm(question, assumptions, retrieved, tool_calls)
    if not answer:
        answer = fallback_answer(question, route, assumptions, retrieved, tool_calls)

    return AgentResponse(
        answer=answer,
        route=route,
        assumptions=assumptions,
        retrieved=retrieved,
        tool_calls=tool_calls,
    )
