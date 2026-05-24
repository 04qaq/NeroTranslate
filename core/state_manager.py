"""翻译状态机.

状态流转:
  IDLE → CAPTURING → TRANSLATING → SHOWING → IDLE
"""

from __future__ import annotations

from enum import Enum, auto


class State(Enum):
    IDLE = auto()
    CAPTURING = auto()
    TRANSLATING = auto()
    SHOWING = auto()


class StateManager:
    def __init__(self) -> None:
        self._state = State.IDLE

    @property
    def state(self) -> State:
        return self._state

    def can_trigger(self) -> bool:
        """只有空闲状态下才允许新触发."""
        return self._state == State.IDLE

    def set(self, new_state: State) -> None:
        self._state = new_state

    def reset(self) -> None:
        self._state = State.IDLE
