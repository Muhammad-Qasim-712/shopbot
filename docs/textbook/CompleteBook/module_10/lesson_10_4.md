# Lesson 10.4: Pattern Anti-Patterns

**Module:** 10 — Design Patterns  
**Difficulty:** Advanced  
**Time:** 15 minutes  
**Prerequisites:** Lesson 10.1-10.3 (All pattern lessons)  
**Learning Outcomes:**
- Understand common pattern mistakes
- Know when patterns hurt more than help
- Recognize over-engineering

**Source Files:** Code examples are anti-patterns only

---

## Context & Prerequisites

### Why This Matters

Knowing patterns is half the battle. The other half is knowing when NOT to use them. Over-engineering with unnecessary patterns creates complexity without benefit. Understanding anti-patterns prevents this.

### What You Should Know First

- Lessons 10.1-10.3: Creational, Structural, Behavioral patterns

### Where This Fits in ShopBot

ShopBot intentionally avoids over-engineering. Understanding why teaches you design judgment.

---

## Key Concepts

### Concept 1: Over-Engineering with Patterns

**Anti-pattern: Singleton for everything**

```python
# ✗ BAD: Singleton for temporary cache
class TemporaryCacheManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.data = {}
    
    def get(self, key):
        return self.data.get(key)

# Wrong because: Cache is short-lived, not a global resource
```

**✓ RIGHT: Simple dict**

```python
# Just use a dict
cache = {}
cache["key"] = "value"
```

---

**Anti-pattern: Factory for simple cases**

```python
# ✗ BAD: Factory for two types
class LoggerFactory:
    @staticmethod
    def create_logger(log_type):
        if log_type == "console":
            return ConsoleLogger()
        elif log_type == "file":
            return FileLogger()

# Wrong because: Only two types, simple conditional is clearer
```

**✓ RIGHT: Direct conditional**

```python
# Just decide
if use_console:
    logger = ConsoleLogger()
else:
    logger = FileLogger()
```

---

### Concept 2: Premature Abstraction

**Anti-pattern: Abstraction before need**

```python
# ✗ BAD: Abstract interface for one implementation
class DataStorage(ABC):
    @abstractmethod
    def save(self, data): pass
    @abstractmethod
    def load(self, key): pass

class SQLiteStorage(DataStorage):
    def save(self, data): ...
    def load(self, key): ...

# Wrong because: No other storage type exists or is planned
```

**✓ RIGHT: Concrete class**

```python
# Just implement it
class Storage:
    def save(self, data): ...
    def load(self, key): ...

# Add abstraction WHEN you need a second implementation
```

---

### Concept 3: Pattern Cargo Cult

**Anti-pattern: Using pattern because it's "best practice"**

```python
# ✗ BAD: Observer for simple event
class FileProcessor:
    def __init__(self):
        self.observers = []
    
    def attach(self, observer):
        self.observers.append(observer)
    
    def process_file(self, filename):
        # ... process ...
        for observer in self.observers:
            observer.on_file_processed()

# Only one observer ever exists: the logger
# Adds complexity for zero benefit
```

**✓ RIGHT: Direct call**

```python
class FileProcessor:
    def process_file(self, filename):
        # ... process ...
        logger.info("File processed")

# Simple and clear
```

---

### Concept 4: When Simplicity Wins

**ShopBot's design philosophy: Simplicity first**

```python
# ShopBot DOESN'T use:
# - Abstract base classes (not needed, Python is duck-typed)
# - Interfaces (not needed, we don't swap implementations)
# - Complex decorators (just add parameters)
# - Extensive inheritance hierarchies (composition is simpler)

# ShopBot DOES use:
# - Simple functions (small, clear)
# - Dictionaries for data (flexible, readable)
# - Straightforward conditionals (obvious intent)
# - Direct dependencies (clear data flow)
```

**Result:** Codebase is easy to understand and maintain.

---

### Concept 5: Red Flags for Over-Engineering

**If you have these, you might be over-engineering:**

1. **More abstraction layers than concrete implementations**
   - Abstract class with one subclass? Remove abstraction.

2. **Pattern complexity exceeds problem complexity**
   - Elaborate Observer for simple notifications? Use a callback.

3. **Difficulty onboarding new developers**
   - People should understand the code quickly.
   - If patterns obscure intent, simplify.

4. **Code is "future-proof" for hypothetical scenarios**
   - "Someday we might use multiple DBs"
   - Solution: Add abstraction when that day comes.

5. **Comments needed to explain the pattern**
   - If people need comments to follow the code, it's too complex.

---

## Hands-On: What To Do

### Exercise 1: Spot Over-Engineering

**Goal:** Identify unnecessary patterns.

**Examples:**

```python
# 1. ✗ Over-engineered: Decorator for simple validation
def validate_quantity(quantity):
    return quantity > 0

# ✓ Simple: Just call it
if not validate_quantity(qty):
    return error

# 2. ✗ Over-engineered: Factory for one type
class NotificationFactory:
    @staticmethod
    def create():
        return EmailNotification()

# ✓ Simple: Direct instantiation
notifier = EmailNotification()

# 3. ✗ Over-engineered: Strategy for two options
class FulfillmentStrategy:
    def fulfill(self): pass

class StandardFulfillment(FulfillmentStrategy):
    def fulfill(self): return "standard"

class ExpressFulfillment(FulfillmentStrategy):
    def fulfill(self): return "express"

# ✓ Simple: Parameter
def fulfill(order_id, express=False):
    mode = "express" if express else "standard"
    return mode
```

---

### Exercise 2: Refactor Over-Engineered Code

**Goal:** Simplify unnecessary patterns.

**Before (over-engineered):**

```python
class LoggerFactory:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_logger(self):
        return Logger()

logger_factory = LoggerFactory()
logger = logger_factory.get_logger()
```

**After (simple):**

```python
def get_logger():
    return Logger()

logger = get_logger()

# Or just instantiate
logger = Logger()
```

---

### Exercise 3: Understand ShopBot's Simplicity

**Goal:** Recognize why ShopBot avoids over-engineering.

**Questions:**

1. Why doesn't ShopBot use abstract base classes?
   - **Answer:** Python is duck-typed; one implementation exists per interface.

2. Why doesn't ShopBot use a complex DI framework?
   - **Answer:** Functions take optional parameters. Simple and clear.

3. Why doesn't ShopBot over-architect for "future multi-DB support"?
   - **Answer:** SQLite works now. Add abstraction when needed.

4. Why is the code easy to understand?
   - **Answer:** Simple patterns, clear data flow, minimal indirection.

**Check Your Understanding:**
- Is ShopBot less capable because it's simple? (Hint: no, equally capable)
- Is it harder to extend? (Hint: no, easier because it's clear)

---

## Takeaways

**Remember:**
- Simple is better than clever
- Add patterns when you have multiple implementations (not hypothetical)
- Use patterns to solve problems, not to follow best practices
- If pattern needs comments to explain, simplify
- One implementation = no abstraction needed

**Avoid:**
- Singleton for everything
- Factory for single types
- Observer for simple callbacks
- Abstract classes with one subclass
- Over-engineering for hypothetical scenarios

**Next:** [Lesson 10.5: Choosing Patterns for Your Project](lesson_10_5.md)

---

**Meta:** The best pattern is the one you don't use. Simplicity is a feature, not a bug.
