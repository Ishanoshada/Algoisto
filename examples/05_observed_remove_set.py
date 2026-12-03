"""Show that removing observed set entries preserves concurrent additions."""

from algoisto import ORSet

alice = ORSet("alice")
bob = ORSet("bob")

alice.add("shared-label")
bob.add("shared-label")
alice.remove("shared-label")

alice.merge(bob)
bob.merge(alice)

print("Alice:", sorted(alice))
print("Bob:  ", sorted(bob))
