# database.py
# Author: Rahim Rozani

import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_member(db_file, member_id):
    """Return one member, or None if there is no member exactly with this ID."""
    return query_one(
        db_file, "SELECT * FROM member_accounts WHERE member_id = ?", (member_id,)
    )


def find_invoice(db_file, invoice_id):
    """Return one invoice, or None if there is no invoice exactly with this ID."""
    return query_one(
        db_file, "SELECT * FROM invoices WHERE invoice_id = ?", (invoice_id,)
    )


def find_request(db_file, request_id):
    """Return one request, or None if there is no request exactly with this ID."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE request_id = ?", (request_id,)
    )


def waiting_requests(db_file):
    """Return a list of pending requests."""
    sql = "SELECT * FROM change_requests WHERE status = ? ORDER BY request_id"
    return query_all(db_file, sql, ("pending",))


def all_invoices(db_file):
    """Return a list of invoices that were recorded."""
    sql = "SELECT * FROM invoices ORDER BY invoice_id"
    return query_all(db_file, sql)


def add_change_request(db_file, invoice_id, orginal_due_date, proposed_due_date):
    """File a change request for invoice due date."""
    sql = """
    INSERT INTO change_requests
        (invoice_id, original_due_date, proposed_due_date)
    VALUES (?, ?, ?)"""
    return change(db_file, sql, (invoice_id, orginal_due_date, proposed_due_date))


def find_request(db_file, request_id):
    """Find a request through request ID, or None if it doesn't exist."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE request_id = ?", (request_id,)
    )


def approve_request(db_file, request_id):
    """ "Apply a pending request due-date change and mark is approved."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row

    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            request = conn.execute(
                "SELECT * FROM change_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()

            if request is None:
                return f"Request {request_id} was not found."
            if request["status"] != "pending":
                return f"Request {request_id} is already {request['status']}."

            updated = conn.execute(
                """UPDATE invoices SET due_date = ? WHERE invoice_id = ? AND billing_status = ? AND due_date = ?""",
                (
                    request["proposed_due_date"],
                    request["invoice_id"],
                    "open",
                    request["original_due_date"],
                ),
            )
            if updated.rowcount == 0:
                return "The invoice is no longer open at the original due date."
            conn.execute(
                "UPDATE change_requests SET status = ? WHERE request_id = ?",
                ("approved", request_id),
            )
            return f"Request {request_id} approved."
    finally:
        conn.close()


def reject_request(db_file, request_id):
    """Mark a pending request as rejected."""
    sql = "UPDATE change_requests SET status = ? WHERE request_id = ? AND status = ?"
    return change(db_file, sql, ("rejected", request_id, "pending"))


def invoices_by_status(db_file):
    """Return the number of invoices in each billing status."""
    sql = """
        SELECT billing_status, COUNT(*) AS invoice_count
        FROM invoices
        GROUP BY billing_status
        ORDER BY billing_status
    """
    return query_all(db_file, sql)


def mark_invoice_paid(db_file, invoice_id):
    """Mark the selected invoice as paid if it is open."""
    sql = """
        UPDATE invoices
        SET billing_status = ?
        WHERE invoice_id = ? AND billing_status = ?
    """
    change(db_file, sql, ("paid", invoice_id, "open"))


def open_invoice_ids(db_file):
    """Return open invoice IDs for the staff dropdown."""
    sql = """
        SELECT invoice_id
        FROM invoices
        WHERE billing_status = ?
        ORDER BY invoice_id
    """
    rows = query_all(db_file, sql, ("open",))
    return [row["invoice_id"] for row in rows]


def reset_database(db_file):
    """Delete all three tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS products")
    conn.execute("DROP TABLE IF EXISTS orders")
    conn.commit()
    conn.close()
    create_tables(db_file)
