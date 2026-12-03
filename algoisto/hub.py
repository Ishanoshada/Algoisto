"""In-process state-sync hub with optional deterministic network chaos."""

from .chaos import Chaos
from .replica import Replica


class Hub:
    def __init__(self, chaos: Chaos | None = None):
        self.replicas: list[Replica] = []
        self.chaos = chaos
        self._queue: list[tuple[Replica, dict]] = []

    def register(self, replica: Replica) -> Replica:
        self.replicas.append(replica)
        replica._hub = self
        return replica

    def publish(self, sender: Replica, snapshot: dict) -> None:
        for replica in self.replicas:
            if replica is not sender:
                self._queue.append((replica, snapshot))

    def flush(self, max_steps: int = 100_000) -> None:
        steps = 0
        while self._queue and steps < max_steps:
            if self.chaos is not None:
                if self.chaos.should_drop():
                    self._queue.pop(0)
                    steps += 1
                    continue
                self.chaos.maybe_duplicate(self._queue)
                self.chaos.maybe_reorder(self._queue)
            target, snapshot = self._queue.pop(0)
            target.apply(snapshot)
            if self.chaos is not None:
                self.chaos.stats["delivered"] += 1
            steps += 1

    def sync_all(self) -> None:
        for replica in self.replicas:
            replica.commit()
        self.flush()
