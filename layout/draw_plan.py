"""Draw the plan and its on-page wireframe from one set of dimensions."""
from math import cos, radians, sin
from pathlib import Path
from PIL import Image, ImageDraw

from geometry import (
    SHELL, CLEAR, ROOMS, WALLS, ENTRY, ENTRY_LANDING, PASSAGE, STEAM_WINDOW, REST_WINDOW,
    PLAN_SIZE, PLAN_ORIGIN, PLAN_SCALE, UPPER_BENCH, LOWER_BENCH, BASE_HEATER, SHOWER, LOUNGE_BENCH, LOUNGE_TABLE, validate,
)

assets = Path(__file__).resolve().parents[1] / "docs/assets"
supersampling = 2
ink = "#302d27"
detail = "#765d48"
wire_color = "#81705cc4"

def draw_layout(filename, size, project, wireframe=False):
    image = Image.new("RGBA", tuple(value * supersampling for value in size),
                      (0, 0, 0, 0) if wireframe else "#eee1d0")
    draw = ImageDraw.Draw(image)

    def point(x, y):
        return tuple(round(value * supersampling) for value in project(x, y))

    def line(points, color, weight=2):
        draw.line([point(*coords) for coords in points], fill=wire_color if wireframe else color,
                  width=weight * supersampling, joint="curve")

    def box(bounds, fill, outline=None, weight=2):
        left, right, front, rear = bounds
        corners = [(left, front), (right, front), (right, rear), (left, rear)]
        if wireframe:
            if outline:
                line([*corners, corners[0]], outline, weight)
            return
        draw.polygon([point(*coords) for coords in corners], fill=fill)
        if outline:
            line([*corners, corners[0]], outline, weight)

    def arc(center, radius, start, end, color, weight=1):
        x, y = center
        points = [(x + radius * cos(radians(angle)), y + radius * sin(radians(angle)))
                  for angle in range(start, end + 1, 3)]
        line(points, color, weight)

    half_x, half_y = SHELL[0] / 2, SHELL[1] / 2
    inner_y = CLEAR[1] / 2
    box(ENTRY_LANDING, "#d3b494", detail, 1)
    box((-half_x, half_x, -half_y, half_y), ink, ink, 2)
    room_fill = {"steam": "#e4c5a7", "shower": "#d8d0c2", "rest": "#efe5d3"}
    for room, bounds in ROOMS.items():
        box((*bounds, -inner_y, inner_y), room_fill[room], detail if wireframe else None, 1)
    for left, right in WALLS:
        box((left, right, PASSAGE[0], PASSAGE[1]), "#eee2d0")
        for front, rear in ((-inner_y, PASSAGE[0]), (PASSAGE[1], inner_y)):
            box((left, right, front, rear), ink, detail if wireframe else None, 1)
    for bounds, fill in [(LOWER_BENCH, "#d2aa84"), (UPPER_BENCH, "#bd8b62"),
                         (SHOWER, "#c5b9ab"), (LOUNGE_BENCH, "#d5b193"), (LOUNGE_TABLE, "#cfaa89")]:
        box(bounds, fill, detail, 1)
        left, right, front, rear = bounds
        if bounds != SHOWER:
            line([(left, (front + rear) / 2), (right, (front + rear) / 2)], detail, 1)
    box(BASE_HEATER, ink, ink, 1)
    for left, right, *_ in (STEAM_WINDOW, REST_WINDOW):
        box((left, right, -half_y, -inner_y), "#bacbc6", ink, 1)
        line([(left, (-half_y - inner_y) / 2), (right, (-half_y - inner_y) / 2)], detail, 1)
    box((*ENTRY, -half_y, -inner_y), "#efe5d3")
    if wireframe:
        line([(ENTRY[0], -half_y), (ENTRY[1], -half_y)], detail, 1)

    arc((-477, 798), 63, 0, 360, detail)
    line([(-477, 857), (-477, 739)], detail, 1)
    line([(-537, 798), (-417, 798)], detail, 1)

    # Both internal doors open towards the exterior exit. The exterior leaf opens out onto the landing.
    for x in (WALLS[0][1], WALLS[1][1]):
        y = PASSAGE[0]
        sweep = PASSAGE[1] - y
        arc((x, y), sweep, 0, 90, detail)
        line([(x, y), (x + sweep, y)], detail, 2)
    hinge_x, hinge_y = ENTRY[1], -half_y
    sweep = ENTRY[1] - ENTRY[0]
    arc((hinge_x, hinge_y), sweep, 180, 270, detail)
    line([(hinge_x, hinge_y), (hinge_x, hinge_y - sweep)], detail, 2)

    result = image.resize(size, Image.Resampling.LANCZOS)
    result.save(assets / filename, quality=91, method=6)

if __name__ == "__main__":
    validate()
    draw_layout("concept-layout-b.webp", PLAN_SIZE,
                lambda x, y: (PLAN_ORIGIN[0] + PLAN_SCALE * x, PLAN_ORIGIN[1] - PLAN_SCALE * y))
    draw_layout("hero-plan-b.webp", (720, 202),
                lambda x, y: (360 + .101 * x - .021 * y, 90 - .009 * x - .042 * y),
                wireframe=True)
