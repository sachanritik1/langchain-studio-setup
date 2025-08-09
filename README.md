## LangGraph Dev Server

Quick steps to run the local dev server for this Python LangGraph app.

### 1) Setup environment

```bash
python3 -m venv .venv
source .venv/bin/activate

# App dependencies (graph code)
pip install -r my_agent/requirements.txt

# LangGraph CLI (Python)
pip install "langgraph-cli[inmem]"
```

### 2) Create .env (repo root)

```bash
cat > .env << 'EOF'
MY_ENV_VAR_1=foo
MY_ENV_VAR_2=bar
# Replace with your real key(s) if using OpenAI/Anthropic/etc.
OPENAI_API_KEY=sk-...
EOF
```

### 3) Start dev server

```bash
langgraph dev -c langgraph.json
```

If successful, it serves the API at http://localhost:2024 and you can open the Studio UI link printed in the console.

### 4) Quick test (curl)

```bash
curl -s --request POST \
  --url "http://localhost:2024/runs/stream" \
  --header 'Content-Type: application/json' \
  --data '{
    "assistant_id": "agent",
    "input": {"messages": [{"role": "human", "content": "Hello"}]},
    "stream_mode": "updates"
  }'
```

### Optional: Docker mode

```bash
langgraph up -c langgraph.json --wait
```

Repo structure of interest:
- `my_agent/agent.py`: defines and exports `graph`
- `langgraph.json`: points to the compiled graph and `.env`
