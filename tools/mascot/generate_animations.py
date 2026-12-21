"""Body animation clips for the Relay Companion rig. Imported by generate_character.py.

Poses are written in armature axes (the character faces -Y, its left is +X, up is +Z), in degrees:
  +X rotation leans forward / swings a hanging limb back
  +Y rotation raises the right arm sideways (use -Y for the left)
  +Z rotation turns toward the character's left
Every clip keys every body bone, so any two clips cross-fade cleanly. The eye bones are never keyed:
gaze belongs to the runtime.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Euler, Quaternion, Vector

FPS = 30
TAU = math.tau


def wave01(t: float) -> float:
    """0 -> 1 -> 0 over t in 0..1, smooth at both ends."""
    return 0.5 - 0.5 * math.cos(TAU * t)


def smooth(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def hold(t: float, rise: float = 0.22, fall: float = 0.78) -> float:
    """Eases from 0 to 1 by `rise`, holds, eases back to 0 from `fall`."""
    return smooth(t / rise) * (1 - smooth((t - fall) / (1 - fall)))


class Pose(dict):
    def rot(self, bone: str, x=0.0, y=0.0, z=0.0):
        r = self.setdefault(bone, [0, 0, 0, 0, 0, 0])
        r[0] += x; r[1] += y; r[2] += z
        return self

    def move(self, bone: str, x=0.0, y=0.0, z=0.0):
        r = self.setdefault(bone, [0, 0, 0, 0, 0, 0])
        r[3] += x; r[4] += y; r[5] += z
        return self


def reach(p: Pose, side: str, k: float, upper, lower):
    """Aims the upper arm and the forearm along two directions, blended in by k."""
    sign = 1 if side == "L" else -1
    rest_u = Vector((0.058 * sign, 0, -0.107)).normalized()
    rest_l = Vector((0.039 * sign, -0.006, -0.096)).normalized()
    q1 = Quaternion().slerp(rest_u.rotation_difference(Vector(upper).normalized()), k)
    full1 = rest_u.rotation_difference(Vector(upper).normalized())
    q2 = Quaternion().slerp(rest_l.rotation_difference(full1.inverted() @ Vector(lower).normalized()), k)
    for bone, q in ((f"Arm_{side}", q1), (f"Forearm_{side}", q2)):
        e = q.to_euler("XYZ")
        p.rot(bone, *(math.degrees(v) for v in e))


def breathe(p: Pose, t: float, amount=1.0, cycles=1):
    s = math.sin(TAU * t * cycles)
    p.move("Hips", z=0.004 * amount * s).rot("Spine", x=1.2 * amount * s).rot("Head", x=-0.9 * amount * s)
    p.rot("Arm_L", y=-1.6 * amount * s).rot("Arm_R", y=1.6 * amount * s)


def idle(t):
    p = Pose(); breathe(p, t, 0.7)
    p.rot("Head", y=1.8 * math.sin(TAU * t)).rot("Antenna", y=4 * math.sin(TAU * t + 0.8))
    return p


def idle_breathing(t):
    p = Pose(); breathe(p, t, 1.5)
    p.rot("Antenna", x=3 * math.sin(TAU * t - 0.7))
    return p


def look_around(t):
    yaw = 34 * math.sin(TAU * t) * hold(t, 0.12, 0.88)
    p = Pose(); breathe(p, t, 0.6, 2)
    p.rot("Head", z=yaw).rot("Chest", z=yaw * 0.22).rot("Antenna", y=-yaw * 0.18)
    return p


def happy(t):
    p = Pose(); k = hold(t, 0.15, 0.82)
    b = abs(math.sin(TAU * t * 1.5)) * k
    p.move("Hips", z=0.045 * b).rot("Head", x=-7 * k, y=6 * math.sin(TAU * t) * k)
    p.rot("Arm_L", y=-32 * k).rot("Arm_R", y=32 * k).rot("Antenna", y=16 * math.sin(TAU * t * 3) * k)
    return p


def wave(t):
    p = Pose(); k = hold(t, 0.25, 0.80)
    swing = math.sin(TAU * t * 3)
    reach(p, "R", k, upper=(-0.80, -0.58, 0.10), lower=(-0.62 + 0.38 * swing, -0.55, 0.72))
    p.rot("Hand_R", y=14 * swing * k)
    p.rot("Head", y=-10 * k, x=-4 * k).rot("Chest", y=-4 * k).rot("Antenna", y=10 * swing * k)
    p.rot("Arm_L", y=-8 * k)
    return p


def thinking(t):
    p = Pose(); k = hold(t, 0.25, 0.82)
    p.rot("Head", x=7 * k, y=15 * k, z=-8 * k)
    reach(p, "R", k, upper=(-0.05, -0.93, -0.36), lower=(0.62, -0.25, 0.75))
    p.rot("Arm_L", x=-22 * k, y=10 * k).rot("Forearm_L", x=-52 * k, y=52 * k)
    p.rot("Antenna", y=(-14 + 5 * math.sin(TAU * t * 2)) * k)
    breathe(p, t, 0.5, 2)
    return p


def working(t):
    p = Pose(); tap = math.sin(TAU * t * 4)
    p.rot("Spine", x=7).rot("Head", x=12, z=4 * math.sin(TAU * t))
    p.rot("Arm_L", x=-44, y=6).rot("Forearm_L", x=-52 + 9 * tap, y=16)
    p.rot("Arm_R", x=-44, y=-6).rot("Forearm_R", x=-52 - 9 * tap, y=-16)
    p.rot("Antenna", x=7 * math.sin(TAU * t * 2))
    breathe(p, t, 0.5)
    return p


def waiting(t):
    p = Pose(); breathe(p, t, 0.8, 2)
    foot = max(0.0, math.sin(TAU * t * 4)) * wave01(t)
    p.rot("Head", x=-6, y=8 + 2.5 * math.sin(TAU * t)).rot("Foot_L", x=-22 * foot)
    p.rot("Arm_L", x=-24, y=16).rot("Forearm_L", x=-38, y=50)
    p.rot("Arm_R", x=-24, y=-16).rot("Forearm_R", x=-38, y=-50)
    p.rot("Antenna", y=9 * math.sin(TAU * t))
    return p


def curious(t):
    p = Pose(); k = hold(t, 0.22, 0.78)
    p.rot("Spine", x=11 * k).rot("Chest", x=6 * k).rot("Head", x=-6 * k, y=-19 * k)
    p.rot("Arm_L", x=18 * k, y=-12 * k).rot("Arm_R", x=18 * k, y=12 * k)
    p.rot("Antenna", x=-22 * k).move("Hips", y=-0.012 * k)
    return p


def attention(t):
    p = Pose(); k = hold(t, 0.12, 0.84)
    pulse = math.sin(TAU * t * 3)
    p.move("Hips", z=0.026 * k).rot("Spine", x=-5 * k).rot("Head", x=-9 * k)
    reach(p, "L", k, upper=(0.80, -0.58, 0.15), lower=(0.55 + 0.18 * pulse, -0.55, 0.78))
    p.rot("Arm_R", y=16 * k).rot("Antenna", y=25 * pulse * k)
    return p


def concern(t):
    p = Pose(); k = hold(t, 0.25, 0.80)
    p.rot("Spine", x=9 * k).rot("Head", x=15 * k, y=8 * math.sin(TAU * t * 1.5) * k)
    p.rot("Arm_L", x=-50 * k, y=14 * k).rot("Forearm_L", x=-72 * k, y=58 * k)
    p.rot("Arm_R", x=-50 * k, y=-14 * k).rot("Forearm_R", x=-72 * k, y=-58 * k)
    p.rot("Antenna", x=42 * k).move("Hips", z=-0.012 * k)
    return p


def jump_height(t: float) -> tuple[float, float]:
    """(height, crouch) of a jump with anticipation and recovery."""
    if t < 0.22:
        return 0.0, wave01(t / 0.22)
    if t < 0.76:
        u = (t - 0.22) / 0.54
        return 4 * u * (1 - u), 0.0
    return 0.0, 0.85 * wave01((t - 0.76) / 0.24)


def crouched(p: Pose, c: float):
    p.move("Hips", z=-0.040 * c)
    for s in "LR":
        p.rot(f"Leg_{s}", x=-34 * c).rot(f"Shin_{s}", x=68 * c).rot(f"Foot_{s}", x=-34 * c)
    p.rot("Spine", x=10 * c)


def jump(t):
    p = Pose(); h, c = jump_height(t)
    crouched(p, c)
    p.move("Root", z=0.19 * h)
    p.rot("Arm_L", y=-105 * h, x=16 * c).rot("Arm_R", y=105 * h, x=16 * c)
    p.rot("Antenna", x=26 * c - 20 * h).rot("Head", x=6 * c - 8 * h)
    return p


def celebrate(t):
    p = Pose(); h, c = jump_height((t * 2) % 1.0)
    k = hold(t, 0.10, 0.90)
    crouched(p, c * k)
    p.move("Root", z=0.14 * h)
    for side, sign in (("L", 1), ("R", -1)):
        reach(p, side, k, upper=(0.78 * sign, -0.60, 0.20 + 0.2 * h), lower=(0.60 * sign, -0.50, 0.85))
    p.rot("Head", x=-11 * k, y=9 * math.sin(TAU * t) * k).rot("Antenna", y=28 * math.sin(TAU * t * 4) * k)
    return p


def sleep(t):
    p = Pose(); s = math.sin(TAU * t)
    p.move("Hips", z=-0.030 + 0.006 * s)
    for side in "LR":
        p.rot(f"Leg_{side}", x=-26).rot(f"Shin_{side}", x=52).rot(f"Foot_{side}", x=-26)
    p.rot("Spine", x=13 + 2 * s).rot("Head", x=20 + 2.5 * s, y=15)
    p.rot("Arm_L", x=-14, y=8).rot("Arm_R", x=-14, y=-8).rot("Antenna", x=55 + 6 * s, y=12)
    return p


def wake(t):
    k = 1 - smooth(t / 0.55)
    asleep = sleep(0)
    p = Pose()
    for bone, v in asleep.items():
        p[bone] = [c * k for c in v]
    stretch = hold(smooth((t - 0.30) / 0.70), 0.45, 0.60)
    p.rot("Arm_L", y=-128 * stretch).rot("Arm_R", y=128 * stretch).rot("Head", x=-14 * stretch)
    p.rot("Spine", x=-7 * stretch).move("Hips", z=0.020 * stretch)
    return p


def gait(t, stride, knee, arm, bounce, lean, elbow):
    p = Pose()
    for side, phase in (("L", 0.0), ("R", 0.5)):
        a = TAU * (t + phase)
        p.rot(f"Leg_{side}", x=-stride * math.sin(a))
        p.rot(f"Shin_{side}", x=knee * max(0.0, math.cos(a)))
        p.rot(f"Foot_{side}", x=stride * 0.5 * math.sin(a))
        p.rot(f"Arm_{side}", x=arm * math.sin(a)).rot(f"Forearm_{side}", x=-elbow)
    p.move("Hips", z=bounce * abs(math.sin(TAU * t)))
    p.rot("Spine", x=lean).rot("Chest", z=5 * math.sin(TAU * t)).rot("Head", z=-4 * math.sin(TAU * t))
    p.rot("Antenna", x=10 * math.sin(2 * TAU * t))
    return p


def walk(t):
    return gait(t, stride=28, knee=38, arm=30, bounce=0.022, lean=4, elbow=12)


def run(t):
    return gait(t, stride=48, knee=76, arm=58, bounce=0.052, lean=16, elbow=58)


def drag(t):
    p = Pose(); s, c = math.sin(TAU * t), math.cos(TAU * t)
    p.rot("Hips", y=7 * s).rot("Head", x=-10, y=-6 * s)
    p.rot("Arm_L", x=-30, y=-96 - 9 * s).rot("Arm_R", x=-30, y=96 - 9 * s)
    p.rot("Leg_L", x=-14 + 18 * c).rot("Leg_R", x=-14 - 18 * c)
    p.rot("Shin_L", x=28 + 12 * s).rot("Shin_R", x=28 - 12 * s)
    p.rot("Antenna", y=-26 * s, x=12)
    return p


def landing(t):
    p = Pose(); c = math.sin(math.pi * min(t / 0.55, 1.0)) * (1 - 0.15 * t)
    wobble = math.sin(TAU * t * 2.5) * (1 - t) ** 2
    crouched(p, c)
    p.rot("Arm_L", y=-58 * c).rot("Arm_R", y=58 * c).rot("Head", x=12 * c)
    p.rot("Antenna", x=38 * wobble)
    return p


def handoff(t):
    p = Pose(); k = hold(t, 0.30, 0.78)
    give = hold(t, 0.48, 0.70)
    p.rot("Spine", x=(6 + 8 * give) * k).rot("Head", x=-9 * k)
    p.rot("Arm_L", x=(-62 - 22 * give) * k, y=16 * k).rot("Forearm_L", x=(-42 + 26 * give) * k, y=30 * k)
    p.rot("Arm_R", x=(-62 - 22 * give) * k, y=-16 * k).rot("Forearm_R", x=(-42 + 26 * give) * k, y=-30 * k)
    p.rot("Antenna", x=-20 * give).move("Hips", y=-0.020 * give)
    return p


def scan(t):
    p = Pose(); s = math.sin(TAU * t)
    p.rot("Head", z=21 * s, x=-3).rot("Chest", z=8 * s).rot("Antenna", y=30 * math.sin(TAU * t * 2), x=-8)
    breathe(p, t, 0.5, 2)
    return p


# name: seconds, loop, pose function, face (shape-key weights the runtime applies with the clip)
CLIPS = {
    "idle": dict(seconds=4.0, loop=True, fn=idle, face={}),
    "idle_breathing": dict(seconds=4.5, loop=True, fn=idle_breathing, face={}),
    "look_around": dict(seconds=4.2, loop=False, fn=look_around, face={}),
    "happy": dict(seconds=2.0, loop=False, fn=happy, face={"happy": 1, "cheeks": 1}),
    "wave": dict(seconds=2.4, loop=False, fn=wave, face={"happy": 1, "cheeks": 1}),
    "thinking": dict(seconds=3.6, loop=False, fn=thinking, face={"focus": 0.75}),
    "working": dict(seconds=2.4, loop=True, fn=working, face={"focus": 0.8}),
    "waiting": dict(seconds=4.0, loop=True, fn=waiting, face={"wide": 0.5}),
    "curious": dict(seconds=2.4, loop=False, fn=curious, face={"wide": 0.9}),
    "attention": dict(seconds=2.6, loop=False, fn=attention, face={"wide": 1}),
    "concern": dict(seconds=3.2, loop=False, fn=concern, face={"concern": 1}),
    "celebrate": dict(seconds=2.8, loop=False, fn=celebrate, face={"happy": 1, "cheeks": 1}),
    "sleep": dict(seconds=5.0, loop=True, fn=sleep, face={"blink": 1}),
    "wake": dict(seconds=2.6, loop=False, fn=wake, face={}),
    "jump": dict(seconds=1.4, loop=False, fn=jump, face={"wide": 0.6}),
    "walk": dict(seconds=1.0, loop=True, fn=walk, face={}),
    "run": dict(seconds=0.6, loop=True, fn=run, face={"focus": 0.4}),
    "drag": dict(seconds=1.6, loop=True, fn=drag, face={"wide": 1}),
    "landing": dict(seconds=1.1, loop=False, fn=landing, face={"happy": 0.6}),
    "handoff": dict(seconds=2.8, loop=False, fn=handoff, face={"happy": 0.7, "cheeks": 0.7}),
    "scan": dict(seconds=3.0, loop=True, fn=scan, face={"focus": 0.55}),
}


def build(arm):
    bones = [b for b in arm.pose.bones if not b.name.startswith("Eye_")]
    rest = {b.name: b.bone.matrix_local.to_quaternion() for b in bones}
    arm.animation_data_create()
    bpy.context.scene.render.fps = FPS
    for name, spec in CLIPS.items():
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        arm.animation_data.action = action
        frames = round(spec["seconds"] * FPS)
        previous: dict[str, Quaternion] = {}
        for frame in range(frames + 1):
            pose = spec["fn"](frame / frames)
            for bone in bones:
                v = pose.get(bone.name, [0] * 6)
                r = Euler([math.radians(a) for a in v[:3]], "XYZ").to_quaternion()
                q = rest[bone.name].inverted() @ r @ rest[bone.name]
                if bone.name in previous and q.dot(previous[bone.name]) < 0:
                    q.negate()
                previous[bone.name] = q.copy()
                bone.rotation_mode = "QUATERNION"
                bone.rotation_quaternion = q
                bone.keyframe_insert("rotation_quaternion", frame=frame)
                if bone.name in ("Root", "Hips"):
                    bone.location = rest[bone.name].inverted() @ Vector(v[3:])
                    bone.keyframe_insert("location", frame=frame)
    arm.animation_data.action = None
    for bone in arm.pose.bones:
        bone.matrix_basis.identity()
