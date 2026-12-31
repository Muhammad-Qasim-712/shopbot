# Lesson 9.2: Web User Interface (FastAPI)

**Module:** 9 — User Interfaces  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 9.1 (CLI User Interface), Lesson 2.3 (Third-Party Libraries)  
**Learning Outcomes:**
- Understand FastAPI endpoints and request/response handling
- Know how to reuse service logic in web API
- Recognize REST API best practices

**Source Files:** `shopbot/api.py`, `shopbot/models.py`, `CLAUDE.md` (Section 3.1)

---

## Context & Prerequisites

### Why This Matters

Web APIs (REST, JSON) are how modern apps expose functionality. Understanding how to build FastAPI endpoints that reuse business logic shows you can support multiple interfaces (CLI, Web, mobile) without duplication.

### What You Should Know First

- Lesson 9.1: CLI interface
- Lesson 2.3: Third-party libraries

### Where This Fits in ShopBot

API.py implements REST endpoints. Each endpoint delegates to service layer (same as CLI).

---

## Key Concepts

### Concept 1: FastAPI Endpoint Structure

**File:** `shopbot/api.py` (lines 1–100)

```python
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from shopbot.auth import login_user, register_user
from shopbot.agent import process_message

app = FastAPI(title="ShopBot API")

# Request/response models
class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    token: str = None
    error: str = None

class ChatRequest(BaseModel):
    message: str
    token: str

class ChatResponse(BaseModel):
    success: bool
    response: str = None
    error: str = None

# Endpoints
@app.post("/auth/login", response_model=LoginResponse)
def api_login(request: LoginRequest):
    """Login and get session token."""
    # Call service (same as CLI!)
    result = login_user(request.username, request.password)
    
    if result["success"]:
        return LoginResponse(success=True, token=result["token"])
    else:
        return LoginResponse(success=False, error=result["error"])

@app.post("/auth/register", response_model=LoginResponse)
def api_register(request: LoginRequest):
    """Register new account."""
    result = register_user(request.username, request.password)
    
    if result["success"]:
        return LoginResponse(success=True, token=result.get("token"))
    else:
        return LoginResponse(success=False, error=result["error"])

@app.post("/chat", response_model=ChatResponse)
def api_chat(request: ChatRequest):
    """Chat with ShopBot."""
    # Call service (same as CLI!)
    result = process_message(request.message, request.token)
    
    if result["success"]:
        return ChatResponse(success=True, response=result["response"])
    else:
        return ChatResponse(success=False, error=result["error"])

@app.get("/health")
def health():
    """Health check."""
    return {"status": "ok"}
```

**Key elements:**
- `@app.post()`: HTTP endpoint (POST request)
- `BaseModel`: Request/response schema (Pydantic)
- `response_model`: Validates response matches schema
- Service call: Same as CLI, no duplication

---

### Concept 2: Reusing Service Layer

**Comparison:**

| Layer | CLI | Web API |
|-------|-----|---------|
| **I/O** | `click.prompt()`, `click.echo()` | HTTP request/response |
| **Service** | `login_user()`, `place_order()` | `login_user()`, `place_order()` |
| **Data** | SQLite queries | SQLite queries |

**Same services, different interfaces!**

```python
# Both CLI and Web use identical service
result = login_user("alice", "password123")

# CLI displays it
click.echo(f"✓ Logged in: {result['token']}")

# Web returns it
return LoginResponse(success=True, token=result["token"])
```

---

### Concept 3: HTTP Status Codes

**Pattern:**
```python
@app.post("/orders", status_code=201)  # 201 = Created
def create_order(request: OrderRequest):
    result = place_order(request.user_id, request.product_id, request.quantity)
    
    if result["success"]:
        return OrderResponse(success=True, order_id=result["order_id"])
    elif result["error"] == "insufficient_stock":
        raise HTTPException(status_code=400, detail="Out of stock")
    elif result["error"] == "product_not_found":
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        raise HTTPException(status_code=500, detail="Order failed")
```

**Common codes:**
- `200`: Success (GET, PUT, DELETE)
- `201`: Created (POST)
- `400`: Bad request (validation error)
- `401`: Unauthorized (auth failed)
- `404`: Not found (resource missing)
- `500`: Server error

---

### Concept 4: API Documentation (Auto-Generated)

**FastAPI auto-generates docs:**

```bash
# Start API
uvicorn shopbot.api:app --reload

# Visit:
# http://localhost:8000/docs  → Interactive Swagger UI
# http://localhost:8000/redoc → ReDoc documentation
```

**Benefit:** Documentation always in sync with code (docstrings + models).

---

## Hands-On: What To Do

### Exercise 1: Test API Endpoints

**Goal:** Call API from HTTP client.

**Steps:**

1. **Start API:**
   ```bash
   cd shopbot
   uvicorn api:app --reload
   # Output: Uvicorn running on http://127.0.0.1:8000
   ```

2. **Register (using curl):**
   ```bash
   curl -X POST http://localhost:8000/auth/register \
     -H "Content-Type: application/json" \
     -d '{"username": "alice", "password": "SecurePass123!"}'
   
   # Response: {"success": true, "token": "abc123..."}
   ```

3. **Login:**
   ```bash
   curl -X POST http://localhost:8000/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username": "alice", "password": "SecurePass123!"}'
   
   # Response: {"success": true, "token": "abc123..."}
   ```

4. **Chat:**
   ```bash
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "Buy 2 keyboards", "token": "abc123..."}'
   
   # Response: {"success": true, "response": "Order placed! ..."}
   ```

**Check Your Understanding:**
- Does API use same services as CLI? (Hint: yes)
- Can you use web and CLI together? (Hint: yes, same database)

---

### Exercise 2: Compare CLI vs. API Implementation

**Goal:** See code reuse.

**CLI (main.py):**
```python
result = login_user(username, password)
if result["success"]:
    click.echo(f"Logged in as {username}")
else:
    click.echo(f"Login failed: {result['error']}")
```

**API (api.py):**
```python
result = login_user(request.username, request.password)
if result["success"]:
    return LoginResponse(success=True, token=result["token"])
else:
    return LoginResponse(success=False, error=result["error"])
```

**Observation:** Service call is identical, only I/O differs.

**Check Your Understanding:**
- How much code is reused? (Hint: 100% of service layer)
- Would you need to rewrite auth logic? (Hint: no)

---

### Exercise 3: Add New API Endpoint

**Goal:** Extend API with new feature.

**Scenario:** Add `GET /products` endpoint (list products).

**Steps:**

1. **Add service (if needed):**
   ```python
   # products.py already has list_products()
   def list_products() -> dict:
       return {"success": True, "products": [...]}
   ```

2. **Add endpoint (api.py):**
   ```python
   class ProductListResponse(BaseModel):
       success: bool
       products: list = []
   
   @app.get("/products", response_model=ProductListResponse)
   def api_list_products():
       """List all products."""
       result = list_products()
       return ProductListResponse(
           success=result["success"],
           products=result.get("products", [])
       )
   ```

3. **Test:**
   ```bash
   curl http://localhost:8000/products
   # Response: {"success": true, "products": [...]}
   ```

**Check Your Understanding:**
- Can you add endpoints without changing services? (Hint: yes)
- How much new code? (Hint: ~10 lines for new endpoint)

---

## Takeaways

**Remember:**
- FastAPI: Decorator-based endpoints (like Click)
- Pydantic models: Request/response validation (like LLM tools)
- Service reuse: Same business logic for CLI and Web
- HTTP codes: 200/201 success, 400/404 errors
- Documentation: Auto-generated from docstrings

**Avoid:**
- Duplicating business logic (call services)
- Mixing I/O and logic (services are pure)
- Ignoring status codes (use semantically correct ones)
- Assuming API is primary interface (it's just another layer)

**Next:** [Lesson 9.3: Shared Business Logic Across Interfaces](lesson_9_3.md)

---

**Meta:** APIs are just another interface. Build them atop solid service layers, and they become as maintainable as any other component.
