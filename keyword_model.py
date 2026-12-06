# keyword_model.py
# Author: Rahim Rozani

import re


class KeywordModel:
    """Choose a Wellspring tool using simple rules."""

    def decide(self, instructions, history, tools):
        """Return a reply or a tool request based on the latest message."""
        last = history[-1]
        message = last["content"]

        if last["role"] == "tool":
            return {"text": message}

        text = message.lower()
        words = [word.strip("?.!,#") for word in text.split()]

        if words and words[0] in ("move", "change", "reschedule"):
            invoice_ids = [
                word.upper() for word in words if re.fullmatch(r"inv-[0-9]{3}", word)
            ]
            dates = [
                word
                for word in words
                if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", word)
            ]

            if len(invoice_ids) == 1 and len(dates) == 1:
                return {
                    "tool": "request_due_date_change",
                    "arguments": {
                        "invoice_id": invoice_ids[0],
                        "new_due_date": dates[0],
                    },
                }

            return {"text": "To change a due date, type: Move INV-101 to 2026-12-12."}

        if "request" in words:
            match = re.search(r"\brequest\s+#?([0-9]+)\b", text)
            if match is None:
                return {"text": "Please provide a request number like 3."}
            return {
                "tool": "check_request",
                "arguments": {"number": match.group(1)},
            }

        if "invoice" in words or any(word.startswith("inv-") for word in words):
            return {
                "tool": "lookup_invoice",
                "arguments": {"invoice_id": message},
            }

        if "member" in words or any(re.fullmatch(r"m[0-9]{3}", word) for word in words):
            return {
                "tool": "lookup_member",
                "arguments": {"member_id": message},
            }

        if "hello" in words:
            return {"text": "Hello! How can I help with Wellspring billing?"}

        return {"text": "I can look up members, invoices, or due-date change requests."}
