"""A Replica holds one actor's view of a local-first document."""

from .crdt import Counter, ORSet, Register, Text


class Replica:
    def __init__(self, actor_id: str):
        self.actor_id = actor_id
        self.register = Register(actor_id)
        self.counter = Counter(actor_id)
        self.tags = ORSet(actor_id)
        self.text = Text(actor_id)
        self._hub = None

    def snapshot(self) -> dict:
        return {
            "register": self.register.to_dict(),
            "counter": self.counter.to_dict(),
            "tags": self.tags.to_dict(),
            "text": self.text.to_dict(),
        }

    def apply(self, snapshot: dict) -> None:
        self.register.merge(Register.from_dict(snapshot["register"]))
        self.counter.merge(Counter.from_dict(snapshot["counter"]))
        self.tags.merge(ORSet.from_dict(snapshot["tags"]))
        self.text.merge(Text.from_dict(snapshot["text"]))

    def commit(self) -> None:
        if self._hub is not None:
            self._hub.publish(self, self.snapshot())

    def __repr__(self) -> str:
        return f"Replica({self.actor_id!r}, text={str(self.text)!r})"
