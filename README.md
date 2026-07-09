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

## Project Status

Under active development. See `docs/specs/` for the layered feature specification.