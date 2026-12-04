from pathlib import Path
from xml.sax.saxutils import escape
from .geometry import CLEAR, ROOMS, ENTRY, PASSAGE
SCALE = .099
X, Y = 48, 6
WIDTH, DEPTH = CLEAR[:2]
PLANS = {
    'shower': (tuple((room, hi-lo) for room, (lo, hi) in ROOMS.items()), (ENTRY[0]+WIDTH//2, ENTRY[1]+WIDTH//2)),
    'lounge': ((('steam', 2450), ('rest', 3150)), (3650, 4500)),
    'vestibule': ((('steam', 1800), ('shower', 950), ('rest', 1500), ('entry', 1150)), (4770, 5620)),
}
LABEL = {'steam':'Парная','shower':'Душ','rest':'Отдых','entry':'Тамбур'}
FILL = {'steam':'#f6dac8','shower':'#dbe9ed','rest':'#edf0e8','entry':'#edece7'}

def px(mm):
    return X + mm * SCALE

def py(mm):
    return Y + mm * SCALE

def rect(x, y, w, h, fill, stroke='none', weight=1):
    return f'<rect x="{px(x):.2f}" y="{py(y):.2f}" width="{w*SCALE:.2f}" height="{h*SCALE:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>'

def furniture(room, left, length):
    if room == 'steam':
        return [
            rect(left+80, 76, length-160, 648, '#c28d69', '#71503b'),
            rect(left+80, 420, length-160, 650, 'none', '#71503b'),
            rect(left+350, 1420, 390, 430, '#454b4a'),
        ]
    if room == 'shower':
        return [rect(left+75, 80, length-150, 750, '#adced7', '#526a74'),
                rect(left+length/2-38, 200, 76, 76, '#526a74')]
    if room == 'rest':
        return [rect(left+130, 90, length-260, 410, '#cfa780', '#71503b'),
                rect(left+length*.39, 570, length*.45, 350, '#dabb9d', '#71503b')]
    return [rect(left+160, 85, length-320, 340, '#cfa780', '#71503b')]

def make_plan(rooms, entrance):
    assert sum(length for _, length in rooms) + (len(rooms)-1)*100 == WIDTH
    assert len(rooms) <= 4 and all(length >= 950 for _,length in rooms)
    last_room_start = WIDTH - rooms[-1][1]
    assert last_room_start < entrance[0] < entrance[1] < WIDTH
    assert entrance[1] - entrance[0] == 850

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 240" width="660" height="240">',
             '<title>Эскиз планировки бани сверху</title>',
             rect(-62, -55, WIDTH+124, DEPTH+110, '#293431')]
    cursor = 0
    for index, (room, length) in enumerate(rooms):
        parts.append(rect(cursor, 0, length, DEPTH, FILL[room]))
        parts.extend(furniture(room, cursor, length))
        text_x = px(cursor+length/2)
        label_y = py(1170)
        parts.append(f'<text x="{text_x:.2f}" y="{label_y:.2f}" fill="#111" text-anchor="middle" font-family="Arial,sans-serif" font-size="24" font-weight="700">{escape(LABEL[room])}</text>')
        cursor += length
        if index == len(rooms)-1:
            continue
        opening_y = 1060
        opening = 720
        parts.append(rect(cursor-2, opening_y, 104, opening, '#fffdf9'))
        hinge = px(cursor + 100)
        top = py(opening_y)
        bottom = py(opening_y + opening)
        leaf = SCALE * opening
        parts.append(f'<path d="M {hinge+leaf:.2f} {bottom:.2f} H {hinge:.2f} M {hinge:.2f} {top:.2f} A {leaf:.2f} {leaf:.2f} 0 0 1 {hinge+leaf:.2f} {bottom:.2f}" fill="none" stroke="#596460" stroke-width="1.3"/>')
        cursor += 100

    parts.append(rect(entrance[0],DEPTH-2,850,65,'#fffdf9'))
    arrow = px((entrance[0]+entrance[1])/2)
    parts.append(f'<path d="M {arrow-6:.2f} 233 l 6 -6 6 6" fill="none" stroke="#a13721" stroke-width="2.4"/>')
    parts.append('</svg>')
    return '\n'.join(parts)+'\n'


def write_plans(target):
    assert PASSAGE[1] - PASSAGE[0] == 720
    for slug, (rooms, entrance) in PLANS.items():
        (target / f'plan-{slug}.svg').write_text(make_plan(rooms, entrance), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    write_plans(Path(__file__).resolve().parents[1] / 'docs/assets')
