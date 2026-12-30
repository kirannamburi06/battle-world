import { skyline } from "./skyline";
import { sampleTick, turnTowards } from "./motion";
import * as T from "three";
import { toScene, toGrid, type Grid, type Position } from "./coordinates";
import { Atlas, buildIsland } from "./island";
export function mountWorld(
  host: HTMLDivElement,
  colors: string[],
  atlas: Atlas,
) {
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(44, 1.6, 0.035, 130);
  const renderer = new T.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(1.5, devicePixelRatio));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.type = T.PCFShadowMap;
  host.append(renderer.domElement);
  const sky = new T.Color();
  scene.background = sky;
  const fog = new T.FogExp2(0xb8d8f5, 0.043);
  scene.fog = fog;
  const ambient = new T.HemisphereLight(0xffeacd, 0x827597, 1.65);
  const sun = new T.DirectionalLight(0xffe1a8, 2.35);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -11,
    right: 11,
    top: 11,
    bottom: -11,
    near: 0.2,
    far: 60,
  });
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.normalBias = 0.01;
  sun.shadow.camera.updateProjectionMatrix();
  scene.add(sun, sun.target, ambient);
  const { land, flames, box, rock } = buildIsland(atlas, scene);
  const drift = skyline(scene, atlas);
  const height = (x: number, z: number) => atlas.ground(x, z);
  let phase = 0;
  function daylight(minutes: number) {
    phase = ((minutes % 1440) / 720) * Math.PI - Math.PI / 2;
    const light = T.MathUtils.clamp(Math.sin(phase) * 2 + 0.14, 0, 1);
    sky.setHex(0x182541).lerp(new T.Color(0xe6bea4), light);
    if (light > 0 && light < 1)
      sky.lerp(new T.Color(0xffad70), Math.sin(light * Math.PI) * 0.56);
    fog.color.copy(sky);
    ambient.color.setHex(0x7594eb).lerp(new T.Color(0xfff6e5), light);
    ambient.intensity = 1.03 + light * 0.21;
    sun.intensity = 0.49 + light * 3.35;
    sun.color.setHex(0x91b9ff).lerp(new T.Color(0xffdb9c), light);
  }
  const agents = colors.map((color, i) => {
    const body = new T.Group();
    const part = (
      x: number,
      y: number,
      z: number,
      w: number,
      h: number,
      d: number,
      tint: string,
      geo: T.BufferGeometry = box,
    ) => {
      const m = new T.Mesh(
        geo,
        new T.MeshLambertMaterial({ color: tint, flatShading: true }),
      );
      m.position.set(x, y, z);
      m.scale.set(w, h, d);
      m.castShadow = true;
      body.add(m);
      return m;
    };
    const skin = [
      "#c88756",
      "#ad6845",
      "#edb980",
      "#955337",
      "#df925a",
      "#c5824c",
    ][i];
    part(0, 1.2, 0, 0.86, 0.96, 0.57, color);
    part(0, 1.25, -0.39, 0.8, 0.78, 0.4, "#51382a");
    part(0, 1.22, -0.59, 0.68, 0.44, 0.14, "#895738");
    for (const sign of [-1, 1]) {
      part(sign * 0.298, 1.29, 0.294, 0.085, 0.77, 0.04, "#432f23");
      part(sign * 0.22, 0.122, 0.05, 0.364, 0.24, 0.59, "#201f1e");
    }
    part(0, 1.99, 0, 0.86, 0.9, 0.82, skin, rock);
    part(
      0,
      2.29,
      -0.05,
      0.93,
      0.55,
      0.88,
      ["#492e25", "#302123", "#ddd0bc", "#291f26", "#a04127", "#63482f"][i],
      rock,
    );
    const legs = [];
    for (const s of [-1, 1]) {
      part(s * 0.51, 1.24, 0, 0.25, 0.7, 0.48, color);
      part(s * 0.51, 0.83, 0, 0.23, 0.25, 0.33, skin);
      part(s * 0.16, 2, 0.375, 0.08, 0.1, 0.08, "#281c21");
      const leg = part(s * 0.22, 0.44, 0, 0.33, 0.86, 0.42, "#293143");
      legs.push(leg);
    }
    const ring = new T.Mesh(
      new T.RingGeometry(0.88, 0.98, 32),
      new T.MeshBasicMaterial({ color: 0xffed97, side: T.DoubleSide }),
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.12;
    body.add(ring);
    scene.add(body);
    body.scale.setScalar(0.222);
    body.visible = false;
    return { body, ring, legs };
  });
  let selected = 0,
    angle = 0,
    zoom = 1,
    pan = [0, 0],
    running = true,
    duration = 1000,
    following = false,
    lastTick = -1,
    start = 0,
    frame = 0;
  let shadowTime = -1000;
  let tracks: Position[][] = [];
  const ray = new T.Raycaster();
  const pin = new T.Mesh(
    new T.RingGeometry(0.093, 0.131, 24),
    new T.MeshBasicMaterial({
      color: 0xffdc69,
      side: T.DoubleSide,
      depthTest: false,
      transparent: true,
    }),
  );
  pin.rotation.x = -Math.PI / 2;
  pin.visible = false;
  pin.renderOrder = 5;
  scene.add(pin);
  const observer = new ResizeObserver(() =>
    renderer.setSize(host.clientWidth, host.clientHeight, false),
  );
  observer.observe(host);
  const pos = new T.Vector3();
  let last = -100;
  function draw(now: number) {
    frame = requestAnimationFrame(draw);
    if (now - last < 31) return;
    if (running) drift(Math.min(100, now - last));
    const elapsed = Math.min(100, now - last) / 1000;
    last = now;
    const progress = Math.min(1, Math.max(0, (now - start) / duration));
    const samples = tracks.map((track) => sampleTick(track, progress));
    const focus =
      following && samples[selected]
        ? toScene(samples[selected], atlas.meta.world)
        : null;
    const cx = focus?.x ?? pan[0],
      cz = focus?.z ?? pan[1];
    const ground = height(cx, cz);
    const range = 7.85 / zoom;
    const xEye = cx + Math.sin(angle) * range,
      zEye = cz + Math.cos(angle) * range;
    camera.position.set(
      xEye,
      Math.max(ground + 3.49 / zoom, height(xEye, zEye) + 1.2),
      zEye,
    );
    camera.lookAt(cx, ground + 0.655 / zoom, cz);
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    sun.target.position.set(cx, 0, cz);
    sun.position.set(
      cx - Math.cos(phase) * 19,
      6 + Math.max(0, Math.sin(phase)) * 15,
      cz - 9,
    );
    fog.density = 0.031 * Math.min(1, zoom);
    const glare =
      Math.max(0, Math.cos(angle)) *
      Math.max(0, Math.cos(phase)) *
      Math.max(0, Math.min(1, Math.sin(phase) * 4));
    host.style.setProperty("--glare", glare.toFixed(2));
    const cutoff = 32 / Math.min(1, zoom);
    for (const patch of land) {
      const center = patch.geometry.boundingSphere!.center;
      patch.visible = Math.hypot(center.x - cx, center.z - cz) < cutoff;
    }
    const labels = host.parentElement!.querySelectorAll<HTMLElement>(".marker");
    samples.forEach((point, i) => {
      const { body, legs, ring } = agents[i];
      const { x, z } = toScene(point, atlas.meta.world);
      const track = tracks[i];
      const stride =
        track.length > 1 ? Math.sin(progress * Math.PI * 2) * 0.35 : 0;
      body.visible = true;
      body.position.set(x, height(x, z) + Math.abs(stride) * 0.03, z);
      if (track.length > 1) {
        const a = sampleTick(track, Math.max(0, progress - 0.03));
        const b = sampleTick(track, Math.min(1, progress + 0.03));
        if (b.x !== a.x || b.y !== a.y)
          body.userData.heading = Math.atan2(b.x - a.x, b.y - a.y);
      }
      body.rotation.y = turnTowards(
        body.rotation.y,
        body.userData.heading,
        elapsed,
      );
      legs[0].rotation.x = stride;
      legs[1].rotation.x = -stride;
      ring.visible = i === selected && !host.closest(".cinema");
      pos.copy(body.position);
      pos.y += 0.57;
      pos.project(camera);
      const el = labels[i];
      if (el) {
        el.style.display = pos.z > 1 || pos.z < 0 ? "none" : "";
        el.style.left = (pos.x + 1) * 50 + "%";
        el.style.top = (1 - pos.y) * 50 + "%";
      }
    });
    if (running)
      for (const fire of flames)
        fire.scale.y = 0.97 + 0.13 * Math.sin(now * 0.02);
    if (now - shadowTime > 160) {
      renderer.shadowMap.needsUpdate = true;
      shadowTime = now;
    }
    renderer.render(scene, camera);
  }
  frame = requestAnimationFrame(draw);
  return {
    clearPin() {
      pin.visible = false;
    },
    inspect(
      clientX: number,
      clientY: number,
      grid: Grid,
    ): Position | "outside" {
      const rect = host.getBoundingClientRect();
      ray.setFromCamera(
        new T.Vector2(
          (2 * (clientX - rect.left)) / rect.width - 1,
          1 - (2 * (clientY - rect.top)) / rect.height,
        ),
        camera,
      );
      const hit = ray.intersectObjects(
        land.filter((p) => p.visible),
        false,
      )[0];
      pin.visible = false;
      if (!hit) return "outside";
      const p = toGrid(hit.point.x, hit.point.z, grid);
      if (!p) return "outside";
      const center = toScene(p, grid);
      pin.position.set(center.x, hit.point.y + 0.04, center.z);
      pin.visible = true;
      return p;
    },
    update(data: {
      world: Grid;
      agents: (Position & { motion: Position[] })[];
      running: boolean;
      speed: number;
      minutes: number;
      tick: number;
    }) {
      daylight(data.minutes);
      running = data.running;
      // Acknowledging a speed or destination command must not replay a tick.
      if (data.tick === lastTick) return;
      const reset = data.tick === 0 || lastTick < 0;
      tracks = data.agents.map((agent, i) => {
        const current = { x: agent.x, y: agent.y };
        if (reset) {
          const body = agents[i].body;
          body.rotation.y = body.userData.heading = i % 2 ? 2.45 : -2.35;
          return [current];
        }
        const previous = tracks[i].at(-1)!;
        return [previous, ...agent.motion];
      });
      duration = data.running ? 1000 / data.speed : 200;
      lastTick = data.tick;
      start = performance.now();
    },
    view(i: number, z: number, p: number[], yaw: number, follow: boolean) {
      following = follow;
      selected = i;
      zoom = z;
      pan = p;
      angle = yaw;
    },
    destroy() {
      cancelAnimationFrame(frame);
      observer.disconnect();
      scene.traverse((o) => {
        if (o instanceof T.Mesh) {
          o.geometry.dispose();
          o.material.dispose();
          if (o instanceof T.InstancedMesh) o.dispose();
        }
      });
      sun.shadow.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
