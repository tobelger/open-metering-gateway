"""Generate R1.0 enclosure solids and print-oriented STLs in Blender 4.5.

From this directory: blender -b --python-exit-code 1 --python modell.py
CAD units are millimetres. PCB positions use the KiCad R1.0 datum.
"""
from pathlib import Path
from math import cos, sin, pi
import struct
import bmesh
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
CENTER_X, CENTER_Y = 130, 97.5
BASE_BACK = -8.0
BASE_RIM = 21.0
LID_FACE = 33.0
WIDTH, DEPTH = 199.0, 144.5

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = "MILLIMETERS"

def xyz(x, y, z):
    return x - CENTER_X, CENTER_Y - y, z

def loft(name, levels, steps=8):
    vertices = []
    for z, w, h, radius in levels:
        for sx, sy, angle in [(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)]:
            for j in range(steps + 1):
                a = (angle + 90 * j / steps) * pi / 180
                vertices.append((sx * (w / 2 - radius) + radius * cos(a),
                                 sy * (h / 2 - radius) + radius * sin(a), z))
    count = 4 * (steps + 1)
    faces = [list(reversed(range(count)))]
    for level in range(len(levels) - 1):
        for j in range(count):
            a = count * level + j
            b = count * level + (j + 1) % count
            faces.append((a, b, b + count, a + count))
    faces.append(list(range(len(vertices) - count, len(vertices))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj

def box(name, x, y, z, width, depth, height):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz(x, y, z))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (width, depth, height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj

def cylinder(name, x, y, z, radius, length, axis="z"):
    rotation = (pi/2, 0, 0) if axis == "y" else (0, pi/2, 0) if axis == "x" else (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=length,
                                       location=xyz(x, y, z), rotation=rotation)
    bpy.context.object.name = name
    return bpy.context.object

def boolean(body, tool, operation="DIFFERENCE"):
    bpy.context.view_layer.objects.active = body
    modifier = body.modifiers.new(tool.name, "BOOLEAN")
    modifier.object = tool
    modifier.operation = operation
    modifier.solver = "EXACT"
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(tool, do_unlink=True)

def inside_piece(name, width, depth, lower, upper, radius):
    return loft(name, [(lower, width, depth, radius), (upper, width, depth, radius)])

def capsule(body, x, from_y, to_y, low, high, radius):
    for y in (from_y, to_y):
        boolean(body, cylinder("Rundung", x, y, (high+low)/2, radius, high-low))
    boolean(body, box("Kanal", x, (from_y+to_y)/2, (high+low)/2,
                      2*radius, abs(to_y-from_y), high-low))

base = loft("Unterschale", [(BASE_BACK, 198, 143.5, 5.5), (-7.5, WIDTH, DEPTH, 6),
                            (BASE_RIM, WIDTH, DEPTH, 6)])
boolean(base, inside_piece("Innenraum", 193, 138.5, -2.0, 22.0, 3.0))

# Two blind backside mounts. The screw heads move toward the north as the box slides down.
for x in (70, 190):
    capsule(base, x, 107, 96, -8.3, -6.0, 2.2)
    boolean(base, cylinder("Schraubkopf-Eintritt", x, 107, -5.95, 4.5, 4.7))
    capsule(base, x, 107, 96, -6.2, -3.2, 4.5)

for x, y in ((44, 39), (216, 39), (44, 156), (216, 156)):
    boolean(base, cylinder("PCB-Stütze", x, y, -1.35, 3.65, 2.7), "UNION")
    boolean(base, cylinder("M3 Kernloch", x, y, -1.45, 1.30, 3.8))

# Drop-in SMA slots let the card enter even though connectors face different walls.
sma = [(59.7, 26.75, "y"), (200.3, 26.75, "y"),
       (32, 129.8, "x"), (228, 109.2, "x")]
slot_width = 8.0
for x, y, axis in sma:
    boolean(base, cylinder("SMA-Unterkante", x, y, 7.95, slot_width/2, 10, axis))
    w, d = (10, slot_width) if axis == "x" else (slot_width, 10)
    boolean(base, box("SMA-Einführschlitz", x, y, 15.1, w, d, 14.3))

# Optional LTE bulkheads, service button, USB-C and J3 cable entry.
for x, y, z, radius, axis in ((228, 126, 11, 3.35, "x"), (228, 144, 11, 3.35, "x"),
                               (87, 26.75, 11, 2.1, "y"), (55, 168.25, 9.5, 4.2, "y")):
    boolean(base, cylinder("Öffnung", x, y, z, radius, 10, axis))
boolean(base, box("USB-C", 103, 26.75, 10.8, 11.0, 10, 4.2))
boolean(base, box("microSD", 32, 92, 4.8, 10, 19.0, 8.6))
for x in range(157, 202, 7):
    boolean(base, box("Lüftung", x, 168.25, 9.1, 2.6, 8, 9.8))

lid = loft("Verjüngter Deckel", [(BASE_RIM, WIDTH, DEPTH, 6), (22, WIDTH, DEPTH, 6),
                                (32.2, 180, 125.5, 7), (LID_FACE, 177.8, 123.3, 7)])
boolean(lid, loft("Deckelinnenraum", [(20.9, 191, 137.5, 3.8),
                                      (22, 191, 137.5, 3.8), (30.5, 176, 121.5, 5)]))

# Short alignment rails hold the lid with two side screws, one per side.
for x in (35.5, 224.5):
    boolean(lid, box("Deckelführung", x, 72, 19.7, 3.0, 27, 6.2), "UNION")
for x, inward in ((32, 1), (228, -1)):
    boolean(base, cylinder("M3 Durchgang", x, 72, 18.4, 1.67, 9, "x"))
    boolean(lid, cylinder("M3 Kernloch Deckel", x + 3.2 * inward, 72, 18.4, 1.25, 6, "x"))

# Tabs on the lid close most of each drop-in slot after inserting the board.
for x, y, axis in sma:
    w, d = (2.55, 7.45) if axis == "x" else (7.45, 2.55)
    boolean(lid, box("SMA-Schlitzabdeckung", x, y, 17.45, w, d, 8.0), "UNION")

def triangle_mesh(obj):
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=1e-5)
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    bmesh.ops.triangulate(mesh, faces=list(mesh.faces))
    nonmanifold = sum(not edge.is_manifold for edge in mesh.edges)
    assert nonmanifold == 0, (obj.name, nonmanifold)
    assert mesh.calc_volume(signed=True) > 0, obj.name
    vertices = set(mesh.verts)
    todo = [vertices.pop()]
    while todo:
        vertex = todo.pop()
        for edge in vertex.link_edges:
            other = edge.other_vert(vertex)
            if other in vertices:
                vertices.remove(other)
                todo.append(other)
    assert not vertices, (obj.name, "disconnected solid")
    return mesh

def stl(obj, filename, invert=False):
    mesh = triangle_mesh(obj)
    with (OUT / filename).open("wb") as file:
        file.write(b"Open Metering Gateway R1.0 - mm".ljust(80, b" "))
        file.write(struct.pack("<I", len(mesh.faces)))
        for face in mesh.faces:
            normal = face.normal
            points = [obj.matrix_world @ vertex.co for vertex in face.verts]
            if invert:
                normal = Vector((normal.x, -normal.y, -normal.z))
                points = [Vector((p.x, -p.y, LID_FACE-p.z)) for p in points]
            else:
                points = [Vector((p.x, p.y, p.z-BASE_BACK)) for p in points]
            file.write(struct.pack("<12fH", *normal, *(c for p in points for c in p), 0))
    print(f"{filename}: {len(mesh.faces)} triangles, one closed solid")
    mesh.free()

stl(base, "R10-Unterschale.stl")
stl(lid, "R10-Deckel.stl", invert=True)
