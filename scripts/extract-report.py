import json
import sys
from pathlib import Path
text = Path(sys.argv[1]).read_text()
decoder = json.JSONDecoder()
matches = []
for i,c in enumerate(text):
    if c == "{":
        try:
            value,_ = decoder.raw_decode(text[i:])
        except ValueError:
            continue
        if isinstance(value,dict) and set(value) == {"finding_ids"}:
            matches.append(value)
if len(matches) != 1:
    raise SystemExit("Expected exactly one finding_ids report in CLI output")
Path(sys.argv[2]).write_text(json.dumps(matches[0]))
