import random

import pytest

from algoisto import Chaos, Counter, Hub, ORSet, Replica, Text, TextAnchor


def test_lww_register_tiebreak():
    a, b = Replica("a"), Replica("b")
    a.register.set("x")
    b.register.set("y")
    a.register.merge(b.register)
    b.register.merge(a.register)
    assert a.register.get() == b.register.get() == "y"


def test_pn_counter_converges():
    a, b = Replica("a"), Replica("b")
    a.counter.increment(3)
    b.counter.decrement(1)
    a.counter.merge(b.counter)
    b.counter.merge(a.counter)
    assert a.counter.value() == b.counter.value() == 2


def test_orset_converges():
    a, b = ORSet("a"), ORSet("b")
    a.add("x")
    b.add("y")
    a.remove("x")
    b.merge(a)
    assert "y" in b
    assert "x" not in b


def test_text_delete_then_insert():
    t = Text("a")
    t.insert(0, "abc")
    t.delete(1)
    assert str(t) == "ac"
    t.insert(1, "X")
    assert str(t) == "aXc"


def test_text_append_and_replace():
    text = Text("alice")
    text.append("red blue red")

    assert text.replace("red", "green", count=1) == 1
    assert str(text) == "green blue red"
    assert text.replace("red", "gold") == 1
    assert str(text) == "green blue gold"
    assert text.replace("missing", "new") == 0


def test_text_anchor_tracks_edits_and_round_trips():
    text = Text("alice")
    text.append("hello world")
    anchor = text.anchor_at(6)

    text.insert(0, "Say ")
    assert text.resolve_anchor(anchor) == 10

    text.delete(10)
    assert text.resolve_anchor(anchor) == 10
    assert TextAnchor.from_dict(anchor.to_dict()) == anchor


def test_text_anchor_validates_positions_and_missing_elements():
    text = Text("alice")
    assert text.resolve_anchor(text.anchor_at(0)) == 0
    with pytest.raises(IndexError):
        text.anchor_at(1)

    other = Text("bob")
    other.append("x")
    with pytest.raises(ValueError, match="not present"):
        text.resolve_anchor(other.anchor_at(0))


def test_text_replace_rejects_empty_pattern_and_invalid_count():
    text = Text("alice")
    with pytest.raises(ValueError, match="must not be empty"):
        text.replace("", "x")
    with pytest.raises(ValueError, match="count"):
        text.replace("a", "b", count=-2)


def test_two_replicas_converge():
    hub = Hub()
    a = hub.register(Replica("a"))
    b = hub.register(Replica("b"))
    a.text.insert(0, "hello ")
    a.commit()
    b.text.insert(0, "world")
    b.commit()
    hub.flush()
    hub.flush()
    for _ in range(10):
        hub.sync_all()
    assert str(a.text) == str(b.text)


def test_chaos_converges_over_50_seeds():
    for seed in range(50):
        chaos = Chaos(seed, drop_rate=0.3, reorder_rate=0.5, duplicate_rate=0.2)
        hub = Hub(chaos)
        a = hub.register(Replica("a"))
        b = hub.register(Replica("b"))
        rng = random.Random(seed)
        for _ in range(20):
            replica = a if rng.random() < 0.5 else b
            replica.text.insert(rng.randrange(len(replica.text) + 1), rng.choice("xyz"))
            replica.commit()
            hub.flush()
        for _ in range(200):
            hub.sync_all()
            if str(a.text) == str(b.text):
                break
        assert str(a.text) == str(b.text), f"seed={seed}: {str(a.text)!r} vs {str(b.text)!r}"
