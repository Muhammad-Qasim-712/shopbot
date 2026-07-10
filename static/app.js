/* ShopBot web chat frontend — Layer 6 (FEAT-019).
 * Vanilla JS, no frameworks, no build step, no external assets.
 * All DOM text insertion uses textContent (XSS-safe by construction).
 */

"use strict";

var TOKEN_KEY = "shopbot_token";

/* ------------------------------------------------------------------ */
/* Token storage                                                      */
/* ------------------------------------------------------------------ */

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

/* ------------------------------------------------------------------ */
/* DOM helpers                                                        */
/* ------------------------------------------------------------------ */

function el(id) {
  return document.getElementById(id);
}

function showAuthView(message) {
  el("chat-view").classList.add("hidden");
  el("auth-view").classList.remove("hidden");
  el("auth-error").textContent = message || "";
}

function showChatView() {
  el("auth-view").classList.add("hidden");
  el("chat-view").classList.remove("hidden");
  el("message-input").focus();
}

function appendBubble(role, text) {
  var bubble = document.createElement("div");
  bubble.className = "message " + role;
  bubble.textContent = text;
  el("message-list").appendChild(bubble);
  bubble.scrollIntoView({ block: "end" });
}

function clearMessages() {
  el("message-list").replaceChildren();
}

function setAuthPending(pending) {
  var controls = document.querySelectorAll(
    "#login-form input, #login-form button, " +
      "#register-form input, #register-form button, #auth-toggle"
  );
  controls.forEach(function (control) {
    control.disabled = pending;
  });
}

function setChatPending(pending) {
  el("send-button").disabled = pending;
  el("message-input").disabled = pending;
  el("typing-indicator").classList.toggle("hidden", !pending);
}

/* ------------------------------------------------------------------ */
/* Initial view: both views start hidden in the raw markup; this is   */
/* the first call on load and reveals exactly one of them.            */
/* ------------------------------------------------------------------ */

function checkAuthOnLoad() {
  if (getToken()) {
    showChatView();
  } else {
    showAuthView("");
  }
}

/* ------------------------------------------------------------------ */
/* Auth flows                                                         */
/* ------------------------------------------------------------------ */

function register(username, password) {
  username = username.trim(); /* password is sent verbatim, never trimmed */
  setAuthPending(true);
  return fetch("/api/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: username, password: password }),
  })
    .then(function (response) {
      return response.json().then(function (data) {
        if (response.ok && data.success) {
          /* Auto-chain: controls stay disabled through the login call. */
          return login(username, password);
        }
        setAuthPending(false);
        el("auth-error").textContent = authErrorMessage(data.code);
      });
    })
    .catch(function () {
      setAuthPending(false);
      el("auth-error").textContent =
        "Could not reach the server. Please try again.";
    });
}

function login(username, password) {
  username = username.trim(); /* password is sent verbatim, never trimmed */
  setAuthPending(true);
  return fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: username, password: password }),
  })
    .then(function (response) {
      return response.json().then(function (data) {
        setAuthPending(false);
        if (response.ok && data.success) {
          setToken(data.token);
          el("auth-error").textContent = "";
          showChatView();
          return;
        }
        el("auth-error").textContent = authErrorMessage(data.code);
      });
    })
    .catch(function () {
      setAuthPending(false);
      el("auth-error").textContent =
        "Could not reach the server. Please try again.";
    });
}

function authErrorMessage(code) {
  var messages = {
    invalid_credentials: "Invalid username or password.",
    username_taken: "That username is already taken.",
    invalid_username: "Username must be 3-32 alphanumeric characters.",
    invalid_password:
      "Password must be at least 8 characters and not a common pattern.",
    validation_error: "Please check your username and password format.",
  };
  return messages[code] || "Something went wrong. Please try again.";
}

/* ------------------------------------------------------------------ */
/* Chat flow                                                          */
/* ------------------------------------------------------------------ */

function sendMessage(text) {
  if (el("send-button").disabled) {
    return Promise.resolve(); /* a request is already in flight */
  }
  appendBubble("user", text); /* optimistic UI */
  el("message-input").value = "";
  setChatPending(true);
  return fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text, token: getToken() }),
  })
    .then(function (response) {
      return response.json().then(function (data) {
        setChatPending(false);
        if (response.ok && data.success) {
          appendBubble("assistant", data.response);
          return;
        }
        if (
          data.code === "session_expired" ||
          data.code === "session_not_found"
        ) {
          clearToken();
          /* Preserve the unsent text before resetting the chat view. */
          el("message-input").value = text;
          clearMessages();
          showAuthView("Your session expired - please log in again.");
          return;
        }
        appendBubble(
          "error",
          "ShopBot is temporarily unavailable - please try again."
        );
      });
    })
    .catch(function () {
      /* Network failure is not a session failure: keep the token. */
      setChatPending(false);
      appendBubble(
        "error",
        "Could not reach the server - please check your connection."
      );
    });
}

function logout() {
  var token = getToken();
  /* Awaited but not branched on; local cleanup proceeds even if the
     server is unreachable (Layer_6.md paragraph 2.3.4). */
  return fetch("/api/logout", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token: token }),
  })
    .catch(function () {})
    .then(function () {
      clearToken();
      clearMessages();
      showAuthView("");
    });
}

/* ------------------------------------------------------------------ */
/* Wiring                                                             */
/* ------------------------------------------------------------------ */

document.addEventListener("DOMContentLoaded", function () {
  checkAuthOnLoad();

  el("auth-toggle").addEventListener("click", function () {
    var loginForm = el("login-form");
    var registerForm = el("register-form");
    var showingLogin = !loginForm.classList.contains("hidden");
    loginForm.classList.toggle("hidden", showingLogin);
    registerForm.classList.toggle("hidden", !showingLogin);
    el("auth-toggle").textContent = showingLogin
      ? "Have an account? Log in"
      : "Need an account? Register";
    el("auth-error").textContent = "";
  });

  el("login-form").addEventListener("submit", function (event) {
    event.preventDefault();
    login(
      event.target.elements.username.value,
      event.target.elements.password.value
    );
  });

  el("register-form").addEventListener("submit", function (event) {
    event.preventDefault();
    register(
      event.target.elements.username.value,
      event.target.elements.password.value
    );
  });

  function submitChatInput() {
    var text = el("message-input").value;
    if (!text.trim()) {
      return; /* blank input: no-op, matching the disabled-send guard */
    }
    sendMessage(text);
  }

  el("send-button").addEventListener("click", submitChatInput);

  el("message-input").addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      event.preventDefault();
      submitChatInput();
    }
  });

  el("logout-button").addEventListener("click", function () {
    logout();
  });
});
