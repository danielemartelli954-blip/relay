"""Build the Relay Companion: mesh, rig, shape keys, clips, .blend, .glb and the preview image.

    python tools/mascot/generate_character.py              # .blend + .glb + manifest + preview
    python tools/mascot/generate_character.py --shots DIR  # also render review images into DIR

Needs Blender as a Python module (pip install bpy, Python 3.13) or run it inside Blender:
    blender -b --python tools/mascot/generate_character.py
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_animations  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets" / "companion"

# name: (sRGB hex, roughness, metallic, emission strength)
MATERIALS = {
    "pearl": ("EDEFF4", 0.32, 0.0, 0.0),
    "graphite": ("2E3440", 0.50, 0.35, 0.0),
    "navy": ("0B1224", 0.18, 0.10, 0.0),
    "cyan_glow": ("22D3EE", 0.30, 0.0, 2.6),
    "blue": ("3B82F6", 0.35, 0.15, 0.0),
    "amber": ("F2B45A", 0.40, 0.0, 1.8),
}
MAT_INDEX = {name: i for i, name in enumerate(MATERIALS)}

HEAD_C = Vector((0.0, 0.0, 0.745))
HEAD_R = (0.335, 0.272, 0.258)
HEAD_P = 2.7
TORSO_C = Vector((0.0, 0.0, 0.338))
TORSO_R = (0.182, 0.148, 0.158)
TORSO_P = 2.35


class Builder:
    """Collects every part into one mesh, with a material and a bone per vertex."""

    def __init__(self):
        self.verts: list[Vector] = []
        self.faces: list[tuple] = []
        self.face_mat: list[int] = []
        self.bone: list[str] = []
        self.morphs: dict[str, dict[int, Vector]] = {}

    def add(self, verts, faces, material: str, bone: str) -> range:
        base = len(self.verts)
        self.verts += [Vector(v) for v in verts]
        self.bone += [bone] * len(verts)
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.face_mat.append(MAT_INDEX[material])
        return range(base, len(self.verts))


DETAIL = 0.86  # one knob for the triangle budget


def lod(n: int) -> int:
    return max(4, round(n * DETAIL))


def sphere_faces(rings: int, segs: int):
    """Faces for a lathe with a pole vertex at each end and `rings` rows between them."""
    faces = []
    last = 1 + rings * segs
    for s in range(segs):
        faces.append((0, 1 + (s + 1) % segs, 1 + s))
        a = 1 + (rings - 1) * segs
        faces.append((last, a + s, a + (s + 1) % segs))
    for r in range(rings - 1):
        for s in range(segs):
            a, b = 1 + r * segs + s, 1 + r * segs + (s + 1) % segs
            faces.append((a, b, b + segs, a + segs))
    return faces


def superellipsoid(center, radii, p: float, rings=28, segs=48):
    c = Vector(center)
    rings, segs = lod(rings), lod(segs)
    verts = []

    def point(theta, phi):
        d = (math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi), math.cos(theta))
        k = sum(abs(d[i] / radii[i]) ** p for i in range(3)) ** (-1 / p)
        return c + Vector(d) * k

    verts.append(point(0, 0))
    for r in range(1, rings + 1):
        for s in range(segs):
            verts.append(point(math.pi * r / (rings + 1), 2 * math.pi * s / segs))
    verts.append(point(math.pi, 0))
    return verts, sphere_faces(rings, segs)


def capsule(p0, p1, radius: float, segs=20, cap=6):
    a, b = Vector(p0), Vector(p1)
    segs, cap = lod(segs), lod(cap)
    axis = (b - a).normalized()
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    rows = []
    for i in range(1, cap + 1):
        t = math.pi / 2 * i / cap
        rows.append((a - axis * radius * math.cos(t), radius * math.sin(t)))
    for i in range(cap):
        t = math.pi / 2 * i / cap
        rows.append((b + axis * radius * math.sin(t), radius * math.cos(t)))
    verts = [a - axis * radius]
    for centre, r in rows:
        for s in range(segs):
            ang = 2 * math.pi * s / segs
            verts.append(centre + (side * math.cos(ang) + other * math.sin(ang)) * r)
    verts.append(b + axis * radius)
    return verts, sphere_faces(len(rows), segs)


def torus(center, axis, major: float, minor: float, segs=40, sides=10):
    segs, sides = lod(segs), lod(sides)
    c, ax = Vector(center), Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    verts, faces = [], []
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        radial = u * math.cos(ang) + v * math.sin(ang)
        for j in range(sides):
            t = 2 * math.pi * j / sides
            verts.append(c + radial * (major + minor * math.cos(t)) + ax * minor * math.sin(t))
    for i in range(segs):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            d, e = ((i + 1) % segs) * sides + j, ((i + 1) % segs) * sides + (j + 1) % sides
            faces.append((a, d, e, b))
    return verts, faces


def front_y(x: float, z: float, center, radii, p: float) -> float:
    """y of the front (-Y) surface of a superellipsoid at (x, z)."""
    rest = 1 - abs((x - center[0]) / radii[0]) ** p - abs((z - center[2]) / radii[2]) ** p
    return center[1] - radii[1] * max(rest, 0.0) ** (1 / p)


def decal(cx, cz, wx, wz, n, offset, center, radii, p, rings=10, segs=48, hole=0.0, depth=0.012):
    """A superellipse-shaped plate that follows the front surface of a superellipsoid.

    Returns (verts, faces, uv) where uv is each vertex's position in the plate, in -1..1.
    """
    rings, segs = lod(rings), lod(segs)
    verts, uv, faces = [], [], []
    radii_t = [hole + (1 - hole) * i / rings for i in range(rings + 1)]
    if hole == 0:
        radii_t = radii_t[1:]
        verts.append(Vector((cx, front_y(cx, cz, center, radii, p) - offset, cz)))
        uv.append((0.0, 0.0))
    first = len(verts)
    for k, t in enumerate(radii_t):
        # the outermost ring dips toward the shell, which gives the plate a soft bevel
        lift = offset if k < len(radii_t) - 1 and (hole == 0 or k > 0) else offset - depth * 0.6
        for s in range(segs):
            ang = 2 * math.pi * s / segs
            ca, sa = math.cos(ang), math.sin(ang)
            u = t * math.copysign(abs(ca) ** (2 / n), ca)
            v = t * math.copysign(abs(sa) ** (2 / n), sa)
            x, z = cx + u * wx, cz + v * wz
            verts.append(Vector((x, front_y(x, z, center, radii, p) - lift, z)))
            uv.append((u, v))
    if hole == 0:
        for s in range(segs):
            faces.append((0, first + s, first + (s + 1) % segs))
    for k in range(len(radii_t) - 1):
        for s in range(segs):
            a, b = first + k * segs + s, first + k * segs + (s + 1) % segs
            faces.append((a, a + segs, b + segs, b))
    return verts, faces, uv


def build_mesh() -> Builder:
    m = Builder()
    head = (HEAD_C, HEAD_R, HEAD_P)
    torso = (TORSO_C, TORSO_R, TORSO_P)

    # head shell, visor
    m.add(*superellipsoid(*head, rings=44, segs=72), "pearl", "Head")
    v, f, _ = decal(0, 0.735, 0.272, 0.178, 3.1, 0.009, *head, rings=16, segs=72)
    m.add(v, f, "navy", "Head")

    # eyes, with their expressions as shape keys
    ew, eh, ez = 0.054, 0.084, 0.748
    for side, bone in ((1, "Eye_L"), (-1, "Eye_R")):
        cx = 0.112 * side
        v, f, uv = decal(cx, ez, ew, eh, 2.5, 0.019, *head, rings=8, segs=40, depth=0.008)
        ids = m.add(v, f, "cyan_glow", bone)

        def morph(name, fn, ids=ids, uv=uv, cx=cx):
            out = m.morphs.setdefault(name, {})
            for i, (u, w) in zip(ids, uv):
                dx, dz = fn(u, w)
                x, z = cx + dx, ez + dz
                lift = front_y(cx + u * ew, ez + w * eh, *head) - m.verts[i].y
                out[i] = Vector((x, front_y(x, z, *head) - lift, z))

        morph("blink", lambda u, w: (u * ew * 1.12, w * eh * 0.10 - 0.012))
        morph("happy", lambda u, w: (u * ew * 1.22, w * eh * 0.30 + eh * 0.62 * (1 - u * u) - eh * 0.22))
        morph("concern", lambda u, w, s=side: (u * ew, w * eh * 0.66 - 0.42 * s * u * ew - 0.008))
        morph("focus", lambda u, w: (u * ew * 1.15, w * eh * 0.36))
        morph("wide", lambda u, w: (u * ew * 1.20, w * eh * 1.17))

        # amber cheek light, hidden inside the head until the `cheeks` shape key brings it out
        ccx, ccz = 0.197 * side, 0.640
        v, f, _ = decal(ccx, ccz, 0.036, 0.017, 2.0, 0.019, *head, rings=4, segs=24, depth=0.006)
        ids = m.add([p + Vector((0, 0.06, 0)) for p in v], f, "amber", "Head")
        m.morphs.setdefault("cheeks", {}).update(dict(zip(ids, v)))

    # ear pucks
    for side in (1, -1):
        x = 0.326 * side
        m.add(*superellipsoid((x, 0, 0.745), (0.052, 0.104, 0.104), 3.2, rings=18, segs=36), "pearl", "Head")
        m.add(*torus((x + 0.047 * side, 0, 0.745), (1, 0, 0), 0.066, 0.011, segs=36, sides=8), "blue", "Head")
        m.add(*superellipsoid((x + 0.046 * side, 0, 0.745), (0.016, 0.036, 0.036), 2.0, rings=10, segs=24),
              "graphite", "Head")

    # baton antenna
    m.add(*superellipsoid((0, 0, 0.999), (0.052, 0.052, 0.022), 2.2, rings=10, segs=28), "graphite", "Head")
    m.add(*capsule((0, 0, 1.005), (0, 0, 1.105), 0.013, segs=14), "graphite", "Antenna")
    tilt = math.radians(38)
    mid, half = Vector((0, 0, 1.150)), Vector((math.sin(tilt), 0, math.cos(tilt))) * 0.050
    m.add(*capsule(mid - half, mid + half, 0.034, segs=24, cap=8), "cyan_glow", "Antenna")

    # torso, core
    m.add(*superellipsoid(*torso, rings=30, segs=52), "pearl", "Chest")
    v, f, _ = decal(0, 0.350, 0.054, 0.054, 2.0, 0.012, *torso, rings=8, segs=48)
    m.add(v, f, "cyan_glow", "Chest")
    v, f, _ = decal(0, 0.350, 0.084, 0.084, 2.0, 0.011, *torso, rings=4, segs=48, hole=0.80, depth=0.006)
    m.add(v, f, "blue", "Chest")
    v, f, _ = decal(0, 0.350, 0.069, 0.069, 2.0, 0.008, *torso, rings=4, segs=48, hole=0.76, depth=0.005)
    m.add(v, f, "navy", "Chest")

    # neck and pelvis
    m.add(*capsule((0, 0, 0.470), (0, 0, 0.505), 0.066, segs=28), "graphite", "Neck")
    m.add(*superellipsoid((0, 0, 0.205), (0.128, 0.104, 0.064), 2.3, rings=16, segs=36), "graphite", "Hips")

    for side, s in ((1, "L"), (-1, "R")):
        sh, el, wr = Vector((0.194 * side, 0, 0.415)), Vector((0.252 * side, 0, 0.308)), Vector((0.291 * side, -0.006, 0.212))
        m.add(*superellipsoid(sh, (0.051,) * 3, 2.0, rings=12, segs=24), "graphite", f"Arm_{s}")
        m.add(*capsule(sh.lerp(el, 0.28), sh.lerp(el, 0.80), 0.044), "pearl", f"Arm_{s}")
        m.add(*superellipsoid(el, (0.038,) * 3, 2.0, rings=12, segs=20), "graphite", f"Forearm_{s}")
        m.add(*capsule(el.lerp(wr, 0.26), el.lerp(wr, 0.78), 0.047), "pearl", f"Forearm_{s}")
        m.add(*torus(el.lerp(wr, 0.83), (wr - el), 0.039, 0.010, segs=28, sides=8), "blue", f"Forearm_{s}")
        hand = wr + (wr - el).normalized() * 0.040
        m.add(*superellipsoid(hand, (0.052, 0.046, 0.057), 2.2, rings=16, segs=28), "graphite", f"Hand_{s}")
        m.add(*capsule(hand + Vector((-0.030 * side, -0.030, 0.014)), hand + Vector((-0.044 * side, -0.050, -0.012)),
                       0.019, segs=12, cap=4), "graphite", f"Hand_{s}")

        hip, knee, ank = Vector((0.092 * side, 0, 0.190)), Vector((0.098 * side, 0, 0.128)), Vector((0.101 * side, 0, 0.072))
        m.add(*capsule(hip, hip.lerp(knee, 0.85), 0.049), "pearl", f"Leg_{s}")
        m.add(*superellipsoid(knee, (0.043,) * 3, 2.0, rings=12, segs=20), "graphite", f"Shin_{s}")
        m.add(*capsule(knee.lerp(ank, 0.25), ank, 0.049), "pearl", f"Shin_{s}")
        m.add(*superellipsoid((0.103 * side, -0.026, 0.050), (0.074, 0.108, 0.050), 2.6, rings=20, segs=36),
              "pearl", f"Foot_{s}")
        m.add(*superellipsoid((0.103 * side, -0.026, 0.017), (0.078, 0.113, 0.017), 2.8, rings=10, segs=36),
              "blue", f"Foot_{s}")
    return m


BONES = {  # name: (parent, head, tail)
    "Root": (None, (0, 0, 0), (0, 0, 0.10)),
    "Hips": ("Root", (0, 0, 0.190), (0, 0, 0.245)),
    "Spine": ("Hips", (0, 0, 0.245), (0, 0, 0.315)),
    "Chest": ("Spine", (0, 0, 0.315), (0, 0, 0.470)),
    "Neck": ("Chest", (0, 0, 0.470), (0, 0, 0.510)),
    "Head": ("Neck", (0, 0, 0.510), (0, 0, 0.990)),
    "Eye_L": ("Head", (0.112, -0.26, 0.748), (0.112, -0.26, 0.800)),
    "Eye_R": ("Head", (-0.112, -0.26, 0.748), (-0.112, -0.26, 0.800)),
    "Antenna": ("Head", (0, 0, 1.005), (0, 0, 1.150)),
}
for _side, _s in ((1, "L"), (-1, "R")):
    BONES[f"Arm_{_s}"] = ("Chest", (0.194 * _side, 0, 0.415), (0.252 * _side, 0, 0.308))
    BONES[f"Forearm_{_s}"] = (f"Arm_{_s}", (0.252 * _side, 0, 0.308), (0.291 * _side, -0.006, 0.212))
    BONES[f"Hand_{_s}"] = (f"Forearm_{_s}", (0.291 * _side, -0.006, 0.212), (0.310 * _side, -0.010, 0.130))
    BONES[f"Leg_{_s}"] = ("Hips", (0.092 * _side, 0, 0.190), (0.098 * _side, 0, 0.128))
    BONES[f"Shin_{_s}"] = (f"Leg_{_s}", (0.098 * _side, 0, 0.128), (0.101 * _side, 0, 0.072))
    BONES[f"Foot_{_s}"] = (f"Shin_{_s}", (0.101 * _side, 0, 0.072), (0.103 * _side, -0.10, 0.040))


def srgb_to_linear(hex_color: str):
    out = []
    for i in (0, 2, 4):
        c = int(hex_color[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def make_materials():
    made = []
    for name, (color, rough, metal, glow) in MATERIALS.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = srgb_to_linear(color)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if glow:
            bsdf.inputs["Emission Color"].default_value = srgb_to_linear(color)
            bsdf.inputs["Emission Strength"].default_value = glow
        made.append(mat)
    return made


def make_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = build_mesh()
    mesh = bpy.data.meshes.new("RelayCompanion")
    mesh.from_pydata([tuple(v) for v in m.verts], [], m.faces)
    for mat in make_materials():
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", m.face_mat)
    mesh.polygons.foreach_set("use_smooth", [True] * len(m.faces))
    mesh.update()

    # consistent outward normals on every part
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("RelayCompanion", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    obj.shape_key_add(name="Basis", from_mix=False)
    for name, moved in m.morphs.items():
        key = obj.shape_key_add(name=name, from_mix=False)
        for i, co in moved.items():
            key.data[i].co = co

    arm_data = bpy.data.armatures.new("RelayRig")
    arm = bpy.data.objects.new("RelayRig", arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (parent, head, tail) in BONES.items():
        bone = arm_data.edit_bones.new(name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = arm_data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")

    groups = {}
    for i, bone in enumerate(m.bone):
        groups.setdefault(bone, []).append(i)
    for bone, ids in groups.items():
        obj.vertex_groups.new(name=bone).add(ids, 1.0, "REPLACE")
    obj.parent = arm
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj, arm


def open_patches_face_front(obj):
    """recalc_face_normals cannot tell the front of an open plate: make those face -Y."""
    mesh = obj.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    seen, flip = set(), []
    for start in bm.faces:
        if start.index in seen:
            continue
        island, stack, is_open = [], [start], False
        seen.add(start.index)
        while stack:
            face = stack.pop()
            island.append(face)
            for edge in face.edges:
                if len(edge.link_faces) == 1:
                    is_open = True
                for nb in edge.link_faces:
                    if nb.index not in seen:
                        seen.add(nb.index)
                        stack.append(nb)
        if is_open and sum(f.normal.y * f.calc_area() for f in island) > 0:
            flip += island
    bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(mesh)
    bm.free()


def export_glb(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True, export_apply=False,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_optimize_animation_size=True, export_morph=True, export_morph_normal=False,
        export_morph_animation=False, export_skins=True, export_texcoords=False, export_cameras=False,
        export_lights=False, export_extras=False,
    )


def read_glb_json(path: Path) -> dict:
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + size])


def write_manifest(glb: Path, path: Path):
    doc = read_glb_json(glb)
    clips = []
    for anim in doc.get("animations", []):
        end = max(doc["accessors"][s["input"]]["max"][0] for s in anim["samplers"])
        spec = generate_animations.CLIPS[anim["name"]]
        clips.append({"name": anim["name"], "duration": round(end, 3), "loop": spec["loop"], "face": spec["face"]})
    prims = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    manifest = {
        "schema": 1,
        "model": "../models/relay_companion.glb",
        "triangles": sum(doc["accessors"][p["indices"]]["count"] // 3 for p in prims),
        "materials": [mat["name"] for mat in doc.get("materials", [])],
        "joints": [doc["nodes"][j]["name"] for j in doc["skins"][0]["joints"]],
        "morphTargets": doc["meshes"][0].get("extras", {}).get("targetNames", []),
        "clips": sorted(clips, key=lambda c: c["name"]),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"GLB {glb.stat().st_size / 1024:.0f} KB, {manifest['triangles']} triangles, {len(clips)} clips")


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.60, 0.70, 1)
    bg.inputs[1].default_value = 0.55
    scene.world = world
    for name, loc, energy, size in (("key", (-1.6, -2.2, 2.4), 90, 1.6), ("fill", (2.2, -1.6, 1.2), 35, 2.0),
                                    ("rim", (0.8, 2.2, 2.0), 110, 1.2)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size = energy, size
        ob = bpy.data.objects.new(name, light)
        ob.location = loc
        ob.rotation_euler = (Vector((0, 0, 0.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(ob)
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    cam.data.lens = 65
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam


def shot(scene, cam, path: Path, size: int, yaw: float, action=None, frame=0, keys=None):
    arm, obj = bpy.data.objects["RelayRig"], bpy.data.objects["RelayCompanion"]
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions[action] if action else None
    if action:
        slots = arm.animation_data.action.slots
        if len(slots):
            arm.animation_data.action_slot = slots[0]
    else:
        for bone in arm.pose.bones:
            bone.matrix_basis.identity()
    for key in obj.data.shape_keys.key_blocks:
        key.value = (keys or {}).get(key.name, 0.0)
    scene.frame_set(frame)
    target, dist = Vector((0, 0, 0.61)), 3.05
    a = math.radians(yaw)
    cam.location = target + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0.32))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    obj, arm = make_scene()
    open_patches_face_front(obj)
    generate_animations.build(arm)

    blend = ASSETS / "source" / "relay_companion.blend"
    blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)

    glb = ASSETS / "models" / "relay_companion.glb"
    export_glb(glb)
    write_manifest(glb, ASSETS / "animations" / "animation_manifest.json")

    scene, cam = setup_render()
    shot(scene, cam, ASSETS / "models" / "relay_companion_preview.png", 640, -24, "idle", 0)
    if "--shots" in argv:
        out = Path(argv[argv.index("--shots") + 1]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        scene.cycles.samples = 12
        shots = [("front", 0, None, 0, {}), ("side", -70, None, 0, {}), ("small", -20, "idle", 0, {}),
                 ("wave", -15, "wave", 30, {"happy": 1, "cheeks": 1}), ("think", -15, "thinking", 45, {"focus": 1}),
                 ("celebrate", -15, "celebrate", 22, {"happy": 1, "cheeks": 1}),
                 ("concern", -15, "concern", 30, {"concern": 1}), ("sleep", -15, "sleep", 60, {"blink": 1}),
                 ("handoff", -35, "handoff", 36, {"wide": 1})]
        for name, yaw, action, frame, keys in shots:
            shot(scene, cam, out / f"{name}.png", 256, yaw, action, frame, keys)


if __name__ == "__main__":
    main()
