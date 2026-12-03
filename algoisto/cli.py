"""The ``algoisto demo`` deterministic convergence proof."""

import argparse
import random

from .chaos import Chaos
from .hub import Hub
from .replica import Replica


def _converged(a: Replica, b: Replica) -> bool:
    return str(a.text) == str(b.text) and a.counter.value() == b.counter.value()


def demo(seed: int, rounds: int = 20) -> int:
    chaos = Chaos(seed, drop_rate=0.2, reorder_rate=0.3, duplicate_rate=0.1)
    hub = Hub(chaos)
    alice = hub.register(Replica("alice"))
    bob = hub.register(Replica("bob"))

    rng = random.Random(seed)
    words = ["hi ", "there ", "world ", "python ", "crdt ", "sync ", "ok "]
    for _ in range(rounds):
        replica = alice if rng.random() < 0.5 else bob
        if rng.random() < 0.7:
            replica.text.insert(rng.randrange(len(replica.text) + 1), rng.choice(words))
        else:
            replica.counter.increment()
        replica.commit()
        hub.flush()

    for _ in range(100):
        hub.sync_all()
        if _converged(alice, bob):
            break

    ok = _converged(alice, bob)
    print(f"seed={seed}")
    print(f"alice: {str(alice.text)!r}  counter={alice.counter.value()}")
    print(f"bob:   {str(bob.text)!r}  counter={bob.counter.value()}")
    print(f"converged: {ok}")
    print(f"chaos: {chaos.stats}")
    return 0 if ok else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="algoisto")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_demo = sub.add_parser("demo", help="Run the deterministic convergence demo")
    p_demo.add_argument("--seed", type=int, default=42)
    p_demo.add_argument("--rounds", type=int, default=20)
    sub.add_parser("version", help="Print version")
    args = parser.parse_args(argv)

    if args.cmd == "demo":
        return demo(args.seed, args.rounds)
    if args.cmd == "version":
        from . import __version__
        print(__version__)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
