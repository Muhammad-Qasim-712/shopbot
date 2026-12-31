# Lesson 10.1: Creational Patterns (Singleton, Factory)

**Module:** 10 — Design Patterns  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 6.2 (Service Functions & DI), Lesson 8.1 (Agentic Loop)  
**Learning Outcomes:**
- Understand Singleton and Factory patterns
- Know when to use creational patterns
- Recognize ShopBot's use of these patterns

**Source Files:** `shopbot/db.py`, `shopbot/agent.py`, `shopbot/tools.py`

---

## Context & Prerequisites

### Why This Matters

Creational patterns solve the problem of "how do I create objects?" in a clean, maintainable way. Understanding them helps you design extensible systems where object creation is separated from usage.

### What You Should Know First

- Lesson 6.2: Service functions & DI
- Lesson 8.1: Agentic loop

### Where This Fits in ShopBot

ShopBot uses Singleton (database connection pool) and Factory (tool dispatch) implicitly. Understanding them makes the code clearer.

---

## Key Concepts

### Concept 1: Singleton Pattern

**Problem:** Some resources should exist once per app (database connection, LLM client).

**Pattern:** Create once, reuse everywhere.

**File:** `shopbot/db.py` (lines 1–30)

```python
# Global connection pool (Singleton-like)
_connection_cache = {}

def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Get or create database connection (Singleton)."""
    
    path = db_path or DB_PATH
    
    # Return cached connection if exists
    if path in _connection_cache:
        return _connection_cache[path]
    
    # Create new connection
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    _enable_wal_mode(conn)
    
    # Cache it
    _connection_cache[path] = conn
    
    return conn
```

**Benefits:**
- Single connection pool
- Consistent database state
- No resource duplication

**File:** `shopbot/agent.py` (lines 1–20)

```python
# Global LLM client (Singleton-like)
client = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url=OPENAI_BASE_URL
)

def process_message(user_message, session_token):
    # Use global client (created once)
    response = client.chat.completions.create(...)
```

---

### Concept 2: Factory Pattern

**Problem:** Creating objects with different types but same interface (tools, services).

**Pattern:** Centralize creation logic.

**File:** `shopbot/agent.py` (lines 250–290)

```python
# Tool factory (dispatcher)
def _dispatch_tool(tool_name: str, arguments: dict, user_id: int) -> str:
    """Factory: Create and execute tool by name."""
    
    # Tool registry (mapping names to functions)
    tools = {
        "place_order": tools_module.place_order,
        "check_order_status": tools_module.check_order_status,
        "list_products": tools_module.list_products,
        "cancel_order": tools_module.cancel_order,
    }
    
    # Get tool by name (factory method)
    tool_fn = tools.get(tool_name)
    if tool_fn is None:
        return json.dumps({"error": f"unknown_tool: {tool_name}"})
    
    # Execute tool
    try:
        result = tool_fn(user_id=user_id, **arguments)
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": "tool_execution_failed"})
```

**Benefits:**
- Easy to add new tools (just add to registry)
- LLM doesn't know implementation details
- Single place to manage tools

---

### Concept 3: Service Factory (Implicit)

**Pattern:** Services are created on-demand but reuse components.

```python
# Service functions (stateless, created on first call)
def place_order(user_id, product_id, quantity, conn=None):
    # Get or create connection (Singleton)
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()  # Gets from cache
    
    try:
        # Use global constants
        conn.execute("BEGIN IMMEDIATE")
        # ... business logic ...
    finally:
        if owned_conn:
            conn.close()
```

**Key:** Services are thin wrappers around singleton resources.

---

### Concept 4: Abstract Factory Pattern

**When you need multiple "families" of objects:**

```python
# Example (not in ShopBot, but illustrative)
class ConnectionFactory:
    """Create different connection types."""
    
    @staticmethod
    def create_sqlite(db_path):
        return sqlite3.connect(db_path)
    
    @staticmethod
    def create_postgresql(connection_string):
        import psycopg2
        return psycopg2.connect(connection_string)

# Usage
if USE_SQLITE:
    conn = ConnectionFactory.create_sqlite("db.db")
else:
    conn = ConnectionFactory.create_postgresql("host=localhost")
```

**ShopBot doesn't use this (single DB type), but pattern is useful for multi-DB support.**

---

## Hands-On: What To Do

### Exercise 1: Trace Singleton Usage

**Goal:** See singleton pattern in action.

**Steps:**

1. **Call get_connection() twice:**
   ```python
   from shopbot.db import get_connection
   
   conn1 = get_connection()
   conn2 = get_connection()
   
   print(f"Same connection? {conn1 is conn2}")  # True (same object)
   ```

2. **Verify connection is reused:**
   ```python
   # Make change with conn1
   conn1.execute("INSERT INTO test VALUES (1)")
   conn1.commit()
   
   # Read with conn2
   result = conn2.execute("SELECT * FROM test").fetchone()
   print(f"Data visible? {result is not None}")  # True (same connection)
   ```

**Check Your Understanding:**
- Is connection created once? (Hint: yes, cached)
- Does second call return same object? (Hint: yes)

---

### Exercise 2: Understand Tool Factory

**Goal:** See factory pattern dispatch.

**Steps:**

1. **Simulate LLM tool call:**
   ```python
   from shopbot.agent import _dispatch_tool
   
   # LLM wants to call place_order
   result = _dispatch_tool("place_order", {"product_id": 7, "quantity": 2}, user_id=1)
   print(f"Result: {result}")  # JSON string with order result
   ```

2. **Try unknown tool:**
   ```python
   result = _dispatch_tool("unknown_tool", {}, user_id=1)
   print(f"Result: {result}")  # Error message
   ```

3. **Observe:**
   - Factory looks up tool by name
   - Returns tool function or error
   - LLM doesn't know implementation

**Check Your Understanding:**
- Does dispatcher know all tools? (Hint: yes, registry)
- Can you add tool without changing dispatcher? (Hint: yes, add to registry)

---

### Exercise 3: Design Factory for New Feature

**Goal:** Practice factory thinking.

**Scenario:** Add notification system (email, SMS, push notifications).

**Design:**

```python
# Notification factory
class NotificationFactory:
    """Create different notification types."""
    
    @staticmethod
    def create(notification_type: str):
        """Factory method: Create notification handler."""
        if notification_type == "email":
            return EmailNotification()
        elif notification_type == "sms":
            return SMSNotification()
        elif notification_type == "push":
            return PushNotification()
        else:
            raise ValueError(f"Unknown notification type: {notification_type}")

# Usage
for user_pref in user_preferences:
    notifier = NotificationFactory.create(user_pref["type"])
    notifier.send("Order shipped!")
```

**Benefits:**
- Easy to add notification types
- Clients don't know implementation
- Single place to manage creation

---

## Takeaways

**Remember:**
- Singleton: One instance per resource (connections, clients)
- Factory: Centralize creation logic
- Registry: Map names to implementations
- Benefits: Easy extension, reduced coupling, single responsibility

**Avoid:**
- Singletons for stateful objects (hard to test, unpredictable)
- Factory with too many conditionals (use subclasses or registry)
- Leaking implementation details (clients see interface, not internals)

**Next:** [Lesson 10.2: Structural Patterns (Decorator, Adapter)](lesson_10_2.md)

---

**Meta:** Creational patterns solve "how do I make objects?" clearly. Good creation logic is invisible until you need to change it.
