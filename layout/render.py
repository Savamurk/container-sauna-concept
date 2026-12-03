"""Generate an orthographic cutaway with Blender's Python module.

Run from this repository with Blender: blender -b -t 6 --python layout/render.py
or with a Python environment providing bpy. All geometry is in geometry.py.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from geometry import (
    SHELL, CLEAR, FLOOR, CEILING, ROOMS, WALLS, PASSAGE, INTERNAL_DOOR_HEIGHT,
    ENTRY, UPPER_BENCH, LOWER_BENCH, BASE_HEATER, SHOWER, LOUNGE_BENCH,
    LOUNGE_TABLE, validate,
)

validate()
rng = random.Random(21)

def metres(value):
    return value / 1000

def linear(value):
    return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4

def color(hex_value):
    return tuple(linear(int(hex_value[i:i + 2], 16) / 255) for i in (0, 2, 4))

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, hex_value, roughness=.55, metallic=0, grain=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    tint = color(hex_value)
    shader.inputs["Base Color"].default_value = (*tint, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if grain:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        coordinate = nodes.new("ShaderNodeTexCoord")
        stretch = nodes.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = grain
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 4.2
        noise.inputs["Detail"].default_value = 2.2
        shade = nodes.new("ShaderNodeValToRGB")
        shade.color_ramp.elements[0].position = .2
        shade.color_ramp.elements[0].color = (*(x * .65 for x in tint), 1)
        shade.color_ramp.elements[1].position = .82
        shade.color_ramp.elements[1].color = (*(min(1, x * 1.29) for x in tint), 1)
        links.new(coordinate.outputs["Object"], stretch.inputs[0])
        links.new(stretch.outputs[0], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], shade.inputs[0])
        links.new(shade.outputs[0], shader.inputs["Base Color"])
    return mat

steel = material("Powder-coated graphite", "29302e", .47, .30)
section_wood = material("Cut end of timber frame", "dcbb8d", .56)
black = material("Hinges and heater fittings", "242620", .32, .39)
trim = material("Warm hardwood edging", "a67449", .5)
stone = material("Warm shower tile", "b29c84", .78, grain=(7, 7, 7))
siding = [material("Exterior timber " + str(i), shade, grain=(11, 18, .8))
          for i, shade in enumerate(["945c38", "a26b44", "aa744b", "996441"])]
pad = material("Hearth", "7a756e", .68)
glass = material("Dark reflective glazing", "67766d", .19, .48)
steam_woods = [material("Steam aspen " + str(i), shade, grain=(16, 16, .9))
               for i, shade in enumerate(["b97c43", "c69256", "cc9a62", "c28a50", "bd864c"])]
rest_woods = [material("Rest pine " + str(i), shade, grain=(16, 16, .9))
              for i, shade in enumerate(["d1ac79", "d8b688", "cba578", "d3ac80", "e3c496"])]
deck_woods = [material("Slat " + str(i), shade, grain=(.7, 18, 18))
              for i, shade in enumerate(["c89b66", "d3aa75", "d7af80", "cc9d66"])]
stone_colors = [material("Heater stone " + str(i), shade, .83)
                for i, shade in enumerate(["45473e", "737061", "645d50", "514e47"])]
warm = material("Recessed warm light", "e49a56")
warm.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value = (*color("f7ad64"), 1)
warm.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = 1.9

def cube(name, x1, x2, y1, y2, z1, z2, mat, bevel=3):
    if min(x2 - x1, y2 - y1, z2 - z1) <= 0:
        return
    loc = tuple(metres((a + b) / 2) for a, b in ((x1, x2), (y1, y2), (z1, z2)))
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = tuple(metres(b - a) for a, b in ((x1, x2), (y1, y2), (z1, z2)))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Edge relief", "BEVEL")
        modifier.width = metres(bevel)
        modifier.segments = 2
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj

def cylinder(name, x, y, z, radius, depth, mat, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=metres(radius), depth=metres(depth),
                                       location=(metres(x), metres(y), metres(z)), rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj

lx, ly, lz = SHELL
x0, x1, y0, y1 = -lx // 2, lx // 2, -ly // 2, ly // 2
ix, iy = CLEAR[0] // 2, CLEAR[1] // 2
cube("Container floor structure", x0, x1, y0, y1, 34, FLOOR - 22, steel, 8)
for y in (y0, y1 - 74):
    cube("Lower steel rail", x0, x1, y, y + 74, 15, 154, steel, 8)
for x in (x0, x1 - 110):
    for y in (y0, y1 - 110):
        cube("Lower corner casting", x, x + 110, y, y + 110, 0, 145, steel, 7)
        if y > 0:
            cube("Rear corner post", x, x + 110, y, y + 110, 145, lz, steel, 5)
cube("Rear upper rail", x0, x1, y1 - 105, y1, CEILING, lz, steel, 7)

def floor_boards(room, a, b, front=-iy, rear=iy):
    for y in range(front, rear, 105):
        cube(room + " floorboards", a + 3, b - 3, y + 1, min(rear, y + 103),
             FLOOR - 24, FLOOR, rng.choice(deck_woods), 1)

for room, (left, right) in ROOMS.items():
    floor_boards(room, left, right)
for left, right in WALLS:
    cube("Passage threshold", left, right, -iy, iy, FLOOR - 23, FLOOR, trim, 2)

def plank_run(back_x0, back_x1, yfront, yrear, z_bottom, z_top, options, label):
    for x in range(back_x0, back_x1, 111):
        cube(label, x + 1, min(back_x1, x + 110), yfront, yrear, z_bottom, z_top,
             rng.choice(options), 1.5)

for room, (a, b) in ROOMS.items():
    # The cut retains a strip of roof and lining over each room's rear wall.
    ceiling_front = 585
    finishes = steam_woods if room == "steam" else rest_woods
    for x in range(a, b, 112):
        cube("Ceiling lining at section", x + 2, min(b, x + 111), ceiling_front, iy,
             CEILING, CEILING + 17, rng.choice(finishes), 1.5)
    cube("Cut roof reveal", a, b, ceiling_front - 19, ceiling_front + 27,
         CEILING + 17, lz - 24, section_wood, 5)
    if room == "rest":
        for x in (a + 490, b - 490):
            cylinder("Recessed ceiling light", x, 805, CEILING - 5, 32, 12, warm)

cube("Graphite cut roof edge", x0, x1, 563, y1 - 100, lz - 24, lz, steel, 4)

for room, (a, b) in ROOMS.items():
    plank_run(a, b, iy, y1 - 58, FLOOR, CEILING,
              steam_woods if room == "steam" else rest_woods, room + " rear cladding")
cube("Back outer envelope", x0, x1, y1 - 59, y1 - 11, FLOOR - 40, CEILING + 42, steel, 4)
for x in range(x0 + 85, x1 - 85, 145):
    cube("Back corrugation", x, x + 42, y1 - 13, y1, FLOOR, CEILING + 31, steel, 2)

for left in (True, False):
    xmin, xmax = (x0 + 30, -ix) if left else (ix, x1 - 30)
    finishes = steam_woods if left else rest_woods
    front = -950 if left else -790
    ceiling = CEILING
    for y in range(front, iy, 116):
        cube("End wood cladding", xmin, xmax, y + 1, min(iy, y + 114),
             FLOOR, ceiling, rng.choice(finishes), 2)
    cube("Sectioned end lining", xmin, xmax, front - 31, front, FLOOR, ceiling, section_wood, 4)
    ix_0 = (x0, x0 + 32) if left else (x1 - 32, x1)
    if left:
        for y in range(front - 8, y1 - 87, 114):
            cube("Cladding on the retained outer end", x0, x0 + 32, y,
                 min(y1 - 87, y + 112), 160, CEILING + 22, rng.choice(siding), 2)
        cube("Front cut post", x0 + 5, x0 + 110, front - 64, front + 42,
             117, CEILING + 43, steel, 7)
        cube("Left cut lintel", x0, x0 + 113, front - 62, y1 - 105,
             CEILING + 28, lz, steel, 5)
    else:
        for y in range(front + 5, iy - 30, 132):
            cube("Steel end corrugation", *ix_0, y, y + 39, FLOOR, ceiling, steel, 2)

for x_left, x_right in WALLS:
    for y_min, y_max in ((-iy, PASSAGE[0]), (PASSAGE[1], iy)):
        cube("Partition", x_left + 11, x_right - 11, y_min, y_max, FLOOR, CEILING, section_wood, 3)
        for y in range(y_min, y_max, 112):
            end = min(y_max, y + 110)
            cube("Partition facing left", x_left, x_left + 12, y, end, FLOOR, CEILING,
                 rng.choice(steam_woods), 1)
            cube("Partition facing right", x_right - 12, x_right, y, end, FLOOR, CEILING,
                 rng.choice(rest_woods), 1)
    cube("Header over interior doorway", x_left, x_right, PASSAGE[0], PASSAGE[1],
         FLOOR + INTERNAL_DOOR_HEIGHT, CEILING, section_wood, 4)
    for jamb_front, jamb_back in ((PASSAGE[0] - 19, PASSAGE[0]), (PASSAGE[1], PASSAGE[1] + 19)):
        cube("Interior door jamb", x_left - 7, x_right + 7, jamb_front, jamb_back,
             FLOOR, FLOOR + INTERNAL_DOOR_HEIGHT, trim, 2)
    for y, z in [(PASSAGE[0] + 14, FLOOR + 390), (PASSAGE[0] + 14, FLOOR + 1640)]:
        cube("Visible door hinge", x_right, x_right + 12, y - 22, y + 22, z, z + 38, black, 2)

# Keep the front skin low enough to see the full layout. It is a cut surface, not glazing.
for front_left, front_right in ((x0 + 24, ENTRY[0]), (ENTRY[1], x1 - 24)):
    cube("Long cut edge", front_left + 17, front_right - 17, y0 + 29, -iy, FLOOR - 16, FLOOR + 96, section_wood, 4)
    cube("Graphite lip at cut edge", front_left, front_right, y0, y0 + 31, FLOOR - 30, FLOOR + 83, steel, 3)
cube("Entrance threshold", *ENTRY, y0 + 20, -iy + 10, FLOOR - 14, FLOOR + 12, steel, 3)

def wooden_slats(name, bounds, z, thick=40):
    xleft, xright, yfront, yrear = bounds
    for y in range(yfront, yrear, 70):
        cube(name, xleft, xright, y, min(yrear, y + 64), z - thick, z,
             rng.choice(deck_woods), 4)

for bounds, z, name in ((UPPER_BENCH, FLOOR + 1120, "Upper steam shelf"),
                        (LOWER_BENCH, FLOOR + 650, "Lower steam shelf"),
                        (LOUNGE_BENCH, FLOOR + 455, "Rest bench")):
    wooden_slats(name, bounds, z)
    a, b, front, rear = bounds
    for x in (a + 90, b - 130):
        cube("Solid wood support", x, x + 57, front + 38, front + 96, FLOOR, z - 36, trim, 4)

for level in (FLOOR + 1280, FLOOR + 1380, FLOOR + 1480):
    cube("Steam backrest board", UPPER_BENCH[0], UPPER_BENCH[1],
         iy - 64, iy - 20, level, level + 58, rng.choice(deck_woods), 4)
cube("Concealed steam lighting", -2770, -1000, 536, 550, FLOOR + 1025, FLOOR + 1041, warm, 2)

a, b, c, d = BASE_HEATER
cube("Noncombustible hearth", a - 91, b + 91, c - 83, d + 120, FLOOR, FLOOR + 24, pad, 13)
cube("Wood-fired stove body", a, b, c, d, FLOOR + 54, FLOOR + 680, steel, 16)
for x in (a + 23, b - 63):
    for y in (c + 28, d - 68):
        cube("Stove foot", x, x + 40, y, y + 40, FLOOR + 24, FLOOR + 61, black, 5)
cube("Firebox glass frame", a + 62, b - 62, d, d + 13, FLOOR + 125, FLOOR + 432, black, 7)
cube("Dark stove glass", a + 88, b - 85, d + 13, d + 18, FLOOR + 164, FLOOR + 399, glass, 3)
for index in range(24):
    x = rng.uniform(a + 34, b - 34)
    y = rng.uniform(c + 40, d - 33)
    z = rng.uniform(FLOOR + 652, FLOOR + 710)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(.034, .059),
                                        location=(metres(x), metres(y), metres(z)))
    obj = bpy.context.object
    obj.name = "Heater stones"
    obj.scale = (1, .78, .58)
    obj.rotation_euler = (rng.random(), rng.random(), rng.random())
    obj.data.materials.append(rng.choice(stone_colors))
cylinder("Cut flue segment", (a + b) / 2, c + 112, FLOOR + 1080, 68, 800, steel)
cylinder("Flue section cap", (a + b) / 2, c + 112, FLOOR + 1482, 70, 8, pad)

a, b, c, d = SHOWER
cube("Shower floor zone", a, b, c, d, FLOOR, FLOOR + 22, stone, 9)
for y in range(c + 15, d, 120):
    cube("Shower floor grout", a + 6, b - 6, y, min(y + 2, d),
         FLOOR + 21, FLOOR + 23, pad, 0)
for z in range(FLOOR + 12, CEILING - 35, 255):
    cube("Shower wall tile", a + 19, b - 19, iy - 38, iy - 13, z,
         min(z + 251, CEILING - 35), stone, 2)
cube("Linear drain", a + 140, b - 140, c + 115, c + 140,
     FLOOR + 20, FLOOR + 25, black, 3)
cylinder("Shower rail", -144, iy - 98, FLOOR + 1450, 13, 1110, black)
cube("Mixer body", -258, -33, iy - 134, iy - 85, FLOOR + 930, FLOOR + 974, black, 11)
cylinder("Overhead arm", -144, iy - 202, FLOOR + 2010, 16, 213, black, (math.pi / 2, 0, 0))
cylinder("Shower head", -144, iy - 305, FLOOR + 1987, 108, 28, black)

a, b, c, d = LOUNGE_TABLE
wooden_slats("Wall table top", (a, b, c, d), FLOOR + 755, 44)
for x in (a + 37, b - 81):
    cube("Wall table leg", x, x + 44, c + 30, c + 77, FLOOR, FLOOR + 714, trim, 5)

# The visible post indicates the entrance end of the removed long wall.
cube("Front right corner section", x1 - 134, x1, y0, y0 + 98,
     FLOOR - 10, CEILING + 30, steel, 9)
cube("Entrance door frame fragment", ENTRY[1], ENTRY[1] + 22, y0 + 12, y0 + 52,
     FLOOR, FLOOR + 108, steel, 3)

scene = bpy.context.scene
def lamp(name, position, target, power, diameter, rgb):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = diameter
    data.color = rgb
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

lamp("Large left window", (-3.4, -5.8, 7.2), (0, 0, .9), 1700, 6.5, (1.0, .88, .74))
lamp("Cool face fill", (4, -4, 5.5), (0, 0, 1.1), 800, 5, (.81, .89, 1))
lamp("Soft rear light", (1, 4, 6.2), (0, 0, 1.2), 1450, 4.5, (1, .93, .83))
lamp("Steam warm interior lighting", (-1.85, .53, 2.23), (-1.8, .96, 1.18),
     36, 1.15, (1, .56, .28))
lamp("Rest room light", (2.35, .10, 2.18), (2.22, .93, .81),
     35, 1.1, (1, .86, .64))

bpy.ops.mesh.primitive_plane_add(size=200)
ground = bpy.context.object
ground.name = "Transparent shadow plane"
ground.location.z = -.012
ground.is_shadow_catcher = True
ground.data.materials.append(material("Sand studio", "d5c5ae", .9))

bpy.ops.object.camera_add(location=(-2.48, -11, 3.64))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, .02, 1.2)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 7.22
scene.camera = camera
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .31
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = True
scene.render.resolution_x = 1680
scene.render.resolution_y = 864
scene.render.resolution_percentage = 100
scene.render.engine = "CYCLES"
scene.cycles.samples = 28
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 6
scene.view_settings.view_transform = "AgX"
scene.render.filepath = str(Path(sys.argv[-1])) if len(sys.argv) > 1 and sys.argv[-1].endswith(".png") else str(root / "cutaway.png")
bpy.context.view_layer.update()
callouts = {}
for room, (left, right) in ROOMS.items():
    point = Vector((metres((left + right) / 2), .74, 1.72))
    screen = world_to_camera_view(scene, camera, point)
    callouts[room] = [round(screen.x * 100, 2), round((1 - screen.y) * 100, 2)]
Path(scene.render.filepath).with_suffix(".json").write_text(json.dumps(callouts), encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(Path(scene.render.filepath).with_suffix(".blend")))
bpy.ops.render.render(write_still=True)
