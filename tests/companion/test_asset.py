"""The committed GLB is what the companion promises: rig, clips, morph targets, budget. Stdlib only."""
import json
import struct
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "companion"
GLB = ASSETS / "models" / "relay_companion.glb"

CLIPS = {"idle", "idle_breathing", "look_around", "happy", "wave", "thinking", "working", "waiting", "curious",
         "attention", "concern", "celebrate", "sleep", "wake", "jump", "walk", "run", "drag", "landing", "handoff", "scan"}
JOINTS = {"Root", "Hips", "Spine", "Chest", "Neck", "Head", "Eye_L", "Eye_R", "Antenna",
          *(f"{b}_{s}" for b in ("Arm", "Forearm", "Hand", "Leg", "Shin", "Foot") for s in "LR")}


@pytest.fixture(scope="module")
def doc():
    data = GLB.read_bytes()
    assert data[:4] == b"glTF" and struct.unpack_from("<I", data, 8)[0] == len(data)
    return json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])


def test_rig(doc):
    assert len(doc["skins"]) == 1
    assert {doc["nodes"][j]["name"] for j in doc["skins"][0]["joints"]} == JOINTS


def test_clips(doc):
    assert {a["name"] for a in doc["animations"]} == CLIPS
    for anim in doc["animations"]:
        assert anim["channels"] and anim["samplers"]


def test_budget(doc):
    prims = [p for m in doc["meshes"] for p in m["primitives"]]
    assert 10_000 <= sum(doc["accessors"][p["indices"]]["count"] // 3 for p in prims) <= 30_000
    assert len(prims) <= 6 and len(doc["materials"]) <= 6  # draw calls
    assert "images" not in doc  # no textures to go missing
    assert GLB.stat().st_size < 2_500_000


def test_face_shape_keys(doc):
    names = set(doc["meshes"][0]["extras"]["targetNames"])
    assert names == {"blink", "happy", "concern", "focus", "wide", "cheeks"}


def test_scale(doc):
    boxes = [doc["accessors"][p["attributes"]["POSITION"]] for m in doc["meshes"] for p in m["primitives"]]
    height = max(b["max"][1] for b in boxes) - min(b["min"][1] for b in boxes)  # glTF is +Y up
    assert 1.1 < height < 1.35


def test_manifest_matches_the_model(doc):
    manifest = json.loads((ASSETS / "animations" / "animation_manifest.json").read_text(encoding="utf-8"))
    assert {c["name"] for c in manifest["clips"]} == {a["name"] for a in doc["animations"]}
