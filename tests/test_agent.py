import database
from agent import SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import WellSpringTools


class SilentModel:
    """A model that never has an answer. It stands in for Ollama being switched off."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("Sunny", "Be friendly.", WellSpringTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("lookup_invoice", {"invoice_id": "INV-101"}),
            {"text": "I found your invoice."},
        ]
    )
    bot = make_bot(tmp_path, model)

    bot.respond("When is INV-101 due?")

    tool_results = [
        message["content"] for message in bot.history if message["role"] == "tool"
    ]
    assert len(tool_results) == 1
    assert "INV-101" in tool_results[0]
    assert "$45.00" in tool_results[0]


def test_made_up_due_date_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_due_date_change",
                {"invoice_id": "INV-101", "new_due_date": "2026-12-12"},
            ),
            {"text": "What is the new due date?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    db_file = bot.tools.db_file
    original_date = database.find_invoice(db_file, "INV-101")["due_date"]

    bot.respond("Please change the due date for INV-101.")

    tool_results = [
        message["content"] for message in bot.history if message["role"] == "tool"
    ]
    assert len(tool_results) == 1
    assert "confirm the new due date" in tool_results[0]
    assert database.waiting_requests(db_file) == []
    assert database.find_invoice(db_file, "INV-101")["due_date"] == original_date
