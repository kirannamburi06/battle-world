import * as T from "three";

export type VisibleHealth = { hp: number; incapacitated: boolean };

export function survivor(
  color: string,
  i: number,
  box: T.BufferGeometry,
  rock: T.BufferGeometry,
) {
  const materials: T.MeshLambertMaterial[] = [];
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
    materials.push(m.material);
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

  const eyes = [-1, 1].map((s) =>
    part(s * 0.16, 2, 0.375, 0.08, 0.1, 0.08, "#281c21"),
  );
  // Attach parts in their standing positions, then rotate around anatomical pivots.
  function joint(parent: T.Group, x: number, y: number, z = 0) {
    const pivot = new T.Group();
    pivot.position.set(x, y, z);
    parent.add(pivot);
    return pivot;
  }
  const upper = joint(body, 0, 0.82);
  const head = joint(upper, 0, 0.78);
  for (const mesh of [...body.children]) {
    if (mesh instanceof T.Mesh)
      (mesh.position.y > 1.6 ? head : upper).attach(mesh);
  }
  const limbs = [-1, 1].map((s) => {
    const shoulder = joint(upper, s * 0.53, 0.75);
    shoulder.attach(part(s * 0.53, 1.24, 0, 0.25, 0.7, 0.48, color));
    shoulder.attach(part(s * 0.53, 0.83, 0, 0.23, 0.25, 0.33, skin));
    const hip = joint(body, s * 0.22, 0.82);
    const knee = joint(hip, 0, -0.37);
    const boot = joint(knee, 0, -0.33);
    hip.attach(part(s * 0.22, 0.64, 0, 0.33, 0.43, 0.42, "#293143"));
    knee.attach(part(s * 0.22, 0.29, 0, 0.33, 0.38, 0.4, "#293143"));
    boot.attach(part(s * 0.22, 0.122, 0.05, 0.364, 0.24, 0.59, "#201f1e"));
    return { shoulder, hip, knee, boot, s };
  });
  // Rotate only the figure. Selection and recovery rings stay on the ground.
  const figure = new T.Group();
  figure.add(...body.children.slice());
  body.add(figure);
  const ring = new T.Mesh(
    new T.RingGeometry(0.88, 0.98, 32),
    new T.MeshBasicMaterial({ color: 0xffed97, side: T.DoubleSide }),
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.y = 0.12;
  body.add(ring);

  const pulse = new T.Mesh(
    new T.RingGeometry(0.89, 1.05, 32),
    new T.MeshBasicMaterial({
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
    }),
  );
  pulse.rotation.x = -Math.PI / 2;
  pulse.position.y = 0.14;
  body.add(pulse);
  // A separate rising ring keeps energy visible during health changes.
  const charge = new T.Mesh(pulse.geometry, pulse.material.clone());
  charge.name = "energy-gain";
  charge.material.color.setHex(0xffc21a);
  charge.rotation.x = -Math.PI / 2;
  charge.visible = false;
  body.add(charge);
  let previousEnergy: number | undefined,
    gainStart = -Infinity;
  function updateEnergy(level: number, reset: boolean, now: number) {
    if (reset) gainStart = -Infinity;
    else if (previousEnergy !== undefined && level > previousEnergy)
      gainStart = now;
    previousEnergy = level;
  }
  body.scale.setScalar(0.222);
  body.visible = false;
  let hp: number | undefined,
    down = false,
    resting = false,
    sleeping = false,
    recline = 0,
    seated = 0,
    flashStart = -Infinity;
  function updateHealth(
    health: VisibleHealth,
    reset: boolean,
    now: number,
    initialTick: boolean,
    rest = false,
    asleep = false,
  ) {
    down = health.incapacitated;
    sleeping = asleep && !down;
    resting = rest && !sleeping;
    if (reset || hp === undefined || (initialTick && health.hp > hp)) {
      flashStart = -Infinity;
      seated = Number(down || resting);
      recline = Number(sleeping);
    } else if (health.hp !== hp) {
      flashStart = now;
      pulse.material.color.setHex(health.hp < hp ? 0xff2028 : 0x21ff76);
    }
    hp = health.hp;
  }
  function animate(
    now: number,
    stride: number,
    elapsed: number,
    reduced: boolean,
  ) {
    const age = Math.max(0, now - flashStart);
    const amount = 1 - T.MathUtils.smoothstep(age, 120, 750);
    pulse.visible = amount > 0;
    pulse.material.opacity = amount * 0.92;
    pulse.scale.setScalar(reduced ? 1.2 : 1.02 + 0.85 * (1 - amount));
    const gainAge = Math.max(0, now - gainStart);
    const gain = 1 - T.MathUtils.smoothstep(gainAge, 160, 800);
    charge.visible = gain > 0;
    charge.material.opacity = gain;
    charge.position.y = reduced ? 0.5 : 0.24 + 1.9 * Math.min(1, gainAge / 800);
    charge.scale.setScalar(reduced ? 1 : 1.15 - 0.4 * (1 - gain));
    // HP effects take priority on the body when both change.
    const healingOrHit = amount > 0;
    const glow = healingOrHit ? pulse.material.color : charge.material.color;
    const intensity = healingOrHit ? amount * 1.15 : gain * 0.72;
    for (const mat of materials) {
      mat.emissive.copy(glow);
      mat.emissiveIntensity = intensity * (reduced ? 0.4 : 1);
    }
    const target = Number(down || resting);
    if (reduced) seated = target;
    else
      seated = T.MathUtils.clamp(
        target,
        seated - elapsed * 3,
        seated + elapsed * 3,
      );
    const sit = T.MathUtils.smoothstep(seated, 0, 1);
    const goal = Number(sleeping);
    recline = reduced
      ? goal
      : T.MathUtils.clamp(goal, recline - elapsed * 2, recline + elapsed * 2);
    const lie = T.MathUtils.smoothstep(recline, 0, 1);
    for (const eye of eyes)
      eye.scale.set(0.08 + 0.04 * lie, 0.1 - 0.08 * lie, 0.08);
    const angle = (lie * Math.PI) / 2;
    figure.rotation.z = angle;
    const breath = reduced ? 0 : Math.sin(now * 0.002) * 0.02;
    figure.position.set(
      Math.sin(angle) * 1.23,
      Math.sin(angle) * (0.61 + breath),
      0,
    );
    // Project the two leg segments onto the vertical axis so the
    // boots stay on the ground as the knees bend.
    const thigh = -1.94 * sit;
    const shin = -0.76 * sit;
    upper.position.y = 0.12 + 0.37 * Math.cos(thigh) + 0.33 * Math.cos(shin);
    upper.rotation.x = (down ? 0.23 : -0.08) * sit;
    head.rotation.x = (down ? 0.32 : 0.08) * sit;
    for (const { hip, knee, boot, shoulder, s } of limbs) {
      hip.position.y = upper.position.y;
      hip.rotation.x = thigh - s * stride * (1 - sit) - 0.48 * lie;
      knee.rotation.x = shin - thigh + 0.82 * lie;
      boot.rotation.x = -shin;
      shoulder.rotation.x = -1.08 * sit - 1.15 * lie;
    }
    return sit;
  }
  return {
    body,
    ring,
    lying: () => T.MathUtils.smoothstep(recline, 0, 1),
    updateHealth,
    updateEnergy,
    animate,
  };
}
