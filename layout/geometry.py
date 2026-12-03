"""One dimensioned concept shared by the perspective render and floor plan.

All dimensions here are millimetres. X follows the length, negative Y is
the front (the entrance), Z is measured from the bottom of the steel frame.
"""
SHELL = (6058, 2438, 2591)
RAW_INSIDE = (5898, 2352, 2393)
CLEAR = (5700, 2150, 2200)
FLOOR = 200
CEILING = FLOOR + CLEAR[2]
PLAN_SIZE = (1536, 830)
PLAN_ORIGIN = (768, 310)
PLAN_SCALE = .225

ROOMS = {
    "steam": (-2850, -850),
    "shower": (-750, 500),
    "rest": (600, 2850),
}
WALLS = ((-850, -750), (500, 600))
PASSAGE = (-720, 0)
INTERNAL_DOOR_HEIGHT = 1950
ENTRY = (760, 1610)
ENTRY_TOP = 2190
ENTRY_LANDING = (365, 1800, -2190, -1219)
STEAM_WINDOW = (-2530, -2090, 1470, 1830)
REST_WINDOW = (1740, 2680, 920, 2080)

UPPER_BENCH = (-2810, -940, 405, 1055)
LOWER_BENCH = (-2810, -940, 75, 525)
BASE_HEATER = (-2520, -2130, -705, -275)
SHOWER = (-700, 454, 265, 1035)
LOUNGE_BENCH = (690, 2710, 645, 1050)
LOUNGE_TABLE = (1550, 2600, 305, 605)

def validate():
    """Keep the footprint, furnishings and visible passage internally consistent."""
    room_intervals = tuple(ROOMS.values())
    assert room_intervals[0][0] == -CLEAR[0] // 2
    assert room_intervals[-1][1] == CLEAR[0] // 2
    assert WALLS == (
        (room_intervals[0][1], room_intervals[1][0]),
        (room_intervals[1][1], room_intervals[2][0]),
    )
    room_lengths = [hi - lo for lo, hi in room_intervals]
    assert sum(room_lengths) + sum(hi - lo for lo, hi in WALLS) == CLEAR[0]
    assert tuple(outer - inner for outer, inner in zip(RAW_INSIDE, CLEAR)) == (198, 202, 193)
    assert CEILING < SHELL[2]
    assert ENTRY[1] - ENTRY[0] == 850
    assert PASSAGE[1] - PASSAGE[0] == 720
    assert SHOWER[2] > PASSAGE[1] and LOUNGE_TABLE[2] > PASSAGE[1]
    leaf = PASSAGE[1] - PASSAGE[0]
    assert WALLS[0][1] + leaf < ROOMS["shower"][1]
    assert WALLS[1][1] + leaf < LOUNGE_TABLE[0]
    landing_left, landing_right, landing_front, landing_back = ENTRY_LANDING
    assert (landing_left < ENTRY[0] < ENTRY[1] < landing_right
            and landing_back == -SHELL[1] / 2
            and landing_back - landing_front > ENTRY[1] - ENTRY[0])
    assert PASSAGE[0] > -CLEAR[1] / 2
    assert all(bounds[0] < bounds[1] and bounds[2] < bounds[3] for bounds in (UPPER_BENCH, LOWER_BENCH))
    x0, x1, y0, y1 = BASE_HEATER
    assert (x1 - x0, y1 - y0) == (390, 430)
    # Spacing in this illustrative layout, with the example body's front towards +Y.
    assert x0 - ROOMS["steam"][0] >= 250
    assert y0 + CLEAR[1] / 2 >= 300
    assert LOWER_BENCH[2] - y1 >= 300
    assert CLEAR[2] - 710 >= 1200
    assert ROOMS["steam"][0] < STEAM_WINDOW[0] < STEAM_WINDOW[1] < ROOMS["steam"][1]
    assert ROOMS["rest"][0] < ENTRY[0] < ENTRY[1] < REST_WINDOW[0] < REST_WINDOW[1] < ROOMS["rest"][1]
    assert all(ROOMS[name][0] <= box[0] < box[1] <= ROOMS[name][1]
               for name, box in (("steam", UPPER_BENCH), ("steam", LOWER_BENCH),
                                 ("steam", BASE_HEATER), ("shower", SHOWER),
                                 ("rest", LOUNGE_BENCH), ("rest", LOUNGE_TABLE)))
    return room_lengths

if __name__ == "__main__":
    print("Internal lengths (mm):", validate())
    print("Clear footprint (mm):", CLEAR[:2])
