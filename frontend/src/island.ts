import { ruin } from "./ruins";
import * as T from "three";
import { toScene, type Position, type Grid } from "./coordinates";
export type Site = Position & { name: string };
export type Meta = {
  world: Grid;
  seed: number;
  chunk: number;
  biomes: string[];
  features: string[];
  sites: Site[];
};
const palette = [
  0x29474c, 0xb79766, 0x947346, 0x796443, 0xc58a51, 0x595c42, 0x776658,
  0xc6c4bd, 0x337b74, 0x3a6965, 0x945435, 0x493e3b, 0x78695d, 0x867637,
];
export class Atlas {
  readonly image: string;
  constructor(
    public bytes: Uint8Array,
    public meta: Meta,
  ) {
    const { width, height } = meta.world;
    if (bytes.length !== width * height * 6)
      throw new Error("Invalid terrain download");
    const c = document.createElement("canvas");
    c.width = width;
    c.height = height;
    const context = c.getContext("2d")!,
      pixels = context.createImageData(width, height);
    for (let n = 0; n < width * height; n++) {
      const color = this.color(n * 6),
        shade = 0.82 + bytes[n * 6 + 1] * 0.003;
      pixels.data.set(
        [
          (color >> 16) * shade,
          ((color >> 8) & 255) * shade,
          (color & 255) * shade,
          255,
        ],
        n * 4,
      );
    }
    context.putImageData(pixels, 0, 0);
    this.image = c.toDataURL();
  }
  color(k: number) {
    const f = this.bytes[k + 4];
    if (f === 16) return 0x3c2a24;
    if (f === 12) return 0x67564a;
    return f === 6 ? 0x544e4a : f === 7 ? 0x674436 : palette[this.bytes[k]];
  }
  index(x: number, y: number) {
    return 6 * (y * this.meta.world.width + x);
  }
  tile(p: Position) {
    const k = this.index(p.x, p.y),
      b = this.bytes;
    return {
      biome: this.meta.biomes[b[k]],
      elevation: b[k + 1],
      heat: b[k + 2],
      wet: b[k + 3],
      feature: this.meta.features[b[k + 4]],
      blocked: !!b[k + 5],
    };
  }
  elevation(x: number, y: number) {
    const { width, height } = this.meta.world;
    const k = this.index(
      T.MathUtils.clamp(x, 0, width - 1),
      T.MathUtils.clamp(y, 0, height - 1),
    );
    return this.bytes[k + 1] * 0.032 + (this.bytes[k + 4] === 7 ? 0.09 : 0);
  }
  ground(x: number, z: number) {
    const u = x * 8 + this.meta.world.width / 2,
      v = z * 8 + this.meta.world.height / 2;
    const a = Math.floor(u),
      b = Math.floor(v);
    return T.MathUtils.lerp(
      T.MathUtils.lerp(this.elevation(a, b), this.elevation(a + 1, b), u - a),
      T.MathUtils.lerp(
        this.elevation(a, b + 1),
        this.elevation(a + 1, b + 1),
        u - a,
      ),
      v - b,
    );
  }
}

// Shared corner heights keep adjacent chunks seamless. Vertices are duplicated
// between tiles so a shoreline, path or bridge retains a sharp boundary.
export function buildIsland(atlas: Atlas, scene: T.Scene) {
  const { world, chunk } = atlas.meta;
  const land: T.Mesh[] = [];
  const floor = new T.MeshStandardMaterial({
    vertexColors: true,
    flatShading: true,
  });
  const box = new T.BoxGeometry(),
    cone = new T.ConeGeometry(0.5, 1, 7),
    stone = new T.DodecahedronGeometry(0.5);
  const matte = new T.MeshStandardMaterial({ flatShading: true });

  const marker = new T.Object3D();
  const tint = new T.Color();
  let seed = atlas.meta.seed + 1;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  // Instance nearby props together. Distant groups can be skipped independently.
  const groups = new Map<
    number,
    Map<T.BufferGeometry, { matrix: T.Matrix4; color: number }[]>
  >();
  const flames: T.Group[] = [];
  for (let y0 = 0; y0 < world.height; y0 += chunk)
    for (let x0 = 0; x0 < world.width; x0 += chunk) {
      const region = Math.floor(y0 / 128) * world.width + Math.floor(x0 / 128);
      if (!groups.has(region)) groups.set(region, new Map());
      const batch = groups.get(region)!;
      const coords = new Float32Array(chunk * chunk * 12),
        colors = new Float32Array(coords.length);
      const indices = new Uint16Array(chunk * chunk * 6);
      let n = 0;
      for (let y = y0; y < y0 + chunk; y++)
        for (let x = x0; x < x0 + chunk; x++) {
          const k = atlas.index(x, y),
            feature = atlas.bytes[k + 4],
            biome = atlas.bytes[k];
          const { x: u, z: v } = toScene({ x, y }, world),
            h = atlas.elevation(x, y);
          const scorch =
            Math.sin(x * 0.33 + y * 0.13) +
            Math.sin(y * 0.5) +
            Math.cos(x * 0.28 - y * 0.42);
          tint
            .setHex(atlas.color(k))
            .multiplyScalar(
              0.91 + random() * 0.16 + (biome === 8 ? 0.055 : 0.089) * scorch,
            );
          if (!feature && [2, 3, 12].includes(biome) && scorch < -1.45)
            tint.lerp(new T.Color(0x3d332c), 0.54);
          for (let i = 0; i < 4; i++) {
            const a = i >= 2 ? 1 : 0,
              b = i === 1 || i === 2 ? 1 : 0;
            const corner =
              (atlas.elevation(x + a - 1, y + b - 1) +
                atlas.elevation(x + a, y + b - 1) +
                atlas.elevation(x + a - 1, y + b) +
                atlas.elevation(x + a, y + b)) *
              0.25;
            const j = 12 * n + 3 * i;
            coords[j] = u + (a - 0.5) / 8;
            coords[j + 1] = corner;
            coords[j + 2] = v + (b - 0.5) / 8;
            tint.toArray(colors, j);
          }
          const base = n * 4;
          indices.set(
            [base, base + 1, base + 2, base, base + 2, base + 3],
            6 * n,
          );
          n++;
          if (feature === 12 || feature === 19) continue;
          function prop(
            shape: T.BufferGeometry,
            dx: number,
            dy: number,
            dz: number,
            w: number,
            height: number,
            d: number,
            color: number,
            roll = 0,
            yaw = 0,
          ) {
            marker.position.set(u + dx, h + dy, v + dz);
            marker.rotation.set(0, yaw, roll, "YXZ");
            marker.scale.set(w, height, d);
            marker.updateMatrix();
            if (!batch.has(shape)) batch.set(shape, []);
            batch.get(shape)!.push({ matrix: marker.matrix.clone(), color });
          }
          const wood = 0x72402a;
          if ([4, 5, 8, 13, 14, 15, 17, 18, 20].includes(feature)) {
            ruin(feature, prop, box, stone, random);
            continue;
          }
          if (feature === 16) {
            const boundary = [-1, 1, -512, 512].some(
              (d) => atlas.bytes[k + d * 6 + 4] !== 16,
            );
            if (boundary) {
              const s = 0.075 + random() * 0.14;
              prop(
                stone,
                0,
                0.028,
                0,
                s,
                s * 0.84,
                s,
                random() < 0.56 ? 0x664736 : 0x8d7560,
                random() * 2,
                random() * 3,
              );
            }
            continue;
          }
          if (feature === 6) {
            const along = [202, 256, 310].includes(y);
            if (!along && [168, 178, 188, 198].includes(x) && y % 5 < 3)
              prop(box, 0, 0.009, 0, 0.025, 0.006, 0.11, 0xcc9443);
            if (along && x % 6 < 4)
              prop(box, 0, 0.009, 0, 0.119, 0.006, 0.035, 0xe3a046);
            if (random() < 0.2)
              prop(
                box,
                0,
                0.011,
                0,
                0.013,
                0.005,
                0.154,
                0x201d1c,
                0,
                random() * 3,
              );
            if (random() < 0.075)
              prop(stone, 0, 0.012, 0, 0.083, 0.052, 0.07, 0x857362);
            continue;
          }
          if (!feature) {
            if (biome === 8 || biome === 9) {
              if (
                [-1, 1, -512, 512].some(
                  (d) => atlas.bytes[k + d * 6] !== biome,
                ) &&
                random() < 0.76
              ) {
                const s = 0.08 + random() ** 2 * 0.36;
                prop(
                  stone,
                  0,
                  0.043,
                  0,
                  s,
                  s * 0.79,
                  s,
                  random() < 0.5 ? 0x695951 : 0x938370,
                  0.3,
                  random(),
                );
              }
            }
            if ([2, 3, 4, 10, 12].includes(biome) && random() < 0.054) {
              const size = 0.04 + random() * 0.11;
              prop(
                stone,
                0,
                0.009,
                0,
                size,
                size * 0.57,
                size * 0.8,
                random() < 0.5 ? 0x493c36 : 0x867364,
                0,
                random(),
              );
            }
            if ([2, 3, 4, 10, 12].includes(biome) && random() < 0.025) {
              for (let t = 0; t < 3; t++)
                prop(
                  box,
                  t * 0.051,
                  0.007,
                  0.03 * (t % 2),
                  0.079,
                  0.006,
                  0.013,
                  0x392922,
                  0,
                  ((t % 2) - 0.5) * 1.22,
                );
            }
            if ((biome === 8 || biome === 9) && random() < 0.105)
              prop(box, 0, 0.012, 0, 0.084, 0.003, 0.016, 0x89bbb0);
            if ((biome === 2 || biome === 3) && random() < 0.09) {
              for (let i = -1; i < 2; i++)
                prop(
                  cone,
                  i * 0.038,
                  0.055,
                  0,
                  0.047,
                  0.1 + random() * 0.09,
                  0.035,
                  i === 0 ? 0xebae4c : 0xbe883d,
                  -i * 0.35,
                );
            }
          } else if (feature === 1) {
            const size = 0.52 + random() * 0.91;
            prop(box, 0, 0.16, 0, 0.066, 0.49, 0.066, wood);
            for (let i = 0; i < 3; i++) {
              const w = size * (0.62 - i * 0.11);
              prop(
                cone,
                0,
                size * (0.31 + i * 0.22),
                0,
                w,
                size * 0.57,
                w,
                biome === 7 && i === 2
                  ? 0xe9f7f9
                  : [0x27302a, 0x404731, 0x565c3a][i],
                0,
                random(),
              );
            }
          } else if (feature === 2) {
            const s = 0.12 + random() * 0.32;
            prop(stone, 0, 0.045, 0, s, s * 0.8, s * 0.94, 0x797878, random());
          } else if (feature === 3 || feature === 9 || feature === 11) {
            const palm = feature === 11;
            prop(
              box,
              0,
              palm ? 0.34 : 0.16,
              0,
              0.068,
              palm ? 0.78 : 0.37,
              0.068,
              palm ? wood : 0x478347,
            );
            for (let i = 0; i < 4; i++)
              prop(
                cone,
                0,
                palm ? 0.72 : 0.2,
                0,
                0.11,
                palm ? 0.64 : 0.32,
                0.095,
                palm ? 0x739736 : 0x93ab42,
                palm ? 1.3 : 0.56,
                i * 1.57,
              );
          } else if (feature === 7) {
            if (y === 258 && x % 4 === 0)
              prop(box, 0, -0.09, 0.07, 0.066, 0.46, 0.069, wood, 0.1);
            if (y === 258 && x % 6 === 0)
              prop(box, 0, 0.026, 0.14, 0.1, 0.049, 0.34, wood, 0.06, 0.19);
            prop(
              box,
              0,
              0.025,
              0,
              0.116,
              0.05,
              0.126,
              random() > 0.5 ? 0x633c29 : 0x895037,
            );
            for (const side of [-1, 1])
              if (
                atlas.bytes[atlas.index(x, y + side) + 4] !== 7 &&
                (x + side * 3) % 10 < 7
              ) {
                prop(box, 0, 0.16, side * 0.04, 0.13, 0.028, 0.033, wood);
                if (x % 3 === 0)
                  prop(box, 0, 0.07, side * 0.04, 0.044, 0.29, 0.045, wood);
              }
          } else if (feature === 10) {
            const fire = new T.Group();
            for (let j = 0; j < 6; j++) {
              const a = j * 1.047;
              prop(
                stone,
                Math.cos(a) * 0.19,
                0.03,
                Math.sin(a) * 0.19,
                0.14,
                0.11,
                0.14,
                0x63504a,
              );
              const m = new T.Mesh(
                cone,
                new T.MeshBasicMaterial({ color: j % 2 ? 0xffda43 : 0xff5822 }),
              );
              m.scale.set(0.16, 0.22 + random() * 0.26, 0.16);
              m.position.set(Math.cos(a) * 0.075, 0.14, Math.sin(a) * 0.075);
              fire.add(m);
            }
            fire.position.set(u, h, v);
            flames.push(fire);
            scene.add(fire);
            const light = new T.PointLight(0xff832f, 2, 1.65);
            light.position.set(u, h + 0.36, v);
            scene.add(light);
          }
        }
      const geometry = new T.BufferGeometry();
      geometry.setAttribute("position", new T.BufferAttribute(coords, 3));
      geometry.setAttribute("color", new T.BufferAttribute(colors, 3));
      geometry.setIndex(new T.BufferAttribute(indices, 1));
      geometry.computeBoundingSphere();
      const mesh = new T.Mesh(geometry, floor);
      mesh.receiveShadow = true;
      scene.add(mesh);
      land.push(mesh);
    }
  for (const group of groups.values())
    for (const [shape, items] of group) {
      const mesh = new T.InstancedMesh(shape, matte, items.length);
      items.forEach(({ matrix, color }, i) => {
        mesh.setMatrixAt(i, matrix);
        mesh.setColorAt(i, tint.setHex(color));
      });
      mesh.castShadow = mesh.receiveShadow = true;
      scene.add(mesh);
    }
  return { land, flames, box, rock: stone };
}
