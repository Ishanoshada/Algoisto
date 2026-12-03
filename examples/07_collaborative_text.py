"""Merge independent text edits into a convergent document."""

from algoisto import Text

alice = Text("alice")
bob = Text("bob")

alice.append("Notes from Alice. ")
bob.append("Notes from Bob.")

alice.merge(bob)
bob.merge(alice)

print("Alice:", str(alice))
print("Bob:  ", str(bob))
assert str(alice) == str(bob)
