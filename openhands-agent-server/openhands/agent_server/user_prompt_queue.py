"""On-disk journal for user prompts accepted by one conversation."""

import os
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from openhands.sdk import Message, TextContent
from openhands.sdk.event.types import EventID


USER_PROMPT_QUEUE_FILE = "user-prompt-queue.json"


def user_prompt_queue_enabled() -> bool:
    return os.environ.get("OH_USER_PROMPT_QUEUE", "").lower() == "true"


class QueuedUserPrompt(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    message: Message
    event_id: EventID = Field(default_factory=lambda: str(uuid4()))


class PendingUserPrompt(BaseModel):
    id: EventID
    text: str


class PromptQueueEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: EventID
    action: Literal["earlier", "later", "remove"]


class UserPromptQueue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    prompts: tuple[QueuedUserPrompt, ...] = ()
    resume_interrupted_turn: bool = False

    def pending(self, active: EventID | None = None) -> list[PendingUserPrompt]:
        return [
            PendingUserPrompt(
                id=prompt.event_id,
                text="\n".join(
                    item.text
                    for item in prompt.message.content
                    if isinstance(item, TextContent)
                )[:2000],
            )
            for prompt in self.prompts
            if prompt.event_id != active
        ]

    @classmethod
    def load(cls, directory: Path) -> "UserPromptQueue":
        try:
            data = (directory / USER_PROMPT_QUEUE_FILE).read_bytes()
        except FileNotFoundError:
            return cls()
        try:
            return cls.model_validate_json(data)
        except ValidationError:
            raise ValueError("Invalid user prompt queue journal") from None
