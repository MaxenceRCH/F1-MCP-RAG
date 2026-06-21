from __future__ import annotations

import json
from pathlib import Path
import sys

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.agent import answer_question

st.set_page_config(page_title="F1 Race Strategy Analyst", layout="wide")

st.title("F1 Race Strategy Analyst")
st.caption("RAG for F1 knowledge. MCP tools for race data and strategy analysis.")

with st.sidebar:
    st.subheader("Demo prompts")
    st.markdown(
        """
- What is an undercut?
- Compare Norris and Leclerc's pace in Monaco.
- Did Ferrari attempt an undercut in Monaco?
- Could Ferrari have won if Leclerc had pitted five laps earlier?
"""
    )
    st.divider()
    st.write("Add PDFs or text files under `data/`, then run:")
    st.code("python -m rag.ingest", language="powershell")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Ask me about F1 race strategy, tire stints, pace comparisons, or strategy concepts.",
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("details"):
            details = message["details"]
            with st.expander("Reasoning trace"):
                st.write(f"Route: `{details['route']}`")
                if details["assumptions"]:
                    st.write("Assumptions")
                    st.json(details["assumptions"])
                if details["tool_calls"]:
                    st.write("MCP tool calls")
                    st.json(details["tool_calls"])
                if details["retrieved"]:
                    st.write("Retrieved documents")
                    st.json(details["retrieved"])

prompt = st.chat_input("Ask a race strategy question")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking through strategy..."):
            response = answer_question(prompt)
        st.markdown(response.answer)

        tool_payload = [
            {
                "name": call.name,
                "arguments": call.arguments,
                "result": call.result,
                "error": call.error,
            }
            for call in response.tool_calls
        ]
        retrieved_payload = [
            {
                "source": chunk.source,
                "distance": chunk.distance,
                "content": chunk.content[:800],
            }
            for chunk in response.retrieved
        ]
        details = {
            "route": response.route,
            "assumptions": response.assumptions,
            "tool_calls": json.loads(json.dumps(tool_payload, default=str)),
            "retrieved": retrieved_payload,
        }
        with st.expander("Reasoning trace"):
            st.write(f"Route: `{response.route}`")
            if response.assumptions:
                st.write("Assumptions")
                st.json(response.assumptions)
            if tool_payload:
                st.write("MCP tool calls")
                st.json(details["tool_calls"])
            if retrieved_payload:
                st.write("Retrieved documents")
                st.json(retrieved_payload)

    st.session_state.messages.append(
        {"role": "assistant", "content": response.answer, "details": details}
    )
