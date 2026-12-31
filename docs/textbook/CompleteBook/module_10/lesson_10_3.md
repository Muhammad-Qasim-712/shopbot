# Lesson 10.3: Behavioral Patterns (Observer, Strategy)

**Module:** 10 — Design Patterns  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 10.2 (Structural Patterns)  
**Learning Outcomes:**
- Understand Observer and Strategy patterns
- Know how to handle complex state/behavior changes
- Recognize when behavioral patterns apply

**Source Files:** `shopbot/agent.py`, `shopbot/orders.py`

---

## Context & Prerequisites

### Why This Matters

Behavioral patterns solve "how do objects communicate and distribute responsibility?" They handle state changes, decision-making, and complex workflows. Understanding them prevents deeply nested conditionals and tight coupling.

### What You Should Know First

- Lesson 10.2: Structural patterns

### Where This Fits in ShopBot

ShopBot uses Strategy (tool dispatch, order status transitions) implicitly. Observer pattern could improve event handling.

---

## Key Concepts

### Concept 1: Strategy Pattern

**Problem:** Multiple algorithms for same operation.

**Pattern:** Encapsulate each algorithm, make them interchangeable.

**Example (order status transitions):**

```python
# Strategy: Different behaviors per order status
class OrderStatusStrategy:
    def can_cancel(self) -> bool:
        raise NotImplementedError
    
    def can_modify(self) -> bool:
        raise NotImplementedError

class PendingStatus(OrderStatusStrategy):
    def can_cancel(self):
        return True  # Can cancel pending orders
    
    def can_modify(self):
        return True

class FulfilledStatus(OrderStatusStrategy):
    def can_cancel(self):
        return False  # Can't cancel fulfilled orders
    
    def can_modify(self):
        return False

class CancelledStatus(OrderStatusStrategy):
    def can_cancel(self):
        return False  # Already cancelled
    
    def can_modify(self):
        return False

# Usage
class Order:
    def __init__(self, status):
        if status == "pending":
            self.strategy = PendingStatus()
        elif status == "fulfilled":
            self.strategy = FulfilledStatus()
        elif status == "cancelled":
            self.strategy = CancelledStatus()
    
    def can_cancel(self):
        return self.strategy.can_cancel()
```

**ShopBot's implicit strategy (simpler):**

```python
# File: shopbot/orders.py
def cancel_order(order_id, conn=None):
    """Cancel order (strategy: check status first)."""
    order = fetch_order(order_id, conn=conn)
    
    # Strategy: Different logic per status
    if order["status"] == "pending":
        # Strategy 1: Can cancel, refund stock
        update_order_status(order_id, "cancelled", conn=conn)
        update_stock(order["product_id"], +order["quantity"], conn=conn)
        return {"success": True}
    
    elif order["status"] == "fulfilled":
        # Strategy 2: Can't cancel
        return {"error": "order_not_cancellable"}
    
    elif order["status"] == "cancelled":
        # Strategy 3: Already cancelled, idempotent success
        return {"success": True}
```

**Benefit:** Each status has different behavior. Strategy pattern makes this explicit.

---

### Concept 2: Observer Pattern

**Problem:** Multiple components need to react to state changes.

**Pattern:** Notify observers when state changes.

**ShopBot could use Observer for:**

```python
# Pseudo-code (not in ShopBot yet)
class OrderObserver:
    def on_order_placed(self, order_id):
        raise NotImplementedError
    
    def on_order_fulfilled(self, order_id):
        raise NotImplementedError

class EmailNotifier(OrderObserver):
    def on_order_placed(self, order_id):
        send_email(f"Order {order_id} placed")
    
    def on_order_fulfilled(self, order_id):
        send_email(f"Order {order_id} is ready!")

class LoggingObserver(OrderObserver):
    def on_order_placed(self, order_id):
        logger.info(f"Order placed: {order_id}")
    
    def on_order_fulfilled(self, order_id):
        logger.info(f"Order fulfilled: {order_id}")

class OrderManager:
    def __init__(self):
        self.observers = []
    
    def attach(self, observer):
        self.observers.append(observer)
    
    def place_order(self, product_id, quantity):
        order_id = self._insert_order(product_id, quantity)
        
        # Notify all observers
        for observer in self.observers:
            observer.on_order_placed(order_id)
        
        return order_id
```

**Benefit:** Multiple handlers (email, logging, analytics) without if/else chains.

**ShopBot's simpler approach (current):**

```python
# Orders.py handles logging inline
def place_order(user_id, product_id, quantity):
    result = _place_order(user_id, product_id, quantity)
    if result["success"]:
        logger.info(f"Order placed: {result['order_id']}")
    return result
```

---

### Concept 3: State Machine Pattern

**Related to Strategy: Model state transitions explicitly.**

```python
# State machine for order
class OrderStateMachine:
    def __init__(self, initial_state="pending"):
        self.state = initial_state
    
    def transition(self, action):
        """Transition based on current state and action."""
        if self.state == "pending" and action == "fulfill":
            self.state = "fulfilled"
        elif self.state == "pending" and action == "cancel":
            self.state = "cancelled"
        elif self.state == "fulfilled" and action == "cancel":
            raise ValueError("Can't cancel fulfilled order")
        else:
            raise ValueError(f"Invalid: {self.state} + {action}")
```

**ShopBot's implicit state machine (in cancel_order logic):**

```
pending ──cancel──> cancelled
pending ──fulfill──> fulfilled
fulfilled ──cancel──> ERROR
cancelled ──cancel──> OK (idempotent)
```

---

## Hands-On: What To Do

### Exercise 1: Trace Strategy in Action

**Goal:** See different strategies per status.

**Steps:**

1. **Place order (status = pending):**
   ```python
   from shopbot.orders import place_order
   
   result = place_order(user_id=1, product_id=7, quantity=2)
   order_id = result["order_id"]
   ```

2. **Cancel pending order (strategy 1: allowed):**
   ```python
   from shopbot.orders import cancel_order
   
   result = cancel_order(order_id)
   print(f"Result: {result}")  # {"success": True}
   ```

3. **Try to cancel cancelled order (strategy 3: idempotent):**
   ```python
   result = cancel_order(order_id)
   print(f"Result: {result}")  # {"success": True} (idempotent)
   ```

**Check Your Understanding:**
- Does cancel work for pending? (Hint: yes)
- Does cancel work for cancelled? (Hint: yes, idempotent)

---

### Exercise 2: Design Observer for New Feature

**Goal:** Practice Observer pattern.

**Scenario:** Add analytics tracking for orders.

**Design:**

```python
# Observer
class AnalyticsTracker:
    def on_order_placed(self, order_id, product_id, quantity):
        analytics.track_event("order_placed", {
            "order_id": order_id,
            "product_id": product_id,
            "quantity": quantity
        })
    
    def on_order_cancelled(self, order_id):
        analytics.track_event("order_cancelled", {"order_id": order_id})

# In orders.py, attach observer
tracker = AnalyticsTracker()

def place_order(user_id, product_id, quantity):
    result = _place_order(user_id, product_id, quantity)
    if result["success"]:
        tracker.on_order_placed(result["order_id"], product_id, quantity)
    return result

def cancel_order(order_id):
    result = _cancel_order(order_id)
    if result["success"]:
        tracker.on_order_cancelled(order_id)
    return result
```

**Benefit:** Analytics logic decoupled from order logic.

---

### Exercise 3: Refactor to Strategy

**Goal:** Extract strategy from if/else.

**Before (if/else):**
```python
def cancel_order(order_id):
    order = fetch_order(order_id)
    
    if order["status"] == "pending":
        update_order_status(order_id, "cancelled")
        update_stock(order["product_id"], +order["quantity"])
        return {"success": True}
    elif order["status"] == "fulfilled":
        return {"error": "not_cancellable"}
    elif order["status"] == "cancelled":
        return {"success": True}
    else:
        return {"error": "unknown_status"}
```

**After (strategy):**
```python
class CancelStrategy:
    @staticmethod
    def execute(order, order_id):
        raise NotImplementedError

class PendingCancelStrategy(CancelStrategy):
    @staticmethod
    def execute(order, order_id):
        update_order_status(order_id, "cancelled")
        update_stock(order["product_id"], +order["quantity"])
        return {"success": True}

class FulfilledCancelStrategy(CancelStrategy):
    @staticmethod
    def execute(order, order_id):
        return {"error": "not_cancellable"}

class CancelledCancelStrategy(CancelStrategy):
    @staticmethod
    def execute(order, order_id):
        return {"success": True}

def cancel_order(order_id):
    order = fetch_order(order_id)
    
    strategies = {
        "pending": PendingCancelStrategy,
        "fulfilled": FulfilledCancelStrategy,
        "cancelled": CancelledCancelStrategy,
    }
    
    strategy_class = strategies.get(order["status"])
    if strategy_class is None:
        return {"error": "unknown_status"}
    
    return strategy_class.execute(order, order_id)
```

**Benefit:** Each status has explicit strategy, easier to extend.

---

## Takeaways

**Remember:**
- Strategy: Different algorithms, same interface
- Observer: Notify multiple handlers on events
- State Machine: Explicit state transitions
- Benefits: Reduced conditionals, decoupled components, extensibility

**Avoid:**
- Deeply nested if/else (use strategy)
- Tight coupling between components (use observer)
- Hidden state transitions (make explicit)

**Next:** [Lesson 10.4: Pattern Anti-Patterns](lesson_10_4.md)

---

**Meta:** Behavioral patterns handle complexity that grows naturally. The more behavior changes with state, the more patterns help.
