# app.py
# Author: Rahim Rozani

import streamlit as st

from agent import SupportChatbot
from database import (
    find_member,
    approve_request,
    create_tables,
    reject_request,
    open_invoice_ids,
    mark_invoice_paid,
    invoices_by_status,
    waiting_requests,
    all_invoices,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import WellSpringTools

# The model switch and show()
COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model the sidebar asks for."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Write text in the page. A $ is escaped so Streamlit does not read it as math."""
    st.markdown(text.replace("$", "\\$"))


# The sidebar
create_tables(DB_FILE)
st.title("Wellspring")
choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look things up but cannot file an address change."
)

# The CHATBOT, created once
if "bot" not in st.session_state:
    tools = WellSpringTools(DB_FILE)
    st.session_state.bot = SupportChatbot("John", INSTRUCTIONS, tools, KeywordModel())
bot = st.session_state.bot
bot.model = make_model(choice)

# The tabs
chat_tab, staff_tab = st.tabs(["Chat", "Staff"])

# The chat tab
with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])
    user_message = st.chat_input(
        "Ask John about a member, an invoice, or a due-date request"
    )
    if user_message:
        with st.spinner("John is thinking..."):
            bot.respond(user_message)
        st.rerun()

# The notice
with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

# The waiting requests
st.subheader("Waiting for approval")
waiting = waiting_requests(DB_FILE)
if waiting == []:
    st.write("Nothing is waiting.")
for request in waiting:
    request_id = request["request_id"]
    text_col, approve_col, reject_col = st.columns([4, 1, 1])
    text_col.text(
        f"Request {request_id}: invoice {request['invoice_id']}\n"
        f"{request['original_due_date']} → {request['proposed_due_date']}"
    )
    if approve_col.button("Approve", key=f"approve{request_id}"):
        st.session_state.notice = approve_request(DB_FILE, request_id)
        st.rerun()
    if reject_col.button("Reject", key=f"reject{request_id}"):
        reject_request(DB_FILE, request_id)
        updated = find_request(DB_FILE, request_id)

        if updated is None:
            st.session_state.notice = f"Request {request_id} was not found."
        else:
            st.session_state.notice = f"Request {request_id} is {updated['status']}."

        st.rerun()

# The orders and the report
with staff_tab:
    st.subheader("Invoices")
    st.dataframe(all_invoices(DB_FILE))

    st.subheader("Invoices by status")
    st.dataframe(invoices_by_status(DB_FILE))

# Mark invoice paid

st.subheader("Mark an invoice as paid")
open_ids = open_invoice_ids(DB_FILE)

if not open_ids:
    st.write("No open invoices to mark as paid.")
else:
    with st.form("mark_invoice_paid"):
        invoice_id = st.selectbox("Open invoice", open_ids)

        if st.form_submit_button("Mark as paid"):
            mark_invoice_paid(DB_FILE, invoice_id)
            st.session_state.notice = f"Invoice {invoice_id} is marked as paid."
            st.rerun()
