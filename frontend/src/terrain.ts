import * as T from "three";

import { toScene, toGrid, type Grid, type Position } from "./coordinates";
const river = (z: number) =>
  2 + Math.sin(z * 0.29) * (z < 0 ? 4 : 1) - Math.max(z, 0) * 0.55;
const road = (x: number) => 1.5 + Math.sin((x - 2) * 0.22) * 1.7;
const height = (x: number, z: number) => {
  const bank = Math.abs(x - river(z));
  const slope =
    Math.max(0, Math.abs(x) - 17) * 0.28 + Math.max(0, -z - 16) * 0.16;
  return (
    Math.min(1, Math.max(0, (bank - 1.7) / 1.3)) *
      (0.52 + 0.14 * Math.cos(x * 0.5) + 0.14 * Math.sin(z * 0.63) + slope) -
    Math.max(0, 2 - bank) * 0.7
  );
};
export function mountWorld(host: HTMLDivElement, colors: string[]) {
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(44, 1.6, 0.2, 220);
  const renderer = new T.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(1.6, devicePixelRatio));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  host.append(renderer.domElement);
  scene.background = new T.Color(0xb5dcf4);
  scene.fog = new T.FogExp2(0xb8d8f5, 0.009);
  scene.add(new T.HemisphereLight(0xfff6e5, 0x9082a1, 1.65));
  const sun = new T.DirectionalLight(0xffe1a8, 2.35);
  sun.position.set(-28, 36, 16);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -33,
    right: 33,
    top: 33,
    bottom: -33,
    near: 0.5,
    far: 110,
  });
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.normalBias = 0.035;
  sun.shadow.camera.updateProjectionMatrix();
  scene.add(sun);
  let seed = 312;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const choose = (a: number[]) => a[Math.floor(rand() * a.length)];
  const grass = [0x929e45, 0x9daa53, 0x8c9c48, 0x9ca348, 0xa1aa51];
  const stone = [0x6d7079, 0x848486, 0x96918a, 0x696466];
  const pine = [0x214c39, 0x326340, 0x466f37, 0x557f40];
  const wood = 0x74462e;
  const box = new T.BoxGeometry(),
    cone = new T.ConeGeometry(0.5, 1, 7),
    rock = new T.DodecahedronGeometry(0.5),
    peak = new T.ConeGeometry(0.5, 1, 8);
  const material = new T.MeshStandardMaterial({
    flatShading: true,
    roughness: 1,
  });
  // Batch scenery by shape so the forest costs only a few draw calls.
  const batches = new Map<
    T.BufferGeometry,
    { matrix: T.Matrix4; color: number }[]
  >();
  function prop(
    shape: T.BufferGeometry,
    x: number,
    y: number,
    z: number,
    w: number,
    h: number,
    d: number,
    color: number,
    yaw = 0,
    roll = 0,
  ) {
    const o = new T.Object3D();
    o.position.set(x, y, z);
    o.scale.set(w, h, d);
    o.rotation.set(0, yaw, roll, "YXZ");
    o.updateMatrix();
    if (!batches.has(shape)) batches.set(shape, []);
    batches.get(shape)!.push({ matrix: o.matrix, color });
  }
  function tree(x: number, z: number, h: number) {
    const y = height(x, z);
    prop(box, x, y + h * 0.18, z, h * 0.075, h * 0.42, h * 0.075, wood);
    for (let j = 0; j < 3; j++) {
      const w = h * (0.55 - j * 0.095);
      prop(
        cone,
        x,
        y + h * (0.39 + j * 0.21),
        z,
        w,
        h * 0.49,
        w,
        pine[j + (rand() > 0.6 ? 1 : 0)],
        rand(),
      );
    }
  }
  // Faceted ground, exposed riverbed and glacial water.
  const vertices: number[] = [],
    tints: number[] = [];
  function triangle(a: number[], b: number[], c: number[], color: number) {
    vertices.push(...a, ...b, ...c);
    const tint = new T.Color(color).toArray();
    tints.push(...tint, ...tint, ...tint);
  }
  for (let z = -84; z < 40; z += 1)
    for (let x = -90; x < 90; x += 1) {
      const point = (u: number, v: number) => [u, height(u, v), v];
      const a = point(x, z),
        b = point(x, z + 1),
        c = point(x + 1, z + 1),
        d = point(x + 1, z);
      const distance = Math.abs(x + 0.5 - river(z + 0.5));
      const palette =
        distance < 2.75
          ? [0xb7a07a, 0xcaba90]
          : Math.abs(z + 0.5 - road(x)) < 1.05 || Math.hypot(x - 9, z - 4) < 3
            ? [0xd3aa75, 0xc29866, 0xe0b981]
            : grass;
      triangle(a, b, c, choose(palette));
      triangle(a, c, d, choose(palette));
      if (distance < 4) {
        const water = [0x229ea7, 0x2395a8, 0x32a6ae, 0x43b7b7];
        triangle(
          [x, 0.06, z],
          [x, 0.06, z + 1],
          [x + 1, 0.06, z + 1],
          choose(water),
        );
        triangle(
          [x, 0.06, z],
          [x + 1, 0.06, z + 1],
          [x + 1, 0.06, z],
          choose(water),
        );
      }
    }
  const ground = new T.BufferGeometry();
  ground.setAttribute("position", new T.Float32BufferAttribute(vertices, 3));
  ground.setAttribute("color", new T.Float32BufferAttribute(tints, 3));
  ground.computeVertexNormals();
  const land = new T.Mesh(
    ground,
    new T.MeshLambertMaterial({ vertexColors: true }),
  );
  land.receiveShadow = true;
  scene.add(land);
  for (let i = 0; i < 55; i++) {
    const x = rand() * 180 - 90,
      z = -50 - rand() * 30,
      h = 11 + rand() * 14,
      w = 23 + rand() * 20;
    prop(peak, x, h / 2, z, w, h, w, choose([0x566786, 0x607694, 0x475a73]));
    prop(peak, x, h * 0.86, z, w * 0.29, h * 0.29, w * 0.29, 0xf6fcff);
  }
  for (let i = 0; i < 1250; i++) {
    const x = rand() * 120 - 60,
      z = rand() * 83 - 58;
    if (
      (Math.abs(x) < 20 && z > -20 && z < 22) ||
      Math.abs(x - river(z)) < 3 ||
      Math.abs(z - road(x)) < 1.6
    )
      continue;
    tree(x, z, 1.5 + rand() * 5);
  }
  for (const [x, z, h] of [
    [-18, 5, 9],
    [-18, 3, 6],
    [-18, -7, 7],
    [-12, -16, 6],
    [-7, -16, 5],
    [19, 6, 7],
    [18, -10, 8],
    [16, -12, 6],
    [-17, 11, 5],
    [14, 11, 6],
    [-14, 13, 5],
    [11, 14, 5],
  ])
    tree(x, z, h);
  for (let i = 0; i < 295; i++) {
    const z = rand() * 49 - 32,
      x = river(z) + (rand() > 0.5 ? 1 : -1) * (2.25 + rand() * 1.15);
    if (Math.abs(z - 1.5) < 2) continue;
    const s = 0.18 + rand() ** 3 * 1.18;
    prop(rock, x, height(x, z), z, s * 1.3, s, s, choose(stone), rand());
    prop(
      box,
      river(z) + rand() * 3 - 1.5,
      0.08,
      z,
      rand() * 0.5,
      0.02,
      0.046,
      0x97e2d9,
    );
  }
  for (let i = 0; i < 700; i++) {
    const x = rand() * 48 - 24,
      z = rand() * 37 - 24;
    if (Math.abs(x - river(z)) < 3 || Math.abs(z - road(x)) < 1.3) continue;
    const s = rand() * 0.35 + 0.1;
    prop(
      cone,
      x,
      height(x, z) + s * 0.3,
      z,
      s * 0.55,
      s,
      s * 0.5,
      choose([0x53732c, 0x63813c, 0xe1b953]),
      rand(),
      rand() - 0.5,
    );
  }

  // Arched timber bridge with rails.
  for (let j = -10; j <= 10; j++) {
    const x = 2 + j * 0.4,
      y = 0.83 - j * j * 0.0026;
    prop(
      box,
      x,
      y,
      1.5,
      0.38,
      0.18,
      2.5,
      choose([0xaa714a, 0x905334, 0xbe8656]),
    );
    for (const z of [0.3, 2.7]) {
      if (j % 5 === 0) prop(box, x, y + 0.15, z, 0.2, 1.6, 0.2, wood);
      prop(box, x, y + 0.72, z, 0.43, 0.13, 0.15, wood);
    }
  }
  function roof(x: number, y: number, z: number, w: number, d: number) {
    for (const side of [-1, 1]) {
      prop(
        box,
        x + side * w * 0.25,
        y,
        z,
        w * 0.6,
        0.22,
        d,
        0xb44728,
        0,
        -side * 0.54,
      );
      for (let j = 0; j < 5; j++)
        prop(
          box,
          x + side * w * 0.25,
          y + 0.12,
          z - d / 2 + (d * j) / 4,
          w * 0.6,
          0.08,
          0.09,
          0x803524,
          0,
          -side * 0.54,
        );
    }
  }
  for (const [x, z] of [
    [6, -14],
    [11, -17],
    [-7, -8],
  ]) {
    prop(box, x, 1.7, z, 4.4, 3.2, 4, 0xe2bb85);
    prop(box, x, 3.25, z, 4.4, 0.25, 4.1, wood);
    roof(x, 3.96, z, 5.2, 5);
    prop(box, x - 1, 1.46, z + 2, 0.99, 2.22, 0.16, 0x54382a);
    prop(box, x + 1, 2, z + 2, 1.15, 1.1, 0.18, 0x324449);
    prop(box, x + 1, 2, z + 2.14, 0.08, 1.15, 0.1, wood);
    prop(box, x + 1.4, 4, z - 0.7, 0.58, 2.5, 0.57, 0x665753);
    for (const side of [-2.1, 2.1])
      prop(box, x + side, 1.8, z + 2, 0.23, 3, 0.26, wood);
  }
  for (const side of [-1, 1]) {
    for (const z of [-12, -9.6])
      prop(box, 16 + side * 1.2, 4, z, 0.3, 8, 0.3, wood);
    prop(box, 16, 3, -9.6, 0.19, 5.6, 0.18, wood, 0, side * 0.46);
  }
  prop(box, 16, 5.7, -10.8, 3.6, 0.4, 3.6, wood);
  prop(box, 16, 6.3, -10.8, 3.2, 0.8, 3.2, 0xad734a);
  roof(16, 8.3, -10.8, 4, 4);
  for (let i = 0; i < 12; i++) {
    const a = (i * Math.PI) / 6;
    prop(
      rock,
      9 + Math.cos(a),
      0.63,
      4 + Math.sin(a),
      0.55,
      0.5,
      0.55,
      choose(stone),
    );
  }
  for (const sign of [-1, 1])
    prop(box, 9, 0.77, 4, 0.36, 0.34, 1.68, wood, sign * 0.8);
  const fire = new T.Group();
  for (let j = 0; j < 5; j++) {
    const flame = new T.Mesh(
      cone,
      new T.MeshBasicMaterial({ color: j % 2 ? 0xffd64c : 0xff6415 }),
    );
    flame.scale.set(0.6, 1 + rand(), 0.6);
    flame.position.set(rand() - 0.5, 0.6, rand() - 0.5);
    fire.add(flame);
  }
  fire.position.set(9, 0.84, 4);
  const light = new T.PointLight(0xff7c26, 10, 6);
  light.position.y = 1;
  fire.add(light);
  scene.add(fire);
  for (const [shape, items] of batches) {
    const batch = new T.InstancedMesh(shape, material, items.length);
    items.forEach(({ matrix, color }, i) => {
      batch.setMatrixAt(i, matrix);
      batch.setColorAt(i, new T.Color(color));
    });
    batch.castShadow = batch.receiveShadow = true;
    scene.add(batch);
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
    body.visible = false;
    return { body, ring, legs };
  });
  let selected = 0,
    angle = 0,
    zoom = 1,
    pan = [0, 0],
    running = true,
    speed = 1,
    start = 0,
    frame = 0;
  let targets: ReturnType<typeof toScene>[] = [],
    from: ReturnType<typeof toScene>[] = [];
  const ray = new T.Raycaster();
  const pin = new T.Mesh(
    new T.RingGeometry(0.38, 0.51, 24),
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
    last = now;
    camera.position.set(Math.sin(angle) * 32, 15.5, Math.cos(angle) * 32);
    camera.lookAt(0, 4.2, 0);
    camera.zoom = zoom;
    camera.setViewOffset(
      host.clientWidth,
      host.clientHeight,
      -pan[0],
      -pan[1],
      host.clientWidth,
      host.clientHeight,
    );
    camera.updateMatrixWorld();
    const progress = Math.min(1, ((now - start) * speed) / 1000);
    const labels = host.parentElement!.querySelectorAll<HTMLElement>(".marker");
    targets.forEach((target, i) => {
      const { body, legs, ring } = agents[i];
      const x = from[i].x + (target.x - from[i].x) * progress,
        z = from[i].z + (target.z - from[i].z) * progress;
      const stride = running ? Math.sin(progress * Math.PI * 2 + i) * 0.35 : 0;
      body.visible = true;
      body.position.set(x, height(x, z) + Math.abs(stride) * 0.15, z);
      body.rotation.y = angle + Math.sign(target.x - from[i].x) * 0.48;
      legs[0].rotation.x = stride;
      legs[1].rotation.x = -stride;
      ring.visible = i === selected;
      pos.copy(body.position);
      pos.y += 2.75;
      pos.project(camera);
      const el = labels[i];
      if (el) {
        el.style.left = (pos.x + 1) * 50 + "%";
        el.style.top = (1 - pos.y) * 50 + "%";
      }
    });
    if (running) fire.scale.y = 0.97 + 0.13 * Math.sin(now * 0.02);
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
      const hit = ray.intersectObject(land, false)[0];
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
      agents: Position[];
      running: boolean;
      speed: number;
      tick: number;
    }) {
      speed = data.speed;
      running = data.running;
      const next = data.agents.map((a) => toScene(a, data.world));
      from = agents.map(({ body }, i) =>
        body.visible && data.tick && running
          ? { x: body.position.x, z: body.position.z }
          : next[i],
      );
      targets = next;
      start = performance.now();
    },
    view(i: number, z: number, p: number[], yaw: number) {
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
