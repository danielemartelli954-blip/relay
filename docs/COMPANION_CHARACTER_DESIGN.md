# Relay Companion: character design

## Concept

Relay carries work from one session to the next, so the character is a small **courier robot**: it listens with a
signal antenna, keeps what matters in the luminous core on its chest, and hands things over.

Three signature features, readable at 200 px:

1. **Baton antenna.** A short stem ending in a capsule tilted like a relay-race baton, glowing cyan. It is the
   "signal" element and the handoff metaphor in one shape.
2. **Visor face.** A wide, dark navy visor wrapping the front of a squircle head, with two tall cyan eyes.
3. **Orbit core.** A glowing disc in the chest inside a thin ring: the Relay core.

Side "ear" pucks with a blue ring complete the head silhouette (wider than tall, with two bumps).

## Proportions

Total height 1.00 unit to the top of the head (antenna adds ~0.22). Faces -Y in Blender (+Z in glTF).

| Part | Size (units) |
|---|---|
| Head | 0.64 w x 0.52 d x 0.50 h, about half the height |
| Neck | hidden graphite joint, 0.05 h |
| Torso | 0.36 w x 0.28 d x 0.30 h, bean shaped |
| Arms | two segments of ~0.11 plus a mitten hand, radius ~0.045 |
| Legs | two short segments plus a rounded boot, 0.20 total |

## Materials and colors

Six PBR materials, no image textures (nothing to download, nothing to lose).

| Material | Base color | Roughness | Metallic | Use |
|---|---|---|---|---|
| `pearl` | #EDEFF4 | 0.32 | 0.0 | head shell, torso, limbs, boots |
| `graphite` | #2E3440 | 0.50 | 0.35 | joints, neck, hands, antenna stem |
| `navy` | #0B1224 | 0.18 | 0.10 | visor |
| `cyan_glow` | #22D3EE, emissive | 0.30 | 0.0 | eyes, core, antenna baton |
| `blue` | #3B82F6 | 0.35 | 0.15 | ear rings, core ring, boot soles |
| `amber` | #F2B45A, emissive | 0.40 | 0.0 | cheek lights: the warm accent for reactions |

Colors come from `assets/branding/brand-colors.md`.

## Facial expressions

The face is geometry on the visor, animated with shape keys (glTF morph targets), driven at runtime on its own
layer so that expressions never interrupt a body clip.

| Morph target | Look | Used for |
|---|---|---|
| `blink` | eyes squash to a thin line | blinking, sleep |
| `happy` | eyes become upward arcs | wave, happy, celebrate |
| `concern` | eyes tilt, inner corners up, shorter | concern |
| `focus` | eyes narrow to horizontal bars | working, scan, thinking |
| `wide` | eyes grow | curious, attention, drag |

Gaze is separate: the `Eye_L` / `Eye_R` bones translate slightly inside the visor. Amber cheek lights are scaled at
runtime (hidden in neutral states).

## Armature

```text
Root
└── Hips
    ├── Spine
    │   └── Chest
    │       ├── Neck
    │       │   └── Head
    │       │       ├── Eye_L
    │       │       ├── Eye_R
    │       │       └── Antenna
    │       ├── Arm_L ── Forearm_L ── Hand_L
    │       └── Arm_R ── Forearm_R ── Hand_R
    ├── Leg_L ── Shin_L ── Foot_L
    └── Leg_R ── Shin_R ── Foot_R
```

It is a hard-surface robot, so skinning is rigid: every part is weighted 100% to one bone and joints are covered by
spheres. This avoids weight-painting artifacts by construction. `_L` is the character's left.

## Animation requirements

30 fps body clips on the armature, one glTF animation per clip. Looping clips start and end on the same pose.

Loops: `idle`, `idle_breathing`, `working`, `waiting`, `sleep`, `walk`, `run`, `drag`, `scan`.
One-shots: `look_around`, `happy`, `wave`, `thinking`, `curious`, `attention`, `concern`, `celebrate`, `wake`, `jump`,
`landing`, `handoff`.

`blink` and `look at cursor` are procedural layers (morph target; eye and head bones), not body clips.

## Export format

- One binary glTF: `assets/companion/models/relay_companion.glb`, +Y up, skinned mesh, morph targets, all clips.
- Editable source: `assets/companion/source/relay_companion.blend`.
- Budget: 10k to 30k triangles, no textures, 6 materials.
- Both are reproduced by `tools/mascot/generate_character.py` (which calls `generate_animations.py`).
