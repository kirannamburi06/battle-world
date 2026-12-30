import * as T from "three";
import { toScene, type Grid, type Position } from "./coordinates";
import type { Vision } from "./vision";

export type Observer = Position & { name: string; vision: Vision };

export function inSight(a: Observer, p: Position) {
  const { radius, mask } = a.vision;
  const x = p.x - a.x + radius,
    y = p.y - a.y + radius,
    size = radius * 2 + 1;
  return x >= 0 && y >= 0 && x < size && y < size && mask[y * size + x] === "1";
}

// Sample the server's row-major mask directly in world space. Apply only to
// scenery. Characters are shown as complete models using the contact list.
export function sceneryFog(scene: T.Scene, grid: Grid) {
  const origin = { value: new T.Vector2() };
  const enabled = { value: false };
  const mask = new T.DataTexture(new Uint8Array(1), 1, 1, T.RedFormat);
  mask.minFilter = mask.magFilter = T.LinearFilter;
  mask.needsUpdate = true;
  const materials = new Set<T.Material>();
  const lights: T.PointLight[] = [];
  scene.traverse((o) => {
    if (o instanceof T.PointLight) lights.push(o);
    if (o instanceof T.Mesh) materials.add(o.material);
  });
  for (const material of materials) {
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, {
        sightOrigin: origin,
        sightMask: { value: mask },
        useSight: enabled,
      });
      shader.vertexShader =
        "varying vec2 sightXZ;\n" +
        shader.vertexShader.replace(
          "#include <project_vertex>",
          `
       #include <project_vertex>
       vec4 localSight = vec4(transformed,1.);
       #ifdef USE_INSTANCING
         localSight = instanceMatrix * localSight;
       #endif
       sightXZ=(modelMatrix * localSight).xz;
     `,
        );
      shader.fragmentShader =
        "varying vec2 sightXZ; uniform vec2 sightOrigin; uniform sampler2D sightMask; uniform bool useSight;\n" +
        shader.fragmentShader
          .replace(
            "#include <clipping_planes_fragment>",
            `
       #include <clipping_planes_fragment>
       float visibility=1.;
       if(useSight){
         ivec2 tile=ivec2(floor((sightXZ-sightOrigin)*8.0+0.5));
         if(any(lessThan(tile,ivec2(0))) || any(greaterThanEqual(tile,textureSize(sightMask,0)))) discard;
         if(texelFetch(sightMask,tile,0).r == 0.) discard;
         vec2 uv=((sightXZ-sightOrigin)*8.+0.5)/vec2(textureSize(sightMask,0));
         visibility=texture2D(sightMask,uv).r;
       }
     `,
          )
          .replace(
            "#include <fog_fragment>",
            `\n#include <fog_fragment>\n gl_FragColor.rgb=mix(vec3(0.063,0.110,0.145),gl_FragColor.rgb,visibility);`,
          );
    };
  }
  let last: string | undefined;
  function update(a?: Observer) {
    enabled.value = !!a;
    if (!a) {
      for (const light of lights) light.visible = true;
      return;
    }
    const { radius, mask: bits } = a.vision;
    const p = toScene({ x: a.x - radius, y: a.y - radius }, grid);
    origin.value.set(p.x, p.z);
    if (bits !== last) {
      const size = radius * 2 + 1;
      if (mask.image.width !== size) mask.dispose();
      const data = new Uint8Array(size * size);
      // Feather only the inside edge. Unseen tiles always stay at zero.
      for (let i = 0; i < data.length; i++) {
        if (bits[i] !== "1") continue;
        const x = i % size,
          y = Math.floor(i / size);
        let depth = Math.min(x + 1, y + 1, size - x, size - y, 5);
        for (let d = 1; d < depth; d++) {
          if (
            [i - d, i + d, i - d * size, i + d * size].some(
              (j) => bits[j] !== "1",
            )
          )
            depth = d;
        }
        data[i] = depth * 51;
      }
      mask.image = { data, width: size, height: size };
      mask.needsUpdate = true;
      last = bits;
    }
    for (const light of lights) {
      const x = Math.round((light.position.x - p.x) * 8),
        y = Math.round((light.position.z - p.z) * 8);
      light.visible = inSight(a, { x: x + a.x - radius, y: y + a.y - radius });
    }
  }
  return { update, dispose: () => mask.dispose() };
}
