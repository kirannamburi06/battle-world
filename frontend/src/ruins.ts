import * as T from "three";
type Prop = (
  shape: T.BufferGeometry,
  x: number,
  y: number,
  z: number,
  w: number,
  h: number,
  d: number,
  color: number,
  roll?: number,
  yaw?: number,
) => void;
const ash = 0x352c29,
  steel = 0x4b4542,
  concrete = 0xa2937e,
  rust = 0x954327;
export function ruin(
  feature: number,
  prop: Prop,
  box: T.BufferGeometry,
  stone: T.BufferGeometry,
  random: () => number,
) {
  const beam = (
    x: number,
    y: number,
    z: number,
    w: number,
    h: number,
    d: number,
    c: number,
    r = 0,
    yaw = 0,
  ) => prop(box, x, y, z, w, h, d, c, r, yaw);
  const debris = (count: number) => {
    for (let j = 0; j < count; j++) {
      const a = random() * 6.28,
        s = 0.065 + random() * 0.16;
      prop(
        stone,
        0.36 * Math.cos(a),
        0.035,
        0.36 * Math.sin(a),
        s,
        s * 0.73,
        s * 0.9,
        [0x746458, concrete, 0x57473c, 0xb9a38a][j % 4],
        a,
        a,
      );
    }
  };
  if (feature === 20) {
    const h = 0.38 + random() * 0.92,
      lean = (random() - 0.5) * 0.31;
    beam(0, h * 0.4, 0, 0.055, h, 0.061, ash, lean);
    for (let i = 0; i < 4; i++) {
      const sign = i % 2 ? 1 : -1,
        dy = h * (0.32 + i * 0.135);
      const yaw = random() * 1.8;
      beam(
        -lean * (dy - h * 0.4) + Math.cos(yaw) * sign * 0.073,
        dy,
        -Math.sin(yaw) * sign * 0.073,
        0.032,
        h * 0.28,
        0.033,
        ash,
        -sign * 0.71,
        yaw,
      );
    }
    return;
  }
  if (feature === 15) {
    // Burned-out station wagon, open windows and a partially detached door.
    beam(0, 0.155, 0, 1.16, 0.235, 0.52, 0x9f4422);
    beam(0, 0.085, 0, 1.22, 0.075, 0.57, steel);
    beam(-0.105, 0.48, 0, 0.82, 0.044, 0.555, 0xb5592c, -0.065);
    beam(0.416, 0.282, 0, 0.34, 0.032, 0.54, 0x753324, 0.04);
    beam(-0.12, 0.281, 0, 0.74, 0.03, 0.49, 0x251f1b);
    for (const side of [-1, 1]) {
      for (const x of [-0.48, -0.12, 0.228])
        beam(
          x,
          0.37,
          side * 0.241,
          0.045,
          0.228,
          0.045,
          rust,
          x > 0 ? 0.38 : -0.06,
        );
      for (const x of [-0.38, 0.36]) {
        prop(stone, x, 0.108, side * 0.25, 0.28, 0.265, 0.125, 0x201f1f);
        prop(stone, x, 0.108, side * 0.315, 0.13, 0.128, 0.018, steel);
      }
      beam(-0.573, 0.226, side * 0.17, 0.05, 0.06, 0.11, 0x581f18);
      beam(-0.3, 0.2, side * 0.265, 0.25, 0.1, 0.012, 0x723521);
    }
    beam(0.1, 0.209, 0.36, 0.34, 0.18, 0.028, rust, 0.04, 0.64);
    beam(0.585, 0.185, 0, 0.023, 0.09, 0.41, 0x211e1b);
    for (let j = 0; j < 7; j++)
      beam(
        random() * 0.65 - 0.43,
        0.517,
        0.36 * random() - 0.18,
        0.1,
        0.009,
        0.07,
        0x5d3628,
        0,
        random(),
      );
    return;
  }
  if (feature === 17) {
    beam(0, 0.61, 0, 0.073, 1.43, 0.082, 0x50382b, -0.24);
    for (const dy of [1.07, 1.24])
      beam(0.135, dy, 0, 0.63, 0.055, 0.069, 0x513b2d, -0.24);
    for (const side of [-1, 1])
      beam(0.14 + side * 0.21, 1.3 - side * 0.05, 0, 0.041, 0.12, 0.045, steel);
    return;
  }
  if (feature === 18) {
    beam(0, 0.23, 0, 0.035, 0.62, 0.035, steel, -0.18);
    beam(0.055, 0.55, 0, 0.31, 0.31, 0.034, ash, 0.62);
    beam(0.055, 0.55, 0.02, 0.275, 0.275, 0.01, 0xf5a826, 0.62);
    for (let i = 0; i < 3; i++) {
      const a = i * 2.094 + 0.12;
      beam(
        0.055 + Math.sin(a) * 0.078,
        0.55 + Math.cos(a) * 0.078,
        0.032,
        0.082,
        0.062,
        0.01,
        ash,
        -a,
      );
    }
    beam(0.055, 0.55, 0.034, 0.04, 0.04, 0.01, ash);
    return;
  }
  if (feature === 5) {
    // Leaning watchtower, with one side of the platform torn open.
    for (const side of [-1, 1]) {
      for (const end of [-1, 1])
        beam(
          side * 0.276 + 0.112,
          0.575,
          end * 0.274,
          0.062,
          1.29,
          0.064,
          0x51392b,
          -0.19,
        );
      beam(0.12, 0.58, side * 0.28, 0.048, 1.03, 0.04, 0x6b4934, side * 0.52);
      beam(0.25 + side * 0.27, 1.36, -0.27, 0.05, 0.54, 0.05, ash, -0.19);
    }
    beam(0.22, 1.13, 0, 0.8, 0.096, 0.74, 0x66462f, -0.16);
    beam(0.264, 1.38, -0.31, 0.62, 0.42, 0.035, 0x78573b, -0.18);
    beam(0.54, 1.32, 0.27, 0.05, 0.5, 0.05, ash, -0.15);
    beam(0.238, 1.29, 0.32, 0.73, 0.14, 0.05, 0x92653e, -0.23);
    for (let i = 0; i < 6; i++)
      if (i !== 2)
        beam(
          0.31,
          1.625,
          i * 0.138 - 0.34,
          0.82,
          0.041,
          0.131,
          i % 2 ? rust : 0x6b3624,
          -0.28,
        );
    debris(8);
    return;
  }
  if (feature === 13 || feature === 14) {
    const clinic = feature === 14,
      floors = clinic ? 2 : 3 + Math.floor(random() * 6);
    const sign = random() < 0.5 ? 1 : -1;
    for (let j = 0; j < floors; j++) {
      const h = j * 0.295,
        broken = j >= floors - 2;
      const cut = broken ? 0.18 + random() * 0.22 : 0;
      beam(-sign * cut * 0.5, h, 0, 0.77 - cut, 0.068, 0.75, 0x75695e);
      beam(
        -sign * cut * 0.5,
        h + 0.14,
        -0.32,
        0.73 - cut,
        0.27,
        0.065,
        j % 3 === 1 ? 0x874633 : 0x918375,
      );
      for (const side of [-1, 1]) {
        if (!broken || side !== sign)
          beam(side * 0.33, h + 0.16, 0, 0.063, 0.3, 0.69, 0x827468);
        if (!broken || side !== sign)
          beam(side * 0.305, h + 0.14, 0.313, 0.067, 0.3, 0.069, concrete);
      }
      if (!broken) {
        beam(
          0,
          h + 0.068,
          0.343,
          0.68,
          0.1,
          0.03,
          j % 3 === 1 ? 0x97503a : concrete,
        );
        beam(0, h + 0.2, 0.335, 0.046, 0.21, 0.03, concrete);
      } else {
        beam(
          -sign * 0.13,
          h + 0.218,
          0.09,
          0.46,
          0.047,
          0.58,
          0x877566,
          0.31 * sign,
        );
        for (let a = 0; a < 4; a++)
          beam(
            -sign * (0.1 + a * 0.05),
            h + 0.295,
            0.28,
            0.015,
            0.24 + random() * 0.2,
            0.014,
            ash,
            random() - 0.5,
          );
      }
    }
    if (clinic) {
      beam(0, 0.62, 0, 0.75, 0.05, 0.72, concrete);
      beam(0, 0.657, 0, 0.4, 0.035, 0.12, 0xd52e24);
      beam(0, 0.658, 0, 0.12, 0.035, 0.4, 0xd52e24);
    }
    debris(16);
    return;
  }
  // Roof panels, exposed rafters and staggered wall fragments.
  const stripped = feature === 8 || random() < 0.26;
  const side = random() > 0.5 ? 1 : -1;
  beam(0, 0.036, 0, 0.74, 0.071, 0.69, 0x645445);
  beam(0, 0.28, -0.31, 0.72, 0.52, 0.08, 0x927b65);
  for (const dir of [-1, 1]) {
    beam(dir * 0.32, 0.22, 0, 0.075, 0.4, 0.65, 0xb39a7b);
    for (let j = 0; j < 4; j++) {
      const h = 0.14 + random() * 0.38;
      beam(dir * (0.14 + j * 0.061), h / 2, 0.325, 0.069, h, 0.08, 0xb8a184);
    }
    for (const z of [-0.32, 0.02, 0.325]) {
      if (stripped && z > 0) continue;
      beam(dir * 0.32, 0.267, z, 0.048, 0.56, 0.052, ash);
      beam(dir * 0.175, 0.636, z, 0.46, 0.046, 0.046, ash, -dir * 0.62);
    }
    for (let j = 0; j < 7; j++) {
      if (stripped || random() < (dir === side ? 0.6 : 0.15)) continue;
      beam(
        dir * 0.192,
        0.667,
        j * 0.113 - 0.34,
        0.506,
        0.043,
        0.113,
        j % 3 === 0 ? 0x843820 : 0xb34b29,
        -dir * 0.617,
      );
    }
  }
  beam(0.18, 0.51, -0.23, 0.12, 0.9, 0.126, 0x664b3d, 0.054);
  beam(0.19, 0.963, -0.23, 0.15, 0.05, 0.16, ash);
  beam(0.02, 0.2, 0.36, 0.7, 0.056, 0.066, 0x553323, side * 0.47, 0.26);
  debris(18);
}
