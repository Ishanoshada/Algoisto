"""Exercise synchronization with reproducible network faults."""

from algoisto import Chaos, Hub, Replica

chaos = Chaos(seed=23, drop_rate=0.25, reorder_rate=0.4, duplicate_rate=0.1)
hub = Hub(chaos)
alice = hub.register(Replica("alice"))
bob = hub.register(Replica("bob"))

for _ in range(20):
    alice.text.append("a")
    alice.commit()
    bob.counter.increment()
    bob.commit()
    hub.flush()

for _ in range(100):
    hub.sync_all()
    if str(alice.text) == str(bob.text) and alice.counter.value() == bob.counter.value():
        break

assert str(alice.text) == str(bob.text)
assert alice.counter.value() == bob.counter.value()
print("converged:", str(alice.text) == str(bob.text))
print("network stats:", chaos.stats)
