from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    """主 Agent 的共享状态。"""

    messages: Annotated[list[BaseMessage], operator.add]
    current_step: str
    error: str | None
