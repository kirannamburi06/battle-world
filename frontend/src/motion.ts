import type { Position } from "./coordinates";

export function turnTowards(angle: number, target: number, seconds: number) {
  // Wrapping the delta keeps a 179° -> -179° change on the short arc.
  const delta = Math.atan2(Math.sin(target - angle), Math.cos(target - angle));
  return angle + delta * (1 - Math.exp(-12 * seconds));
}

function mix(a: Position, b: Position, t: number) {
  return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
}
function distance(a: Position, b: Position) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

// A tick covers at most one unit of distance. It can finish one edge and
// start the next. Round only the part inside their shared, validated tile.
export function sampleTick(points: Position[], progress: number) {
  const [start, corner, end] = points;
  if (!corner) return start;
  if (!end) return mix(start, corner, progress);
  const before = distance(start, corner),
    after = distance(corner, end);
  const radius = Math.min(0.24, before, after);
  const along = progress * (before + after);
  if (!before || !after) return mix(start, end, progress);
  if (along <= before - radius) return mix(start, corner, along / before);
  if (along >= before + radius)
    return mix(corner, end, (along - before) / after);
  const t = (along - before + radius) / (2 * radius);
  const entry = mix(corner, start, radius / before),
    exit = mix(corner, end, radius / after);
  return mix(mix(entry, corner, t), mix(corner, exit, t), t);
}
