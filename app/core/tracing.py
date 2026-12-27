import os
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from langfuse import observe

P = ParamSpec("P")
R = TypeVar("R")

tracing_enabled = (
    bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))
    and os.getenv("LANGFUSE_TRACING_ENABLED", "true").lower() == "true"
)


def observe_if_enabled(fn: Callable[P, R]) -> Callable[P, R]:
    return observe()(fn) if tracing_enabled else fn
