from hashlib import sha256
import json
from pathlib import Path
import re

from layout.geometry import SHELL, CLEAR, ROOMS, validate

root = Path(__file__).resolve().parent
output = root / "docs"
template = (root / "index.template.html").read_text(encoding="utf-8")
validate()

def metres(value):
    return f"{value / 1000:.2f}".replace(".", ",")

image_dimensions = dict(line.split() for line in (root / "layout/image-sizes.txt").read_text(encoding="utf-8").splitlines())

def fingerprint(asset):
    return sha256((output / asset).read_bytes()).hexdigest()[:10]

fields = {
    "TOKENS_HASH": fingerprint("assets/tokens.css"),
    "STYLE_HASH": fingerprint("assets/site.css"),
    "SHELL_LENGTH": metres(SHELL[0]),
    "SHELL_WIDTH": metres(SHELL[1]),
    "INNER_WIDTH": metres(CLEAR[1]),
    "STEAM_LENGTH": metres(ROOMS["steam"][1] - ROOMS["steam"][0]),
    "SHOWER_LENGTH": metres(ROOMS["shower"][1] - ROOMS["shower"][0]),
    "REST_LENGTH": metres(ROOMS["rest"][1] - ROOMS["rest"][0]),
    "FACADE_HEIGHT": image_dimensions["facade"],
    "LOUNGE_HEIGHT": image_dimensions["lounge"],
}
callouts = json.loads((root / "layout/callouts.json").read_text(encoding="utf-8"))
for room, (x, y) in callouts.items():
    fields[f"{room.upper()}_X"] = str(x)
    fields[f"{room.upper()}_Y"] = str(y)

template = re.sub(r"\{\{([A-Z_]+)\}\}", lambda match: fields[match[1]], template)
(output / "index.html").write_text(template, encoding="utf-8", newline="\n")
