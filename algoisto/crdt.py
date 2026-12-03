"""State-based CRDTs: Register, Counter, ORSet, and Text."""

from collections import defaultdict
from dataclasses import dataclass

from .ids import ElementId, LamportClock


@dataclass(frozen=True)
class TextAnchor:
    """A stable position relative to an RGA element."""

    element_id: tuple[int, str] | None
    side: str

    def __post_init__(self):
        if self.side not in ("before", "after"):
            raise ValueError("side must be 'before' or 'after'")

    def to_dict(self) -> dict:
        return {
            "element_id": list(self.element_id) if self.element_id is not None else None,
            "side": self.side,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TextAnchor":
        element_id = data["element_id"]
        return cls(tuple(element_id) if element_id is not None else None, data["side"])


class Register:
    """Last-writer-wins register. Ties are broken by actor id."""

    def __init__(self, actor_id: str, value=None, timestamp: ElementId | None = None):
        self.actor_id = actor_id
        self.clock = LamportClock(timestamp.clock if timestamp else 0)
        self._value = value
        self._timestamp = timestamp or ElementId(0, "")

    def set(self, value) -> None:
        self.clock.tick()
        self._value = value
        self._timestamp = ElementId(self.clock.value, self.actor_id)

    def get(self):
        return self._value

    def merge(self, other: "Register") -> None:
        if other._timestamp > self._timestamp:
            self._value = other._value
            self._timestamp = other._timestamp
        self.clock.observe(self._timestamp.clock)

    def to_dict(self) -> dict:
        return {"value": self._value, "timestamp": list(self._timestamp.to_tuple())}

    @classmethod
    def from_dict(cls, d: dict) -> "Register":
        ts = ElementId.from_tuple(tuple(d["timestamp"]))
        return cls("_", d["value"], ts)


class Counter:
    """PN-Counter: per-actor positive and negative totals."""

    def __init__(self, actor_id: str):
        self.actor_id = actor_id
        self._pos: dict[str, int] = defaultdict(int)
        self._neg: dict[str, int] = defaultdict(int)

    def increment(self, amount: int = 1) -> None:
        self._pos[self.actor_id] += amount

    def decrement(self, amount: int = 1) -> None:
        self._neg[self.actor_id] += amount

    def value(self) -> int:
        return sum(self._pos.values()) - sum(self._neg.values())

    def merge(self, other: "Counter") -> None:
        for k, v in other._pos.items():
            if v > self._pos[k]:
                self._pos[k] = v
        for k, v in other._neg.items():
            if v > self._neg[k]:
                self._neg[k] = v

    def to_dict(self) -> dict:
        return {"pos": dict(self._pos), "neg": dict(self._neg)}

    @classmethod
    def from_dict(cls, d: dict) -> "Counter":
        c = cls("_")
        c._pos = defaultdict(int, d["pos"])
        c._neg = defaultdict(int, d["neg"])
        return c


class ORSet:
    """Observed-remove set."""

    def __init__(self, actor_id: str):
        self.actor_id = actor_id
        self.clock = LamportClock()
        self._entries: dict[tuple[int, str], object] = {}
        self._removed: set[tuple[int, str]] = set()

    def add(self, value) -> None:
        self.clock.tick()
        self._entries[(self.clock.value, self.actor_id)] = value

    def remove(self, value) -> None:
        for tag, v in list(self._entries.items()):
            if v == value:
                self._removed.add(tag)

    def __iter__(self):
        return iter({v for t, v in self._entries.items() if t not in self._removed})

    def __contains__(self, value) -> bool:
        return value in set(self)

    def __len__(self) -> int:
        return len(set(self))

    def merge(self, other: "ORSet") -> None:
        for t, v in other._entries.items():
            self._entries.setdefault(t, v)
        self._removed |= other._removed
        for clock, _actor in other._entries:
            self.clock.observe(clock)

    def to_dict(self) -> dict:
        return {
            "entries": [[list(t), v] for t, v in self._entries.items()],
            "removed": [list(t) for t in self._removed],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ORSet":
        s = cls("_")
        s._entries = {tuple(t): v for t, v in d["entries"]}
        s._removed = {tuple(t) for t in d["removed"]}
        for clock, _actor in s._entries:
            s.clock.observe(clock)
        return s


class Text:
    """RGA sequence CRDT with tombstones."""

    def __init__(self, actor_id: str):
        self.actor_id = actor_id
        self.clock = LamportClock()
        self._elems: dict[tuple[int, str], dict] = {}
        self._tombstones: set[tuple[int, str]] = set()

    def _order(self) -> list[tuple[int, str]]:
        children: dict = defaultdict(list)
        for eid, elem in self._elems.items():
            children[elem["after"]].append(eid)
        for ids in children.values():
            ids.sort(reverse=True)
        out: list[tuple[int, str]] = []

        def walk(anchor) -> None:
            for child in children[anchor]:
                out.append(child)
                walk(child)

        walk(None)
        return out

    def _visible(self) -> list[tuple[int, str]]:
        return [eid for eid in self._order() if eid not in self._tombstones]

    def insert(self, index: int, text: str) -> None:
        visible = self._visible()
        after = None if index <= 0 else (
            visible[-1] if index >= len(visible) else visible[index - 1]
        )
        for char in text:
            self.clock.tick()
            eid = (self.clock.value, self.actor_id)
            self._elems[eid] = {"value": char, "after": after}
            after = eid

    def append(self, text: str) -> None:
        """Insert text at the current end of the document."""
        self.insert(len(self), text)

    def delete(self, index: int, length: int = 1) -> None:
        for eid in self._visible()[index:index + length]:
            self._tombstones.add(eid)

    def replace(self, old: str, new: str, count: int = -1) -> int:
        """Replace non-overlapping matches and return the number replaced."""
        if not old:
            raise ValueError("old must not be empty")
        if count < -1:
            raise ValueError("count must be -1 or non-negative")
        if count == 0:
            return 0

        current = str(self)
        positions = []
        start = 0
        while count == -1 or len(positions) < count:
            position = current.find(old, start)
            if position == -1:
                break
            positions.append(position)
            start = position + len(old)

        for position in reversed(positions):
            self.delete(position, len(old))
            self.insert(position, new)
        return len(positions)

    def anchor_at(self, index: int) -> TextAnchor:
        """Create a stable cursor anchor at a visible character boundary."""
        visible = self._visible()
        if index < 0 or index > len(visible):
            raise IndexError("text anchor index out of range")
        if index == len(visible):
            if not visible:
                return TextAnchor(None, "before")
            return TextAnchor(visible[-1], "after")
        return TextAnchor(visible[index], "before")

    def resolve_anchor(self, anchor: TextAnchor) -> int:
        """Resolve an anchor to its current visible character boundary."""
        if anchor.element_id is None:
            return 0

        order = self._order()
        try:
            position = order.index(anchor.element_id)
        except ValueError as exc:
            raise ValueError("anchor element is not present in this text") from exc

        if anchor.side == "after":
            position += 1
        return sum(eid not in self._tombstones for eid in order[:position])

    def __str__(self) -> str:
        return "".join(self._elems[eid]["value"] for eid in self._visible())

    def __len__(self) -> int:
        return len(self._visible())

    def merge(self, other: "Text") -> None:
        for eid, elem in other._elems.items():
            self._elems.setdefault(eid, dict(elem))
        self._tombstones |= other._tombstones
        for clock, _actor in other._elems:
            self.clock.observe(clock)

    def to_dict(self) -> dict:
        return {
            "elems": [
                [list(eid), elem["value"], list(elem["after"]) if elem["after"] else None]
                for eid, elem in self._elems.items()
            ],
            "tombstones": [list(tag) for tag in self._tombstones],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Text":
        text = cls("_")
        for eid, value, after in d["elems"]:
            text._elems[tuple(eid)] = {
                "value": value,
                "after": tuple(after) if after else None,
            }
        text._tombstones = {tuple(tag) for tag in d["tombstones"]}
        for clock, _actor in text._elems:
            text.clock.observe(clock)
        return text
