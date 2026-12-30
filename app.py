import json
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from ollama import chat
from pydantic import BaseModel, create_model

MODEL = os.getenv("MODEL") or Path(__file__).with_name("model.txt").read_text().strip()
INTENTS = json.loads(Path(__file__).with_name("intents.json").read_text())


class Ticket(BaseModel):
    text: str


class Result(BaseModel):
    category: str
    intent: str


ModelOutput = create_model("ModelOutput", intent=(Literal[tuple(INTENTS)], ...))

HINTS = {
    "check_refund_policy": "asks when or whether refunds are allowed",
    "get_refund": "wants their money back now",
    "track_refund": "asks about the status of a refund already requested",
    "cancel_order": "cancel a purchase, not an account",
    "change_order": "add, remove or swap items in an order",
    "delete_account": "close or remove their account",
    "switch_account": "move to a different account type or tier",
    "contact_human_agent": "asks to talk to a person or agent",
    "contact_customer_service": "asks how or when to reach support",
    "delivery_period": "how long or when delivery takes in general, e.g. 'how soon will it arrive?'",
    "track_order": "asks where a specific order is",
    "get_invoice": "be sent or download a copy of an invoice, e.g. 'send me my bill'",
    "check_invoice": "look at or check something on an invoice, e.g. 'can I see what's on my bill?'",
    "place_order": "wants to buy something",
    "create_account": "sign up for a first or new account, e.g. 'I want to register'",
}

PROMPT = ("Classify the customer's message into exactly one intent.\n\nIntents:\n"
          + "\n".join(f"- {n}: {HINTS[n]}" if n in HINTS else f"- {n}" for n in INTENTS))

app = FastAPI()


@app.post("/classify")
def classify(ticket: Ticket) -> Result:
    reply = chat(model=MODEL, format=ModelOutput.model_json_schema(),
                 options={"temperature": 0},
                 messages=[{"role": "system", "content": PROMPT},
                           {"role": "user", "content": ticket.text}])
    intent = ModelOutput.model_validate_json(reply.message.content).intent
    return Result(category=INTENTS[intent], intent=intent)