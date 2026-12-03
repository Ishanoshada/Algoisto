"""Deterministic network chaos: drop, reorder, and duplicate."""

import random


class Chaos:
    def __init__(
        self,
        seed: int,
        drop_rate: float = 0.1,
        reorder_rate: float = 0.2,
        duplicate_rate: float = 0.05,
    ):
        self.seed = seed
        self.rng = random.Random(seed)
        self.drop_rate = drop_rate
        self.reorder_rate = reorder_rate
        self.duplicate_rate = duplicate_rate
        self.stats = {
            "delivered": 0,
            "dropped": 0,
            "duplicated": 0,
            "reordered": 0,
        }

    def should_drop(self) -> bool:
        if self.rng.random() < self.drop_rate:
            self.stats["dropped"] += 1
            return True
        return False

    def maybe_reorder(self, queue: list) -> None:
        if len(queue) > 1 and self.rng.random() < self.reorder_rate:
            i = self.rng.randrange(len(queue))
            j = self.rng.randrange(len(queue))
            queue[i], queue[j] = queue[j], queue[i]
            self.stats["reordered"] += 1

    def maybe_duplicate(self, queue: list) -> None:
        if queue and self.rng.random() < self.duplicate_rate:
            queue.append(queue[self.rng.randrange(len(queue))])
            self.stats["duplicated"] += 1
