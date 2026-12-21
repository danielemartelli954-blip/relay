import "./preview.css";
/** Standalone 3D viewer: the same GLB and the same runtime as the desktop pet. */
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { Character } from "./pet/character.ts";
import type { Clip } from "./pet/machine.ts";

const canvas = document.querySelector<HTMLCanvasElement>("#view")!;
const status = document.querySelector("#status")!;
try {
  const pet = new Character(canvas);
  await pet.load();
  pet.setQuality("high");
  const controls = new OrbitControls(pet.camera, canvas);
  controls.target.set(0, 0.66, 0);
  controls.minDistance = 1.6;
  controls.maxDistance = 7;
  controls.update();
  controls.saveState();
  const box = document.querySelector("#clips")!;
  for (const name of Object.keys(pet.durations).sort()) {
    const b = document.createElement("button");
    b.textContent = name.replace("_", " ");
    b.dataset.clip = name;
    b.onclick = () => { pet.playing = pet.playing === name ? null : pet.playing; pet.play(name as Clip); };
    box.append(b);
  }
  pet.onFrame = () => {
    for (const b of box.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.clip === pet.playing));
    status.textContent = `${pet.playing} · ${pet.renderer.info.render.triangles.toLocaleString()} triangles · ${pet.renderer.info.render.calls} draw calls`;
  };
  addEventListener("resize", () => pet.resize());
  addEventListener("pointermove", (e) => {
    pet.gaze.x = (e.clientX / innerWidth) * 2 - 1;
    pet.gaze.y = 1 - (e.clientY / innerHeight) * 2;
  });
  document.querySelector<HTMLButtonElement>("#reset")!.onclick = () => controls.reset();
  document.querySelector<HTMLButtonElement>("#bg")!.onclick = () => document.body.classList.toggle("light");
  document.querySelector<HTMLInputElement>("#light")!.oninput = (e) => pet.setLight(+(e.target as HTMLInputElement).value);
  pet.start();
  Object.assign(window, { pet });
} catch (error) {
  status.textContent = "3D is not available here: " + String(error);
}
