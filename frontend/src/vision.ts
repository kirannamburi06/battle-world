import * as T from "three";
import type { Atlas } from "./island";
import { toScene, type Position } from "./coordinates";

export type Vision = {
  radius: number;
  count: number;
  mask: string;
  contacts: string[];
  distress: {
    adjacent: boolean;
    id: string;
    name: string;
    items: ("water" | "ration")[];
  }[];
};

// Match the averaged corners of the island mesh. The server supplies the
// visibility mask, so the viewer never has to repeat line-of-sight decisions.
export function visionOverlay(atlas: Atlas) {
  const layer = new T.Group();
  const fill = new T.Mesh(
    new T.BufferGeometry(),
    new T.MeshBasicMaterial({
      color: 0x39e2ce,
      transparent: true,
      opacity: 0.28,
      depthWrite: false,
      side: T.DoubleSide,
      polygonOffset: true,
      polygonOffsetFactor: -1,
      polygonOffsetUnits: -1,
    }),
  );
  const outline = new T.LineSegments(
    new T.BufferGeometry(),
    new T.LineBasicMaterial({
      color: 0x90ffe9,
      transparent: true,
      opacity: 0.95,
      depthWrite: false,
    }),
  );
  layer.add(fill, outline);
  let previous: (Position & { vision: Vision }) | undefined;
  function update(agent?: Position & { vision: Vision }) {
    layer.visible = !!agent?.vision.count;
    if (!agent || !layer.visible) return;
    const { radius, mask } = agent.vision;
    if (
      previous?.x === agent.x &&
      previous.y === agent.y &&
      previous.vision.mask === mask
    )
      return;
    previous = agent;
    const side = radius * 2 + 1,
      verts: number[] = [],
      faces: number[] = [],
      edges: number[] = [];
    const visible = (x: number, y: number) =>
      x >= 0 && y >= 0 && x < side && y < side && mask[y * side + x] === "1";
    const corner = (x: number, y: number) => y * (side + 1) + x;
    for (let j = 0; j <= side; j++) {
      for (let i = 0; i <= side; i++) {
        const x = agent.x - radius + i,
          y = agent.y - radius + j;
        const center = toScene({ x, y }, atlas.meta.world);
        verts.push(
          center.x - 1 / 16,
          atlas.ground(center.x - 1 / 16, center.z - 1 / 16) + 0.008,
          center.z - 1 / 16,
        );
        if (!visible(i, j)) continue;
        const a = corner(i, j),
          b = a + 1,
          c = corner(i, j + 1),
          d = c + 1;
        faces.push(a, b, d, a, d, c);
        if (!visible(i, j - 1)) edges.push(a, b);
        if (!visible(i, j + 1)) edges.push(c, d);
        if (!visible(i - 1, j)) edges.push(a, c);
        if (!visible(i + 1, j)) edges.push(b, d);
      }
    }
    for (const mesh of [fill, outline]) {
      mesh.geometry.dispose();
      mesh.geometry = new T.BufferGeometry();
      mesh.geometry.setAttribute(
        "position",
        new T.Float32BufferAttribute(verts, 3),
      );
      mesh.geometry.setIndex(mesh === fill ? faces : edges);
    }
  }
  function dispose() {
    outline.geometry.dispose();
    outline.material.dispose();
  }
  return { layer, update, dispose };
}
