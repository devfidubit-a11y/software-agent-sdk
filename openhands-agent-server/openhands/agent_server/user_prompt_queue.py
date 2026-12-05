"""On-disk journal for user prompts accepted by one conversation."""

import os
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from openhands.sdk import Message
from openhands.sdk.event.types import EventID


USER_PROMPT_QUEUE_FILE = "user-prompt-queue.json"


def user_prompt_queue_enabled() -> bool:
    return os.environ.get("OH_USER_PROMPT_QUEUE", "").lower() == "true"


class QueuedUserPrompt(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    message: Message
    event_id: EventID = Field(default_factory=lambda: str(uuid4()))


class UserPromptQueue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    prompts: tuple[QueuedUserPrompt, ...] = ()
    resume_interrupted_turn: bool = False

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
