# tools.py
# Author: Rahim Rozani

from datetime import date
import database


class WellSpringTools:
    def __init__(self, db_file):
        """Remember which database the tools use."""
        self.db_file = db_file

    def lookup_member(self, member_id):
        """Look up a member's plan and account status.

        Args:
        member_id: and ID like M101, or sentence containing that ID.
        """
        for word in member_id.upper().split():
            candidate = word.strip("?.!,#")
            member = database.find_member(self.db_file, candidate)

            if member is not None:
                return (
                    f"Member {member['member_id']} is on the "
                    f"{member['plan_name']} plan. "
                    f"Their account is {member['account_status']}."
                )
        return "No member was found. Member IDs look like M101."

    def lookup_invoice(self, invoice_id):
        """Look up an invoice's amount, due date, and billing status.

        Args:
            invoice_id: An ID like INV-101, or a sentence containing it.
        """
        for word in invoice_id.upper().split():
            candidate = word.strip("?.!,#")
            invoice = database.find_invoice(self.db_file, candidate)

            if invoice is not None:
                amount = invoice["amount_cents"] / 100
                return (
                    f"Invoice {invoice['invoice_id']} is {invoice['billing_status']}. "
                    f"The amount is ${amount:.2f}, due {invoice['due_date']}."
                )

        return "No invoice was found. Invoice IDs look like INV-101."

    def request_due_date_change(self, invoice_id, new_due_date):
        """File an invoice due-date change for staff review.

        Args:
            invoice_id: The invoice ID, like INV-101.
            new_due_date: The proposed date in YYYY-MM-DD format.
        """
        invoice_id = invoice_id.strip().upper()
        new_due_date = new_due_date.strip()

        try:
            parsed_date = date.fromisoformat(new_due_date)
        except ValueError:
            return "Enter a valid date in YYYY-MM-DD format."

        if parsed_date.isoformat() != new_due_date:
            return "Enter the new due date in YYYY-MM-DD format."

        invoice = database.find_invoice(self.db_file, invoice_id)
        if invoice is None:
            return f"No invoice was found for {invoice_id}."
        if invoice["billing_status"] != "open":
            return "Only open invoices can have a due-date change."

        original_due_date = invoice["due_date"]
        if new_due_date == original_due_date:
            return f"{invoice_id} is already due on {original_due_date}."

        request_id = database.add_change_request(
            self.db_file, invoice_id, original_due_date, new_due_date
        )
        return f"Request {request_id} was filed and is pending staff review."

    def check_request(self, number):
        """Look up the current status of a due-date change request.

        Args:
            number: The request number, such as 3 or "3".
        """
        try:
            request_id = int(str(number).strip())
        except ValueError:
            return "Request numbers look like 3."

        if not 1 <= request_id <= 2**63 - 1:
            return "Please provide a valid request number."

        request = database.find_request(self.db_file, request_id)
        if request is None:
            return f"There is no request {request_id}."

        invoice_id = request["invoice_id"]
        status = request["status"]
        return f"Request {request_id} for invoice {invoice_id} is {status}."

    def tool_list(self):
        """Return the tools the model can request."""
        return [
            self.lookup_member,
            self.lookup_invoice,
            self.request_due_date_change,
            self.check_request,
        ]

    def run(self, name, arguments, history):
        """Check a model's tool request, then call the matching tool."""
        if name == "lookup_member":
            member_id = self.clean(arguments, "member_id")
            if member_id == "":
                return "Please provide a member ID like M101."
            if not self.customer_said(history, member_id):
                return "The user has not given that member ID."
            return self.lookup_member(member_id)

        if name == "lookup_invoice":
            invoice_id = self.clean(arguments, "invoice_id")
            if invoice_id == "":
                return "Please provide an invoice ID like INV-101."
            if not self.customer_said(history, invoice_id):
                return "The user has not given that invoice ID."
            return self.lookup_invoice(invoice_id)

        if name == "request_due_date_change":
            invoice_id = self.clean(arguments, "invoice_id")
            new_due_date = self.clean(arguments, "new_due_date")

            if invoice_id == "" or new_due_date == "":
                return "Please provide both the invoice ID and the new due date."
            if not self.customer_said(history, invoice_id):
                return "The user has not given that invoice ID."
            if not self.customer_said(history, new_due_date):
                return "Please confirm the new due date in YYYY-MM-DD format."

            return self.request_due_date_change(invoice_id, new_due_date)

        if name == "check_request":
            number = self.clean(arguments, "number")
            if number == "":
                return "Please provide a request number."
            if not self.customer_said(history, number):
                return "The user has not given that request number."
            return self.check_request(number)

        return f"There is no tool named {name}."

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,# around each word."""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False
