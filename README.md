# F1 Race Strategy Analyst

An AI-powered Formula 1 race strategy analyst that combines:

- **RAG** over local F1 regulations, race reports, and strategy notes
- **MCP tools** backed by FastF1 for race results, stints, pace comparison, and strategy simulation
- **Streamlit chat UI** for end-to-end strategic questions

## Quick Start

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Install and start Ollama, then pull a local open-source model:

```powershell
ollama pull llama3.1:8b
```

The app uses `llama3.1:8b` by default through Ollama at `http://localhost:11434`.
You can choose a different local model:

```powershell
$env:OLLAMA_MODEL="qwen2.5:7b"
```

Build or refresh the local knowledge base:

```powershell
python -m rag.ingest
```

Run the app:

```powershell
streamlit run app/streamlit_app.py
```

Run the MCP server separately if you want to connect it to an MCP client:

```powershell
python -m mcp_server.server
```

## Project Layout

```text
app/
  streamlit_app.py      Streamlit chat app
  agent.py              Routing, RAG/tool orchestration, final answer synthesis
  prompts.py            Agent prompts
mcp_server/
  server.py             FastMCP server
  tools/                FastF1-backed analysis tools
rag/
  ingest.py             PDF/text ingestion into ChromaDB
  retrieve.py           Retrieval utilities
data/
  regulations/          FIA regulation PDFs or text notes
  race_reports/         Race summaries
  strategy_articles/    Strategy concept documents
```

## Demo Queries

- `What is an undercut?`
- `Compare Norris and Leclerc's pace in Monaco.`
- `Did Ferrari attempt an undercut in Monaco?`
- `Could Ferrari have won if Leclerc had pitted five laps earlier?`

## Notes

FastF1 downloads and caches session data on first use. The app creates a local `.fastf1_cache/` folder automatically. If Ollama is not running, the app still runs with deterministic answer synthesis. The RAG embeddings use a local deterministic hash embedding function, so no embedding API key is required.

Generated cache folders such as `.fastf1_cache/` and `rag/chroma_db/` are ignored by Git.
