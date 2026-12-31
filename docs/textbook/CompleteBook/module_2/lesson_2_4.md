# Lesson 2.4: CLI Framework (Click vs. argparse)

**Module:** 2 — Technology Stack  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 2.3 (Third-Party Libraries)  
**Learning Outcomes:**
- Compare click and argparse approaches
- Understand why ShopBot chose click
- Know when to use each

**Source Files:** `shopbot/main.py`, `CLAUDE.md` (Section 1)

---

## Context & Prerequisites

### Why This Matters

CLI frameworks handle argument parsing, help text, command grouping. Choosing the right one affects code clarity and user experience.

### What You Should Know First

- Lesson 2.3: Third-party libraries

### Where This Fits in ShopBot

ShopBot uses click for `python -m shopbot chat` and future commands. Understanding the choice helps you extend the CLI.

---

## Key Concepts

### Concept 1: argparse (Stdlib)

**Pros:**
- No external dependency
- Built into Python
- Powerful option handling

**Cons:**
- Verbose (lots of setup code)
- Harder to read at a glance
- Limited decorator support

**Example:**
```python
import argparse

parser = argparse.ArgumentParser(description="ShopBot CLI")
parser.add_argument("--token", type=str, help="Session token")
parser.add_argument("--model", type=str, default="gpt-4o", help="LLM model")
args = parser.parse_args()

def chat(token, model):
    pass

chat(args.token, args.model)
```

---

### Concept 2: click (Third-party)

**Pros:**
- Decorator-based (clean syntax)
- Automatic help text
- Composable commands

**Cons:**
- External dependency
- Learning curve for advanced features

**Example:**
```python
import click

@click.command()
@click.option("--token", type=str, help="Session token")
@click.option("--model", type=str, default="gpt-4o", help="LLM model")
def chat(token, model):
    """Start interactive chat."""
    pass

if __name__ == "__main__":
    chat()
```

---

### Concept 3: ShopBot's Choice: click

**File:** `shopbot/main.py` (lines 1–50)

```python
import click

@click.command()
@click.option(
    "--token",
    default=None,
    type=str,
    help="Session token for chat (optional; uses saved token if available)",
)
def chat(token: str | None):
    """Start an interactive AI shopping assistant chat."""
    # ... chat loop ...
```

**Why click?**
- Code is cleaner and more readable
- Decorators make structure obvious
- Easy to add subcommands later (`shopbot order list`, `shopbot product search`)
- Automatic `--help` generation

**Trade-off:** External dependency (worth it for cleanliness)

---

## Hands-On: What To Do

### Exercise 1: Compare Approaches

**Goal:** See same CLI in both frameworks.

**argparse version:**
```python
import argparse
parser = argparse.ArgumentParser()
parser.add_argument("--name", type=str, required=True)
parser.add_argument("--verbose", action="store_true")
args = parser.parse_args()
print(f"Name: {args.name}, Verbose: {args.verbose}")
```

**click version:**
```python
import click
@click.command()
@click.option("--name", type=str, required=True)
@click.option("--verbose", is_flag=True)
def main(name, verbose):
    print(f"Name: {name}, Verbose: {verbose}")
if __name__ == "__main__":
    main()
```

**Which is clearer?** Click (decorators vs. imperative setup)

---

### Exercise 2: Test ShopBot's CLI

**Goal:** See click in action.

**Steps:**

1. **Start interactive chat:**
   ```bash
   python -m shopbot chat
   ```

2. **Check help:**
   ```bash
   python -m shopbot chat --help
   ```

3. **Observe:** Clear description, option info (all from click + docstring)

---

### Exercise 3: Add a New Option

**Goal:** Extend ShopBot's CLI.

**Steps:**

1. **Add `--model` option to main.py:**
   ```python
   @click.command()
   @click.option("--token", default=None)
   @click.option("--model", default="openai/gpt-4o", help="LLM model")
   def chat(token, model):
       """Start chat with optional model selection."""
       # Pass model to agent
   ```

2. **Test:** `python -m shopbot chat --model openai/gpt-4o-mini`

3. **Check help:** `python -m shopbot chat --help` (includes new option)

**Check Your Understanding:**
- How hard was it to add an option? (Hint: one decorator line)
- Did help text auto-update? (Hint: yes, from help= parameter)

---

## Takeaways

**Remember:**
- **click:** Decorator-based, cleaner, worth the dependency
- **argparse:** Stdlib, no dependency, more verbose
- ShopBot chose click for readability and future subcommand support

**Avoid:**
- Manual sys.argv parsing (too error-prone)
- Mixing argparse + click (pick one)

**Next:** [Lesson 3.1: Environment Variables & .env Files](../module_3/lesson_3_1.md) (Module 3)

---

**Meta:** CLI frameworks are thin layers. The right choice improves readability without adding complexity. Click wins for ShopBot's learning-first approach.

---

## Module 2 Complete ✅

You now understand:
- ✓ Python 3.12 features (type hints, f-strings, unions)
- ✓ Package management (venv, pip, dependencies)
- ✓ Third-party libraries (bcrypt, pydantic, openai, click)
- ✓ CLI framework trade-offs

**Ready for:** Module 3 (Configuration), Module 4 (Database), or Module 5 (Auth)
