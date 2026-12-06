# main.py
# Author: Rahim Rozani

from agent import SupportChatbot
from database import (
    all_invoices,
    approve_request,
    create_tables,
    reject_request,
    waiting_requests,
    find_request,
)
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import WellSpringTools

create_tables(DB_FILE)
bot = SupportChatbot(
    "John", INSTRUCTIONS, WellSpringTools(DB_FILE), OllamaModel(MODEL_NAME)
)

print("Type a message, or type quit to stop.")
user_message = input("You: ")
while user_message != "quit":
    print(f"{bot.name}: {bot.respond(user_message)}")
    user_message = input("You: ")

print(f"Messages in this conversation {len(bot.history)}")
for request in waiting_requests(DB_FILE):
    request_id = request["request_id"]
    print(
        f"Request {request_id}: invoice {request['invoice_id']} "
        f"from {request['original_due_date']} to {request['proposed_due_date']}"
    )

    answer = input("Approve? yes or no: ").strip().lower()

    if answer == "yes":
        print(approve_request(DB_FILE, request_id))
    elif answer == "no":
        reject_request(DB_FILE, request_id)
        updated = find_request(DB_FILE, request_id)
        print(f"Request {request_id} is {updated['status']}.")
    else:
        print(f"Request {request_id} is still waiting for approval.")
