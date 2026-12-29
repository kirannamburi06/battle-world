import * as T from "three";
import type { Atlas } from "./island";
import { toScene } from "./coordinates";

// Long structures span several cells, so place their endpoints in world space.
export function skyline(scene: T.Scene, atlas: Atlas) {
  const box = new T.BoxGeometry(),
    pool = new Map<number, T.MeshLambertMaterial>();
  function point(x: number, y: number, rise = 0) {
    const p = toScene({ x, y }, atlas.meta.world);
    return new T.Vector3(p.x, atlas.elevation(x, y) + rise, p.z);
  }
  function beam(
    a: T.Vector3,
    b: T.Vector3,
    h: number,
    d: number,
    color: number,
  ) {
    if (!pool.has(color)) pool.set(color, new T.MeshLambertMaterial({ color }));
    const m = new T.Mesh(box, pool.get(color));
    m.position.copy(a).lerp(b, 0.5);
    m.scale.set(a.distanceTo(b), h, d);
    m.quaternion.setFromUnitVectors(
      new T.Vector3(1, 0, 0),
      b.clone().sub(a).normalize(),
    );
    m.castShadow = m.receiveShadow = true;
    scene.add(m);
  }
  for (const poles of [
    [
      [224, 264],
      [220, 244],
      [212, 228],
    ],
    [
      [298, 264],
      [302, 239],
    ],
  ]) {
    for (let i = 1; i < poles.length; i++) {
      const [x, y] = poles[i - 1],
        [u, v] = poles[i];
      if (
        atlas.tile({ x, y }).feature !== "Utility pole" ||
        atlas.tile({ x: u, y: v }).feature !== "Utility pole"
      )
        continue;
      for (const side of [-1, 1]) {
        const a = point(x, y, 1.29 - side * 0.05),
          b = point(u, v, 1.29 - side * 0.05);
        a.x += 0.14 + side * 0.21;
        b.x += 0.14 + side * 0.21;
        const mid = a.clone().lerp(b, 0.5);
        mid.y -= side > 0 ? 1.06 : 1.55;
        const wire = new T.QuadraticBezierCurve3(a, mid, b);
        scene.add(
          new T.Mesh(
            new T.TubeGeometry(wire, 16, 0.009, 4, false),
            new T.MeshBasicMaterial({ color: 0x1f1e1b }),
          ),
        );
      }
    }
  }
  const piers = [209, 218, 227, 236].map((x, i) => {
    const y = 217 - i * 2;
    if (atlas.tile({ x, y }).feature !== "Viaduct pier") return null;
    const a = point(x, y),
      b = a.clone();
    b.y = 1.51 + i * 0.11;
    beam(a, b, 0.28, 0.44, 0x71665a);
    return b;
  });
  for (let i = 0; i < piers.length; i++) {
    const a = piers[i];
    if (!a) continue;
    const b = piers[i + 1] ?? a.clone().add(new T.Vector3(0.87, -0.83, -0.2));
    beam(a, b, 0.16, 0.88, 0x685f56);
    for (const side of [-1, 1]) {
      const off = new T.Vector3(0, 0.14, side * 0.39);
      beam(a.clone().add(off), b.clone().add(off), 0.135, 0.072, 0x938579);
    }
  }
  // Rising soot from the city and the far edge of the valley.
  // Distant ridgeline beyond the playable island.
  const ridge = new T.ConeGeometry(1, 1, 7);
  for (let i = 0; i < 28; i++) {
    const peak = new T.Mesh(
      ridge,
      new T.MeshLambertMaterial({
        color: i % 2 ? 0x74655e : 0x585061,
        flatShading: true,
      }),
    );
    peak.scale.set(
      6 + (i % 4),
      7 + Math.sin(i * 12.73) * 2 + Math.cos(i * 3.7) * 1.5,
      7,
    );
    peak.position.set((i - 14) * 3.2, peak.scale.y * 0.48, -38 - 2 * (i % 4));
    peak.rotation.y = i;
    scene.add(peak);
  }
  const smoke = new T.IcosahedronGeometry(1, 0);
  const clouds = [
    [202, 214],
    [237, 205],
    [311, 197],
    [172, 198],
  ].flatMap(([x, y], source) =>
    Array.from({ length: 14 }, (_, i) => {
      const mesh = new T.Mesh(
        smoke,
        new T.MeshLambertMaterial({
          color: 0x413936,
          flatShading: true,
          transparent: true,
          depthWrite: false,
        }),
      );
      scene.add(mesh);
      return { mesh, base: point(x, y, 0.12), offset: i / 14, source };
    }),
  );
  let time = 0;
  return (elapsed: number) => {
    time += elapsed;
    for (const { mesh, base, offset, source } of clouds) {
      const f = (offset + time * 0.000095) % 1;
      const radius = 0.13 + f * 0.56;
      mesh.position.copy(base);
      mesh.position.y += f * 4;
      mesh.position.x += f * f * 2 + Math.sin(f * 15 + source) * radius * 0.51;
      mesh.position.z += Math.sin(f * 12) * 0.19;
      mesh.scale.set(radius, radius * 1.23, radius);
      mesh.rotation.z = f * 3 + source;
      mesh.material.opacity = 0.52 * (1 - f) * Math.min(1, f * 12);
    }
  };
}
