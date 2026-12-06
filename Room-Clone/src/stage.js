// Renderer, lighting, the observatory room around the table, and post-processing.

import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { SMAAPass } from 'three/addons/postprocessing/SMAAPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import * as T from './textures.js';
import { M, buildMaterials, lensUniforms } from './materials.js';
import { lathe, mesh, planarUVxz, bake } from './geo.js';
import { TAU, rng } from './util.js';

const _right = new THREE.Vector3();

const FinalShader = {
  uniforms: {
    tDiffuse: { value: null },
    uRes: { value: new THREE.Vector2(1, 1) },
    uLens: { value: new THREE.Vector2(0.5, 0.5) }, // uv
    uLensR: { value: 0 }, // fraction of height
    uTime: { value: 0 },
    uFade: { value: 0 },
    uVig: { value: 0.72 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 uRes; uniform vec2 uLens;
    uniform float uLensR, uTime, uFade, uVig;
    varying vec2 vUv;
    float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    void main(){
      vec2 uv = vUv;
      vec2 asp = vec2(uRes.x / uRes.y, 1.0);
      vec3 col;
      vec2 d = (uv - uLens) * asp;
      float r = uLensR > 0.001 ? length(d) / uLensR : 99.0;
      if (r < 1.0) {
        // the Vesper Glass: magnified, cooled, fringed at the rim
        float k = mix(0.80, 0.84, r * r);
        vec2 suv = uLens + (uv - uLens) * k;
        vec2 dir = normalize(d + 1e-6) / asp;
        float ca = 0.0035 * r * r;
        col.r = texture2D(tDiffuse, suv + dir * ca).r;
        col.g = texture2D(tDiffuse, suv).g;
        col.b = texture2D(tDiffuse, suv - dir * ca).b;
        float l = dot(col, vec3(0.3, 0.6, 0.1));
        col = mix(col, l * vec3(0.50, 0.72, 1.20), 0.62) * 0.82;
        col *= 1.0 - 0.7 * smoothstep(0.80, 1.0, r);
        col += vec3(0.20, 0.42, 0.9) * 0.05 * pow(r, 5.0);
      } else {
        col = texture2D(tDiffuse, uv).rgb;
        if (r < 1.11) {
          // brass rim
          float t = (r - 1.0) / 0.11;
          float bevel = sin(t * 3.14159);
          float ang = atan(d.y, d.x);
          float spec = pow(max(0.0, sin(ang + 0.9)), 10.0) + 0.5 * pow(max(0.0, sin(ang + 3.9)), 18.0);
          float knurl = 0.85 + 0.15 * sin(ang * 140.0) * step(0.55, t);
          col = vec3(0.50, 0.33, 0.11) * (0.18 + 0.95 * bevel) * knurl + vec3(1.0, 0.86, 0.6) * spec * bevel * 1.4;
        } else if (r < 1.4) {
          col *= mix(0.45, 1.0, smoothstep(1.11, 1.4, r));
        }
      }
      // vignette
      vec2 v = (uv - 0.5) * vec2(1.0, 1.08);
      float vg = smoothstep(0.86, 0.22, length(v));
      col *= mix(1.0 - uVig, 1.0, vg);
      // film grain
      col += (hash(uv * uRes + fract(uTime) * 91.7) - 0.5) * 0.014;
      gl_FragColor = vec4(max(col, 0.0) * uFade, 1.0);
    }`,
};

// Bump-mapped surfaces seen exactly edge-on can emit a NaN; bloom would smear a single
// bad pixel into a black block. This pass scrubs them and caps runaway highlights.
const ScrubShader = {
  uniforms: { tDiffuse: { value: null }, uMax: { value: 7.0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float uMax; varying vec2 vUv;
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      if (!(c.r >= 0.0 && c.r < 1e6)) c.r = 0.0;
      if (!(c.g >= 0.0 && c.g < 1e6)) c.g = 0.0;
      if (!(c.b >= 0.0 && c.b < 1e6)) c.b = 0.0;
      float m = max(c.r, max(c.g, c.b));
      if (m > uMax) c *= uMax / m;
      gl_FragColor = vec4(c, 1.0);
    }`,
};

/**
 * Draws the room, then (when something is held up) the inspection scene over it, into
 * one multisampled HDR target of its own, and hands the scrubbed result to the composer.
 * Only this target is multisampled: the full-screen passes after it have no edges to smooth.
 */
class ScenePass extends Pass {
  constructor(scene, camera, over, samples) {
    super();
    this.scene = scene;
    this.camera = camera;
    this.over = over; // { scene, camera, enabled }
    this.target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples });
    this.quad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.clone(ScrubShader.uniforms),
      vertexShader: ScrubShader.vertexShader,
      fragmentShader: ScrubShader.fragmentShader,
      depthTest: false, depthWrite: false,
    }));
  }

  setSize(w, h) {
    this.target.setSize(w, h);
  }

  render(renderer, writeBuffer) {
    const auto = renderer.autoClear;
    renderer.setRenderTarget(this.target);
    renderer.autoClear = true;
    renderer.render(this.scene, this.camera);
    if (this.over.enabled) {
      renderer.autoClear = false;
      renderer.clearDepth();
      renderer.render(this.over.scene, this.over.camera);
    }
    renderer.autoClear = auto;
    this.quad.material.uniforms.tDiffuse.value = this.target.texture;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.quad.render(renderer);
  }

  dispose() {
    this.target.dispose();
    this.quad.dispose();
  }
}

function bakeEnvironment(renderer, wall, panels) {
  const env = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.BoxGeometry(12, 7, 12), new THREE.MeshBasicMaterial({ color: wall, side: THREE.BackSide }));
  room.position.y = 2;
  env.add(room);
  for (const [w, h, col, k, x, y, z] of panels) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z);
    m.lookAt(0, 0.3, 0);
    env.add(m);
  }
  const pm = new THREE.PMREMGenerator(renderer);
  const rt = pm.fromScene(env, 0.035);
  pm.dispose();
  return rt.texture;
}

/** The dark observatory, as the casket's metal sees it. */
function buildEnvironment(renderer) {
  return bakeEnvironment(renderer, 0x141110, [
    [1.3, 1.3, 0xffd9a0, 34, 0.6, 5.2, 1.0], // the lamp overhead
    [4.0, 2.6, 0xffb070, 1.5, -3.5, 2.2, 4.5], // warm bounce, front-left
    [2.2, 3.6, 0x86a8ff, 1.3, -3.2, 2.0, -5.2], // the window
    [5.0, 1.0, 0xff9050, 0.7, 4.5, 0.2, -3.0], // low embers
    [0.5, 0.5, 0xffc880, 9, 4.8, 2.6, 2.6], // a far candle
    [8, 8, 0x1a120c, 1.0, 0, -1.2, 0], // floor
    [2.6, 2.6, 0xa07a50, 0.85, 0, -0.3, 0], // the lamplit table top, bouncing warm light up
  ]);
}

/** An item held up to the lamp: broad soft sources so that flat brass has something to mirror. */
function buildInspectEnvironment(renderer) {
  return bakeEnvironment(renderer, 0x1d1a18, [
    [3.2, 3.2, 0xffe2bc, 8, 3.0, 4.2, 3.6], // the lamp, close, upper right
    [6.0, 4.0, 0xffe6cc, 1.25, 0, 1.2, 5.8], // the lit room behind the viewer
    [3.0, 4.0, 0x9fb4ff, 1.9, -5.0, 1.6, 1.5], // window light from the left
    [2.2, 2.2, 0xffc890, 4.5, -1.5, 3.4, -4.5], // rim
    [7, 7, 0x8a6a48, 0.8, 0, -1.4, 0], // table bounce
  ]);
}

function flameTexture() {
  const c = T.canvas(64, 128), x = c.getContext('2d');
  const g = x.createRadialGradient(32, 92, 2, 32, 76, 52);
  g.addColorStop(0, 'rgba(255,250,225,1)');
  g.addColorStop(0.25, 'rgba(255,214,120,0.95)');
  g.addColorStop(0.6, 'rgba(255,128,30,0.45)');
  g.addColorStop(1, 'rgba(255,60,0,0)');
  x.fillStyle = g;
  x.beginPath();
  x.moveTo(32, 4);
  x.bezierCurveTo(46, 48, 58, 78, 50, 104);
  x.bezierCurveTo(44, 124, 20, 124, 14, 104);
  x.bezierCurveTo(6, 78, 20, 48, 32, 4);
  x.fill();
  const b = x.createRadialGradient(32, 116, 1, 32, 116, 16);
  b.addColorStop(0, 'rgba(90,140,255,0.8)');
  b.addColorStop(1, 'rgba(60,90,255,0)');
  x.fillStyle = b;
  x.fillRect(0, 96, 64, 32);
  return T.tex(c, { srgb: true });
}

export function createStage(canvasEl, quality) {
  const renderer = new THREE.WebGLRenderer({ canvas: canvasEl, antialias: false, powerPreference: 'high-performance', stencil: false });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  renderer.info.autoReset = false;
  T.setMaxAnisotropy(renderer.capabilities.getMaxAnisotropy());
  buildMaterials();

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x020306);
  scene.fog = new THREE.FogExp2(0x03040a, 0.2);
  const camera = new THREE.PerspectiveCamera(32, 1, 0.02, 40);

  scene.environment = buildEnvironment(renderer);
  scene.environmentIntensity = 0.55;

  // ---- lights
  const key = new THREE.SpotLight(0xffd3a0, 120, 9, 0.36, 0.75, 2);
  key.position.set(0.95, 2.0, 1.45);
  key.target.position.set(0, 0.18, 0);
  key.castShadow = true;
  key.shadow.mapSize.set(quality.shadow, quality.shadow);
  key.shadow.camera.near = 1.2;
  key.shadow.camera.far = 4.2;
  key.shadow.bias = -0.00035;
  key.shadow.normalBias = 0.004;
  key.shadow.radius = 5;
  scene.add(key, key.target);

  const moon = new THREE.DirectionalLight(0x6f8fe6, 0.3);
  moon.position.set(-2.6, 1.5, -3.0);
  scene.add(moon);
  const bounce = new THREE.DirectionalLight(0xff9a5a, 0.16);
  bounce.position.set(1.5, 0.2, 2.5);
  scene.add(bounce);
  scene.add(new THREE.HemisphereLight(0x23273a, 0x160d07, 0.2));
  // a faint light that travels with the viewer: it makes the brass glint as you move
  const hand = new THREE.PointLight(0xffe6c8, 0.42, 3.5, 2);
  scene.add(hand);

  // ---- the table
  const room = new THREE.Group();
  scene.add(room);
  const top = lathe([[0, 0], [0.60, 0], [0.625, -0.004], [0.642, -0.014], [0.636, -0.026], [0.615, -0.034], [0.61, -0.052], [0, -0.052]], 96);
  planarUVxz(top, 1 / 1.3);
  room.add(mesh(top, M.table));
  const leather = new THREE.CircleGeometry(0.5, 96);
  leather.rotateX(-Math.PI / 2);
  const le = mesh(leather, M.leather, 0, 0.0006, 0);
  le.castShadow = false;
  room.add(le);
  const gilt = lathe([[0.498, 0.0004], [0.499, 0.0016], [0.507, 0.0016], [0.508, 0.0004]], 128);
  room.add(mesh(gilt, M.brassBright));
  const gilt2 = lathe([[0.478, 0.0004], [0.4785, 0.0012], [0.4815, 0.0012], [0.482, 0.0004]], 128);
  room.add(mesh(gilt2, M.brassBright));
  const ped = lathe([[0.11, -0.05], [0.13, -0.1], [0.07, -0.2], [0.06, -0.5], [0.1, -0.66], [0.3, -0.76], [0.32, -0.8]], 32);
  room.add(mesh(ped, M.table));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.MeshStandardMaterial({ color: 0x0d0a08, roughness: 0.9 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.8;
  floor.receiveShadow = true;
  room.add(floor);

  // ---- the window and what stands before it
  const win = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 3.4), new THREE.MeshBasicMaterial({ map: T.tex(T.windowCanvas(), { srgb: true }), fog: false, color: 0x6e7aa0 }));
  win.position.set(-1.9, 1.05, -3.6);
  win.lookAt(0.2, 0.9, 0);
  room.add(win);
  const tele = new THREE.Group();
  const tube = mesh(new THREE.CylinderGeometry(0.05, 0.062, 1.0, 20), M.brassDark);
  tube.rotation.z = 0.9;
  tube.position.set(0, 0.62, 0);
  tele.add(tube);
  const eye = mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.25, 16), M.brassDark);
  eye.rotation.z = 0.9;
  eye.position.set(0.47, 0.25, 0);
  tele.add(eye);
  for (let i = 0; i < 3; i++) {
    const leg = mesh(new THREE.CylinderGeometry(0.012, 0.018, 1.5, 8), M.ebony);
    const a = (i / 3) * TAU + 0.4;
    leg.position.set(Math.cos(a) * 0.26, -0.2, Math.sin(a) * 0.26);
    leg.rotation.z = -Math.cos(a) * 0.36;
    leg.rotation.x = Math.sin(a) * 0.36;
    tele.add(leg);
  }
  tele.position.set(-1.25, 0, -2.2);
  tele.rotation.y = 0.9;
  room.add(tele);

  // ---- candle
  const candle = new THREE.Group();
  candle.add(mesh(lathe([[0, 0], [0.052, 0], [0.056, 0.004], [0.05, 0.008], [0.03, 0.006], [0.014, 0.012], [0.016, 0.03], [0.012, 0.034], [0, 0.034]], 40), M.brass));
  candle.add(mesh(new THREE.TorusGeometry(0.013, 0.003, 8, 20), M.brass, 0.062, 0.008, 0));
  const waxGeo = lathe([[0, 0.03], [0.0105, 0.03], [0.0105, 0.118], [0.009, 0.122], [0.004, 0.119], [0, 0.119]], 20);
  candle.add(mesh(waxGeo, M.candle));
  candle.add(mesh(new THREE.CylinderGeometry(0.0006, 0.0006, 0.008, 5), M.ink, 0, 0.123, 0));
  const flame = new THREE.Sprite(new THREE.SpriteMaterial({ map: flameTexture(), blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, color: new THREE.Color(2.2, 1.9, 1.5) }));
  flame.scale.set(0.02, 0.042, 1);
  flame.position.set(0, 0.143, 0);
  flame.raycast = () => {};
  candle.add(flame);
  const candleLight = new THREE.PointLight(0xff9a4a, 0.2, 2.2, 2);
  candleLight.position.set(0, 0.15, 0);
  candle.add(candleLight);
  candle.position.set(-0.33, 0, -0.3);
  room.add(candle);
  bake(candle);

  // ---- dust in the lamplight
  const N = quality.dust;
  const pos = new Float32Array(N * 3), seed = new Float32Array(N);
  const r = rng(12);
  for (let i = 0; i < N; i++) {
    const a = r() * TAU, rad = Math.sqrt(r()) * 0.85;
    pos[i * 3] = Math.cos(a) * rad;
    pos[i * 3 + 1] = r() * 1.3;
    pos[i * 3 + 2] = Math.sin(a) * rad;
    seed[i] = r() * 100;
  }
  const dg = new THREE.BufferGeometry();
  dg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  dg.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
  const dustMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, map: { value: T.tex(T.dotCanvas()) }, uScale: { value: 1 }, uSwirl: { value: 0 } },
    vertexShader: `
      attribute float seed; uniform float uTime, uScale, uSwirl; varying float vA;
      void main(){
        vec3 p = position;
        float t = uTime * 0.05 + seed;
        p.x += sin(t * 1.3 + seed) * 0.06; p.z += cos(t * 1.1 + seed * 1.7) * 0.06;
        p.y = mod(p.y + uTime * (0.004 + fract(seed) * 0.006) + uSwirl * fract(seed * 3.1) * 0.5, 1.3);
        float a = uSwirl * (1.2 + fract(seed * 7.0));
        p.xz = mat2(cos(a), -sin(a), sin(a), cos(a)) * p.xz;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        float beam = 1.0 - smoothstep(0.25, 0.7, length(p.xz - vec2(0.12, 0.2) * (1.0 - p.y / 1.3)));
        vA = (0.15 + 0.85 * beam) * (0.4 + 0.6 * fract(seed * 13.7)) * smoothstep(0.0, 0.08, p.y) * smoothstep(1.3, 1.1, p.y);
        gl_PointSize = uScale * (1.4 + fract(seed * 5.3) * 2.2) / max(0.2, -mv.z);
      }`,
    fragmentShader: `uniform sampler2D map; varying float vA; void main(){ float a = texture2D(map, gl_PointCoord).a; gl_FragColor = vec4(vec3(1.0, 0.86, 0.62) * a * vA * 0.5, 1.0); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const dust = new THREE.Points(dg, dustMat);
  dust.frustumCulled = false;
  dust.raycast = () => {};
  scene.add(dust);

  // ---- the inspection scene (an item held up to the light)
  const inspectScene = new THREE.Scene();
  inspectScene.environment = buildInspectEnvironment(renderer);
  inspectScene.environmentIntensity = 1.0;
  const inspectCam = new THREE.PerspectiveCamera(30, 1, 0.01, 5);
  inspectCam.position.set(0, 0, 0.32);
  // The veil dims the room behind a held item. It must be drawn before the item, so it
  // sits in the opaque queue (not `transparent`) and blends by hand.
  const veil = new THREE.Mesh(new THREE.PlaneGeometry(4, 4), new THREE.MeshBasicMaterial({
    color: 0x020203, opacity: 0, depthWrite: false, depthTest: false,
    blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  }));
  veil.position.z = -0.6;
  veil.renderOrder = -10;
  veil.raycast = () => {};
  inspectScene.add(veil);
  const ik = new THREE.DirectionalLight(0xffe0b8, 3.4);
  ik.position.set(0.5, 0.9, 1);
  const ir = new THREE.DirectionalLight(0x8fa8ff, 1.3);
  ir.position.set(-1, 0.3, -0.6);
  inspectScene.add(ik, ir, new THREE.AmbientLight(0x443830, 0.6));

  // ---- post
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false });
  const composer = new EffectComposer(renderer, rt);
  const inspectPass = { scene: inspectScene, camera: inspectCam, enabled: false };
  composer.addPass(new ScenePass(scene, camera, inspectPass, quality.msaa));
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.3, 0.7, 1.0);
  composer.addPass(bloom);
  const final = new ShaderPass(FinalShader);
  composer.addPass(final);
  composer.addPass(new OutputPass());
  // Multisampling is resolved in HDR, which leaves a bright brass edge against the dark as
  // hard as ever. A morphological pass on the tone-mapped image smooths what is left.
  if (quality.smaa) composer.addPass(new SMAAPass(4, 4));

  const stage = {
    renderer, scene, camera, composer, bloom, key, hand, candleLight, flame, dust, quality,
    inspectScene, inspectCam, inspectPass, veil,
    post: final.uniforms,
    pixelRatio: 1,
    width: 1, height: 1,
    lens: { x: 0, y: 0, r: 0 }, // css pixels
    time: 0,

    resize() {
      const w = Math.max(1, canvasEl.clientWidth), h = Math.max(1, canvasEl.clientHeight);
      // Standard-density screens are supersampled; dense ones are drawn at their own pitch.
      const dpr = window.devicePixelRatio || 1;
      let pr = Math.max(dpr, Math.min(dpr * (quality.supersample || 1), quality.ssCap || 2));
      pr = Math.min(pr, quality.maxPixelRatio);
      if (quality.maxPixels) pr = Math.min(pr, Math.sqrt(quality.maxPixels / (w * h)));
      pr = Math.max(pr * (quality.scale || 1), Math.min(pr, quality.minPixelRatio || 1));
      this.width = w; this.height = h; this.pixelRatio = pr;
      renderer.setPixelRatio(pr);
      renderer.setSize(w, h, false);
      composer.setPixelRatio(pr);
      composer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      inspectCam.aspect = w / h;
      inspectCam.position.z = w / h < 0.8 ? 0.44 : 0.32;
      inspectCam.updateProjectionMatrix();
      final.uniforms.uRes.value.set(w * pr, h * pr);
    },

    render(dt) {
      renderer.info.reset();
      this.time += dt;
      const t = this.time;
      final.uniforms.uTime.value = t;
      lensUniforms.uTime.value = t;
      dustMat.uniforms.uTime.value = t;
      dustMat.uniforms.uScale.value = this.height * this.pixelRatio * 0.0016;
      // candle flicker
      const f = 0.85 + 0.1 * Math.sin(t * 11.3) + 0.07 * Math.sin(t * 23.7 + 1.3) + 0.05 * Math.sin(t * 5.1);
      candleLight.intensity = 0.2 * f;
      flame.scale.set(0.02 * (0.95 + 0.08 * Math.sin(t * 17)), 0.042 * (0.92 + 0.14 * f), 1);
      flame.position.x = 0.0008 * Math.sin(t * 9.1);
      hand.position.copy(camera.position);
      hand.position.y += 0.28;
      hand.position.addScaledVector(_right.setFromMatrixColumn(camera.matrixWorld, 0), 0.22);
      // lens uniforms
      const L = this.lens;
      lensUniforms.uLensPos.value.set(L.x * this.pixelRatio, (this.height - L.y) * this.pixelRatio);
      lensUniforms.uLensR.value = L.r * this.pixelRatio;
      final.uniforms.uLens.value.set(L.x / this.width, 1 - L.y / this.height);
      final.uniforms.uLensR.value = L.r / this.height;
      composer.render(dt);
    },
  };
  return stage;
}
