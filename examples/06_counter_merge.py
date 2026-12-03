"""Merge independent increments and decrements."""

from algoisto import Counter

alice = Counter("alice")
bob = Counter("bob")

alice.increment(3)
bob.increment(2)
bob.decrement()

alice.merge(bob)
bob.merge(alice)

print("Alice count:", alice.value())
print("Bob count:  ", bob.value())
