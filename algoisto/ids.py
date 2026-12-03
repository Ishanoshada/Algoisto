"""Causally ordered identifiers used by every CRDT."""

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class ElementId:
    """A (Lamport clock, actor id) pair."""

    clock: int
    actor: str

    def to_tuple(self) -> tuple[int, str]:
        return (self.clock, self.actor)

    @classmethod
    def from_tuple(cls, t: tuple[int, str]) -> "ElementId":
        return cls(int(t[0]), str(t[1]))


class LamportClock:
    """Monotonic clock that advances past observed peer clocks."""

    __slots__ = ("value",)

    def __init__(self, value: int = 0):
        self.value = value

    def tick(self) -> int:
        self.value += 1
        return self.value

    def observe(self, other: int) -> None:
        if other > self.value:
            self.value = other
