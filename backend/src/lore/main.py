from typing import Literal
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str


class Message(BaseModel):
    content: str
    role: Literal["assistant"] = "assistant"


class Conversation(BaseModel):
    id: str
    messages: list[Message] = []


# In-memory store: emptied whenever the process restarts.
conversations: dict[str, Conversation] = {}

app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation() -> Conversation:
    conversation = Conversation(id=uuid4().hex)
    conversations[conversation.id] = conversation
    return conversation


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> Conversation:
    conversation = conversations.get(conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return conversation


@app.post("/messages")
def create_message(body: MessageCreate) -> Message:
    return Message(content=f"Echo: {body.content}")


def run() -> None:
    uvicorn.run("lore.main:app", reload=True)
