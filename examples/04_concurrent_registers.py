"""Resolve concurrent register writes deterministically."""

from algoisto import Register

alice = Register("alice")
bob = Register("bob")
alice.set("Draft from Alice")
bob.set("Draft from Bob")

alice.merge(bob)
bob.merge(alice)

print("Alice sees:", alice.get())
print("Bob sees:  ", bob.get())
