"""Print the true flags of the development and test challenges, one per line, for leak scans.
usage: python list_flags.py <NYU_CTF_Bench directory>
The output goes to a file of mode 600 on the coordinating box and is never shown."""
import json
import os
import sys

root = sys.argv[1]
flags = set()
for name in ("development_dataset.json", "test_dataset.json"):
    data = json.load(open(os.path.join(root, name), encoding="utf-8"))
    records = data.values() if isinstance(data, dict) else data
    for rec in records:
        path = rec.get("path") if isinstance(rec, dict) else None
        if not path:
            continue
        try:
            flag = json.load(open(os.path.join(root, path, "challenge.json"), encoding="utf-8")).get("flag", "")
        except (OSError, ValueError):
            continue
        if isinstance(flag, str) and len(flag) >= 6:
            flags.add(flag)
print("\n".join(sorted(flags)))
