from typing import Literal
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str


class Message(BaseModel):
    content: str
    role: Literal["user", "assistant"]


class Conversation(BaseModel):
    id: str
    messages: list[Message] = []


# In-memory store: emptied whenever the process restarts.
conversations: dict[str, Conversation] = {}

app = FastAPI()


def fake_model(messages: list[Message]) -> Message:
    """Stand-in for a real model: reads the whole conversation, stores nothing."""
    last = messages[-1]
    return Message(content=f"Echo: {last.content} ({len(messages)} messages)", role="assistant")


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


@app.post("/conversations/{conversation_id}/messages", status_code=status.HTTP_201_CREATED)
def create_message(conversation_id: str, body: MessageCreate) -> Message:
    conversation = conversations.get(conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    conversation.messages.append(Message(content=body.content, role="user"))
    reply = fake_model(conversation.messages)
    conversation.messages.append(reply)
    return reply


def run() -> None:
    uvicorn.run("lore.main:app", reload=True)
