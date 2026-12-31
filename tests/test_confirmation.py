"""Order changes need the customer's agreement, enforced in code."""

import json
from types import SimpleNamespace
from unittest import mock

import pytest

from shopbot import agent

TOKEN = "22222222-2222-4222-8222-222222222222"


def _call(name, arguments):
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    call = SimpleNamespace(
        id="call_1", function=SimpleNamespace(name=name, arguments=raw)
    )
    msg = SimpleNamespace(content=None, tool_calls=[call])
    return SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="tool_calls", message=msg)]
    )


def _say(text="Done."):
    msg = SimpleNamespace(content=text, tool_calls=None)
    return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=msg)])


@pytest.fixture
def shop(temp_sessions_dir):
    """Send messages to the agent with a scripted model and a fake order tool."""
    placed = []

    def place_order(product_id, quantity, user_id):
        placed.append((product_id, quantity, user_id))
        return {"success": True, "order_id": len(placed)}

    session = {"success": True, "user_id": 42}
    with (
        mock.patch.object(agent, "validate_session", return_value=session),
        mock.patch.object(agent, "SESSIONS_DIR", temp_sessions_dir),
        mock.patch.dict(agent.TOOL_MAP, {"place_order": place_order}),
        mock.patch.object(agent, "client") as client,
    ):

        def send(text, *replies):
            client.chat.completions.create.side_effect = list(replies)
            return agent.process_message(text, TOKEN)

        yield SimpleNamespace(send=send, placed=placed)


MOUSE = {"product_id": 1, "quantity": 2}


def test_first_call_changes_nothing(shop):
    assert shop.send("I like it", _call("place_order", MOUSE), _say())["success"]
    assert shop.placed == []


def test_repeating_the_call_in_the_same_turn_changes_nothing(shop):
    order = _call("place_order", MOUSE)
    shop.send("two mice", order, order, _say())
    assert shop.placed == []


def test_order_is_placed_after_the_customer_replies(shop):
    shop.send("two mice", _call("place_order", MOUSE), _say("Shall I?"))
    shop.send("yes", _call("place_order", MOUSE), _say())
    assert shop.placed == [(1, 2, 42)]


def test_one_yes_places_one_order(shop):
    shop.send("two mice", _call("place_order", MOUSE), _say("Shall I?"))
    order = _call("place_order", MOUSE)
    shop.send("yes", order, order, _say())
    assert len(shop.placed) == 1


def test_different_values_need_a_new_confirmation(shop):
    shop.send("two mice", _call("place_order", MOUSE), _say("Shall I?"))
    changed = {"product_id": 1, "quantity": 20}
    shop.send("yes", _call("place_order", changed), _say())
    assert shop.placed == []


def test_an_old_request_cannot_be_confirmed_later(shop):
    shop.send("two mice", _call("place_order", MOUSE), _say("Shall I?"))
    shop.send("what is the weather?", _say("I only know this shop."))
    shop.send("yes", _call("place_order", MOUSE), _say())
    assert shop.placed == []


@pytest.mark.parametrize("bad", ["{bad json", "[1, 2]", '"text"'])
def test_bad_tool_arguments_do_not_crash(shop, bad):
    assert shop.send("hi", _call("place_order", bad), _say())["success"]
    assert shop.placed == []
