# ShopBot

AI Shopping Assistant — a CLI-based conversational agent powered by the OpenAI API
via OpenRouter. Users browse products, place orders, check status, modify orders,
and cancel orders through a stateful terminal agent.

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
.venv\Scripts\activate      # Windows

# 2. Install the package and dev dependencies
pip install -e .
pip install -e ".[dev]"

# 3. Set your OpenRouter API key
export OPENROUTER_API_KEY=sk-or-v1-...

# 4. Run the CLI
python -m shopbot --help
```

## Running the Web App

ShopBot includes a FastAPI-powered web interface for a modern browsing experience.

### Quick Start (One Command)

```bash
# Ensure OPENROUTER_API_KEY is set
export OPENROUTER_API_KEY=sk-or-v1-...

# Start the web server
python -m uvicorn shopbot.api:app --host 127.0.0.1 --port 8000 --reload
```

Then open your browser to: **http://127.0.0.1:8000**

### Step-by-Step Guide

1. **Set the API Key** (one-time per terminal session):
   ```bash
   export OPENROUTER_API_KEY=sk-or-v1-your-key-here
   ```

2. **Navigate to project directory**:
   ```bash
   cd /path/to/shopbot
   ```

3. **Start the FastAPI server**:
   ```bash
   python -m uvicorn shopbot.api:app --host 127.0.0.1 --port 8000 --reload
   ```

4. **Open in browser**:
   - Visit: http://127.0.0.1:8000
   - Or auto-open (on Windows): `start http://127.0.0.1:8000`

### Server Options

| Option | Purpose |
|--------|---------|
| `--host 127.0.0.1` | Runs on localhost (accessible only from your machine) |
| `--port 8000` | Uses port 8000 (configurable in `config.py`) |
| `--reload` | Auto-restarts on code changes (development mode) |

### Stop the Server

Press `CTRL+C` in the terminal where the server is running.

### Development Features

- **Hot reload**: Code changes automatically restart the server
- **Static files**: Served from `static/` directory
- **API documentation**: Visit http://127.0.0.1:8000/docs for interactive Swagger UI
- **Database**: Uses SQLite at `~/.shopbot/shopbot.db`

### Web App Features

Register an account, log in, and interact with the AI shopping assistant:
- Browse products
- Place orders
- Check order status
- Modify orders
- Cancel orders

## Project Status

Under active development. See `docs/specs/` for the layered feature specification.