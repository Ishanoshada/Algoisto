"""Serialize a replica snapshot as JSON and restore it."""

import json

from algoisto import Replica

original = Replica("writer")
original.text.append("saved locally")
original.counter.increment(2)

encoded = json.dumps(original.snapshot())
restored = Replica("restored")
restored.apply(json.loads(encoded))

print("text:", str(restored.text))
print("counter:", restored.counter.value())
