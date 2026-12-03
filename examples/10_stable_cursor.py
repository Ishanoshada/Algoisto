"""Persist a cursor anchor and resolve it after text changes."""

import json

from algoisto import Replica, TextAnchor

replica = Replica("writer")
replica.text.append("hello world")
cursor = replica.text.anchor_at(6)

replica.text.insert(0, "Say ")
stored_anchor = json.dumps(cursor.to_dict())
restored_anchor = TextAnchor.from_dict(json.loads(stored_anchor))

print("document:", str(replica.text))
print("cursor position:", replica.text.resolve_anchor(restored_anchor))
