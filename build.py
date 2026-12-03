import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from shutil import copytree
from urllib.parse import quote

from layout.geometry import SHELL, CLEAR, ROOMS, PLAN_SIZE, PLAN_ORIGIN, PLAN_SCALE, validate

root = Path(__file__).resolve().parent
output = root / "docs"
template = (root / "index.template.html").read_text(encoding="utf-8")
validate()
contact = json.loads((root / "site.json").read_text(encoding="utf-8-sig"))

def metres(value):
    return f"{value / 1000:.2f}".replace(".", ",")

image_dimensions = dict(line.split() for line in (root / "layout/image-sizes.txt").read_text(encoding="utf-8").splitlines())

def fingerprint(asset):
    return sha256((output / asset).read_bytes()).hexdigest()[:10]

fields = {
    "TOKENS_HASH": fingerprint("assets/tokens.css"),
    "STYLE_HASH": fingerprint("assets/site.css"),
    "SCRIPT_HASH": fingerprint("assets/site.js"),
    "PHONE_URI": escape(contact["phone_uri"]),
    "PHONE_DISPLAY": escape(contact["phone"]),
    "CONTACT_EMAIL": escape(contact["email"]),
    "MAIL_SUBJECT": quote("Вопрос по контейнерной бане"),
    "DETAIL_WIDTH": "1000",
    "DETAIL_HEIGHT": "750",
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

def write_page(directory, filename, html):
    (directory / filename).write_text(html, encoding="utf-8", newline="\n")


def paragraph(text):
    return f"<p>{escape(text)}</p>"


def legal_documents(live):
    address = "%%SITE_URL%%" if live else contact["preview_url"]
    operator = "%%OPERATOR_NAME%%%%OPERATOR_DETAILS%%" if live else "владелец сайта «Контейнерная баня»"
    email = escape(contact["email"])
    contact_line = f'<p>Связаться по вопросам обработки данных можно по адресу <a href="mailto:{email}">{email}</a>.</p>'
    header = paragraph(f"Оператор: {operator}. Адрес сайта: {address}.")
    if live:
        privacy = [
            "Эта политика относится к обращениям по изготовлению и установке бань из морских контейнеров. Через форму поступают имя и телефон. Вместе с обращением фиксируются дата, время и редакция принятого согласия.",
            "Оператор использует эти сведения, чтобы ответить на вопросы и обсудить расчёт бани. Основание обработки обращения через форму – отдельное согласие посетителя. Данные для оформления заказа обрабатываются по договору и применимому законодательству.",
            "Обращения хранятся в базе на территории России. Сведения доступны оператору и уполномоченным им лицам в объёме, нужном для ответа. %%NOTIFICATION_POLICY%%",
            "Для защиты формы используются технические файлы cookie и кратковременный идентификатор запроса. Они помогают отличать обращения от повторных и автоматических отправок.",
            "Контакты из заявки хранятся до решения вопроса, отзыва согласия или истечения 12 месяцев с даты обращения в зависимости от того, что наступит раньше. Другой срок применяется, если этого требует закон. Вы можете запросить сведения об обработке, уточнить данные или попросить прекратить их обработку.",
        ]
        consent = [
            "Я даю оператору отдельное согласие обработать имя и номер телефона, которые указываю в форме, чтобы получить ответ на своё обращение и обсудить расчёт бани.",
            "К обращению прилагаются дата, время и редакция согласия. Допустимые действия с данными включают запись, хранение, использование для ответа, уточнение по моему запросу, блокирование и удаление. %%NOTIFICATION_CONSENT%%",
            "Согласие действует до решения вопроса, отзыва или истечения 12 месяцев с момента отправки. Отзыв можно направить оператору по электронной почте. По вопросам обработки и удаления данных можно обратиться по тому же адресу.",
        ]
    else:
        privacy = [
            "На этой версии сайта для вопросов по планировке, цене и установке бани доступны телефон и электронная почта. Сайт не принимает заявки через форму.",
            "Если вы сами звоните или пишете, оператор использует сообщённые вами контактные данные и содержание письма, чтобы ответить и обсудить ваш запрос. Данные можно уточнить или попросить удалить, если закон не требует дальнейшего хранения.",
        ]
        consent = [
            "На этой версии сайта нет формы, через которую нужно дать согласие оператору. Для консультации можно позвонить по указанному на сайте телефону или написать письмо.",
        ]
    return {
        "privacy": ("Политика конфиденциальности", header + "".join(map(paragraph, privacy)) + contact_line),
        "consent": ("Согласие на обработку данных", header + "".join(map(paragraph, consent)) + contact_line),
    }


def build_pages(directory, live=False):
    directory.mkdir(parents=True, exist_ok=True)
    base = "%%SITE_URL%%" if live else contact["preview_url"]
    social = "\n  ".join([
        f'<link rel="canonical" href="{base}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:title" content="Баня из морского контейнера">',
        '<meta property="og:description" content="Планировка с размерами, парная, душевая и комната отдыха.">',
        f'<meta property="og:url" content="{base}">',
        f'<meta property="og:image" content="{base}assets/facade-b.webp">',
    ])
    values = {
        **fields,
        "ROBOTS": "index, follow" if live else "noindex, nofollow",
        "SOCIAL_META": social,
        "PRIVACY_URL": "privacy.php" if live else "privacy.html",
        "CONSENT_URL": "consent.php" if live else "consent.html",
        "REQUEST_TITLE": "Оставить заявку" if live else "Обсудим вашу баню",
        "REQUEST_AREA": render((root / ("request.template.html" if live else "contact.template.html")).read_text(encoding="utf-8"), fields),
    }
    legal_template = (root / "legal.template.html").read_text(encoding="utf-8")
    for slug, (title, content) in legal_documents(live).items():
        values[f"{slug.upper()}_TEXT"] = content
        write_page(directory, f"{slug}.html", render(legal_template, {**values, "DOCUMENT_TITLE": title, "DOCUMENT_BODY": content}))
    write_page(directory, "index.html", render(template, values))


def package(directory):
    directory.mkdir(parents=True, exist_ok=False)
    try:
        copytree(root / "server", directory, dirs_exist_ok=True, ignore=lambda _, names: [n for n in names if n in {"config.php", "private", "__pycache__"}])
        copytree(output / "assets", directory / "public" / "assets")
        build_pages(directory / "app" / "launch", live=True)
        build_pages(directory / "app" / "preview")
        write_page(directory / "app", "contact.json", json.dumps(contact, ensure_ascii=False))
    except Exception:
        print(f"Package was not completed: {directory}")
        raise


parser = argparse.ArgumentParser()
parser.add_argument("--deployment", type=Path)
args = parser.parse_args()
build_pages(output)
if args.deployment:
    package(args.deployment.resolve())
