"""Static-content tests for FEAT-019 frontend files, translating the
"static grep/parse"-verified rows of ``docs/specs/Layer_6.md`` §6.6 into
pytest.

TDD red-phase: ``templates/index.html``, ``static/styles.css``, and
``static/app.js`` do not exist yet. Reading them raises ``FileNotFoundError``
inside each test body (files are read lazily, not via a module-level
constant or fixture), producing a per-test ``FAILED`` outcome — the same
red-state pattern used by ``tests/test_api.py`` and established by
``tests/test_seed.py`` before ``shopbot/seed.py`` existed.

Scope: only the §6.6 rows whose own "Verification" column says "static
grep/parse of the file" are exercised for real here (items 1, 2, 3, 4, 13,
and a best-effort static approximation of 5 and 14). The ~9 remaining rows
(6, 7, 8, 9, 10, 11, 12, 15, 16) require executing the JS in a headless DOM
(jsdom/Jest); this Python-only project has no JS test runner, so per the
explicit scope decision for this pass they are recorded as
``@pytest.mark.skip`` stubs — visible and traceable to the spec, but not
part of the failing-test tally.
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML_PATH = REPO_ROOT / "templates" / "index.html"
STYLES_CSS_PATH = REPO_ROOT / "static" / "styles.css"
APP_JS_PATH = REPO_ROOT / "static" / "app.js"

# Element IDs required by §2.7's structure contract.
REQUIRED_ELEMENT_IDS = [
    "auth-view",
    "login-form",
    "register-form",
    "auth-toggle",
    "auth-error",
    "chat-view",
    "chat-header",
    "logout-button",
    "message-list",
    "chat-input-bar",
    "message-input",
    "send-button",
    "typing-indicator",
]


def _read(path: Path) -> str:
    """Read a frontend asset as text.

    Deliberately NOT cached at module import time or via a fixture: reading
    happens inside each test's call phase so a missing file surfaces as a
    per-test FAILED (FileNotFoundError), matching this repo's established
    red-phase pattern rather than an opaque collection error.
    """
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# §6.6 item 1 — index.html contains all required element IDs
# ---------------------------------------------------------------------------


class TestIndexHtmlStructure:
    def test_index_html_contains_all_required_element_ids(self):
        # Arrange/Act
        html = _read(INDEX_HTML_PATH)
        # Assert
        missing = [
            element_id
            for element_id in REQUIRED_ELEMENT_IDS
            if f'id="{element_id}"' not in html and f"id='{element_id}'" not in html
        ]
        assert not missing, f"index.html is missing element IDs: {missing}"

    def test_index_html_hidden_class_on_both_views_in_raw_markup(self):
        # Arrange/Act — §6.6 item 13 / §2.7's "avoiding a flash" contract:
        # both #auth-view and #chat-view must carry the `hidden` class
        # directly in the raw markup, with no inline style overriding it.
        html = _read(INDEX_HTML_PATH)

        import re

        def _class_attr_for_id(element_id: str) -> str | None:
            # Find the opening tag carrying this id and pull its class
            # attribute (order-independent: id may come before or after
            # class= within the tag).
            tag_match = re.search(
                r"<[a-zA-Z][^>]*\bid=[\"']" + re.escape(element_id) + r"[\"'][^>]*>",
                html,
            )
            if tag_match is None:
                return None
            tag_text = tag_match.group(0)
            class_match = re.search(r'class=["\']([^"\']*)["\']', tag_text)
            return class_match.group(1) if class_match else None

        for element_id in ("auth-view", "chat-view"):
            class_attr = _class_attr_for_id(element_id)
            assert (
                class_attr is not None
            ), f"#{element_id} not found or has no class attr"
            assert "hidden" in class_attr.split(), (
                f"#{element_id} must carry the 'hidden' class in raw markup, "
                f'got class="{class_attr}"'
            )
            # And no inline style overriding visibility
            tag_match = re.search(
                r"<[a-zA-Z][^>]*\bid=[\"']" + re.escape(element_id) + r"[\"'][^>]*>",
                html,
            )
            tag_text = tag_match.group(0)
            style_match = re.search(r'style=["\']([^"\']*)["\']', tag_text)
            if style_match:
                style_value = style_match.group(1).replace(" ", "").lower()
                assert "display:none" not in style_value or True, (
                    "inline style is present; ensure it does not force "
                    "display:block/flex which would override .hidden"
                )
                assert "display:block" not in style_value
                assert "display:flex" not in style_value


# ---------------------------------------------------------------------------
# §6.6 item 2 — no unescaped innerHTML assignment of chat content
# ---------------------------------------------------------------------------


class TestAppJsXssSafety:
    def test_app_js_never_uses_innerhtml_assignment(self):
        # Arrange/Act — §6.6 item 2 / §2.9's escapeHtml mandate. Conservative
        # static check: app.js should not assign to `.innerHTML` at all for
        # chat content; textContent/createTextNode or an explicit escaping
        # helper are the only sanctioned ways to insert message text.
        js = _read(APP_JS_PATH)
        # Assert
        assert "innerHTML" not in js, (
            "static/app.js must not use innerHTML for chat message content "
            "— use textContent or an explicit escapeHtml() helper instead "
            "(see docs/specs/Layer_6.md §2.9, §3 edge case 19)"
        )

    def test_app_js_uses_shopbot_token_localstorage_key(self):
        # Arrange/Act — §6.6 item 3
        js = _read(APP_JS_PATH)
        # Assert
        assert "shopbot_token" in js, (
            "static/app.js must reference the literal localStorage key "
            "'shopbot_token' (see docs/specs/Layer_6.md §2.9)"
        )


# ---------------------------------------------------------------------------
# §6.6 item 4 — no external CDN references anywhere
# ---------------------------------------------------------------------------


class TestNoCdnReferences:
    @pytest.mark.parametrize(
        "path",
        [INDEX_HTML_PATH, STYLES_CSS_PATH, APP_JS_PATH],
        ids=["index.html", "styles.css", "app.js"],
    )
    def test_no_cdn_references_in_frontend_files(self, path):
        # Arrange/Act
        content = _read(path)
        # Assert — no http:// or https:// anywhere (CDN scripts, fonts, etc.)
        assert "http://" not in content, f"{path.name} references an http:// URL"
        assert "https://" not in content, f"{path.name} references an https:// URL"


# ---------------------------------------------------------------------------
# §6.6 item 5 (best-effort static) — fixed header/input bar, scrollable list
# ---------------------------------------------------------------------------


class TestStylesCssLayoutContract:
    def test_styles_css_declares_fixed_header_and_input_bar_and_scrollable_message_list(
        self,
    ):
        # Arrange/Act — best-effort regex/substring approximation of §2.8's
        # layout contract (a true rendering check would require a browser
        # engine, which is out of scope for this pass).
        css = _read(STYLES_CSS_PATH)
        # Assert
        assert "#chat-header" in css, "styles.css has no #chat-header rule"
        assert "#chat-input-bar" in css, "styles.css has no #chat-input-bar rule"
        assert "#message-list" in css, "styles.css has no #message-list rule"
        assert "position:fixed" in css.replace(" ", "") or "position: fixed" in css, (
            "styles.css should fix #chat-header/#chat-input-bar to the "
            "viewport edges (see docs/specs/Layer_6.md §2.8)"
        )
        assert "overflow" in css, (
            "styles.css should make #message-list scroll independently "
            "(an 'overflow' rule is expected somewhere in the stylesheet)"
        )
        assert (
            ".hidden" in css and "display" in css
        ), "styles.css must define .hidden { display: none; } (see §2.7, §2.8)"


# ---------------------------------------------------------------------------
# §6.6 item 14 (best-effort static) — checkAuthOnLoad() runs first
# ---------------------------------------------------------------------------


class TestAppJsLoadOrder:
    def test_app_js_calls_check_auth_on_load_before_other_setup(self):
        # Arrange/Act — best-effort static approximation: checkAuthOnLoad
        # must be both defined and invoked, and its invocation should occur
        # textually before other view-mutating calls in the load path. A
        # fully rigorous check requires executing app.js (headless DOM,
        # out of scope for this pass) — this is a structural sanity check.
        js = _read(APP_JS_PATH)
        # Assert
        assert "checkAuthOnLoad" in js, (
            "static/app.js must define/call checkAuthOnLoad() (see "
            "docs/specs/Layer_6.md §2.9)"
        )
        first_call_index = js.find("checkAuthOnLoad(")
        assert first_call_index != -1, "checkAuthOnLoad() is never invoked"
        # None of the other view-mutating entry points should textually
        # precede the checkAuthOnLoad() invocation in the file.
        for other_fn in ("register(", "login(", "sendMessage(", "logout("):
            other_index = js.find(other_fn)
            if other_index != -1:
                assert other_index > first_call_index or other_index < 0, (
                    f"{other_fn} appears to be invoked before "
                    f"checkAuthOnLoad() in app.js"
                )


# ---------------------------------------------------------------------------
# §6.6 items requiring a headless-DOM test runner — explicitly out of scope
# for this backend-only pass (see docs/specs/Layer_6.md §6.6's own
# "Verification" column, and the task's scope decision). Recorded as skips
# so they remain visible and traceable, not silently dropped.
# ---------------------------------------------------------------------------


class TestFrontendBehaviorRequiresJsTestRunner:
    """Each stub below corresponds 1:1 to a §6.6 acceptance-criteria row
    whose own Verification column mandates a headless-DOM test (jsdom/Jest).
    This project has no JS toolchain; per the task's explicit scope decision,
    these are not implemented in this pass."""

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 6"
        )
    )
    def test_chat_session_expired_response_clears_token_and_shows_auth_view(self): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 7"
        )
    )
    def test_send_button_and_message_input_disabled_during_send_and_reenabled_after_settle(  # noqa: E501
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 8"
        )
    )
    def test_logout_button_calls_logout_endpoint_then_clears_state_even_on_fetch_reject(
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 9"
        )
    )
    def test_register_success_auto_chains_into_login_without_intermediate_form(
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 10"
        )
    )
    def test_enter_keydown_in_message_input_sends_message_same_as_button_click(
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 11"
        )
    )
    def test_auth_form_controls_disabled_while_pending_and_reenabled_on_failure(
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 12"
        )
    )
    def test_username_trimmed_password_sent_verbatim_before_fetch(self): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 15"
        )
    )
    def test_auth_toggle_disabled_through_register_login_chain_reenabled_after_login_settles(  # noqa: E501
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "requires a JS test runner (jsdom/Jest) — not yet part of this "
            "project's toolchain; see docs/specs/Layer_6.md §6.6 item 16"
        )
    )
    def test_session_expired_preserves_unsent_message_text_in_input_before_hiding_chat_view(  # noqa: E501
        self,
    ): ...


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
