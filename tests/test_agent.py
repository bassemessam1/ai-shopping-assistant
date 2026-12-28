import json

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from shopping_assistant.agent.context import CustomerContext
from shopping_assistant.agent.graph import build_agent
from shopping_assistant.db.orders import create_order, list_orders


class ScriptedModel(GenericFakeChatModel):
    """Fake chat model that replays a fixed list of AI messages, in order."""

    def bind_tools(self, tools, **kwargs):
        return self  # the script already decides which tool is called


def tool_call(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def run(script: list[AIMessage], customer_id: int, text: str = "hi") -> list:
    agent = build_agent(ScriptedModel(messages=iter(script)))  # fresh iterator per test
    result = agent.invoke(
        {"messages": [{"role": "user", "content": text}]},
        context=CustomerContext(customer_id=customer_id, customer_name="Test"),
    )
    return result["messages"]


def tool_outputs(messages) -> list[str]:
    return [m.content for m in messages if m.type == "tool"]


def test_checkout_orders_for_the_logged_in_customer():
    messages = run(
        [tool_call("checkout", {"product_id": 1}), AIMessage(content="Done")], customer_id=2
    )
    assert messages[-1].content == "Done"
    assert "Order #" in tool_outputs(messages)[0]
    assert len(list_orders(2)) == 1  # the context customer got the order
    assert list_orders(1) == []  # nobody else did


def test_order_history_uses_context_customer():
    create_order(customer_id=1, product_id=1)
    create_order(customer_id=2, product_id=2)
    messages = run([tool_call("get_orders_history", {}), AIMessage(content="ok")], customer_id=2)
    orders = json.loads(tool_outputs(messages)[0])
    assert [o["product_id"] for o in orders] == [2]


def test_search_tool_result_reaches_the_model():
    messages = run(
        [
            tool_call("search_products", {"query": "honey", "is_organic": True}),
            AIMessage(content="ok"),
        ],
        customer_id=1,
    )
    products = json.loads(tool_outputs(messages)[0])
    assert products and all(p["is_organic"] for p in products)
