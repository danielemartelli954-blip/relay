/** The real-time 3D character: GLB + AnimationMixer, plus face, gaze and blink layers. */
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import manifest from "../../../assets/companion/animations/animation_manifest.json";
import type { Clip } from "./machine.ts";

export type Quality = "low" | "balanced" | "high";
const RATES: Record<Quality, { active: number; calm: number; dpr: number }> = {
  low: { active: 24, calm: 12, dpr: 1 },
  balanced: { active: 30, calm: 20, dpr: 1.5 },
  high: { active: 60, calm: 30, dpr: 2 },
};
const CALM: Clip[] = ["idle", "idle_breathing", "sleep", "waiting"];
const FACE = Object.fromEntries(manifest.clips.map((c) => [c.name, c.face as Record<string, number>]));
const LOOPS = new Set(manifest.clips.filter((c) => c.loop).map((c) => c.name));

export class Character {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(26, 1, 0.1, 20);
  readonly renderer: THREE.WebGLRenderer;
  readonly durations: Record<string, number> = {};
  playing: Clip | null = null;
  /** Where to look, each in -1..1 (x right, y up). */
  gaze = { x: 0, y: 0 };
  intensity = 1;
  paused = false;
  frames = 0;
  onFrame: (now: number) => void = () => {};
  private mixer!: THREE.AnimationMixer;
  private actions = new Map<Clip, THREE.AnimationAction>();
  private bones: Record<string, THREE.Object3D> = {};
  private restored: [THREE.Object3D, THREE.Quaternion, THREE.Vector3][] = [];
  private faces: THREE.Mesh[] = [];
  private face: Record<string, number> = {};
  private look = { x: 0, y: 0 };
  private nextBlink = 2;
  private blinkAt = -1;
  private last = 0;
  private quality: Quality = "balanced";
  private key = new THREE.DirectionalLight(0xffffff, 2.2);

  constructor(canvas: HTMLCanvasElement) {
    // preserveDrawingBuffer: the desktop window reads the alpha under the cursor for hit testing
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, preserveDrawingBuffer: true,
      powerPreference: "low-power" });
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    pmrem.dispose();
    this.key.position.set(-2, 3, 3);
    const rim = new THREE.DirectionalLight(0x9fd8ff, 1.6);
    rim.position.set(1.5, 2.5, -3);
    this.scene.add(this.key, rim);
    this.camera.position.set(0, 0.92, 3.45);
    this.camera.lookAt(0, 0.68, 0);
  }

  async load(url = "relay_companion.glb") {
    const gltf = await new GLTFLoader().loadAsync(url);
    this.scene.add(gltf.scene);
    gltf.scene.traverse((o) => {
      if ((o as THREE.Bone).isBone) this.bones[o.name] = o;
      const mesh = o as THREE.Mesh;
      if (mesh.isMesh) {
        mesh.frustumCulled = false;
        if (mesh.morphTargetDictionary) this.faces.push(mesh);
      }
    });
    this.mixer = new THREE.AnimationMixer(gltf.scene);
    for (const clip of gltf.animations) {
      const action = this.mixer.clipAction(clip);
      const name = clip.name as Clip;
      if (!LOOPS.has(name)) { action.setLoop(THREE.LoopOnce, 1); action.clampWhenFinished = true; }
      this.actions.set(name, action);
      this.durations[name] = clip.duration;
    }
    this.play("idle");
  }

  play(clip: Clip) {
    if (clip === this.playing) return;
    const next = this.actions.get(clip);
    if (!next) throw new Error("unknown clip " + clip);
    const previous = this.playing ? this.actions.get(this.playing) : null;
    next.reset().setEffectiveWeight(1).play();
    if (previous) previous.crossFadeTo(next, 0.32, false);
    this.playing = clip;
  }

  setQuality(q: Quality) {
    this.quality = q;
    this.resize();
  }

  setLight(intensity: number) { this.key.intensity = intensity; }

  resize() {
    const el = this.renderer.domElement;
    const w = el.clientWidth || 1, h = el.clientHeight || 1;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, RATES[this.quality].dpr));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  /** Whether the character is drawn at this CSS pixel of the canvas. */
  hit(x: number, y: number): boolean {
    const gl = this.renderer.getContext();
    const r = this.renderer.getPixelRatio(), el = this.renderer.domElement;
    if (x < 0 || y < 0 || x >= el.clientWidth || y >= el.clientHeight) return false;
    const px = new Uint8Array(4);
    gl.readPixels(Math.floor(x * r), Math.floor((el.clientHeight - y) * r) - 1, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
    return px[3] > 40;
  }

  start() {
    this.renderer.setAnimationLoop((ms: number) => {
      if (document.hidden) return;
      const now = ms / 1000;
      const rate = RATES[this.quality];
      const calm = this.playing !== null && CALM.includes(this.playing);
      if (now - this.last < 1 / (calm ? rate.calm : rate.active) - 0.002) return;
      const dt = Math.min(now - this.last, 0.1);
      this.last = now;
      this.onFrame(now);
      this.update(now, this.paused ? 0 : dt);
      this.renderer.render(this.scene, this.camera);
      this.frames++;
    });
  }

  private update(now: number, dt: number) {
    // take last frame's procedural offsets off before the mixer writes the clip pose
    for (const [bone, q, p] of this.restored) { bone.quaternion.copy(q); bone.position.copy(p); }
    this.restored = [];
    this.mixer.update(dt);

    const k = 1 - Math.exp(-dt * 7);
    this.look.x += (this.gaze.x - this.look.x) * k;
    this.look.y += (this.gaze.y - this.look.y) * k;
    const asleep = this.playing === "sleep";
    const free = asleep ? 0 : this.intensity;
    const head = this.bones.Head, antenna = this.bones.Antenna;
    for (const b of [head, antenna]) this.restored.push([b, b.quaternion.clone(), b.position.clone()]);
    const e = new THREE.Euler(
      (-this.look.y * 0.20 + Math.sin(now * 0.53) * 0.015) * free,
      (this.look.x * 0.34 + Math.sin(now * 0.31) * 0.02) * free, 0, "YXZ");
    head.quaternion.multiply(new THREE.Quaternion().setFromEuler(e));
    antenna.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(
      Math.sin(now * 1.7) * 0.04 * free, 0, (Math.sin(now * 1.13) * 0.06 - this.look.x * 0.12) * free)));

    for (const [name, sign] of [["Eye_L", 1], ["Eye_R", -1]] as const) {
      const eye = this.bones[name];
      eye.userData.rest ??= eye.position.clone();
      const rest = eye.userData.rest as THREE.Vector3;
      eye.position.set(rest.x + this.look.x * 0.017 * free, rest.y + this.look.y * 0.014 * free,
        rest.z - Math.abs(this.look.x) * 0.004 * sign * Math.sign(this.look.x));
    }

    if (now > this.nextBlink && !asleep) {
      this.blinkAt = now;
      // irregular, sometimes a quick double blink
      this.nextBlink = now + (Math.random() < 0.15 ? 0.32 : 2.2 + Math.random() * 4.2);
    }
    const phase = (now - this.blinkAt) / 0.17;
    const blink = phase >= 0 && phase <= 1 ? Math.sin(phase * Math.PI) : 0;
    const target = (this.playing && FACE[this.playing]) || {};
    for (const mesh of this.faces) {
      const dict = mesh.morphTargetDictionary!, inf = mesh.morphTargetInfluences!;
      for (const [name, i] of Object.entries(dict)) {
        this.face[name] = (this.face[name] ?? 0) + ((target[name] ?? 0) - (this.face[name] ?? 0)) * (1 - Math.exp(-dt * 10));
        inf[i] = name === "blink" ? Math.max(this.face[name], blink) : this.face[name] * (1 - blink);
        if (name === "cheeks") inf[i] = this.face[name];
      }
    }
  }
}
