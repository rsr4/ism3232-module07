import database
from tools import WellSpringTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return WellSpringTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_lookup_finds_invoice_id_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    message = "When is inv-101 due?"

    reply = tools.run(
        "lookup_invoice",
        {"invoice_id": message},
        customer(message),
    )

    assert "Invoice INV-101 is open." in reply
    assert "$45.00" in reply


def test_due_date_change_waits_for_staff(tmp_path):
    tools = make_tools(tmp_path)
    invoice_id = "INV-101"
    proposed_date = "2026-12-12"
    original_date = database.find_invoice(tools.db_file, invoice_id)["due_date"]

    reply = tools.run(
        "request_due_date_change",
        {"invoice_id": invoice_id, "new_due_date": proposed_date},
        customer(f"Move {invoice_id} to {proposed_date}."),
    )

    assert "pending staff review" in reply

    waiting = database.waiting_requests(tools.db_file)
    assert len(waiting) == 1
    assert waiting[0]["invoice_id"] == invoice_id
    assert waiting[0]["proposed_due_date"] == proposed_date
    assert database.find_invoice(tools.db_file, invoice_id)["due_date"] == original_date


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)

    reply = tools.run("unknown_tool", {}, customer("Can you help?"))

    assert "There is no tool named unknown_tool" in reply


def test_missing_invoice_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)

    reply = tools.run("lookup_invoice", {}, customer("When is my invoice due?"))

    assert "Please provide an invoice ID" in reply


def test_invoice_id_the_user_never_typed_is_refused(tmp_path):
    tools = make_tools(tmp_path)

    reply = tools.run(
        "lookup_invoice",
        {"invoice_id": "INV-102"},
        customer("When is INV-101 due?"),
    )

    assert "has not given that invoice ID" in reply
