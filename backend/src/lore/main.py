from typing import Literal

import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str


class Message(BaseModel):
    content: str
    role: Literal["assistant"] = "assistant"


app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/messages")
def create_message(body: MessageCreate) -> Message:
    return Message(content=f"Echo: {body.content}")


def run() -> None:
    uvicorn.run("lore.main:app", reload=True)
