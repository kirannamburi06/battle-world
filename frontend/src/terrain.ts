import { sceneryFog, inSight, type Observer } from "./fog";
import { visionOverlay, type Vision } from "./vision";
import { survivor, type VisibleHealth } from "./survivor";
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

  // Finite food lives in the simulation. Reuse meshes across pickups and resets.
  const supplies: T.Group[] = [];
  let caches: Position[] = [];
  function updateSupplies(points: Position[]) {
    caches = points;
    while (supplies.length < points.length) {
      const crate = new T.Group();
      function part(
        w: number,
        h: number,
        d: number,
        x: number,
        y: number,
        color: number,
      ) {
        const m = new T.Mesh(box, new T.MeshLambertMaterial({ color }));
        m.scale.set(w, h, d);
        m.position.set(x, y, 0);
        crate.add(m);
      }
      part(0.22, 0.15, 0.18, 0, 0.08, 0xc68028);
      part(0.235, 0.036, 0.19, 0, 0.17, 0xffd770);
      for (const x of [-0.07, 0.07]) part(0.027, 0.19, 0.2, x, 0.098, 0x593920);
      supplies.push(crate);
      scene.add(crate);
    }
    supplies.forEach((crate, i) => {
      crate.visible = i < points.length;
      if (crate.visible) {
        const { x, z } = toScene(points[i], atlas.meta.world);
        crate.position.set(x, height(x, z), z);
      }
    });
  }
  let showVision = false;
  let latest: (Observer & { dead?: boolean })[] = [];
  const drift = skyline(scene, atlas);
  const shroud = sceneryFog(scene, atlas.meta.world);
  const night = new T.Color(0x101c25);
  const overlay = visionOverlay(atlas);
  scene.add(overlay.layer);
  let limited = false;
  let pinned: Position | undefined;
  function refreshFog() {
    const a = limited ? latest[selected] : undefined;
    supplies.forEach((crate, i) => {
      crate.visible =
        !!caches[i] && (!limited || (!!a && inSight(a, caches[i])));
    });
    shroud.update(a);
    scene.background = limited ? night : sky;
    sun.castShadow = !limited;
    if (limited && pinned && (!a || !inSight(a, pinned))) pin.visible = false;
  }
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
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const agents = colors.map((color, i) => {
    const model = survivor(color, i, box, rock);
    scene.add(model.body);
    return model;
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
    host.style.setProperty("--glare", limited ? "0" : glare.toFixed(2));
    const cutoff = 32 / Math.min(1, zoom);
    for (const patch of land) {
      const center = patch.geometry.boundingSphere!.center;
      patch.visible = Math.hypot(center.x - cx, center.z - cz) < cutoff;
    }
    const labels = host.parentElement!.querySelectorAll<HTMLElement>(".marker");
    const visible = (i: number) =>
      !latest[i].dead &&
      (!limited ||
        selected === i ||
        latest[selected].vision.contacts.includes(latest[i].name));
    const occupiedLabels: { x: number; y: number }[] = [];
    samples.forEach((point, i) => {
      const { body, ring } = agents[i];
      const { x, z } = toScene(point, atlas.meta.world);
      const track = tracks[i];
      const stride =
        track.length > 1 ? Math.sin(progress * Math.PI * 2) * 0.35 : 0;
      body.visible = visible(i);
      // Models are wider than a grid cell. Separate close figures visually
      // without moving their simulated positions or changing reach.
      let dx = 0,
        dz = 0;
      for (const [j, peer] of samples.entries()) {
        if (i === j || !visible(j)) continue;
        const xGap = point.x - peer.x,
          zGap = point.y - peer.y;
        const gap = Math.hypot(xGap, zGap);
        if (gap === 0 || gap >= 3.6) continue;
        const shift = (3.6 - gap) / (16 * gap);
        dx += shift * xGap;
        dz += shift * zGap;
        if (gap <= 1.5 && agents[i].offering(now))
          body.userData.heading = Math.atan2(-xGap, -zGap);
      }
      body.position.set(x + dx, height(x, z) + Math.abs(stride) * 0.03, z + dz);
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
      const sit = agents[i].animate(now, stride, elapsed, reduced.matches);
      ring.visible = i === selected && !host.closest(".cinema");
      pos.copy(body.position);
      pos.y += 0.57 - 0.14 * sit - 0.23 * agents[i].lying();
      pos.project(camera);
      const el = labels[i];
      if (el) {
        el.style.display =
          !body.visible || pos.z > 1 || pos.z < 0 ? "none" : "";
        el.style.left = (pos.x + 1) * 50 + "%";
        let top = (1 - pos.y) * 50;
        if (el.style.display !== "none" && host.closest(".challenge")) {
          const x = ((pos.x + 1) * host.clientWidth) / 2;
          let y = (top * host.clientHeight) / 100;
          while (
            occupiedLabels.some(
              (label) =>
                Math.abs(x - label.x) < 70 && Math.abs(y - label.y) < 21,
            )
          )
            y -= 22;
          occupiedLabels.push({ x, y });
          top = (y * 100) / host.clientHeight;
        }
        el.style.top = top + "%";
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
      if (!p || (limited && !inSight(latest[selected], p))) return "outside";
      pinned = p;
      const center = toScene(p, grid);
      pin.position.set(center.x, hit.point.y + 0.04, center.z);
      pin.visible = true;
      return p;
    },
    update(data: {
      world: Grid;
      food?: Position[];
      agents: (Position & {
        name: string;
        gesture: string;
        sequence: number;
        vision: Vision;
        motion: Position[];
        health: VisibleHealth;
        sleep: { asleep: boolean };
        energy: { resting: boolean; level: number };
      })[];
      running: boolean;
      speed: number;
      minutes: number;
      tick: number;
    }) {
      latest = data.agents;
      updateSupplies(data.food ?? []);
      if (limited) refreshFog();
      if (showVision) overlay.update(latest[selected]);
      daylight(data.minutes);
      running = data.running;
      // Injuries can arrive while paused, without advancing the tick.
      const now = performance.now();
      const reset = lastTick < 0 || data.tick < lastTick;
      data.agents.forEach((a, i) => {
        agents[i].updateAction(a.sequence, a.gesture, reset, now);
        agents[i].updateEnergy(a.energy.level, reset, now);
        agents[i].updateHealth(
          a.health,
          reset,
          now,
          data.tick === 0,
          a.energy.resting,
          a.sleep.asleep,
        );
      });
      // Acknowledging a speed or destination command must not replay a tick.
      if (data.tick === lastTick) return;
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
    view(
      i: number,
      z: number,
      p: number[],
      yaw: number,
      follow: boolean,
      vision: boolean,
      fogMode: boolean,
    ) {
      following = follow;
      selected = i;
      limited = fogMode;
      refreshFog();
      showVision = vision;
      overlay.update(vision ? latest[i] : undefined);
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
      shroud.dispose();
      overlay.dispose();
      sun.shadow.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
