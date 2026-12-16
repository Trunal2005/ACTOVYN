from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = "ACTOVYN"
    version: str = "0.1.0"


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    name: str
    version: str
    timestamp: datetime


class SystemInfo(BaseModel):
    os: str
    release: str
    logical_cores: int | None
    memory_gib: float | None


class ModelStatus(BaseModel):
    provider: Literal["ollama"] = "ollama"
    installed: bool
    reachable: bool
    checked: bool = True
    model_readiness_checked: Literal[False] = False


class Capability(BaseModel):
    id: str
    name: str
    status: Literal["available", "planned", "unavailable"]
