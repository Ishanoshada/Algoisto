"""Make offline edits on two replicas and synchronize them."""

from algoisto import Hub, Replica

hub = Hub()
alice = hub.register(Replica("alice"))
bob = hub.register(Replica("bob"))

alice.text.append("hello ")
alice.commit()

bob.text.append("world")
bob.commit()

hub.flush()
hub.sync_all()

print("alice:", str(alice.text))
print("bob:  ", str(bob.text))
