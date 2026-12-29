export type Grid = { width: number; height: number };
export type Position = { x: number; y: number };
const unit = 1 / 8;
// Three.js uses Y for elevation. Our grid's south axis maps to scene Z.
export function toScene(p: Position, g: Grid) {
  return {
    x: (p.x - Math.floor(g.width / 2)) * unit,
    z: (p.y - Math.floor(g.height / 2)) * unit,
  };
}
export function toGrid(x: number, z: number, g: Grid): Position | null {
  const col = Math.round(x / unit + Math.floor(g.width / 2));
  const row = Math.round(z / unit + Math.floor(g.height / 2));
  if (col < 0 || row < 0 || col >= g.width || row >= g.height) return null;
  return { x: col, y: row };
}
