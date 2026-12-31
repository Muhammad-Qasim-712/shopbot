# ShopBot

An AI shopping assistant that customers talk to in plain language. They can browse products, place orders, check an order, change it or cancel it, from a web page or the terminal.

This is the first version, built for a single shop. A WhatsApp version for several shops is planned.

## Screenshots

![Finding a product and placing an order after confirming it](docs/images/chat-order.png)

<p>
  <img src="docs/images/sign-up.png" alt="Creating an account" width="58%">
  <img src="docs/images/phone-dark.png" alt="Checking and cancelling an order on a phone in dark mode" width="27%">
</p>

These show the real app with the sample products. The AI's replies were scripted for the pictures, so a real model will word things differently.

## How it works

1. The customer sends a message.
2. The AI model chooses one of eight tools, such as `search_products` or `place_order`.
3. Ordinary Python code checks the request and updates the database.
4. The model explains the result to the customer.

The model never touches the database directly.

## What keeps it safe

- **Orders stay private.** The user's ID comes from the login session, never from the AI model, so nobody can reach another customer's order by asking.
- **You always confirm.** An order is placed, changed or cancelled only after the customer has seen the details and replied. The code enforces this, not only the prompt.
- **No overselling.** The stock check and the order happen in one database transaction.
- **Passwords** are stored as bcrypt hashes, and sessions expire after 24 hours without use.

## Run it

You need Python 3.12 or newer and an [OpenRouter](https://openrouter.ai) API key. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
$env:OPENROUTER_API_KEY="your-key"
python -m shopbot.seed
python -m uvicorn shopbot.api:app --port 8000
```

`python -m shopbot.seed` adds eight sample products. Run it once.

Then open <http://127.0.0.1:8000>, create an account and start chatting.

To use the terminal instead, run `python -m shopbot --help`.

## Tests

```powershell
pip install -e ".[dev]"
python -m pytest
```

## Known limits

There is no payment step and no limit on requests, so do not put it online as it is.

## Built with

Python, FastAPI, SQLite, Pydantic, the OpenAI SDK through OpenRouter, HTML, CSS and JavaScript. Developed with Claude Code from the layered specifications in [docs/specs](docs/specs).

## Licence

[MIT](LICENSE)
