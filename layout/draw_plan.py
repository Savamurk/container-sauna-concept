"""Draw the concept in plan view from geometry.py. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw

from geometry import (
    SHELL, CLEAR, ROOMS, WALLS, ENTRY, ENTRY_LANDING, PASSAGE, STEAM_WINDOW, REST_WINDOW,
    UPPER_BENCH, LOWER_BENCH, BASE_HEATER, SHOWER, LOUNGE_BENCH, LOUNGE_TABLE, validate,
)

validate()
assets = Path(__file__).resolve().parents[1] / "docs/assets"
width, height = 1536, 830
factor = 2
scale = .225 * factor
origin = (width * factor / 2, 310 * factor)
image = Image.new("RGB", (width * factor, height * factor), "#e3d9c9")
draw = ImageDraw.Draw(image)

def point(x, y):
    return (round(origin[0] + scale * x), round(origin[1] - scale * y))

def box(bounds, color, outline=None, weight=2):
    left, right, front, rear = bounds
    draw.rectangle([point(left, rear), point(right, front)], fill=color,
                   outline=outline, width=weight * factor)

def line(p1, p2, color, weight=2):
    draw.line([point(*p1), point(*p2)], fill=color, width=weight * factor)

ink, detail = "#302d27", "#765d48"
half_x, half_y = SHELL[0] / 2, SHELL[1] / 2
inner_x, inner_y = CLEAR[0] / 2, CLEAR[1] / 2
box(ENTRY_LANDING, "#d3b494", detail, 1)
box((-half_x, half_x, -half_y, half_y), ink)
for room, bounds in ROOMS.items():
    box((*bounds, -inner_y, inner_y), {"steam": "#e4c5a7", "shower": "#d8d0c2", "rest": "#efe5d3"}[room])
for left, right in WALLS:
    box((left, right, PASSAGE[0], PASSAGE[1]), "#eee2d0")
    box((left, right, -inner_y, PASSAGE[0]), ink)
    box((left, right, PASSAGE[1], inner_y), ink)
for bounds, fill in [(LOWER_BENCH, "#d2aa84"), (UPPER_BENCH, "#bd8b62"),
                     (SHOWER, "#c5b9ab"), (LOUNGE_BENCH, "#d5b193"),
                     (LOUNGE_TABLE, "#cfaa89")]:
    box(bounds, fill, detail)
    left, right, front, rear = bounds
    if bounds != SHOWER:
        line((left, (front + rear) / 2), (right, (front + rear) / 2), detail, 1)
box(BASE_HEATER, ink)
for left, right, *_ in (STEAM_WINDOW, REST_WINDOW):
    box((left, right, -half_y, -inner_y), "#bacbc6", ink)
    line((left, (-half_y - inner_y) / 2), (right, (-half_y - inner_y) / 2), detail, 1)
box((*ENTRY, -half_y, -inner_y), "#efe5d3")
circle = point(-540, 860), point(-414, 734)
draw.ellipse(circle, outline=detail, width=2 * factor)
line((-477, 857), (-477, 739), detail, 1)
line((-537, 798), (-417, 798), detail, 1)

# Each door swings towards the entrance. Arc shown in the same plan scale.
for x in (WALLS[0][1], WALLS[1][1]):
    y = PASSAGE[0]
    sweep = PASSAGE[1] - y
    draw.arc([point(x - sweep, y + sweep), point(x + sweep, y - sweep)],
             start=270, end=360, fill=detail, width=factor)
    line((x, y), (x + sweep, y), detail, 2)
hinge_x, hinge_y = ENTRY[1], -half_y
sweep = ENTRY[1] - ENTRY[0]
draw.arc([point(hinge_x - sweep, hinge_y + sweep), point(hinge_x + sweep, hinge_y - sweep)],
         start=90, end=180, fill=detail, width=factor)
line((hinge_x, hinge_y), (hinge_x, hinge_y - sweep), detail, 2)

image.resize((width, height), Image.Resampling.LANCZOS).save(assets / "concept-layout-v2.webp",
                                                              quality=93, method=6)
