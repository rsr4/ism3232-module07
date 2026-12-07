import database


def make_db(tmp_path):
    """Create and seed a fresh database for the test."""
    db_file = tmp_path / "wellspring_test.db"
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)

    members_before = database.query_all(db_file, "SELECT * FROM member_accounts")
    invoices_before = database.all_invoices(db_file)
    assert members_before
    assert invoices_before

    database.create_tables(db_file)

    members_after = database.query_all(db_file, "SELECT * FROM member_accounts")
    invoices_after = database.all_invoices(db_file)

    assert len(members_after) == len(members_before)
    assert len(invoices_after) == len(invoices_before)


def test_find_member_needs_the_exact_id(tmp_path):
    """Test if lookup functions finds the exact ID."""
    db_file = make_db(tmp_path)

    member = database.find_member(db_file, "M101")
    assert member is not None
    assert member["member_id"] == "M101"

    assert database.find_member(db_file, "M10") is None


def test_sql_in_an_member_id_is_just_text(tmp_path):
    """SQL in an ID is just text."""
    db_file = make_db(tmp_path)
    unusual_id = "SELECT 'M101'"

    database.change(
        db_file,
        """
        INSERT INTO member_accounts
            (member_id, display_name, plan_name, account_status)
        VALUES (?, ?, ?, ?)
        """,
        (unusual_id, "Test Member", "Basic", "active"),
    )

    member = database.find_member(db_file, unusual_id)

    assert member is not None
    assert member["member_id"] == unusual_id


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)
    invoice_id = "INV-101"
    original_date = database.find_invoice(db_file, invoice_id)["due_date"]

    request_id = database.add_change_request(
        db_file, invoice_id, original_date, "2026-12-12"
    )

    assert isinstance(request_id, int)
    assert request_id > 0

    waiting = database.waiting_requests(db_file)
    assert len(waiting) == 1
    assert waiting[0]["request_id"] == request_id
    assert waiting[0]["status"] == "pending"
    assert database.find_invoice(db_file, invoice_id)["due_date"] == original_date


def test_approve_changes_the_due_date_once(tmp_path):
    db_file = make_db(tmp_path)
    invoice_id = "INV-101"
    original_date = database.find_invoice(db_file, invoice_id)["due_date"]
    proposed_date = "2026-12-12"
    request_id = database.add_change_request(
        db_file, invoice_id, original_date, proposed_date
    )

    assert database.approve_request(db_file, request_id) == (
        f"Request {request_id} approved."
    )
    assert database.find_invoice(db_file, invoice_id)["due_date"] == proposed_date
    assert database.find_request(db_file, request_id)["status"] == "approved"

    assert database.approve_request(db_file, request_id) == (
        f"Request {request_id} is already approved."
    )
    assert database.waiting_requests(db_file) == []


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    invoice_id = "INV-101"
    original_date = database.find_invoice(db_file, invoice_id)["due_date"]
    request_id = database.add_change_request(
        db_file, invoice_id, original_date, "2026-12-12"
    )

    database.reject_request(db_file, request_id)

    assert database.find_request(db_file, request_id)["status"] == "rejected"
    assert database.find_invoice(db_file, invoice_id)["due_date"] == original_date

    database.approve_request(db_file, request_id)

    assert database.find_request(db_file, request_id)["status"] == "rejected"
    assert database.find_invoice(db_file, invoice_id)["due_date"] == original_date
    assert database.waiting_requests(db_file) == []


def test_invoices_by_status_counts_invoices(tmp_path):
    db_file = make_db(tmp_path)

    report = database.invoices_by_status(db_file)

    assert report == [
        {"billing_status": "open", "invoice_count": 4},
        {"billing_status": "paid", "invoice_count": 2},
    ]


def test_mark_invoice_paid_changes_selected_invoice(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_invoice(db_file, "INV-101")["billing_status"] == "open"

    database.mark_invoice_paid(db_file, "INV-101")

    assert database.find_invoice(db_file, "INV-101")["billing_status"] == "paid"


def test_mark_invoice_paid_leaves_other_invoices_alone(tmp_path):
    db_file = make_db(tmp_path)

    database.mark_invoice_paid(db_file, "INV-101")

    assert database.find_invoice(db_file, "INV-101")["billing_status"] == "paid"
    assert database.find_invoice(db_file, "INV-103")["billing_status"] == "open"
