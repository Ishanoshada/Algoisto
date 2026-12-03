"""Use the basic CRDT data types directly."""

from algoisto import Counter, ORSet, Register

title = Register("editor-a")
title.set("Local-first notes")

visits = Counter("editor-a")
visits.increment(3)
visits.decrement()

labels = ORSet("editor-a")
labels.add("offline")
labels.add("collaborative")

print("title:", title.get())
print("visits:", visits.value())
print("labels:", sorted(labels))
