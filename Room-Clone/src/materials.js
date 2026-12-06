// The material library. Built once after fonts are ready.

import * as THREE from 'three';
import * as T from './textures.js';

export const M = {};

export function buildMaterials() {
  // ---- wood
  const wood = T.woodCanvases();
  const woodMap = T.tex(wood.color, { srgb: true, wrap: true });
  const woodData = T.tex(wood.data, { wrap: true });
  M.walnut = new THREE.MeshPhysicalMaterial({
    map: woodMap, roughnessMap: woodData, bumpMap: woodData, bumpScale: 0.5,
    roughness: 1, metalness: 0, clearcoat: 0.32, clearcoatRoughness: 0.36,
  });
  M.ebony = M.walnut.clone();
  M.ebony.color.set(0x4a3f3a);
  M.ebony.clearcoat = 0.4;
  M.ebony.clearcoatRoughness = 0.33;
  M.pale = M.walnut.clone(); // drawer linings, lighter fruitwood
  M.pale.color.set(0xd9b08a);
  M.pale.clearcoat = 0.15;
  const tMap = woodMap.clone(); tMap.repeat.set(3, 3);
  const tData = woodData.clone(); tData.repeat.set(3, 3);
  M.table = new THREE.MeshPhysicalMaterial({
    map: tMap, roughnessMap: tData, bumpMap: tData, bumpScale: 0.6, color: 0x84705f,
    roughness: 1, clearcoat: 0.22, clearcoatRoughness: 0.45,
  });

  // ---- brass family
  const b = T.brassCanvases();
  const bMap = T.tex(b.color, { srgb: true, wrap: true });
  const bData = T.tex(b.data, { wrap: true });
  M.brass = new THREE.MeshStandardMaterial({ map: bMap, roughnessMap: bData, bumpMap: bData, bumpScale: 0.25, metalness: 1, roughness: 1 });
  M.brassDark = M.brass.clone();
  M.brassDark.color.set(0xa58d70);
  M.brassBright = M.brass.clone();
  M.brassBright.color.set(0xfff0d0);
  M.brassBright.roughness = 0.65;
  M.copper = M.brass.clone();
  M.copper.color.set(0xff9a78);
  M.bronze = M.brass.clone();
  M.bronze.color.set(0xd9a070);

  const kn = T.tex(T.knurlCanvas(), { wrap: true });
  M.knurl = M.brass.clone();
  M.knurl.bumpMap = kn;
  M.knurl.roughnessMap = kn;
  M.knurl.bumpScale = 1.6;
  const th = T.tex(T.threadCanvas(), { wrap: true, repeat: [3, 34] });
  M.thread = M.brass.clone();
  M.thread.bumpMap = th;
  M.thread.roughnessMap = th;
  M.thread.bumpScale = 2.2;
  M.thread.color.set(0xf2d9a8);

  // ---- steels
  M.steel = new THREE.MeshStandardMaterial({ color: 0xc9ccd2, metalness: 1, roughness: 0.9, roughnessMap: bData });
  M.chrome = new THREE.MeshStandardMaterial({ color: 0xf2f3f5, metalness: 1, roughness: 0.07 });
  M.iron = new THREE.MeshStandardMaterial({ color: 0x3c3e44, metalness: 1, roughness: 1.4, roughnessMap: bData });
  M.blued = new THREE.MeshStandardMaterial({ color: 0x2b3f96, metalness: 1, roughness: 0.28 });
  const pl = T.perlageCanvases();
  M.perlage = new THREE.MeshStandardMaterial({
    map: T.tex(pl.color, { srgb: true }), roughnessMap: T.tex(pl.data), bumpMap: T.tex(pl.data), bumpScale: 0.5,
    metalness: 1, roughness: 1,
  });

  // ---- soft goods
  M.ink = new THREE.MeshStandardMaterial({ color: 0x0b0806, roughness: 0.95, metalness: 0 });
  M.velvet = new THREE.MeshPhysicalMaterial({ color: 0x4b0d16, roughness: 1, sheen: 1, sheenColor: new THREE.Color(0xe0606e), sheenRoughness: 0.45 });
  M.velvetBlue = new THREE.MeshPhysicalMaterial({ color: 0x0d1a3c, roughness: 1, sheen: 1, sheenColor: new THREE.Color(0x6a86d8), sheenRoughness: 0.45 });
  const le = T.leatherCanvases();
  const leMap = T.tex(le.color, { srgb: true, wrap: true, repeat: [5, 5] });
  const leData = T.tex(le.data, { wrap: true, repeat: [5, 5] });
  M.leather = new THREE.MeshStandardMaterial({ map: leMap, roughnessMap: leData, bumpMap: leData, bumpScale: 1.2, roughness: 1 });

  // ---- glass, gems, enamel
  M.glass = new THREE.MeshPhysicalMaterial({
    color: 0x000000, roughness: 0.03, metalness: 0, transparent: true,
    blending: THREE.AdditiveBlending, depthWrite: false, envMapIntensity: 1.6,
  });
  M.garnet = new THREE.MeshPhysicalMaterial({ color: 0x7c0612, roughness: 0.06, clearcoat: 1, emissive: 0x4a0006, emissiveIntensity: 0.9 });
  M.enamel = new THREE.MeshPhysicalMaterial({ color: 0x12307c, roughness: 0.18, clearcoat: 1, clearcoatRoughness: 0.08 });
  M.enamelRed = new THREE.MeshPhysicalMaterial({ color: 0x8a2412, roughness: 0.2, clearcoat: 1, clearcoatRoughness: 0.08 });
  M.moonstone = new THREE.MeshPhysicalMaterial({ color: 0xdde6f2, roughness: 0.3, clearcoat: 0.7, emissive: 0x1c2a44, emissiveIntensity: 0.5 });
  M.wax = new THREE.MeshPhysicalMaterial({ color: 0x6a0d12, roughness: 0.35, clearcoat: 0.4 });
  M.candle = new THREE.MeshStandardMaterial({ color: 0xe8dcc0, roughness: 0.6, emissive: 0x3a2410, emissiveIntensity: 0.6 });

  const sky = T.skyCanvases(1024, 77);
  M.sky = new THREE.MeshPhysicalMaterial({
    map: T.tex(sky.color, { srgb: true }), emissiveMap: T.tex(sky.emissive, { srgb: true }),
    emissive: 0xffe2a8, emissiveIntensity: 0.55, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.1,
  });
  const sky2 = T.skyCanvases(512, 5, { ring: false });
  M.skySmall = new THREE.MeshPhysicalMaterial({
    map: T.tex(sky2.color, { srgb: true }), emissiveMap: T.tex(sky2.emissive, { srgb: true }),
    emissive: 0xffe2a8, emissiveIntensity: 0.35, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.1,
  });
  return M;
}

/** Brass engraved by a canvas drawing function (see textures.engravedCanvases). */
export function engraved(w, h, draw, opts = {}) {
  const c = T.engravedCanvases(w, h, draw, opts);
  const data = T.tex(c.data);
  const m = new THREE.MeshStandardMaterial({
    map: T.tex(c.color, { srgb: true }), roughnessMap: data, bumpMap: data,
    bumpScale: opts.bump ?? 1.4, metalness: 1, roughness: 1,
  });
  if (opts.tint) m.color.set(opts.tint);
  return m;
}

// --------------------------------------------------- the glass's hidden layer ---
export const lensUniforms = {
  uLensPos: { value: new THREE.Vector2(-9999, -9999) }, // drawing-buffer pixels, GL origin
  uLensR: { value: 0 },
  uTime: { value: 0 },
};

/**
 * Writing that only exists inside the Vesper Glass. `map` is a white-on-black mask.
 * Under the glass the surface it lies on falls dark (by `shade`) and the ink glows on top,
 * so it reads as well on pale paper as on brass.
 */
export function hiddenMaterial(map, color = 0x7fd8ff, gain = 2.6, shade = 0.74) {
  return new THREE.ShaderMaterial({
    uniforms: { ...lensUniforms, map: { value: map }, color: { value: new THREE.Color(color) }, gain: { value: gain }, shade: { value: shade } },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `
      uniform sampler2D map; uniform vec3 color; uniform float gain, shade;
      uniform vec2 uLensPos; uniform float uLensR; uniform float uTime;
      varying vec2 vUv;
      void main(){
        float d = distance(gl_FragCoord.xy, uLensPos);
        float m = 1.0 - smoothstep(uLensR * 0.74, uLensR * 0.83, d);
        if (uLensR < 1.0 || m < 0.01) discard;
        float a = texture2D(map, vUv).r;
        float pulse = 0.82 + 0.18 * sin(uTime * 2.2 + vUv.x * 9.0 + vUv.y * 5.0);
        gl_FragColor = vec4(color * a * m * pulse * gain, shade * m);
      }`,
    transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  });
}
