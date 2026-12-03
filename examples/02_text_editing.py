"""Append, replace, and delete text."""

from algoisto import Text

document = Text("writer")
document.append("hello offline world")
replaced = document.replace("offline", "local-first")
document.insert(0, "A ")
document.delete(len(document) - 1)

print(str(document))
print("replacements:", replaced)
