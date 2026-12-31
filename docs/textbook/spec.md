# ShopBot Textbook: Lesson Specification & Standards

**Purpose:** Define mandatory structure, content standards, grounding rules, tone, and code hygiene for all 63 lessons.

**Audience:** Anyone writing lessons for the ShopBot textbook.

**Enforcement:** This spec is binding. All lessons must comply.

---

## PART 1: MANDATORY LESSON TEMPLATE

Every lesson **must** have exactly these 6 sections in this order:

```markdown
# Lesson X.Y: [Clear, Descriptive Title]

## Context & Prerequisites

## Key Concepts

## Code in Context

## Hands-On: What To Do

## Takeaways

## Next Lesson
```

---

## 1. LESSON HEADER

### Format
```markdown
# Lesson X.Y: [Title]
```

**Rules:**
- `X.Y` = module number, lesson number (e.g., `4.3`, `8.2`)
- Title must be clear and actionable (not vague)
- Title should answer "what will I learn?"

**Examples:**
- ✓ "Lesson 4.1: Connection Management & WAL Mode"
- ✓ "Lesson 6.2: Preventing Race Conditions with BEGIN IMMEDIATE"
- ✗ "Lesson 4.1: Databases" (too vague)
- ✗ "Lesson 6.2: Transactions" (lacks specificity)

**Metadata Block (Required):**
```markdown
# Lesson X.Y: [Title]

**Module:** [Module X Name]
**Difficulty:** Beginner | Intermediate | Advanced
**Time:** [20-45 minutes]
**Prerequisites:** [List prior lessons, e.g., "Lesson 4.1, Lesson 5.2"]
**Learning Outcomes:**
- [Outcome 1]
- [Outcome 2]
- [Outcome 3]
**Source Files:** `shopbot/filename.py`, `tests/test_filename.py`

---
```

---

## 2. CONTEXT & PREREQUISITES

### Purpose
Orient the learner. Answer: "Why do I need to know this? Where does it fit?"

### Structure
```markdown
## Context & Prerequisites

### Why This Matters

[2-3 sentences explaining the importance and context]

### What You Should Know First

- [Prerequisite skill 1]
- [Prerequisite skill 2]
- [Prerequisite knowledge 3]

### Where This Fits in ShopBot

[1-2 sentences explaining how this connects to the overall architecture]
[Reference the layer diagram if applicable]
```

### Content Rules
- **Minimal fluff** — Get to the point in 2-3 sentences
- **Connect to larger system** — Explain relevance, not just concept
- **Acknowledge prerequisites** — Be honest about what's needed
- **Motivate learning** — Why should they care?

### Examples

**Good:**
```markdown
## Context & Prerequisites

### Why This Matters
SQLite connections are the bridge between Python code and persistent data. 
Understanding connection management prevents resource leaks, ensures proper 
cleanup, and enables transaction safety—critical for correct order placement.

### What You Should Know First
- Python context managers (try/except/finally)
- Basic SQL concepts (SELECT, INSERT, UPDATE)
- The role of the data layer

### Where This Fits in ShopBot
We're in Layer 1 (Data Layer, db.py). Connection management is foundational; 
every query function uses connections created here.
```

**Mediocre:**
```markdown
## Context & Prerequisites

This lesson is about database connections. Connections are important for 
accessing databases.
```

---

## 3. KEY CONCEPTS

### Purpose
Teach the core ideas. This is the heart of the lesson.

### Structure
```markdown
## Key Concepts

### Concept 1: [Name]

[Explanation paragraph]

**In ShopBot:** [How ShopBot specifically implements this]

### Concept 2: [Name]

[Explanation paragraph]

**In ShopBot:** [How ShopBot specifically implements this]

### Concept 3: [Name]

[Explanation paragraph]

**In ShopBot:** [How ShopBot specifically implements this]
```

### Content Rules
- **2-4 concepts per lesson** — Not too many, not too few
- **Each concept ≤ 200 words** — Concise, digestible
- **Every concept must have a ShopBot example** — Never abstract without grounding
- **Use precise terminology** — Define jargon on first use
- **Avoid "because"** — Use "to enable" or "to prevent" instead

### Tone Guidance
Write for an **intermediate developer**:
- Assume familiarity with Python, SQL, HTTP, git
- Don't explain what `def` means, but explain WHY we chose `bcrypt.rounds=12`
- Use technical vocabulary freely, but explain architectural choices
- Assume curiosity; invite them to think deeper

### Examples

**Good:**
```markdown
## Key Concepts

### Concept 1: Write-Ahead Logging (WAL Mode)

SQLite normally locks the entire database file during writes, blocking 
concurrent readers. WAL mode separates write operations into a log file, 
allowing readers to access the main file simultaneously. This trades off 
recovery complexity for dramatically better concurrency.

**In ShopBot:** We enable WAL mode in `get_connection()`:
```python
conn.execute("PRAGMA journal_mode=WAL")
```
This allows multiple CLI instances to chat simultaneously without blocking 
each other's reads.
```

**Mediocre:**
```markdown
## Key Concepts

### WAL Mode

WAL mode is a feature of SQLite. It helps with concurrency.
```

---

## 4. CODE IN CONTEXT

### Purpose
Show real ShopBot code that demonstrates the concepts.

### Structure
```markdown
## Code in Context

### [Code Example 1 Title]

[Brief context: "Here's how ShopBot implements this..."]

**File:** `path/to/file.py` (lines X-Y)

```python
[actual code from repo]
```

**Explanation:**
- **Line X:** [Why this line matters]
- **Line Y:** [What this does]
- **Return value:** [What we get back]

---

### [Code Example 2 Title]

[Similar structure...]
```

### Content Rules

**Mandatory Attributes:**
- **File path** — Must point to actual ShopBot file (e.g., `shopbot/db.py`)
- **Line numbers** — Include (lines X-Y) for easy navigation
- **Code snippet** — Must be real, unmodified code from repo
- **Explanation** — Use bullet points to explain key lines
- **Relevance** — Code must directly demonstrate the concept

**Code Snippet Rules:**
- Never fabricate or simplified code
- Extract exact code from ShopBot using line numbers
- Include imports if they're important
- Omit imports if they're not central to the lesson
- Always show the surrounding context (3-5 lines before/after)

**Explanation Format:**
```markdown
**Explanation:**
- **Line X-Y (description):** [Why this matters]
- **Line Z (description):** [What this does]
- **[Variable name]:** [What it represents]
- **[Function call]:** [Why called here]
```

### Examples

**Good:**
```markdown
### Connection with WAL Mode Enabled

Every connection to ShopBot's SQLite database enables WAL mode explicitly.

**File:** `shopbot/db.py` (lines 63-85)

```python
def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open a new connection to db_path, enable WAL and foreign keys."""
    path = Path(db_path) if db_path else DB_PATH
    if str(path) == ":memory:":
        conn = sqlite3.connect("file::memory:?cache=shared", uri=True)
    else:
        conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn
```

**Explanation:**
- **Line 78-79 (memory database):** Uses shared cache URI so multiple 
  connections see the same in-memory DB (critical for testing)
- **Line 81 (row factory):** Enables dict-like access to rows via column names
- **Line 82 (WAL mode):** Enables write-ahead logging for better concurrency
- **Line 83 (foreign keys):** Enforces referential integrity
```

**Mediocre:**
```markdown
### Connection Management

Here's how you open a connection:

```python
conn = sqlite3.connect(db_path)
```

This opens a connection. Then you can query.
```

---

## 5. HANDS-ON: WHAT TO DO

### Purpose
Give the learner concrete practice. They should be able to **do** something after reading.

### Structure
```markdown
## Hands-On: What To Do

### Exercise 1: [Description]

**Goal:** [What they'll accomplish]

**Steps:**
1. [Step 1]
2. [Step 2]
3. [Step 3]

**Check Your Understanding:**
- [Verification question 1]
- [Verification question 2]

---

### Exercise 2: [Description]

[Same structure]
```

### Content Rules
- **2-3 exercises per lesson** — Not busywork, not overwhelming
- **Hands-on means: write code, run code, inspect output** — Not just reading
- **Verification questions** — Self-check, not graded
- **Progressive difficulty** — Easy first, then harder
- **Real ShopBot code** — Modify or explore actual files, not toy examples

### Exercise Types

**Type 1: Code Navigation**
```markdown
### Exercise 1: Read the Query Pattern

**Goal:** Understand why db.py functions accept optional `conn` parameter.

**Steps:**
1. Open `shopbot/db.py` and find the `insert_order()` function (line 378)
2. Find the line that says `c, owned = _ensure_conn(conn)`
3. Scroll to the `_ensure_conn()` helper (line 134)
4. Answer: What does `owned = True/False` indicate?

**Check Your Understanding:**
- Can you explain why `insert_order()` closes the connection only if `owned == True`?
- What happens if a service layer function passes its own connection?
```

**Type 2: Modify & Test**
```markdown
### Exercise 2: Trace a Transaction

**Goal:** Follow how `place_order()` uses transactions.

**Steps:**
1. Open `shopbot/orders.py` and find `place_order()` (line 77)
2. Create a test file (or use Python REPL) and run:
   ```bash
   python -c "from shopbot.orders import place_order; help(place_order)"
   ```
3. Read the docstring. Count how many DB operations happen inside the transaction.
4. Check: Which line starts the transaction? Which line ends it?

**Check Your Understanding:**
- If `insert_order()` raises an error, what happens to `update_stock()`?
- Why does the code call both? What does atomicity mean here?
```

**Type 3: Predict Behavior**
```markdown
### Exercise 3: Race Condition Scenario

**Goal:** Predict what would break without `BEGIN IMMEDIATE`.

**Steps:**
1. Imagine two users trying to buy the last item simultaneously.
2. Without `BEGIN IMMEDIATE`, trace what happens:
   - User A: SELECT stock → sees 1
   - User B: SELECT stock → sees 1
   - User A: INSERT order → succeeds, stock = 0
   - User B: INSERT order → succeeds (BUG! Oversold!)
3. With `BEGIN IMMEDIATE`, how does the second user's SELECT differ?

**Check Your Understanding:**
- Would adding a sleep() between SELECT and INSERT make it worse or better?
- Why can't we just check stock in Python after SELECT? (Hint: think about timing)
```

### Content Rules
- **No busy work** — Every exercise teaches something
- **Actionable** — Clear steps to follow
- **Verification** — Self-check questions, not external grading
- **Time-bound** — Should take 10-20 minutes max

---

## 6. TAKEAWAYS

### Purpose
Reinforce core learning. What's the essence the learner should remember?

### Structure
```markdown
## Takeaways

**Remember:**
- [Key concept 1]
- [Key concept 2]
- [Key concept 3]

**Avoid:**
- [Pitfall 1]
- [Pitfall 2]

**Next:** Read Lesson X.Y to learn about [topic]
```

### Content Rules
- **3-5 bullet points max** — The essence, nothing more
- **Use action verbs** — "Enable WAL mode to...", "Always use `?` to..."
- **Highlight dangers** — "Never interpolate user input into SQL"
- **Forward-looking** — Point to the next lesson

### Examples

**Good:**
```markdown
## Takeaways

**Remember:**
- Connection management (WAL, foreign keys, row factory) is setup once and 
  invisible to higher layers
- Optional `conn` parameter enables transaction composition (multiple queries, 
  one atomic action)
- Parameterized queries (`?` placeholders) are not optional—they prevent SQL injection

**Avoid:**
- Never use f-strings or `.format()` in SQL—always use `?` placeholders
- Don't assume connections close automatically; use try/finally
- Don't forget to commit() if you own the connection

**Next:** Read Lesson 4.3 (users Table Deep Dive) to see how schema constraints 
add a third validation layer.
```

**Mediocre:**
```markdown
## Takeaways

- Connections are important
- Always remember transactions
- Use SQL safely
```

---

## PART 2: CODE GROUNDING RULES

### Rule 1: All Code Must Be Real

**Requirement:** Every code example must be extracted directly from the ShopBot repository.

**Process:**
1. Open the actual file in an editor
2. Copy the exact code (line-for-line, no simplification)
3. Include line numbers: `(lines X-Y)`
4. Include the full file path: `shopbot/filename.py`
5. Verify it matches the current HEAD of the repo

**Never:**
- Simplify code "for clarity"
- Pseudocode or conceptual examples
- Hypothetical "what if we did..." (unless explicitly labeled as a thought experiment)
- Fabricated variable names

**Example (Correct):**
```markdown
**File:** `shopbot/auth.py` (lines 64-87)

```python
def _validate_password(password: str, username: str) -> str | None:
    if len(password) < 8:
        return "invalid_password"
    lower_pw = password.lower()
    lower_user = username.lower()
    if lower_user in lower_pw:
        return "invalid_password"
    for common in COMMON_PASSWORDS:
        if common in lower_pw:
            return "invalid_password"
    for pattern in SEQUENTIAL_PATTERNS:
        if pattern in lower_pw:
            return "invalid_password"
    return None
```
```

### Rule 2: Always Include Context

**Requirement:** Show enough surrounding code to understand why the code matters.

**Standard:** Include 3-5 lines of context before and after the snippet.

**Example (Good):**
```python
def insert_user(username: str, password_hash: str, conn: sqlite3.Connection | None = None) -> int:
    """Insert a new user. Returns the new user's id."""
    c, owned = _ensure_conn(conn)  # ← This line is key
    try:
        c.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        if owned:
            c.commit()
        return int(c.execute("SELECT last_insert_rowid()").fetchone()[0])
```

**Example (Bad - Missing Context):**
```python
c, owned = _ensure_conn(conn)
```
(Unclear why this matters without seeing the rest of the function)

### Rule 3: Link to File Locations

**Format:**
```
**File:** `path/to/file.py` (lines X-Y)
```

**Rules:**
- Always use repository-relative paths (start with `shopbot/` or `tests/`)
- Always include line numbers (helps readers navigate)
- Always verify the file exists and lines are current

**Example:**
- ✓ `shopbot/db.py` (lines 63-85)
- ✓ `shopbot/auth.py` (lines 95-132)
- ✓ `tests/conftest.py` (lines 27-50)
- ✗ `/home/user/shopbot/db.py` (absolute paths)
- ✗ `database.py` (ambiguous)
- ✗ `shopbot/db.py` (missing line numbers)

### Rule 4: Syntax Highlighting Language Tags

**Requirement:** Every code block must have a language tag.

**Format:**
```markdown
​```python
[code here]
​```
```

**Allowed Languages:**
- `python` — Python code (most common)
- `sql` — SQL queries
- `bash` — Shell commands (for setup, running tests)
- `json` — JSON (request/response examples)
- `yaml` — YAML (config examples)
- `html` — HTML (for web interface lesson)
- `javascript` — JavaScript (for web interface lesson)

**Never:**
- ` ```code ` (no language tag)
- ` ```pseudo ` (not a real language; use comments)
- ` ```text ` (use a real language)

**Example (Correct):**
````markdown
```python
password_hash = bcrypt.hashpw(
    password.encode("utf-8"),
    bcrypt.gensalt(rounds=12)
)
```

```bash
export OPENROUTER_API_KEY=sk-or-v1-...
python -m shopbot register
```

```sql
SELECT id, username FROM users WHERE username = ?
```
````

### Rule 5: Inline Code for Identifiers

**Requirement:** When referring to variables, functions, or files by name, use backticks.

**Format:**
- Variable: `variable_name`
- Function: `function_name()`
- Class: `ClassName`
- File: `filename.py`
- Module: `module_name`

**Example (Correct):**
```markdown
The `get_connection()` function in `db.py` enables `PRAGMA journal_mode=WAL` 
to improve concurrency. The `_ensure_conn()` helper checks the `conn` parameter 
and either uses it or creates a new connection.
```

**Example (Incorrect):**
```markdown
The get_connection() function enables PRAGMA journal_mode=WAL. The _ensure_conn 
helper checks conn.
```

### Rule 6: Quote Repository Documentation

**Requirement:** When citing CLAUDE.md, FEATURES_BACKLOG, or other docs, quote directly.

**Format:**
```markdown
From CLAUDE.md (§3.1):
> The project follows a strict **service > controller > IO** layering...

This means...
```

**Rules:**
- Always attribute (cite the source document)
- Always quote exactly (no paraphrasing)
- Always explain why the quote matters to this lesson

---

## PART 3: TONE & EDUCATIONAL FLUENCY

### Target Audience

**Who:** Intermediate developers with:
- 1+ years Python experience
- Familiarity with SQL, HTTP, git
- Understanding of basic security concepts
- Curiosity about system design and LLM integration

**Not For:**
- Absolute beginners (assuming Python fundamentals)
- Expert architects (avoiding over-explanation)

### Voice & Tone

**Be:**
- **Direct** — Get to the point in 1-2 sentences
- **Curious** — Invite thinking, not just memorization
- **Technical** — Use precise terminology; don't oversimplify
- **Grounded** — Always reference real ShopBot code
- **Honest** — Admit complexity; don't hide trade-offs

**Avoid:**
- Casual metaphors ("think of bcrypt like a bouncer...")
- Patronizing language ("as you probably know...")
- Wishy-washy phrases ("might be", "could be", "sort of")
- Unnecessary motivation ("you'll love this!")

### Educational Principles

**Principle 1: Show, Don't Tell**
```markdown
❌ "Transactions are important for concurrency."
✓ "Without BEGIN IMMEDIATE, two users buying the last item both succeed 
  (oversell). With it, the second user waits for the lock."
```

**Principle 2: Why Before What**
```markdown
❌ "We use bcrypt to hash passwords."
✓ "Passwords must be hashed so attackers can't recover them from dumps. 
  We use bcrypt (rounds=12, ~100ms per hash) to make brute-forcing 
  infeasible (takes years for password-list attacks)."
```

**Principle 3: Complexity Scaffolding**
- Start simple: "WAL mode lets writers and readers coexist"
- Add nuance: "The log file is separate, so readers see the main DB"
- Explain trade-offs: "Slower recovery in exchange for better concurrency"

**Principle 4: Connect to Student Goals**
```markdown
❌ "SQL injection is when you concatenate strings into SQL."
✓ "SQL injection breaks authentication: if username = `"; DROP TABLE 
  users; --`, the table is deleted. Parameterized queries (`?` placeholders) 
  prevent this because the DB never interprets user input as SQL syntax."
```

### Writing Checklist

For every lesson, ask:

- [ ] Does every code example point to real ShopBot code (file + line numbers)?
- [ ] Do I explain the WHY, not just the WHAT?
- [ ] Are there 2-3 concrete exercises a reader can do?
- [ ] Is the tone direct, not condescending?
- [ ] Did I avoid jargon or define it on first use?
- [ ] Does the "Next Lesson" pointer make sense?

---

## PART 4: CODE HYGIENE & SYNTAX HIGHLIGHTING

### Code Quality Standards

**Requirement:** All code examples must meet ShopBot's actual code standards.

**Standards:**
- Black-formatted (88-character line length, double quotes)
- PEP 8 compliant (flake8 passes)
- Type-hinted (mypy strict mode)
- No unused variables
- Meaningful variable names (not `x`, `tmp`, `data`)

**Example (Good):**
```python
def validate_session(token: str) -> dict[str, object]:
    """Validate token and return user_id or error."""
    session = fetch_session(token)
    if session is None:
        return {"success": False, "error": "session_not_found"}
    return {"success": True, "user_id": session["user_id"]}
```

**Example (Bad - Imaginary, Not In Repo):**
```python
def validate_session(token):
    s = fetch_session(token)
    if s == None:
        return {"success":False,"error":"session_not_found"}
    return {"success":True,"user_id":s["user_id"]}
```

### Syntax Highlighting Best Practices

**Line Numbers in Code Blocks:**
When explaining specific lines, consider numbering:

````markdown
```python
1  def insert_order(user_id: int, product_id: int, quantity: int) -> int:
2      """Insert an order. Returns the new order id."""
3      c, owned = _ensure_conn(None)  # Get connection, track ownership
4      try:
5          c.execute("INSERT INTO orders ...")
6          if owned:
7              c.commit()  # Only commit if we created the connection
8          return c.lastrowid
9      finally:
10         if owned:
11             c.close()
```

**Explanation:**
- **Line 3:** `_ensure_conn(None)` creates a new connection and returns `owned=True`
- **Lines 6-7:** Only commit if we own the connection
- **Lines 10-11:** Only close if we own the connection (caller's connection stays open)
````

**Inline Highlighting:**
Use `**bold**` or `` `code` `` for key points:

```markdown
The `conn` parameter is **optional**—if provided, the function reuses it; 
if None, it creates its own and commits immediately.
```

**Callouts for Warnings/Tips:**

```markdown
**⚠️ Common Mistake:** Forgetting to pass `conn=conn` in nested DB calls.
This breaks atomicity because each call auto-commits independently.

**💡 Pro Tip:** Always trace the `owned` flag—it tells you who's responsible 
for cleanup.
```

### Formatting Rules

**Emphasis:**
- **Bold** for key concepts: `**BEGIN IMMEDIATE**` transaction
- *Italic* for file names: *db.py* (or backticks for code: `db.py`)
- `` `code` `` for identifiers: `_ensure_conn()`, `SESSION_MAX_AGE_HOURS`

**Lists:**
- Bullet lists for unordered items
- Numbered lists for steps/procedures
- Use `-` for bullets (consistent with Markdown standard)

**Tables:**
Use for comparisons (don't overuse; one per lesson max):

```markdown
| Approach | Pros | Cons |
|----------|------|------|
| **Without BEGIN IMMEDIATE** | Simple code | Race conditions, oversell |
| **With BEGIN IMMEDIATE** | Atomic, safe | Slightly more complex |
```

**Blockquotes:**
Use for quotes from docs or rules:

```markdown
From CLAUDE.md:
> **Rule:** Services never import IO modules. This keeps business logic 
> independent of how it's invoked (CLI, HTTP, testing).
```

---

## PART 5: DEPTH & CONTEXT GUIDELINES (Editor Decisions)

These decisions clarify ambiguities in content depth, cross-referencing, and code snippet scope. **All decisions align with ShopBot's layered architecture and the intermediate developer audience.**

### DEPTH OF TECHNICAL EXPLANATIONS

#### Rule 5.1: Library Scope — ShopBot Use Only
- **Only explain what ShopBot uses from each library**
- Pydantic: input validation at boundaries (not model-layer validation)
- FastAPI: HTTP request handlers and middleware (not WebSockets, streaming)
- Pytest: fixtures, AAA pattern, mocking (not parametrize, markers, xfail)
- **Rationale:** Readers become ShopBot experts, not library experts. Point to official docs for deep dives.

#### Rule 5.2: Configuration Trade-Offs Over Implementation
- **Explain the *why* of configuration choices, not complete implementation**
- Example ✓: "bcrypt rounds=12 means ~100ms per hash, which makes brute-force take years"
- Example ✗: "Bcrypt uses Blowfish cipher with salt and iterative hashing..."
- **Rationale:** Intermediate devs trust libraries. They need judgment about *when* to use them.

#### Rule 5.3: ShopBot Patterns Only
- **Cover only error handling, security, and patterns that ShopBot implements**
- Include: Rate limit backoff, timeout retry, fail-fast authentication
- Exclude: Connection pooling (not in ShopBot), deadlock handling (not in SQLite MVP), DDoS protection (out of scope)
- **Rationale:** Focus on what readers will encounter in ShopBot and can practice immediately.

#### Rule 5.4: Vulnerabilities as Teaching Moments
- **When teaching security, include the vulnerability AND ShopBot's mitigation**
- Example: "SQL injection happens when [attack scenario]. We prevent it by [parameterized queries]."
- Exclude: Vulnerabilities ShopBot doesn't address (HTTPS, DDoS, supply chain)
- **Rationale:** Learning what goes wrong cements understanding more than "just use this."

---

### CROSS-REFERENCES & PREREQUISITES

#### Rule 5.5: Required vs. Recommended Dependencies
Add a "Prerequisites" section at the start of every lesson metadata:

```markdown
## Prerequisites

**Required:** Lesson X.Y (concept you must understand first)
**Recommended:** Lesson A.B (helpful context but not blocking)
```

- **Required:** Reader cannot understand this lesson without it (enforce dependency)
- **Recommended:** Provides better context but lesson is readable without it
- **Example:** Lesson 6.2 (Races) requires Lesson 4.8 (Transactions) but recommends Lesson 4.1 (Connections)

#### Rule 5.6: Brief Recap + Link Strategy
When referencing another lesson inline:
1. **Brief recap** (1 sentence): Summarize the concept
2. **Link** to the full lesson: Enable deeper reading

**When to use:**
- Recap: Concept is essential to understanding but taught elsewhere
- Link: Reader who needs details can find them; others continue

**Example:**
```markdown
Transactions group operations so they either all succeed or all fail together 
(atomicity). [See Lesson 4.8: Transactions & ACID](../module_4/lesson_4_8.md) 
for a full explanation.
```

#### Rule 5.7: Reference Format
Use inline text with hyperlink:
- **Text:** Readable in plaintext/grep/offline
- **Link:** Clickable in HTML/Markdown viewers
- **Format:** `[descriptive text](relative/path/to/lesson.md)`
- **Example:** `[See Lesson 4.8: Transactions & ACID](../module_4/lesson_4_8.md)`

---

### CODE SNIPPETS: MODULAR vs. FULL CONTEXT

#### Rule 5.8: Show Patterns with Real Code + Diagram
When showing how multiple concepts work together:
1. **Show the full real function** (all lines, exactly as in repo)
2. **Add a pseudocode pattern diagram** (separate, simplified)

**Never:** Show only the relevant lines (violates "all code is real")

**Example (Lesson 6.2 - Race Prevention):**
```markdown
**File:** `shopbot/orders.py` (lines 77-122)

[full place_order function code]

**Transaction Pattern (pseudocode):**
```
BEGIN IMMEDIATE (acquire exclusive lock)
  READ product stock
  IF stock < quantity
    ROLLBACK
    return error
  INSERT order
  UPDATE stock (decrement)
COMMIT (release lock)
```
```

**Rationale:** Full code shows ShopBot's real patterns; diagram shows conceptual flow without obscuring details.

#### Rule 5.9: Sequences as Single Code Flow
When showing multiple related functions in sequence:
- **Show them together in one code block** (not separated)
- Highlight how they're called (one after another)
- Include comments explaining each step

**Never:** Show functions separately (obscures the flow)

**Example (Lesson 6.3 - Stock Validation Flow):**
```python
conn.execute("BEGIN IMMEDIATE")  # Acquire exclusive lock
product = fetch_product(product_id, conn=conn)  # Step 1: Read stock
if product["stock_quantity"] < quantity:        # Step 2: Check
    conn.rollback()
    return {"success": False, "error": "insufficient_stock"}
order_id = insert_order(user_id, product_id, quantity, conn=conn)  # Step 3: Insert
update_stock(product_id, -quantity, conn=conn)  # Step 4: Update
conn.commit()  # Finalize, release lock
```

#### Rule 5.10: Database Schema with Dependencies
When teaching schema (Lesson 4.3 onward):
- **Show the table's CREATE statement**
- **Show foreign key relationships** (which tables reference it)
- **Show indexes or constraints** that matter to understanding

**Never:** Show table in isolation

**Example (Lesson 4.3 - users Table):**
```markdown
**File:** `shopbot/db.py` (lines 17-23)

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
)
```

**Relationships:**
- Referenced by `sessions.user_id` (one-to-many)
- Referenced by `orders.user_id` (one-to-many)
- UNIQUE constraint prevents duplicate usernames
```

#### Rule 5.11: Pattern Examples — Show 2-3, Not 1
When teaching a pattern (decorators, validation, transactions):
- **Show 2-3 examples** to demonstrate how pattern scales
- Single example might make readers think it's only for that use case

**Example (Lesson 9.1 - CLI Decorators):**
```python
# Example 1: Simple command
@click.command()
@click.option("--username")
def register(username):
    ...

# Example 2: Command with multiple options
@click.command()
@click.option("--username")
@click.option("--password", hide_input=True)
def login(username, password):
    ...

# Example 3: Command with no options
@click.command()
def chat():
    ...
```

#### Rule 5.12: Import Management
- **Include imports** in code examples (makes code copy-pasteable)
- If imports are explained in prior lesson, add a comment:
  ```python
  from shopbot.db import get_connection  # See Lesson 4.1
  from shopbot.auth import validate_session
  ```
- **Rationale:** Code should be immediately useful; comments help learners navigate back if needed.

---

## PART 7: LESSON REVIEW CHECKLIST

Before submitting a lesson, verify:

### Structure
- [ ] Title clearly states what's taught (not vague)
- [ ] Metadata block present: Module, Difficulty, Time, Prerequisites, Learning Outcomes, Source Files
- [ ] All 6 sections present and in order
- [ ] No additional sections added

### Context & Prerequisites
- [ ] Explains why this matters (1-2 sentences)
- [ ] Lists prerequisites
- [ ] Connects to layer or component in ShopBot

### Key Concepts
- [ ] 2-4 concepts covered
- [ ] Each concept ≤ 200 words
- [ ] Every concept has ShopBot grounding (specific code or example)
- [ ] Tone targets intermediate dev (not beginner, not expert)

### Code in Context
- [ ] All code is real (from repo)
- [ ] File paths include line numbers: `path/to/file.py` (lines X-Y)
- [ ] Code snippets have language tags (e.g., ` ```python `)
- [ ] Explanations use bullet format
- [ ] 2-3 code examples per lesson

### Hands-On: What To Do
- [ ] 2-3 exercises provided
- [ ] Each exercise has Goal, Steps, Check Your Understanding
- [ ] Exercises are doable in 10-20 minutes
- [ ] No made-up toy examples (only real ShopBot code exploration/modification)

### Takeaways
- [ ] 3-5 bullets maximum
- [ ] Covers the essence
- [ ] Includes pitfalls (what to avoid)
- [ ] Points to next lesson

### Code Quality
- [ ] All code matches ShopBot style (Black, PEP 8, type hints)
- [ ] No simplified "pseudocode"
- [ ] Identifiers in backticks
- [ ] No jargon without explanation

### Grounding
- [ ] Every major claim tied to code or architecture doc
- [ ] No abstract examples without ShopBot grounding
- [ ] Quotes from CLAUDE.md or other docs are attributed
- [ ] Line numbers are current (not stale)

---

## PART 8: COMMON MISTAKES & HOW TO FIX THEM

### Mistake 1: Fabricated Code Examples

**Wrong:**
```markdown
Here's how you'd write a simple connection handler:

```python
def connect():
    return sqlite3.connect(db)
```
```

**Right:**
```markdown
**File:** `shopbot/db.py` (lines 63-85)

```python
def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open a new connection to db_path (default config.DB_PATH)..."""
    # [real code from repo]
```

**Why:** Readers learn actual patterns from real code, not simplified hypotheticals.
```

### Mistake 2: No Line Numbers

**Wrong:**
```markdown
**File:** `shopbot/db.py`

```python
c, owned = _ensure_conn(conn)
```
```

**Right:**
```markdown
**File:** `shopbot/db.py` (lines 147-161)

```python
c, owned = _ensure_conn(conn)
```
```

**Why:** Line numbers let readers navigate quickly and verify freshness.

### Mistake 3: Code Without Context

**Wrong:**
```markdown
```python
conn.execute("BEGIN IMMEDIATE")
```
```

**Right:**
```markdown
```python
owned = conn is None
c = conn if conn else get_connection()
try:
    if owned:
        c.execute("BEGIN IMMEDIATE")  # ← Acquire exclusive lock
    # ... business logic ...
    c.commit()
finally:
    if owned:
        c.close()
```

**Why:** Isolated lines lose meaning. Context shows why the line matters.

### Mistake 4: Vague Titles

**Wrong:** "Lesson 4.1: Databases"
**Right:** "Lesson 4.1: Connection Management & WAL Mode"

**Why:** Readers should know what they'll learn from the title.

### Mistake 5: Missing Why

**Wrong:**
```markdown
We use bcrypt for password hashing.
```

**Right:**
```markdown
Passwords must be hashed so attackers can't recover them from database dumps. 
We use bcrypt (rounds=12, ~100ms per operation) to make brute-force attacks 
prohibitively expensive—an attacker would need years to crack even one password.
```

**Why:** "Why" cements understanding and enables judgment calls.

### Mistake 6: Weak Exercises

**Wrong:**
```markdown
### Exercise: Read the Code

Open shopbot/db.py and look at the get_connection() function.
```

**Right:**
```markdown
### Exercise: Trace a Connection Lifecycle

**Goal:** Understand when connections open and close.

**Steps:**
1. Open `shopbot/db.py`, find `get_connection()` (line 63)
2. In the same file, find any query function like `insert_user()` (line 154)
3. Answer: Does `insert_user()` close the connection it creates?
4. Answer: What happens if a caller passes their own connection?

**Check Your Understanding:**
- Why do some functions create connections while others accept them as parameters?
- How does the `owned` flag control cleanup?
```

**Why:** Real exercises build skills; reading-only exercises don't stick.

### Mistake 7: Tone Too Casual

**Wrong:**
```markdown
Bcrypt is like a really slow hash function—it takes forever to compute, which 
is awesome because it stops hackers from just trying a million passwords.
```

**Right:**
```markdown
Bcrypt deliberately slows down hashing (rounds=12, ~100ms per operation) to 
make brute-force attacks infeasible. An attacker would need years to try 
enough password combinations to crack a single hash.
```

**Why:** Intermediate devs respect technical precision over metaphors.

### Mistake 8: Tone Too Condescending

**Wrong:**
```markdown
As you probably know, a transaction is when you do multiple things at once. 
In ShopBot, we use transactions to...
```

**Right:**
```markdown
Transactions ensure multiple database operations either all succeed or all 
fail together (atomicity). In ShopBot, place_order() uses BEGIN IMMEDIATE to...
```

**Why:** Respect your audience; assume they've coded before.

---

## SUMMARY: THE GOLDEN RULES

### Structure & Content
1. **Every lesson has exactly 6 sections** — No more, no less, in order
2. **All code is real** — Never fabricate or simplify; extract from repo
3. **All code has line numbers** — `path/to/file.py` (lines X-Y)
4. **Every code snippet has language tags** — ` ```python `, ` ```sql `, etc.
5. **Include concrete exercises** — Not busywork; real practice
6. **Follow ShopBot's code standards** — Black, PEP 8, type hints

### Depth & Scope
7. **Explain only what ShopBot uses** — Don't teach the full library ecosystem
8. **Explain why, not implementation** — Trade-offs matter; implementation doesn't
9. **Include vulnerabilities + mitigations** — Learning what goes wrong cements understanding
10. **ShopBot patterns only** — Don't teach concepts ShopBot doesn't use

### Pedagogy & Tone
11. **Target intermediate devs** — Technical, direct, grounded (not beginner, not expert)
12. **Ground everything in ShopBot** — No abstract examples without context
13. **Use precise language** — Define jargon; avoid metaphors
14. **Tie to trade-offs and goals** — Answer "why" not just "what"

### Cross-References & Context
15. **Show patterns with real code + diagram** — Never show isolated snippets
16. **Show sequences as single flows** — Not separated code blocks
17. **Link with brief recap + hyperlink** — One sentence + link to full lesson
18. **Required vs. Recommended dependencies** — Distinguish blocking from helpful context
19. **Show 2-3 pattern examples** — Single example hides generalization
20. **Include imports** — Make code copy-pasteable

---

**End of Specification**

*This spec is binding for all 63 lessons. Deviations require explicit approval from the project lead.*
