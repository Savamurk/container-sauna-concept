from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
output = root / "docs"
template = (root / "index.template.html").read_text(encoding="utf-8")

for token, asset in {
    "{{TOKENS_HASH}}": "assets/tokens.css",
    "{{STYLE_HASH}}": "assets/site.css",
}.items():
    content = (output / asset).read_bytes()
    template = template.replace(token, sha256(content).hexdigest()[:10])

(output / "index.html").write_text(template, encoding="utf-8", newline="\n")
