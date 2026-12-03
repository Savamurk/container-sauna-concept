from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

from layout.geometry import SHELL, CLEAR, ROOMS, PLAN_SIZE, PLAN_ORIGIN, PLAN_SCALE, validate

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
    "SCRIPT_HASH": fingerprint("assets/site.js"),
    "PLAN_ROOM_TOP": f"{(PLAN_ORIGIN[1] - CLEAR[1] * PLAN_SCALE / 2) / PLAN_SIZE[1] * 100:.4f}",
    "PLAN_ROOM_HEIGHT": f"{CLEAR[1] * PLAN_SCALE / PLAN_SIZE[1] * 100:.4f}",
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

for room, (left, right) in ROOMS.items():
    fields[f"{room.upper()}_START"] = f"{(PLAN_ORIGIN[0] + left * PLAN_SCALE) / PLAN_SIZE[0] * 100:.4f}"
    fields[f"{room.upper()}_EXTENT"] = f"{(right - left) * PLAN_SCALE / PLAN_SIZE[0] * 100:.4f}"

def render(text, values):
    return re.sub(r"[{][{]([A-Z_]+)[}][}]", lambda match: values[match[1]], text)

def write_page(filename, html):
    (output / filename).write_text(html, encoding="utf-8", newline="\n")

legal_template = (root / "legal.template.html").read_text(encoding="utf-8")
notices = {
    "privacy": (
        "Политика конфиденциальности",
        "Это демонстрационная версия сайта. Форма нужна для проверки сценария заявки.",
        "Имя и номер используются только для проверки полей на устройстве. Прототип не отправляет и не сохраняет эти сведения.",
        "Для рабочего сайта владелец разместит здесь свою политику с реквизитами и условиями обработки данных.",
    ),
    "consent": (
        "Согласие на обработку данных",
        "Это пример согласия для демонстрационной формы.",
        "Галочка позволяет проверить сценарий заявки. Имя и номер телефона при отправке остаются на устройстве и очищаются из полей.",
        "Текст согласия для рабочего сайта владелец добавит при подключении приёма заявок.",
    ),
}
for slug, (title, *paragraphs) in notices.items():
    content = "".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraphs)
    fields[f"{slug.upper()}_TEXT"] = content
    write_page(f"{slug}.html", render(legal_template, {**fields, "DOCUMENT_TITLE": escape(title), "DOCUMENT_BODY": content}))

write_page("index.html", render(template, fields))
