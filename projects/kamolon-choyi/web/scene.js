import * as THREE from "three";

// ---------------------------------------------------------------------------
// Config & deterministic helpers (ZERO Math.random / Date.now during render)
// ---------------------------------------------------------------------------
const CAPTURE_MODE = new URLSearchParams(window.location.search).get("capture") === "1";
const STAGE_W = 1080;
const STAGE_H = 1920;
const FLOOR_Y = -1.35;
const POT_BASE_Y_LOCAL = -0.92;
const POT_REST_Y = FLOOR_Y - POT_BASE_Y_LOCAL; // -0.43 -> flush on floor
const WARMER_H = 0.68;
const POT_WARMER_Y = FLOOR_Y + WARMER_H - POT_BASE_Y_LOCAL; // +0.25 -> flush on warmer

if (CAPTURE_MODE) {
  document.body.classList.add("capture-mode");
} else {
  const fitStage = () => {
    const s = Math.min(window.innerWidth / STAGE_W, window.innerHeight / STAGE_H, 1) * 0.96;
    const el = document.getElementById("stage");
    if (el) el.style.transform = `translate(-50%, -50%) scale(${s})`;
  };
  window.addEventListener("resize", fitStage);
  fitStage();
}

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (e0, e1, x) => {
  const t = clamp01((x - e0) / Math.max(1e-6, e1 - e0));
  return t * t * (3 - 2 * t);
};
const easeOutCubic = (t) => 1 - Math.pow(1 - clamp01(t), 3);
const easeInOutCubic = (t) => {
  t = clamp01(t);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};
const easeInQuad = (t) => {
  t = clamp01(t);
  return t * t;
};

function hexToColor(hex) {
  return new THREE.Color(hex);
}

function colorToCss(c) {
  const r = Math.round(clamp01(c.r) * 255);
  const g = Math.round(clamp01(c.g) * 255);
  const b = Math.round(clamp01(c.b) * 255);
  return `rgb(${r}, ${g}, ${b})`;
}

// ---------------------------------------------------------------------------
// Load timeline.json (graceful fallback if opened offline)
// ---------------------------------------------------------------------------
const tlRes = await fetch("./timeline.json");
const TIMELINE = await tlRes.json();
const DURATION = TIMELINE.duration || 40.0;
const CHAPTERS = TIMELINE.chapters;
const WORDS = TIMELINE.words || [];

// ---------------------------------------------------------------------------
// DOM references
// ---------------------------------------------------------------------------
const canvas = document.getElementById("webgl-canvas");
const rootStyle = document.documentElement.style;
const giantA = document.getElementById("giant-a");
const giantB = document.getElementById("giant-b");
const topPill = document.getElementById("top-pill");
const metaEyebrow = document.getElementById("meta-eyebrow");
const metaTitle = document.getElementById("meta-title");
const metaPill = document.getElementById("meta-pill");
const heroMeta = document.getElementById("hero-meta");
const captionBar = document.getElementById("caption-bar");
const scrollHint = document.getElementById("scroll-hint");
const hintFill = document.getElementById("hint-fill");
const finaleLockup = document.getElementById("finale-lockup");
const navItems = Array.from(document.querySelectorAll(".nav-item"));
const bgOrbitSvg = document.getElementById("bg-orbit-svg");

function formatGiantHtml(ch) {
  if (!ch.giant || ch.giant.length === 0) return "";
  if (ch.unit) {
    return `<div class="giant-measure">${ch.giant[0]}<span class="unit">${ch.unit}</span></div>`;
  }
  return ch.giant
    .map((w) => {
      const cls = w.length >= 7 ? "giant-word word-wide" : w.length >= 6 ? "giant-word word-sm" : "giant-word";
      return `<div class="${cls}">${w}</div>`;
    })
    .join("");
}

let cachedGiantA = "";
let cachedGiantB = "";
let cachedCaptionCh = "";

function setCaptionChapter(ch) {
  if (cachedCaptionCh === ch.id) return;
  cachedCaptionCh = ch.id;
  const words = ch.words || [];
  captionBar.innerHTML = words
    .map((w, i) => {
      const dashAfter = ch.id === "ch9b" && i === 1 ? ' <span class="w spoken">—</span>' : "";
      return `<span class="w" data-idx="${i}">${w.word}</span>${dashAfter}`;
    })
    .join(" ");
}

// ---------------------------------------------------------------------------
// Three.js Renderer, Scene, Camera, Studio PMREM Environment
// ---------------------------------------------------------------------------
const renderer = new THREE.WebGLRenderer({
  canvas,
  alpha: true,
  antialias: true,
  preserveDrawingBuffer: true,
  powerPreference: "high-performance",
});
renderer.setPixelRatio(1);
renderer.setSize(STAGE_W, STAGE_H, false);
renderer.setClearColor(0x000000, 0);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(38, STAGE_W / STAGE_H, 0.1, 80);
camera.position.set(0.35, 0.85, 6.4);
camera.lookAt(0, -0.1, 0);

// Bake procedural studio softbox HDR-like environment via PMREMGenerator
function buildStudioEnv() {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x28211b);

  const addPanel = (w, h, color, intensity, pos, look = [0, 0, 0]) => {
    const mat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(color).multiplyScalar(intensity),
      side: THREE.DoubleSide,
    });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
    m.position.set(...pos);
    m.lookAt(...look);
    envScene.add(m);
  };

  // Classic crisp studio bottle/glass lighting strips
  addPanel(2.4, 9.0, 0xfff8ed, 4.2, [-6.5, 1.8, 3.8]);  // Tall left key strip
  addPanel(1.6, 8.2, 0xffe4bc, 3.4, [6.2, 2.0, 3.0]);   // Warm right accent strip
  addPanel(8.0, 4.5, 0xffffff, 2.6, [0.0, 8.5, 1.0]);   // Overhead diffuser softbox
  addPanel(6.5, 3.5, 0xffd194, 2.4, [-2.0, 1.2, -7.2]); // Back golden rim wall
  addPanel(9.0, 3.0, 0x8f7458, 0.7, [0.0, -4.5, 0.0]);  // Warm floor bounce

  const rt = pmrem.fromScene(envScene, 0.035);
  pmrem.dispose();
  return rt.texture;
}

scene.environment = buildStudioEnv();
scene.environmentIntensity = 1.35;

// Studio Lights
const keyLight = new THREE.DirectionalLight(0xfff5e6, 2.5);
keyLight.position.set(3.4, 6.4, 4.8);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
keyLight.shadow.camera.near = 1.0;
keyLight.shadow.camera.far = 16.0;
keyLight.shadow.camera.left = -3.6;
keyLight.shadow.camera.right = 3.6;
keyLight.shadow.camera.top = 3.6;
keyLight.shadow.camera.bottom = -3.6;
keyLight.shadow.bias = -0.0005;
keyLight.shadow.radius = 4;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xffe6cc, 0.95);
fillLight.position.set(-4.2, 2.4, 3.2);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xffd7a1, 1.95);
rimLight.position.set(-1.6, 4.2, -4.6);
scene.add(rimLight);

const hemiLight = new THREE.HemisphereLight(0xfff4e4, 0x5c4028, 0.78);
scene.add(hemiLight);

// ---------------------------------------------------------------------------
// Procedural Canvas2D PBR Textures (orange flesh, rind, mint leaf, steam, meniscus)
// ---------------------------------------------------------------------------
function createOrangeFleshTexture() {
  const s = 512;
  const c = document.createElement("canvas");
  c.width = c.height = s;
  const ctx = c.getContext("2d");
  const cx = s / 2;
  const cy = s / 2;
  const R = s * 0.49;

  // Outer bright orange peel
  ctx.fillStyle = "#e86a0c";
  ctx.fillRect(0, 0, s, s);
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.fillStyle = "#f27812";
  ctx.fill();

  // Ivory pith ring
  ctx.beginPath();
  ctx.arc(cx, cy, R * 0.89, 0, Math.PI * 2);
  ctx.fillStyle = "#f9edd3";
  ctx.fill();

  // Deep juicy pulp center
  const segs = 10;
  const rng = mulberry32(4201);
  for (let i = 0; i < segs; i++) {
    const a0 = (i / segs) * Math.PI * 2 + 0.045;
    const a1 = ((i + 1) / segs) * Math.PI * 2 - 0.045;
    const grad = ctx.createRadialGradient(cx, cy, R * 0.08, cx, cy, R * 0.82);
    grad.addColorStop(0, "#ffb636");
    grad.addColorStop(0.55, "#f57c0f");
    grad.addColorStop(1, "#da5908");
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos((a0 + a1) * 0.5) * R * 0.08, cy + Math.sin((a0 + a1) * 0.5) * R * 0.08);
    ctx.arc(cx, cy, R * 0.82, a0, a1);
    ctx.closePath();
    ctx.fillStyle = grad;
    ctx.fill();

    // Subtle juicy vesicles inside segment
    for (let k = 0; k < 22; k++) {
      const aa = lerp(a0 + 0.04, a1 - 0.04, rng());
      const rr = lerp(R * 0.16, R * 0.77, rng());
      ctx.beginPath();
      ctx.ellipse(cx + Math.cos(aa) * rr, cy + Math.sin(aa) * rr, 6 + rng() * 6, 2.5 + rng() * 2, aa, 0, Math.PI * 2);
      ctx.fillStyle = k % 3 === 0 ? "rgba(255, 224, 130, 0.38)" : "rgba(255, 165, 45, 0.25)";
      ctx.fill();
    }
  }

  // Soft pith core star
  ctx.beginPath();
  ctx.arc(cx, cy, R * 0.095, 0, Math.PI * 2);
  ctx.fillStyle = "#faf0d8";
  ctx.fill();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function createOrangePeelTexture() {
  const s = 256;
  const c = document.createElement("canvas");
  c.width = c.height = s;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#ef720e";
  ctx.fillRect(0, 0, s, s);
  const rng = mulberry32(991);
  for (let i = 0; i < 650; i++) {
    const x = rng() * s;
    const y = rng() * s;
    const r = 1.2 + rng() * 2.2;
    ctx.fillStyle = rng() > 0.5 ? "rgba(210, 82, 6, 0.36)" : "rgba(255, 168, 56, 0.28)";
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

function createMintLeafTexture() {
  const s = 512;
  const c = document.createElement("canvas");
  c.width = c.height = s;
  const ctx = c.getContext("2d");
  ctx.clearRect(0, 0, s, s);

  const grad = ctx.createLinearGradient(0, s * 0.9, 0, s * 0.08);
  grad.addColorStop(0, "#1c572b");
  grad.addColorStop(0.45, "#2f7f3e");
  grad.addColorStop(1, "#54aa52");

  // Serrated mint silhouette
  ctx.beginPath();
  ctx.moveTo(s * 0.5, s * 0.92);
  const teeth = 10;
  for (let i = 1; i <= teeth; i++) {
    const t = i / teeth;
    const y = lerp(s * 0.88, s * 0.08, t);
    const w = Math.sin(t * Math.PI) * s * 0.34;
    const notch = i < teeth ? 16 : 0;
    ctx.lineTo(s * 0.5 + w, y + notch * 0.25);
    if (i < teeth) ctx.lineTo(s * 0.5 + w * 0.84, y - notch * 0.35);
  }
  ctx.lineTo(s * 0.5, s * 0.05);
  for (let i = teeth - 1; i >= 1; i--) {
    const t = i / teeth;
    const y = lerp(s * 0.88, s * 0.08, t);
    const w = Math.sin(t * Math.PI) * s * 0.34;
    const notch = 16;
    ctx.lineTo(s * 0.5 - w * 0.84, y - notch * 0.35);
    ctx.lineTo(s * 0.5 - w, y + notch * 0.25);
  }
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  // Midrib & lateral veins
  ctx.strokeStyle = "rgba(170, 224, 152, 0.58)";
  ctx.lineCap = "round";
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.moveTo(s * 0.5, s * 0.92);
  ctx.lineTo(s * 0.5, s * 0.10);
  ctx.stroke();

  ctx.lineWidth = 3.2;
  for (let i = 1; i <= 7; i++) {
    const t = i / 8.5;
    const y = lerp(s * 0.82, s * 0.16, t);
    const span = Math.sin(t * Math.PI) * s * 0.27;
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.moveTo(s * 0.5, y);
      ctx.quadraticCurveTo(s * 0.5 + side * span * 0.55, y - 16, s * 0.5 + side * span, y - 34);
      ctx.stroke();
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function createSteamPuffTexture() {
  const s = 256;
  const c = document.createElement("canvas");
  c.width = c.height = s;
  const ctx = c.getContext("2d");
  const rng = mulberry32(7731);
  ctx.clearRect(0, 0, s, s);
  for (let i = 0; i < 6; i++) {
    const ox = s * 0.5 + (rng() - 0.5) * 44;
    const oy = s * 0.5 + (rng() - 0.5) * 44;
    const r = 64 + rng() * 34;
    const g = ctx.createRadialGradient(ox, oy, 4, ox, oy, r);
    g.addColorStop(0, "rgba(255, 250, 240, 0.42)");
    g.addColorStop(0.45, "rgba(255, 246, 232, 0.18)");
    g.addColorStop(1, "rgba(255, 246, 232, 0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(ox, oy, r, 0, Math.PI * 2);
    ctx.fill();
  }
  return new THREE.CanvasTexture(c);
}

function createMeniscusTexture() {
  const s = 512;
  const c = document.createElement("canvas");
  c.width = c.height = s;
  const ctx = c.getContext("2d");
  const cx = s / 2;
  const cy = s / 2;
  ctx.fillStyle = "#8a5c38";
  ctx.fillRect(0, 0, s, s);

  // Subtle concentric ripples + spiral arms for vortex readability
  for (let r = 24; r < s * 0.49; r += 34) {
    ctx.strokeStyle = "rgba(255, 224, 175, 0.24)";
    ctx.lineWidth = 3.5;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.strokeStyle = "rgba(255, 232, 185, 0.42)";
  ctx.lineWidth = 8;
  for (let arm = 0; arm < 5; arm++) {
    ctx.beginPath();
    for (let k = 0; k < 60; k++) {
      const t = k / 59;
      const rr = t * s * 0.46;
      const aa = arm * ((Math.PI * 2) / 5) + t * 3.1;
      const px = cx + Math.cos(aa) * rr;
      const py = cy + Math.sin(aa) * rr;
      if (k === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const ORANGE_FLESH_TEX = createOrangeFleshTexture();
const ORANGE_PEEL_TEX = createOrangePeelTexture();
const MINT_LEAF_TEX = createMintLeafTexture();
const STEAM_PUFF_TEX = createSteamPuffTexture();
const MENISCUS_TEX = createMeniscusTexture();

// ---------------------------------------------------------------------------
// Analytical Anti-Aliased Perspective Checkerboard Floor + Real Shadow Plane
// ---------------------------------------------------------------------------
const floorUniforms = {
  uTileA: { value: new THREE.Color("#ece3d4") },
  uTileB: { value: new THREE.Color("#e0d5c3") },
  uTileScale: { value: 1.55 },
  uOpacity: { value: 0.72 },
};

const floorMat = new THREE.ShaderMaterial({
  uniforms: floorUniforms,
  transparent: true,
  depthWrite: false,
  vertexShader: /* glsl */ `
    varying vec3 vWorldPos;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: /* glsl */ `
    uniform vec3 uTileA;
    uniform vec3 uTileB;
    uniform float uTileScale;
    uniform float uOpacity;
    varying vec3 vWorldPos;
    void main() {
      vec2 uv = vWorldPos.xz / uTileScale + vec2(0.5, 0.25);
      vec2 w = fwidth(uv) + 0.001;
      vec2 i = 2.0 * (abs(fract((uv - 0.5 * w) * 0.5) - 0.5) - abs(fract((uv + 0.5 * w) * 0.5) - 0.5)) / w;
      float checker = 0.5 - 0.5 * i.x * i.y;
      vec3 col = mix(uTileA, uTileB, checker);
      float dist = length(vWorldPos.xz);
      float fade = 1.0 - smoothstep(2.2, 6.8, dist);
      float backFade = smoothstep(-5.6, -1.2, vWorldPos.z);
      gl_FragColor = vec4(col, fade * backFade * uOpacity);
    }
  `,
});

const floorMesh = new THREE.Mesh(new THREE.PlaneGeometry(18, 18), floorMat);
floorMesh.rotation.x = -Math.PI / 2;
floorMesh.position.y = FLOOR_Y;
floorMesh.renderOrder = 0;
scene.add(floorMesh);

const shadowFloor = new THREE.Mesh(
  new THREE.PlaneGeometry(12, 12),
  new THREE.ShadowMaterial({ opacity: 0.28, color: 0x1a0f08 })
);
shadowFloor.rotation.x = -Math.PI / 2;
shadowFloor.position.y = FLOOR_Y + 0.004;
shadowFloor.receiveShadow = true;
shadowFloor.renderOrder = 0;
scene.add(shadowFloor);

// ---------------------------------------------------------------------------
// Shared Luxury PBR Materials (NO transmission > 0 -> always crisp transparent!)
// ---------------------------------------------------------------------------
const goldMat = new THREE.MeshPhysicalMaterial({
  color: 0xe6c474,
  metalness: 0.94,
  roughness: 0.14,
  clearcoat: 0.85,
  clearcoatRoughness: 0.08,
  envMapIntensity: 1.85,
});

const steelMat = new THREE.MeshPhysicalMaterial({
  color: 0xdedad2,
  metalness: 0.92,
  roughness: 0.16,
  envMapIntensity: 1.65,
});

const glassBackMat = new THREE.MeshPhysicalMaterial({
  color: 0xfff8ec,
  transparent: true,
  opacity: 0.10,
  roughness: 0.08,
  metalness: 0.04,
  envMapIntensity: 1.4,
  side: THREE.BackSide,
  depthWrite: false,
});

const glassFrontMat = new THREE.MeshPhysicalMaterial({
  color: 0xffffff,
  transparent: true,
  opacity: 0.18,
  roughness: 0.035,
  metalness: 0.06,
  clearcoat: 1.0,
  clearcoatRoughness: 0.02,
  reflectivity: 1.0,
  envMapIntensity: 2.9,
  side: THREE.FrontSide,
  depthWrite: false,
});

const glassRimUniforms = {
  uRimColor: { value: new THREE.Color("#ffffff") },
  uEdgeDark: { value: new THREE.Color("#6e563f") },
  uDarkMix: { value: 0.35 },
  uStrength: { value: 0.92 },
};

const glassRimMat = new THREE.ShaderMaterial({
  uniforms: glassRimUniforms,
  transparent: true,
  depthWrite: false,
  side: THREE.FrontSide,
  vertexShader: /* glsl */ `
    varying vec3 vNormalW;
    varying vec3 vViewW;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vNormalW = normalize(mat3(modelMatrix) * normal);
      vViewW = normalize(cameraPosition - wp.xyz);
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: /* glsl */ `
    uniform vec3 uRimColor;
    uniform vec3 uEdgeDark;
    uniform float uDarkMix;
    uniform float uStrength;
    varying vec3 vNormalW;
    varying vec3 vViewW;
    void main() {
      float ndv = abs(dot(normalize(vNormalW), normalize(vViewW)));
      float fres = pow(1.0 - ndv, 2.35);
      // Soft vertical studio softbox highlight stripes baked onto glass silhouette
      vec3 keyDir1 = normalize(vec3(-0.75, 0.25, 0.62));
      vec3 keyDir2 = normalize(vec3(0.78, 0.32, 0.52));
      vec3 refl = reflect(-normalize(vViewW), normalize(vNormalW));
      float spec1 = smoothstep(0.84, 0.97, dot(refl, keyDir1)) * 0.72;
      float spec2 = smoothstep(0.86, 0.98, dot(refl, keyDir2)) * 0.52;
      float rimAlpha = clamp((fres * 0.72 + spec1 + spec2) * uStrength, 0.0, 0.92);
      vec3 baseEdge = mix(uRimColor, uEdgeDark, uDarkMix * (1.0 - (spec1 + spec2)));
      vec3 outCol = mix(baseEdge, vec3(1.0, 0.985, 0.94), clamp(spec1 + spec2, 0.0, 1.0));
      gl_FragColor = vec4(outCol, rimAlpha);
    }
  `,
});

// ---------------------------------------------------------------------------
// Kamolon Borosilicate Glass Teapot (matching referans-caydanlik.jpg)
// ---------------------------------------------------------------------------
const teapotGroup = new THREE.Group();
teapotGroup.position.set(0, POT_REST_Y, 0);
scene.add(teapotGroup);

// Smooth radial profile (radius, y) in local space — flat base at y = -0.92
const POT_OUTER_PTS = [
  [0.00, -0.92],
  [0.72, -0.92],
  [0.90, -0.86],
  [1.08, -0.68],
  [1.21, -0.40],
  [1.24, -0.10],
  [1.18, 0.16],
  [1.02, 0.36],
  [0.84, 0.45],
  [0.79, 0.50],
  [0.79, 0.62],
].map(([r, y]) => new THREE.Vector2(r, y));

const POT_INNER_PROFILE = [
  [-0.88, 0.00],
  [-0.86, 0.76],
  [-0.78, 0.92],
  [-0.62, 1.05],
  [-0.38, 1.15],
  [-0.10, 1.18],
  [0.14, 1.12],
  [0.32, 0.96],
  [0.42, 0.78],
  [0.58, 0.74],
];

function getInnerRadiusAt(y) {
  if (y <= POT_INNER_PROFILE[0][0]) return 0.02;
  for (let i = 0; i < POT_INNER_PROFILE.length - 1; i++) {
    const [y0, r0] = POT_INNER_PROFILE[i];
    const [y1, r1] = POT_INNER_PROFILE[i + 1];
    if (y >= y0 && y <= y1) {
      return lerp(r0, r1, (y - y0) / Math.max(1e-5, y1 - y0));
    }
  }
  return 0.74;
}

const bodyGeo = new THREE.LatheGeometry(POT_OUTER_PTS, 64);
bodyGeo.computeVertexNormals();

const bodyBack = new THREE.Mesh(bodyGeo, glassBackMat);
bodyBack.renderOrder = 1;
teapotGroup.add(bodyBack);

const bodyFront = new THREE.Mesh(bodyGeo, glassFrontMat);
bodyFront.castShadow = true;
bodyFront.renderOrder = 4;
teapotGroup.add(bodyFront);

const bodyRim = new THREE.Mesh(bodyGeo, glassRimMat);
bodyRim.scale.setScalar(1.005);
bodyRim.renderOrder = 5;
teapotGroup.add(bodyRim);

// Rolled clear glass mouth lip
const mouthLip = new THREE.Mesh(new THREE.TorusGeometry(0.79, 0.032, 18, 64), glassFrontMat);
mouthLip.rotation.x = Math.PI / 2;
mouthLip.position.y = 0.62;
mouthLip.renderOrder = 5;
teapotGroup.add(mouthLip);

const mouthRim = new THREE.Mesh(new THREE.TorusGeometry(0.79, 0.032, 18, 64), glassRimMat);
mouthRim.rotation.x = Math.PI / 2;
mouthRim.position.y = 0.62;
mouthRim.renderOrder = 5;
teapotGroup.add(mouthRim);

// Subtle thick borosilicate glass bottom disc glow
const glassBase = new THREE.Mesh(
  new THREE.CylinderGeometry(0.76, 0.72, 0.06, 48),
  new THREE.MeshPhysicalMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.28,
    roughness: 0.08,
    metalness: 0.08,
    envMapIntensity: 2.0,
    depthWrite: false,
  })
);
glassBase.position.y = -0.89;
glassBase.castShadow = true;
glassBase.renderOrder = 1;
teapotGroup.add(glassBase);

// Straight angled glass spout (-X shoulder) + coiled steel spring strainer inside base
const spoutGroup = new THREE.Group();
spoutGroup.position.set(-1.08, 0.04, 0);
spoutGroup.rotation.z = 0.96; // tilted upward to upper-left
const spoutGeo = new THREE.CylinderGeometry(0.185, 0.245, 0.92, 36, 1, true);
const spoutBack = new THREE.Mesh(spoutGeo, glassBackMat);
spoutBack.position.y = 0.34;
spoutBack.renderOrder = 1;
spoutGroup.add(spoutBack);

const spoutFront = new THREE.Mesh(spoutGeo, glassFrontMat);
spoutFront.position.y = 0.34;
spoutFront.castShadow = true;
spoutFront.renderOrder = 4;
spoutGroup.add(spoutFront);

const spoutRim = new THREE.Mesh(spoutGeo, glassRimMat);
spoutRim.position.y = 0.34;
spoutRim.scale.setScalar(1.01);
spoutRim.renderOrder = 5;
spoutGroup.add(spoutRim);

const spoutLip = new THREE.Mesh(new THREE.TorusGeometry(0.185, 0.022, 16, 36), glassRimMat);
spoutLip.rotation.x = Math.PI / 2;
spoutLip.position.y = 0.80;
spoutLip.renderOrder = 5;
spoutGroup.add(spoutLip);

// Coiled stainless-steel spiral strainer inside spout base (iconic detail from reference!)
const coilPts = [];
for (let i = 0; i <= 140; i++) {
  const t = i / 140;
  const ang = t * Math.PI * 2 * 7.5;
  const rr = lerp(0.21, 0.175, t);
  coilPts.push(new THREE.Vector3(Math.cos(ang) * rr, -0.02 + t * 0.28, Math.sin(ang) * rr));
}
const coilMesh = new THREE.Mesh(
  new THREE.TubeGeometry(new THREE.CatmullRomCurve3(coilPts), 140, 0.011, 8, false),
  steelMat
);
coilMesh.renderOrder = 3;
spoutGroup.add(coilMesh);
teapotGroup.add(spoutGroup);

// Sweeping champagne-gold C-handle (+X)
const handleCurve = new THREE.CatmullRomCurve3([
  new THREE.Vector3(0.80, 0.39, 0),
  new THREE.Vector3(1.42, 0.44, 0),
  new THREE.Vector3(1.78, 0.06, 0),
  new THREE.Vector3(1.74, -0.44, 0),
  new THREE.Vector3(1.36, -0.68, 0),
  new THREE.Vector3(0.95, -0.66, 0),
]);
const handleGeo = new THREE.TubeGeometry(handleCurve, 64, 0.048, 16, false);
handleGeo.scale(1, 1, 1.55); // flat strap silhouette matching reference photo
const handleMesh = new THREE.Mesh(handleGeo, goldMat);
handleMesh.castShadow = true;
handleMesh.renderOrder = 4;
teapotGroup.add(handleMesh);

// Handle mount flanges
for (const [hx, hy, rz] of [
  [0.84, 0.39, Math.PI * 0.5],
  [0.98, -0.66, Math.PI * 0.48],
]) {
  const flange = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.095, 0.06, 20), goldMat);
  flange.position.set(hx, hy, 0);
  flange.rotation.z = rz;
  flange.scale.set(1, 1, 1.25);
  flange.renderOrder = 4;
  teapotGroup.add(flange);
}

// Removable champagne-gold lid + turned baluster stem + faceted diamond crystal knob
const lidGroup = new THREE.Group();
lidGroup.position.set(0, 0.63, 0);
const lidPts = [
  [0.00, 0.05],
  [0.82, 0.05],
  [0.845, 0.03],
  [0.845, -0.02],
  [0.78, -0.04],
  [0.74, -0.04],
  [0.73, -0.14],
  [0.00, -0.14],
].map(([r, y]) => new THREE.Vector2(r, y));
const lidDisc = new THREE.Mesh(new THREE.LatheGeometry(lidPts, 64), goldMat);
lidDisc.castShadow = true;
lidDisc.renderOrder = 4;
lidGroup.add(lidDisc);

// Inner silicone/glass seal ring beneath lid
const lidSeal = new THREE.Mesh(
  new THREE.CylinderGeometry(0.735, 0.72, 0.14, 48),
  new THREE.MeshPhysicalMaterial({
    color: 0xf4eee6,
    transparent: true,
    opacity: 0.36,
    roughness: 0.25,
    depthWrite: false,
  })
);
lidSeal.position.y = -0.12;
lidSeal.renderOrder = 3;
lidGroup.add(lidSeal);

// Turned gold baluster knob stem
const stemPts = [
  [0.00, 0.04],
  [0.16, 0.04],
  [0.13, 0.08],
  [0.075, 0.12],
  [0.095, 0.18],
  [0.058, 0.25],
  [0.11, 0.30],
  [0.00, 0.31],
].map(([r, y]) => new THREE.Vector2(r, y));
const knobStem = new THREE.Mesh(new THREE.LatheGeometry(stemPts, 32), goldMat);
knobStem.castShadow = true;
knobStem.renderOrder = 4;
lidGroup.add(knobStem);

// Faceted diamond crystal sphere knob (non-indexed flatShading sparkles crisply!)
const crystalGeo = new THREE.IcosahedronGeometry(0.245, 1).toNonIndexed();
crystalGeo.computeVertexNormals();
const crystalShell = new THREE.Mesh(
  crystalGeo,
  new THREE.MeshPhysicalMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.40,
    roughness: 0.03,
    metalness: 0.25,
    flatShading: true,
    clearcoat: 1.0,
    clearcoatRoughness: 0.02,
    envMapIntensity: 4.0,
    depthWrite: false,
  })
);
crystalShell.position.y = 0.51;
crystalShell.scale.set(1.0, 1.06, 1.0);
crystalShell.renderOrder = 5;
lidGroup.add(crystalShell);

const crystalCore = new THREE.Mesh(
  new THREE.OctahedronGeometry(0.155, 1).toNonIndexed(),
  new THREE.MeshStandardMaterial({
    color: 0xf4eee6,
    emissive: 0x3b2c1a,
    emissiveIntensity: 0.16,
    metalness: 0.98,
    roughness: 0.04,
    flatShading: true,
    transparent: true,
    opacity: 0.72,
  })
);
crystalCore.position.y = 0.51;
crystalCore.renderOrder = 4;
lidGroup.add(crystalCore);
teapotGroup.add(lidGroup);

// ---------------------------------------------------------------------------
// Dynamic Liquid Volume + Meniscus Surface (updates vertices cleanly each frame)
// ---------------------------------------------------------------------------
const LIQ_RAD = 40;
const LIQ_ROWS = 18;
const liqGeo = new THREE.BufferGeometry();
const liqPos = new Float32Array((LIQ_ROWS + 1) * (LIQ_RAD + 1) * 3);
const liqIdx = [];
for (let j = 0; j < LIQ_ROWS; j++) {
  for (let i = 0; i < LIQ_RAD; i++) {
    const a = j * (LIQ_RAD + 1) + i;
    const b = a + 1;
    const c = (j + 1) * (LIQ_RAD + 1) + i;
    const d = c + 1;
    liqIdx.push(a, c, b, b, c, d);
  }
}
liqGeo.setIndex(liqIdx);
liqGeo.setAttribute("position", new THREE.BufferAttribute(liqPos, 3));

const liquidMat = new THREE.MeshPhysicalMaterial({
  color: 0xb84309,
  emissive: 0x5c1c02,
  emissiveIntensity: 0.28,
  roughness: 0.09,
  metalness: 0.02,
  clearcoat: 0.55,
  transparent: true,
  opacity: 0.89,
  depthWrite: true,
});
const liquidMesh = new THREE.Mesh(liqGeo, liquidMat);
liquidMesh.renderOrder = 2;
teapotGroup.add(liquidMesh);

const meniscusMat = new THREE.MeshPhysicalMaterial({
  color: 0xc96218,
  map: MENISCUS_TEX,
  emissive: 0x4d1d03,
  emissiveIntensity: 0.22,
  roughness: 0.14,
  metalness: 0.04,
  transparent: true,
  opacity: 0.90,
  side: THREE.DoubleSide,
});
const meniscusMesh = new THREE.Mesh(new THREE.CircleGeometry(1, 48), meniscusMat);
meniscusMesh.rotation.x = -Math.PI / 2;
meniscusMesh.renderOrder = 3;
teapotGroup.add(meniscusMesh);

function updateLiquid(fillNorm, color, swirlRot, rippleAmp, t) {
  const show = fillNorm > 0.015;
  liquidMesh.visible = show;
  meniscusMesh.visible = show;
  if (!show) return -0.88;

  const yMin = -0.875;
  const yMax = lerp(-0.84, 0.36, clamp01(fillNorm));
  const attr = liqGeo.attributes.position;
  for (let j = 0; j <= LIQ_ROWS; j++) {
    const v = j / LIQ_ROWS;
    const yy = lerp(yMin, yMax, v);
    const rr = j === 0 ? 0.0 : getInnerRadiusAt(yy) * 0.935;
    for (let i = 0; i <= LIQ_RAD; i++) {
      const ang = (i / LIQ_RAD) * Math.PI * 2;
      const wave =
        j === LIQ_ROWS
          ? Math.sin(ang * 3 + t * 5.0 + swirlRot * 2) * rippleAmp * 0.032
          : 0;
      const idx = (j * (LIQ_RAD + 1) + i) * 3;
      attr.array[idx] = Math.cos(ang) * rr;
      attr.array[idx + 1] = yy + wave;
      attr.array[idx + 2] = Math.sin(ang) * rr;
    }
  }
  attr.needsUpdate = true;
  liqGeo.computeVertexNormals();

  const topR = getInnerRadiusAt(yMax) * 0.935;
  meniscusMesh.position.y = yMax + 0.004;
  meniscusMesh.scale.set(topR, topR, 1);
  meniscusMesh.rotation.z = swirlRot;

  liquidMat.color.copy(color);
  liquidMat.emissive.copy(color).multiplyScalar(0.42);
  meniscusMat.color.copy(color).lerp(new THREE.Color(0xfff0cc), 0.25);
  meniscusMat.emissive.copy(color).multiplyScalar(0.38);
  return yMax;
}

// ---------------------------------------------------------------------------
// Recipe Ingredients: 4 Orange Half-Slices, Fresh Mint Leaves, 60 Earl Grey, 70 Bubbles
// ---------------------------------------------------------------------------
function makeOrangeHalfSlice(radius = 0.44, thickness = 0.075) {
  const grp = new THREE.Group();
  const shape = new THREE.Shape();
  shape.absarc(0, 0, radius, 0, Math.PI, false);
  shape.closePath();

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: thickness,
    bevelEnabled: true,
    bevelThickness: 0.012,
    bevelSize: 0.010,
    bevelSegments: 2,
    curveSegments: 28,
  });
  geo.center();
  // Normalize UVs on flat faces to match circular flesh texture centered at (0.5, 0.5)
  const pos = geo.attributes.position;
  const uv = geo.attributes.uv;
  const norm = geo.attributes.normal;
  for (let i = 0; i < pos.count; i++) {
    if (Math.abs(norm.getZ(i)) > 0.6) {
      uv.setXY(i, 0.5 + (pos.getX(i) / (radius * 2.08)), 0.5 + (pos.getY(i) - radius * 0.44) / (radius * 2.08));
    }
  }
  uv.needsUpdate = true;

  const fleshMat = new THREE.MeshStandardMaterial({
    map: ORANGE_FLESH_TEX,
    roughness: 0.34,
    metalness: 0.02,
  });
  const peelMat = new THREE.MeshStandardMaterial({
    map: ORANGE_PEEL_TEX,
    roughness: 0.52,
    metalness: 0.02,
  });
  const mesh = new THREE.Mesh(geo, [fleshMat, peelMat]);
  mesh.castShadow = true;
  mesh.renderOrder = 3;
  grp.add(mesh);
  return grp;
}

function makeMintLeaf(scale = 0.34) {
  const geo = new THREE.PlaneGeometry(scale, scale * 1.25, 4, 5);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    // Natural botanical curl & V-fold
    pos.setZ(i, Math.abs(x) * 0.22 - (y * y) * 0.32);
  }
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({
    map: MINT_LEAF_TEX,
    alphaTest: 0.35,
    side: THREE.DoubleSide,
    roughness: 0.46,
    metalness: 0.02,
  });
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = true;
  m.renderOrder = 3;
  return m;
}

// 4 Recipe Orange Half-Slices inside teapot
const ORANGE_REST = [
  { pos: [-0.30, -0.50, 0.56], rot: [0.22, 0.32, 2.75], s: 1.05 },
  { pos: [0.46, -0.44, 0.48], rot: [0.18, -0.52, -2.55], s: 0.98 },
  { pos: [0.06, -0.60, -0.46], rot: [-0.28, 2.8, 2.9], s: 1.02 },
  { pos: [-0.48, -0.58, -0.18], rot: [0.42, 1.35, -2.9], s: 0.95 },
];
const orangeSlices = ORANGE_REST.map((r) => {
  const sl = makeOrangeHalfSlice(0.45, 0.072);
  sl.scale.setScalar(r.s);
  teapotGroup.add(sl);
  return sl;
});

// 10 Fresh Mint Leaves inside teapot
const mintRng = mulberry32(3033);
const MINT_REST = Array.from({ length: 10 }, (_, i) => {
  const ang = (i / 10) * Math.PI * 2 + mintRng() * 0.35;
  const rad = 0.22 + mintRng() * 0.42;
  return {
    x: Math.cos(ang) * rad,
    z: Math.sin(ang) * rad,
    y: -0.68 + mintRng() * 0.14,
    rx: 1.15 + (mintRng() - 0.5) * 0.65,
    ry: mintRng() * Math.PI * 2,
    rz: (mintRng() - 0.5) * 0.9,
    delay: i * 0.065,
    s: 0.85 + mintRng() * 0.42,
  };
});
const mintLeaves = MINT_REST.map((m) => {
  const leaf = makeMintLeaf(0.32 * m.s);
  teapotGroup.add(leaf);
  return leaf;
});

// 60 Dark Curled Earl Grey Tea Leaves (InstancedMesh)
const leafGeo = new THREE.BoxGeometry(0.032, 0.012, 0.11);
const leafMat = new THREE.MeshStandardMaterial({ color: 0x23160f, roughness: 0.82, metalness: 0.05 });
const TEA_COUNT = 60;
const teaInst = new THREE.InstancedMesh(leafGeo, leafMat, TEA_COUNT);
teaInst.renderOrder = 3;
teapotGroup.add(teaInst);

const teaRng = mulberry32(5512);
const TEA_DATA = Array.from({ length: TEA_COUNT }, () => {
  const a = teaRng() * Math.PI * 2;
  const r = Math.sqrt(teaRng()) * 0.62;
  return {
    a,
    r,
    rx: Math.cos(a) * r,
    rz: Math.sin(a) * r,
    ry: -0.82 + teaRng() * 0.11,
    rotX: teaRng() * Math.PI,
    rotY: teaRng() * Math.PI,
    rotZ: teaRng() * Math.PI,
    delay: teaRng() * 1.15,
    speed: 1.8 + teaRng() * 1.1,
    scale: 0.8 + teaRng() * 0.95,
  };
});
const dummy = new THREE.Object3D();

// 70 Sparkling Rising Micro-Bubbles (Ch 8 underwater steam)
const BUB_COUNT = 70;
const bubGeo = new THREE.SphereGeometry(0.032, 8, 8);
const bubMat = new THREE.MeshPhysicalMaterial({
  color: 0xfff8e6,
  emissive: 0xffe0b0,
  emissiveIntensity: 0.5,
  transparent: true,
  opacity: 0.72,
  roughness: 0.08,
});
const bubInst = new THREE.InstancedMesh(bubGeo, bubMat, BUB_COUNT);
bubInst.renderOrder = 3;
teapotGroup.add(bubInst);
const bubRng = mulberry32(8821);
const BUB_DATA = Array.from({ length: BUB_COUNT }, () => ({
  a: bubRng() * Math.PI * 2,
  r: Math.sqrt(bubRng()) * 0.72,
  phase: bubRng(),
  spd: 0.6 + bubRng() * 0.9,
  s: 0.45 + bubRng() * 1.35,
}));

// Ambient Floating Editorial Orange Slices & Mint Leaves (outside teapot!)
const ambientGroup = new THREE.Group();
scene.add(ambientGroup);
const ambientSlices = [
  { obj: makeOrangeHalfSlice(0.32, 0.052), base: [-2.15, 0.95, -1.6], rot: [0.35, 0.65, 0.45], spd: 0.45, ph: 0.2 },
  { obj: makeOrangeHalfSlice(0.28, 0.048), base: [2.25, -0.15, -1.2], rot: [-0.25, -0.75, -0.6], spd: 0.52, ph: 1.9 },
  { obj: makeMintLeaf(0.42), base: [1.95, 1.35, -1.4], rot: [0.4, -0.5, 0.8], spd: 0.62, ph: 0.9 },
  { obj: makeMintLeaf(0.38), base: [-2.05, -0.68, -0.8], rot: [-0.3, 0.7, -0.55], spd: 0.58, ph: 2.7 },
];
ambientSlices.forEach((a) => ambientGroup.add(a.obj));

// Thin 3D Metallic Orbital Accent Rings around hero silhouette
const orbitRingMat = new THREE.MeshBasicMaterial({
  color: 0xd9a84e,
  transparent: true,
  opacity: 0.42,
});
const ring1 = new THREE.Mesh(new THREE.TorusGeometry(1.92, 0.006, 8, 128), orbitRingMat);
ring1.rotation.set(1.32, 0.18, 0.22);
const ring2 = new THREE.Mesh(new THREE.TorusGeometry(2.32, 0.0045, 8, 128), orbitRingMat);
ring2.rotation.set(1.18, -0.34, -0.16);
ambientGroup.add(ring1, ring2);

// ---------------------------------------------------------------------------
// Chapter Props: Steam Wand, Muddler, Gold Jigger, Bar Spoon, Gooseneck Kettle, Candle Warmer
// ---------------------------------------------------------------------------
// 1. Espresso Steam Wand (Ch 1 & Ch 8)
const steamWand = new THREE.Group();
const wandCurve = new THREE.CatmullRomCurve3([
  new THREE.Vector3(0.0, 2.2, 0.0),
  new THREE.Vector3(0.0, 1.15, 0.0),
  new THREE.Vector3(-0.08, 0.65, 0.0),
  new THREE.Vector3(-0.22, 0.05, 0.0),
]);
const wandPipe = new THREE.Mesh(new THREE.TubeGeometry(wandCurve, 28, 0.048, 14, false), steelMat);
const wandGrip = new THREE.Mesh(
  new THREE.CylinderGeometry(0.068, 0.068, 0.34, 18),
  new THREE.MeshStandardMaterial({ color: 0x221c18, roughness: 0.72 })
);
wandGrip.position.set(0.0, 1.48, 0.0);
const wandNut = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.11, 6), goldMat);
wandNut.position.set(0.0, 1.98, 0.0);
const wandTip = new THREE.Mesh(new THREE.CylinderGeometry(0.066, 0.050, 0.16, 16), steelMat);
wandTip.position.set(-0.22, 0.03, 0.0);
wandTip.rotation.z = -0.22;
steamWand.add(wandPipe, wandGrip, wandNut, wandTip);
steamWand.visible = false;
teapotGroup.add(steamWand);

// 2. Walnut & Champagne-Gold Cocktail Muddler (Ch 3)
const muddler = new THREE.Group();
const mudPts = [
  [0.00, 0.00],
  [0.145, 0.00],
  [0.155, 0.06],
  [0.115, 0.22],
  [0.092, 0.55],
  [0.105, 1.05],
  [0.135, 1.65],
  [0.13, 1.98],
  [0.00, 2.02],
].map(([r, y]) => new THREE.Vector2(r, y));
const mudBody = new THREE.Mesh(
  new THREE.LatheGeometry(mudPts, 32),
  new THREE.MeshStandardMaterial({ color: 0x4b2c1a, roughness: 0.42, metalness: 0.05 })
);
mudBody.castShadow = true;
const mudFerrule = new THREE.Mesh(new THREE.CylinderGeometry(0.128, 0.138, 0.14, 28), goldMat);
mudFerrule.position.y = 0.22;
const mudTipRing = new THREE.Mesh(new THREE.CylinderGeometry(0.152, 0.150, 0.09, 28), steelMat);
mudTipRing.position.y = 0.045;
muddler.add(mudBody, mudFerrule, mudTipRing);
muddler.visible = false;
teapotGroup.add(muddler);

// 3. Champagne-Gold Hourglass Double Jigger (Ch 4a-4d)
const jigger = new THREE.Group();
const jigPts = [
  [0.24, -0.52],
  [0.14, -0.18],
  [0.065, -0.02],
  [0.065, 0.02],
  [0.16, 0.22],
  [0.31, 0.62],
].map(([r, y]) => new THREE.Vector2(r, y));
const jigBody = new THREE.Mesh(
  new THREE.LatheGeometry(jigPts, 40),
  new THREE.MeshPhysicalMaterial({
    color: 0xedc878,
    metalness: 0.95,
    roughness: 0.14,
    clearcoat: 0.85,
    side: THREE.DoubleSide,
    envMapIntensity: 1.9,
  })
);
jigBody.castShadow = true;
const jigBand = new THREE.Mesh(new THREE.TorusGeometry(0.072, 0.018, 12, 32), goldMat);
jigBand.rotation.x = Math.PI / 2;
jigger.add(jigBody, jigBand);
jigger.visible = false;
teapotGroup.add(jigger);

// 4. Twisted Champagne-Gold Bar Spoon (Ch 5)
const barSpoon = new THREE.Group();
const spoonShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.024, 2.5, 12), goldMat);
spoonShaft.position.y = 0.72;
const twistPts = [];
for (let i = 0; i <= 90; i++) {
  const t = i / 90;
  const a = t * Math.PI * 2 * 9.0;
  twistPts.push(new THREE.Vector3(Math.cos(a) * 0.032, -0.25 + t * 2.0, Math.sin(a) * 0.032));
}
const spoonTwist = new THREE.Mesh(
  new THREE.TubeGeometry(new THREE.CatmullRomCurve3(twistPts), 90, 0.011, 8, false),
  goldMat
);
const spoonBowl = new THREE.Mesh(new THREE.SphereGeometry(0.115, 20, 14), goldMat);
spoonBowl.scale.set(0.75, 0.25, 1.35);
spoonBowl.position.set(0, -0.52, 0);
const spoonFinial = new THREE.Mesh(new THREE.SphereGeometry(0.055, 16, 16), goldMat);
spoonFinial.position.y = 1.98;
barSpoon.add(spoonShaft, spoonTwist, spoonBowl, spoonFinial);
barSpoon.visible = false;
teapotGroup.add(barSpoon);

// 5. Matte-Black & Gold Gooseneck Pour-Over Kettle (Ch 7)
const kettle = new THREE.Group();
const kettleBodyMat = new THREE.MeshStandardMaterial({ color: 0x22201f, roughness: 0.48, metalness: 0.35 });
const kPts = [
  [0.00, -0.68],
  [0.64, -0.68],
  [0.68, -0.56],
  [0.54, 0.22],
  [0.44, 0.42],
  [0.00, 0.42],
].map(([r, y]) => new THREE.Vector2(r, y));
const kBody = new THREE.Mesh(new THREE.LatheGeometry(kPts, 40), kettleBodyMat);
kBody.castShadow = true;
const kLidRim = new THREE.Mesh(new THREE.TorusGeometry(0.44, 0.025, 12, 36), goldMat);
kLidRim.rotation.x = Math.PI / 2;
kLidRim.position.y = 0.42;
const kKnob = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.08, 0.16, 20), goldMat);
kKnob.position.y = 0.52;
const kSpoutCurve = new THREE.CatmullRomCurve3([
  new THREE.Vector3(-0.56, -0.44, 0),
  new THREE.Vector3(-1.02, -0.22, 0),
  new THREE.Vector3(-1.12, 0.24, 0),
  new THREE.Vector3(-1.44, 0.36, 0),
]);
const kSpout = new THREE.Mesh(new THREE.TubeGeometry(kSpoutCurve, 40, 0.056, 14, false), kettleBodyMat);
const kHandleCurve = new THREE.CatmullRomCurve3([
  new THREE.Vector3(0.48, 0.28, 0),
  new THREE.Vector3(1.06, 0.32, 0),
  new THREE.Vector3(1.10, -0.34, 0),
  new THREE.Vector3(0.64, -0.48, 0),
]);
const kHandle = new THREE.Mesh(
  new THREE.TubeGeometry(kHandleCurve, 32, 0.058, 12, false),
  new THREE.MeshStandardMaterial({ color: 0x4e301d, roughness: 0.45 })
);
kettle.add(kBody, kLidRim, kKnob, kSpout, kHandle);
kettle.visible = false;
teapotGroup.add(kettle);

// 6. Dynamic Parabolic Pouring Stream Mesh (shared for jigger pours & kettle)
const streamMat = new THREE.MeshPhysicalMaterial({
  color: 0xe8d95a,
  emissive: 0x9c7212,
  emissiveIntensity: 0.45,
  roughness: 0.04,
  clearcoat: 1.0,
  transparent: true,
  opacity: 0.88,
});
let streamMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.025, 1.0, 12), streamMat);
streamMesh.visible = false;
streamMesh.renderOrder = 3;
teapotGroup.add(streamMesh);

function updateStreamArc(p0, p1, radiusTop, radiusBot, color, show, wobble = 0) {
  streamMesh.visible = show;
  if (!show) return;
  const mid = p0.clone().lerp(p1, 0.5);
  mid.y += 0.22 + wobble;
  const curve = new THREE.QuadraticBezierCurve3(p0, mid, p1);
  streamMesh.geometry.dispose();
  const tube = new THREE.TubeGeometry(curve, 22, lerp(radiusTop, radiusBot, 0.5), 10, false);
  streamMesh.geometry = tube;
  streamMat.color.copy(color);
  streamMat.emissive.copy(color).multiplyScalar(0.38);
}

// 7. Glass & Champagne-Gold Candle Warmer Stand (Ch 9)
const warmerGroup = new THREE.Group();
warmerGroup.position.set(0, FLOOR_Y, 0);
scene.add(warmerGroup);

// Bottom gold base ring + top gold resting ring
const wBot = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.99, 0.08, 48), goldMat);
wBot.position.y = 0.04;
wBot.castShadow = true;
const wTop = new THREE.Mesh(new THREE.TorusGeometry(0.86, 0.045, 16, 48), goldMat);
wTop.rotation.x = Math.PI / 2;
wTop.position.y = WARMER_H - 0.02;
wTop.castShadow = true;
// Vertical arched borosilicate warmer glass wall
const wGlass = new THREE.Mesh(
  new THREE.CylinderGeometry(0.88, 0.92, WARMER_H - 0.08, 48, 1, true),
  glassFrontMat
);
wGlass.position.y = WARMER_H * 0.5;
wGlass.renderOrder = 4;
const wGlassRim = new THREE.Mesh(
  new THREE.CylinderGeometry(0.885, 0.925, WARMER_H - 0.08, 48, 1, true),
  glassRimMat
);
wGlassRim.position.y = WARMER_H * 0.5;
wGlassRim.renderOrder = 5;
// 4 slender gold support struts
for (let i = 0; i < 4; i++) {
  const a = (i / 4) * Math.PI * 2 + Math.PI * 0.25;
  const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, WARMER_H - 0.06, 10), goldMat);
  strut.position.set(Math.cos(a) * 0.89, WARMER_H * 0.5, Math.sin(a) * 0.89);
  warmerGroup.add(strut);
}
// Tealight cup + glowing wax + flickering multi-layer flame
const teaCup = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.23, 0.14, 28), steelMat);
teaCup.position.y = 0.14;
const wax = new THREE.Mesh(
  new THREE.CylinderGeometry(0.22, 0.22, 0.11, 28),
  new THREE.MeshStandardMaterial({ color: 0xfef4da, emissive: 0xffc66e, emissiveIntensity: 0.45, roughness: 0.35 })
);
wax.position.y = 0.16;
const flameOuter = new THREE.Mesh(
  new THREE.ConeGeometry(0.075, 0.24, 16),
  new THREE.MeshBasicMaterial({ color: 0xff8c1a, transparent: true, opacity: 0.85 })
);
flameOuter.position.y = 0.32;
const flameInner = new THREE.Mesh(
  new THREE.ConeGeometry(0.038, 0.14, 12),
  new THREE.MeshBasicMaterial({ color: 0xfff6c7 })
);
flameInner.position.y = 0.28;
const candleLight = new THREE.PointLight(0xffa438, 0, 5.2, 1.5);
candleLight.position.set(0, 0.42, 0);
warmerGroup.add(wBot, wTop, wGlass, wGlassRim, teaCup, wax, flameOuter, flameInner, candleLight);
warmerGroup.visible = false;

// ---------------------------------------------------------------------------
// Seeded Steam Particle Plumes (55 soft backlit billowing wisps)
// ---------------------------------------------------------------------------
const STEAM_COUNT = 55;
const steamRng = mulberry32(1299);
const steamSprites = Array.from({ length: STEAM_COUNT }, (_, i) => {
  const mat = new THREE.SpriteMaterial({
    map: STEAM_PUFF_TEX,
    color: 0xfff6ea,
    transparent: true,
    opacity: 0,
    depthWrite: false,
  });
  const sp = new THREE.Sprite(mat);
  sp.renderOrder = 6;
  scene.add(sp);
  return {
    sp,
    mat,
    phase: steamRng(),
    ox: (steamRng() - 0.5) * 0.45,
    oz: (steamRng() - 0.5) * 0.45,
    driftX: (steamRng() - 0.5) * 0.9,
    speed: 0.45 + steamRng() * 0.45,
    baseScale: 0.45 + steamRng() * 0.85,
  };
});

function updateSteam(originX, originY, originZ, intensity, t, spread = 1.0) {
  for (let i = 0; i < STEAM_COUNT; i++) {
    const s = steamSprites[i];
    if (intensity <= 0.01) {
      s.mat.opacity = 0;
      s.sp.visible = false;
      continue;
    }
    s.sp.visible = true;
    const life = (t * s.speed * 0.65 + s.phase) % 1.0;
    const rise = life * 2.75 * spread;
    const sway = Math.sin(t * 2.1 + s.phase * 12.0 + life * 4.5) * 0.24 * (0.3 + life);
    s.sp.position.set(
      originX + s.ox * spread + s.driftX * life * spread + sway,
      originY + rise,
      originZ + s.oz * spread
    );
    const sc = s.baseScale * (0.45 + life * 1.45) * (0.75 + 0.45 * spread);
    s.sp.scale.set(sc, sc, 1);
    const env = Math.sin(life * Math.PI);
    s.mat.opacity = env * intensity * 0.36;
  }
}

// ---------------------------------------------------------------------------
// Camera Choreography Keyframes (Smooth continuous glide — ZERO hard cuts!)
// ---------------------------------------------------------------------------
const CAM_KEYS = [
  { t: 0.00, pos: [0.45, 0.85, 9.65], tgt: [0.00, 0.16, 0.0], fov: 42 }, // Ch 0 Hero (full spout + handle + lid!)
  { t: 2.80, pos: [-0.55, 0.68, 9.05], tgt: [0.00, 0.14, 0.0], fov: 41 },
  { t: 4.24, pos: [-1.15, 1.05, 6.95], tgt: [-0.15, 0.25, 0.0], fov: 40 }, // Ch 1 Steam Wand macro
  { t: 6.40, pos: [0.95, 0.85, 7.10], tgt: [0.00, 0.18, 0.0], fov: 40 },
  { t: 7.40, pos: [0.45, 1.55, 8.85], tgt: [0.00, 0.12, 0.0], fov: 41 }, // Ch 2 50g Orange drops
  { t: 9.60, pos: [-0.30, 1.32, 8.55], tgt: [0.00, 0.10, 0.0], fov: 41 },
  { t: 10.28, pos: [0.55, 2.05, 7.65], tgt: [0.00, 0.08, 0.0], fov: 40 }, // Ch 3 3g Mint + Muddler
  { t: 12.90, pos: [-0.35, 1.65, 7.35], tgt: [0.00, 0.06, 0.0], fov: 40 },
  { t: 13.50, pos: [1.35, 1.25, 8.15], tgt: [0.15, 0.22, 0.0], fov: 41 }, // Ch 4a 30ml limon
  { t: 15.97, pos: [-1.00, 1.10, 7.95], tgt: [0.12, 0.24, 0.0], fov: 41 }, // Ch 4b 30ml shakar
  { t: 18.12, pos: [1.15, 1.35, 8.05], tgt: [0.15, 0.26, 0.0], fov: 41 }, // Ch 4c 45ml apelsin
  { t: 20.34, pos: [-0.85, 1.02, 7.85], tgt: [0.10, 0.22, 0.0], fov: 41 }, // Ch 4d 30ml qulupnay
  { t: 22.48, pos: [0.45, 5.25, 3.65], tgt: [0.00, -0.15, 0.0], fov: 42 }, // Ch 5 Top-down vortex!
  { t: 24.80, pos: [-0.65, 5.05, 3.75], tgt: [0.00, -0.15, 0.0], fov: 42 },
  { t: 25.33, pos: [0.85, 1.85, 8.20], tgt: [0.00, 0.16, 0.0], fov: 41 }, // Ch 6 5g Earl Grey
  { t: 27.30, pos: [-0.45, 1.48, 8.00], tgt: [0.00, 0.12, 0.0], fov: 41 },
  { t: 27.84, pos: [1.65, 1.60, 9.25], tgt: [0.32, 0.25, 0.0], fov: 42 }, // Ch 7 Boiling water kettle
  { t: 29.30, pos: [0.95, 1.25, 8.65], tgt: [0.18, 0.16, 0.0], fov: 41 },
  { t: 29.66, pos: [-1.18, 0.72, 7.65], tgt: [0.00, 0.10, 0.0], fov: 40 }, // Ch 8 Underwater steam
  { t: 31.90, pos: [1.15, 0.65, 7.85], tgt: [0.00, 0.08, 0.0], fov: 40 },
  { t: 32.50, pos: [0.55, 0.58, 9.45], tgt: [0.00, 0.36, 0.0], fov: 42 }, // Ch 9a Candle warmer orbit
  { t: 34.70, pos: [-0.45, 0.62, 9.25], tgt: [0.00, 0.42, 0.0], fov: 42 },
  { t: 35.60, pos: [0.38, 1.12, 9.95], tgt: [0.00, 0.96, 0.0], fov: 42 }, // Ch 9b Lower-half teapot+warmer + Logo above!
  { t: 40.00, pos: [-0.36, 1.04, 9.85], tgt: [0.00, 0.96, 0.0], fov: 42 },
];

function sampleCamera(t) {
  let k0 = CAM_KEYS[0];
  let k1 = CAM_KEYS[CAM_KEYS.length - 1];
  for (let i = 0; i < CAM_KEYS.length - 1; i++) {
    if (t >= CAM_KEYS[i].t && t <= CAM_KEYS[i + 1].t) {
      k0 = CAM_KEYS[i];
      k1 = CAM_KEYS[i + 1];
      break;
    }
  }
  const u = easeInOutCubic((t - k0.t) / Math.max(1e-5, k1.t - k0.t));
  // Gentle living micro-breathing drift
  const bx = Math.sin(t * 0.72) * 0.07;
  const by = Math.cos(t * 0.55) * 0.04;
  camera.position.set(
    lerp(k0.pos[0], k1.pos[0], u) + bx,
    lerp(k0.pos[1], k1.pos[1], u) + by,
    lerp(k0.pos[2], k1.pos[2], u)
  );
  camera.fov = lerp(k0.fov, k1.fov, u);
  camera.updateProjectionMatrix();
  camera.lookAt(
    lerp(k0.tgt[0], k1.tgt[0], u),
    lerp(k0.tgt[1], k1.tgt[1], u),
    lerp(k0.tgt[2], k1.tgt[2], u)
  );
}

// ---------------------------------------------------------------------------
// Palette & Chapter Helper
// ---------------------------------------------------------------------------
const bgTopCol = new THREE.Color();
const bgBotCol = new THREE.Color();
const inkCol = new THREE.Color();
const liqCol = new THREE.Color();

function getChapterBlend(t) {
  let idx = 0;
  for (let i = 0; i < CHAPTERS.length; i++) {
    if (t >= CHAPTERS[i].start) idx = i;
  }
  const cur = CHAPTERS[idx];
  const prev = idx > 0 ? CHAPTERS[idx - 1] : cur;
  const tr = 0.36; // crisp yet silky crossfade across boundary
  const blend = idx > 0 ? smooth(cur.start - 0.08, cur.start + tr, t) : 1.0;
  return { idx, cur, prev, blend };
}

function updateDOM(p, t, chInfo) {
  const { idx, cur, prev, blend } = chInfo;

  // Smoothly interpolate backdrop, ink, checkerboard floor, and glass rim tone
  bgTopCol.copy(hexToColor(prev.bg)).lerp(hexToColor(cur.bg), blend);
  bgBotCol.copy(hexToColor(prev.bg2)).lerp(hexToColor(cur.bg2), blend);
  inkCol.copy(hexToColor(prev.ink)).lerp(hexToColor(cur.ink), blend);

  const luma = 0.2126 * bgTopCol.r + 0.7152 * bgTopCol.g + 0.0722 * bgTopCol.b;
  const lineAlpha = luma > 0.5 ? 0.20 : 0.26;
  const pillBg = luma > 0.5 ? "rgba(29, 21, 16, 0.06)" : "rgba(255, 248, 232, 0.11)";

  rootStyle.setProperty("--bg-top", colorToCss(bgTopCol));
  rootStyle.setProperty("--bg-bot", colorToCss(bgBotCol));
  rootStyle.setProperty("--ink", colorToCss(inkCol));
  rootStyle.setProperty("--ink-line", luma > 0.5 ? `rgba(29,21,16,${lineAlpha})` : `rgba(248,240,226,${lineAlpha})`);
  rootStyle.setProperty("--pill-bg", pillBg);

  // Perspective checkerboard floor tiles match chapter backdrop dynamically
  const tA = bgTopCol.clone().multiplyScalar(luma > 0.5 ? 0.97 : 1.15);
  const tB = bgTopCol.clone().multiplyScalar(luma > 0.5 ? 0.90 : 0.86);
  floorUniforms.uTileA.value.copy(tA);
  floorUniforms.uTileB.value.copy(tB);
  floorUniforms.uOpacity.value = lerp(0.70, 0.80, 1.0 - luma);

  // Adapt glass Fresnel rim contrast so silhouette gleams on BOTH cream & dark backgrounds
  glassRimUniforms.uDarkMix.value = luma > 0.5 ? 0.44 : 0.05;
  glassRimUniforms.uStrength.value = luma > 0.5 ? 0.92 : 0.98;
  orbitRingMat.color.copy(luma > 0.5 ? new THREE.Color("#b8862d") : new THREE.Color("#f0c874"));
  orbitRingMat.opacity = luma > 0.5 ? 0.34 : 0.42;

  // Giant background serif crossfade + gentle parallax float
  const htmlPrev = formatGiantHtml(prev);
  const htmlCur = formatGiantHtml(cur);
  if (cachedGiantA !== htmlPrev) {
    giantA.innerHTML = htmlPrev;
    cachedGiantA = htmlPrev;
  }
  if (cachedGiantB !== htmlCur) {
    giantB.innerHTML = htmlCur;
    cachedGiantB = htmlCur;
  }
  const parallaxY = Math.sin(t * 0.45) * 14;
  giantA.style.opacity = idx === 0 ? "0" : String(clamp01(1 - blend * 1.25));
  giantA.style.transform = `translateY(${parallaxY - blend * 42}px) scale(${lerp(1, 0.95, blend)})`;
  giantB.style.opacity = String(clamp01(blend * 1.25));
  giantB.style.transform = `translateY(${parallaxY + (1 - blend) * 44}px) scale(${lerp(1.04, 1, blend)})`;
  bgOrbitSvg.style.opacity = cur.id === "ch9b" ? String(lerp(0.85, 0.20, blend)) : "0.85";

  // Top nav active item + pills
  navItems.forEach((el) => el.classList.toggle("active", el.dataset.nav === cur.nav));
  topPill.textContent = cur.pill;

  // Bottom-left editorial block (subtle fade transition at chapter switch)
  metaEyebrow.textContent = cur.eyebrow;
  metaTitle.textContent = cur.title;
  metaPill.textContent = cur.badge;
  const metaAlpha = cur.id === "ch9b" ? lerp(1, 0.0, smooth(34.9, 35.6, t)) : 1.0;
  heroMeta.style.opacity = String(metaAlpha);
  heroMeta.style.transform = `translateY(${(1 - blend) * 12}px)`;

  // Word-synced Uzbek subtitles
  setCaptionChapter(cur);
  const chWords = cur.words || [];
  const spans = captionBar.querySelectorAll(".w[data-idx]");
  spans.forEach((sp) => {
    const i = Number(sp.dataset.idx);
    const w = chWords[i];
    if (!w) return;
    const isAct = t >= w.start && t <= w.end + 0.08;
    const isSpk = t > w.end + 0.08;
    sp.classList.toggle("active", isAct);
    sp.classList.toggle("spoken", isSpk);
  });
  const capFade = t > 38.0 ? clamp01(1 - (t - 38.0) / 0.8) : 1.0;
  captionBar.style.opacity = String(capFade);

  // Scroll hint & progress track
  hintFill.style.width = `${(clamp01(p) * 100).toFixed(2)}%`;
  const hintFade = cur.id === "ch9b" ? lerp(1, 0, smooth(35.0, 35.8, t)) : 1.0;
  scrollHint.style.opacity = String(hintFade);

  // Finale authentic logo + OSH BIRLASHTIRADI lockup (Ch 9b: 35.0-40.0s)
  const logoIn = smooth(35.00, 35.95, t);
  finaleLockup.style.opacity = String(logoIn);
  finaleLockup.style.transform = `translateY(${lerp(30, 0, logoIn)}px) scale(${lerp(0.95, 1.0, logoIn)})`;
}

// ---------------------------------------------------------------------------
// Master Deterministic Render Function: window.__renderFrame(p, t)
// ---------------------------------------------------------------------------
function renderAt(p, t) {
  p = clamp01(p);
  t = Math.max(0, Math.min(DURATION, t));

  const chInfo = getChapterBlend(t);
  updateDOM(p, t, chInfo);
  sampleCamera(t);

  // Ambient floating citrus & mint + thin gold orbit rings
  ambientSlices.forEach((a) => {
    const bob = Math.sin(t * a.spd + a.ph) * 0.14;
    a.obj.position.set(a.base[0], a.base[1] + bob, a.base[2]);
    a.obj.rotation.set(a.rot[0] + t * 0.16, a.rot[1] + t * 0.22, a.rot[2]);
  });
  ring1.rotation.z = 0.22 + t * 0.08;
  ring2.rotation.z = -0.16 - t * 0.06;

  // Hide transient recipe props by default
  steamWand.visible = false;
  muddler.visible = false;
  jigger.visible = false;
  barSpoon.visible = false;
  kettle.visible = false;
  streamMesh.visible = false;
  warmerGroup.visible = false;
  candleLight.intensity = 0;

  // Subtle hero teapot rotation
  teapotGroup.rotation.y = Math.sin(t * 0.35) * 0.08;

  // Teapot vertical seat & lid choreography
  if (t < 4.24) {
    teapotGroup.position.y = POT_REST_Y;
    lidGroup.visible = true;
    lidGroup.position.set(0, 0.63, 0);
    lidGroup.rotation.y = 0;
  } else if (t < 32.50) {
    teapotGroup.position.y = POT_REST_Y;
    // Smooth lift-off right at start of Ch 1
    const lift = smooth(4.15, 4.75, t);
    lidGroup.visible = lift < 0.99;
    lidGroup.position.set(0, 0.63 + lift * 2.6, 0);
    lidGroup.rotation.y = lift * 0.8;
  } else {
    // Ch 9: warmer slides up flush on floor, teapot rises smoothly to sit on warmer, lid glides back on!
    const wIn = easeOutCubic((t - 32.50) / 0.80);
    teapotGroup.position.y = lerp(POT_REST_Y, POT_WARMER_Y, wIn);
    warmerGroup.visible = true;
    warmerGroup.position.set(0, FLOOR_Y, lerp(2.2, 0, wIn));

    const lIn = easeOutCubic((t - 32.60) / 0.68);
    lidGroup.visible = true;
    lidGroup.position.set(0, lerp(2.8, 0.63, lIn), 0);
    lidGroup.rotation.y = (1 - lIn) * 1.4;

    // Flickering 3D candle flame + pulsing warm golden illumination through glass!
    const f1 = Math.sin(t * 17.3) * 0.14 + Math.cos(t * 29.1) * 0.08;
    const f2 = Math.sin(t * 11.7) * 0.08;
    flameOuter.scale.set(1 + f1 * 0.35, 1 + f1 * 0.45, 1 + f1 * 0.35);
    flameOuter.rotation.z = f2 * 0.65;
    flameInner.scale.set(1 + f1 * 0.25, 1 + f1 * 0.32, 1 + f1 * 0.25);
    candleLight.intensity = (2.6 + f1 * 0.65) * wIn;
  }

  // Liquid level, color, swirl, ripple choreography
  let fill = 0.0;
  let swirlRot = 0.0;
  let ripple = 0.15;
  liqCol.set("#e8d95a");

  if (t < 4.24) {
    // Ch 0 Hero: full glowing Kamolon amber tea!
    fill = 0.78;
    liqCol.set("#c65412");
    ripple = 0.18;
    updateSteam(-1.35, 0.56, 0, 0.58, t, 0.9);
  } else if (t < 7.40) {
    // Ch 1 ISITMA: steam wand preheats empty teapot!
    fill = 0.0;
    steamWand.visible = true;
    const enter = easeOutCubic((t - 4.24) / 0.48);
    const exit = smooth(6.92, 7.40, t);
    steamWand.position.set(lerp(0.85, 0.12, enter) + exit * 1.4, lerp(2.2, 0.15, enter) + exit * 1.8, 0.05);
    steamWand.rotation.z = lerp(-0.35, -0.05, enter);
    updateSteam(0.0, 0.15, 0, (1 - exit) * 1.15 * enter, t, 1.15);
  } else if (t < 10.28) {
    fill = 0.0;
    updateSteam(0, 0.3, 0, 0.14, t, 0.7);
  } else if (t < 13.50) {
    fill = 0.02;
    updateSteam(0, 0.3, 0, 0.0, t, 0.6);
  } else if (t < 15.97) {
    // Ch 4a: 30ml limon
    const u = smooth(14.00, 15.35, t);
    fill = lerp(0.02, 0.13, u);
    liqCol.set("#e8d95a");
    ripple = u > 0 && u < 1 ? 1.1 : 0.25;
  } else if (t < 18.12) {
    // Ch 4b: 30ml shakar siropi
    const u = smooth(16.30, 17.55, t);
    fill = lerp(0.13, 0.21, u);
    liqCol.copy(new THREE.Color("#e8d95a")).lerp(new THREE.Color("#e8b85c"), u);
    ripple = u > 0 && u < 1 ? 1.0 : 0.2;
  } else if (t < 20.34) {
    // Ch 4c: 45ml apelsin siropi
    const u = smooth(18.52, 19.85, t);
    fill = lerp(0.21, 0.31, u);
    liqCol.copy(new THREE.Color("#e8b85c")).lerp(new THREE.Color("#ef7914"), u);
    ripple = u > 0 && u < 1 ? 1.15 : 0.2;
  } else if (t < 22.48) {
    // Ch 4d: 30ml qulupnay pyuresi
    const u = smooth(20.72, 21.95, t);
    fill = lerp(0.31, 0.39, u);
    liqCol.copy(new THREE.Color("#ef7914")).lerp(new THREE.Color("#c42b34"), u);
    ripple = u > 0 && u < 1 ? 1.2 : 0.25;
  } else if (t < 25.33) {
    // Ch 5: Bar spoon vortex!
    const u = clamp01((t - 22.48) / 2.85);
    fill = 0.39;
    liqCol.copy(new THREE.Color("#c42b34")).lerp(new THREE.Color("#cc5b18"), smooth(0.1, 0.9, u));
    swirlRot = u * Math.PI * 5.2;
    ripple = 1.65;
  } else if (t < 27.84) {
    // Ch 6: 5g Earl Grey
    fill = 0.39;
    liqCol.set("#cc5b18");
    swirlRot = 5.2 * Math.PI + (t - 25.33) * 0.4;
    ripple = 0.45;
  } else if (t < 29.66) {
    // Ch 7: Boiling water fill 0.39 -> 0.78!
    const u = smooth(28.00, 29.45, t);
    fill = lerp(0.39, 0.78, u);
    liqCol.copy(new THREE.Color("#cc5b18")).lerp(new THREE.Color("#d46d22"), u);
    swirlRot = 5.8 * Math.PI + u * 2.2;
    ripple = u > 0 && u < 1 ? 1.5 : 0.3;
    updateSteam(0.0, 0.45, 0, u * 0.85, t, 1.0);
  } else if (t < 32.50) {
    // Ch 8: Underwater steam wand mixing -> deep rich Kamolon amber!
    const u = clamp01((t - 29.66) / 2.84);
    fill = 0.78;
    liqCol.copy(new THREE.Color("#d46d22")).lerp(new THREE.Color("#bd4c0e"), smooth(0.05, 0.85, u));
    swirlRot = 8.0 * Math.PI + u * Math.PI * 4.0;
    ripple = 2.0;
    updateSteam(0.0, 0.45, 0, 1.25 * (1 - smooth(31.9, 32.5, t)), t, 1.18);
  } else {
    // Ch 9: Warm glowing Hero on candle warmer!
    fill = 0.78;
    liqCol.set("#c65412");
    swirlRot = (t - 32.50) * 0.16;
    ripple = 0.16;
    updateSteam(-1.35, 1.15, 0, 0.56, t, 0.88);
  }

  const topLiqY = updateLiquid(fill, liqCol, swirlRot, ripple, t);

  // Orange half-slices: visible in Hero (Ch 0), drop 1-by-1 in Ch 2, swirl in Ch 5, float gently in Ch 7-9
  const showAllOrange = t < 4.24 || t >= 7.40;
  const vortexAng = t >= 22.48 && t < 25.33 ? (t - 22.48) * 3.8 : t >= 25.33 ? 2.85 * 3.8 + (t - 25.33) * 0.25 : 0;
  orangeSlices.forEach((sl, i) => {
    const r = ORANGE_REST[i];
    if (!showAllOrange) {
      sl.visible = false;
      return;
    }
    if (t >= 7.40 && t < 10.28) {
      const dropStart = 7.70 + i * 0.48;
      if (t < dropStart) {
        sl.visible = false;
        return;
      }
      sl.visible = true;
      const du = clamp01((t - dropStart) / 0.52);
      const bounce = du < 0.72 ? easeInQuad(du / 0.72) : 1 - Math.sin(((du - 0.72) / 0.28) * Math.PI) * 0.08;
      sl.position.set(r.pos[0], lerp(2.6, r.pos[1], bounce), r.pos[2]);
      sl.rotation.set(r.rot[0] + (1 - du) * 1.4, r.rot[1] + (1 - du) * 0.9, r.rot[2] + (1 - du) * 1.6);
    } else {
      sl.visible = true;
      const floatUp = t < 4.24 ? 0.45 : smooth(27.9, 29.4, t) * 0.45;
      const ca = Math.cos(vortexAng);
      const sa = Math.sin(vortexAng);
      const rx = r.pos[0] * ca - r.pos[2] * sa;
      const rz = r.pos[0] * sa + r.pos[2] * ca;
      const bob = Math.sin(t * 1.4 + i * 1.7) * 0.035;
      sl.position.set(rx, r.pos[1] + floatUp + bob, rz);
      sl.rotation.set(r.rot[0], r.rot[1] + vortexAng, r.rot[2]);
    }
  });

  // Mint leaves: visible in Hero, cascade in Ch 3, squash twice on muddler presses, float in Ch 7-9
  const showMint = t < 4.24 || t >= 10.28;
  const press1 = Math.sin(clamp01((t - 11.98) / 0.44) * Math.PI);
  const press2 = Math.sin(clamp01((t - 12.56) / 0.44) * Math.PI);
  const squash = Math.max(press1, press2);
  mintLeaves.forEach((leaf, i) => {
    const m = MINT_REST[i];
    if (!showMint) {
      leaf.visible = false;
      return;
    }
    if (t >= 10.28 && t < 13.50) {
      const ds = 10.42 + m.delay;
      if (t < ds) {
        leaf.visible = false;
        return;
      }
      leaf.visible = true;
      const du = clamp01((t - ds) / 0.65);
      const sway = Math.sin(du * Math.PI * 3 + i) * 0.14 * (1 - du);
      leaf.position.set(m.x + sway, lerp(2.2, m.y, easeOutCubic(du)) - squash * 0.08, m.z);
      leaf.rotation.set(m.rx + (1 - du) * 1.5, m.ry + du * 1.2, m.rz);
      leaf.scale.set(1 + squash * 0.12, 1 - squash * 0.16, 1);
    } else {
      leaf.visible = true;
      const floatUp = t < 4.24 ? 0.88 : smooth(27.9, 29.4, t) * 0.88;
      const ca = Math.cos(vortexAng * 0.85);
      const sa = Math.sin(vortexAng * 0.85);
      const rx = m.x * ca - m.z * sa;
      const rz = m.x * sa + m.z * ca;
      leaf.position.set(rx, m.y + floatUp + Math.sin(t * 1.8 + i) * 0.025, rz);
      leaf.rotation.set(m.rx, m.ry + vortexAng, m.rz);
      leaf.scale.setScalar(1);
    }
  });

  // Muddler prop (Ch 3)
  if (t >= 11.45 && t <= 13.45) {
    muddler.visible = true;
    const enter = easeOutCubic((t - 11.45) / 0.45);
    const exit = smooth(13.05, 13.45, t);
    muddler.position.set(0, lerp(2.5, -0.35, enter) - squash * 0.28 + exit * 2.8, 0);
    muddler.rotation.set(0.08, t * 0.6, -0.10);
  }

  // Jigger & 4 glossy pouring arcs (Ch 4a-4d)
  const pours = [
    { t0: 13.60, t1: 15.70, p0: 14.00, p1: 15.35, col: "#e8d95a" }, // 30ml limon
    { t0: 15.97, t1: 17.95, p0: 16.30, p1: 17.55, col: "#f0d494" }, // 30ml shakar
    { t0: 18.12, t1: 20.15, p0: 18.52, p1: 19.85, col: "#f07a16" }, // 45ml apelsin
    { t0: 20.34, t1: 22.30, p0: 20.72, p1: 21.95, col: "#c42632" }, // 30ml qulupnay
  ];
  for (const pr of pours) {
    if (t >= pr.t0 && t <= pr.t1) {
      jigger.visible = true;
      const enter = easeOutCubic((t - pr.t0) / 0.35);
      const exit = smooth(pr.t1 - 0.32, pr.t1, t);
      const tiltEnv = Math.sin(clamp01((t - (pr.p0 - 0.15)) / (pr.p1 - pr.p0 + 0.30)) * Math.PI);
      jigger.position.set(lerp(1.55, 0.72, enter) + exit * 1.1, lerp(2.35, 1.48, enter) + exit * 1.0, 0.08);
      jigger.rotation.z = lerp(0.15, 1.48, tiltEnv);
      const pouring = t >= pr.p0 && t <= pr.p1;
      if (pouring) {
        updateStreamArc(
          new THREE.Vector3(0.28, 1.32, 0.06),
          new THREE.Vector3(0.02, topLiqY + 0.02, 0.02),
          0.044,
          0.028,
          new THREE.Color(pr.col),
          true,
          Math.sin(t * 22.0) * 0.02
        );
      }
      break;
    }
  }

  // Bar Spoon (Ch 5)
  if (t >= 22.48 && t <= 25.33) {
    barSpoon.visible = true;
    const enter = easeOutCubic((t - 22.48) / 0.38);
    const exit = smooth(24.92, 25.33, t);
    const orb = (t - 22.48) * 6.4;
    barSpoon.position.set(Math.cos(orb) * 0.42, lerp(2.2, 0.08, enter) + exit * 2.4, Math.sin(orb) * 0.42);
    barSpoon.rotation.set(Math.sin(orb) * 0.16, orb * 2.2, Math.cos(orb) * 0.16);
  }

  // Earl Grey Tea Leaves (Hero + Ch 6 cascade -> Ch 9)
  const showTea = t < 4.24 || t >= 25.33;
  teaInst.visible = showTea;
  if (showTea) {
    for (let i = 0; i < TEA_COUNT; i++) {
      const td = TEA_DATA[i];
      if (t >= 25.33 && t < 27.84) {
        const ds = 25.45 + td.delay;
        if (t < ds) {
          dummy.scale.setScalar(0.0001);
          dummy.updateMatrix();
          teaInst.setMatrixAt(i, dummy.matrix);
          continue;
        }
        const du = clamp01((t - ds) / 0.72);
        dummy.position.set(td.rx * 0.9, lerp(2.3, -0.35 + td.ry * -0.1, easeInQuad(du)), td.rz * 0.9);
        dummy.rotation.set(td.rotX + du * 5, td.rotY + du * 4, td.rotZ);
        dummy.scale.setScalar(td.scale);
      } else {
        const ang = td.a + swirlRot * 0.35;
        dummy.position.set(Math.cos(ang) * td.r, td.ry, Math.sin(ang) * td.r);
        dummy.rotation.set(td.rotX, td.rotY + ang, td.rotZ);
        dummy.scale.setScalar(td.scale);
      }
      dummy.updateMatrix();
      teaInst.setMatrixAt(i, dummy.matrix);
    }
    teaInst.instanceMatrix.needsUpdate = true;
  }

  // Gooseneck Kettle + Boiling Water Arc (Ch 7)
  if (t >= 27.84 && t <= 29.66) {
    kettle.visible = true;
    const enter = easeOutCubic((t - 27.84) / 0.35);
    const exit = smooth(29.36, 29.66, t);
    const tilt = Math.sin(clamp01((t - 27.95) / 1.55) * Math.PI);
    kettle.position.set(lerp(2.75, 1.85, enter) + exit * 1.1, lerp(2.35, 1.55, enter) + exit * 1.0, 0.05);
    kettle.rotation.z = lerp(0.08, 0.62, tilt);
    if (t >= 28.00 && t <= 29.45) {
      updateStreamArc(
        new THREE.Vector3(0.45, 1.56, 0.04),
        new THREE.Vector3(0.0, topLiqY + 0.02, 0.02),
        0.055,
        0.040,
        new THREE.Color("#fff5e6"),
        true,
        Math.sin(t * 28.0) * 0.025
      );
    }
  }

  // Underwater Steam Wand (Ch 8) + Sparkling Rising Bubbles
  if (t >= 29.66 && t <= 32.50) {
    steamWand.visible = true;
    const enter = easeOutCubic((t - 29.66) / 0.42);
    const exit = smooth(32.05, 32.50, t);
    steamWand.position.set(0.18 + exit * 0.9, lerp(2.1, -0.35, enter) + exit * 2.4, 0.06);
    steamWand.rotation.z = 0.06;
  }

  const bubVis = (t >= 29.75 && t <= 32.55) || (t >= 28.0 && t <= 29.66);
  bubInst.visible = bubVis;
  if (bubVis) {
    for (let i = 0; i < BUB_COUNT; i++) {
      const b = BUB_DATA[i];
      const life = (t * b.spd + b.phase) % 1.0;
      const by = lerp(-0.68, topLiqY - 0.04, life);
      const ang = b.a + swirlRot * 0.6;
      const rad = b.r * (0.6 + life * 0.45);
      dummy.position.set(Math.cos(ang) * rad, by, Math.sin(ang) * rad);
      dummy.scale.setScalar(b.s * (0.5 + 0.6 * Math.sin(life * Math.PI)));
      dummy.updateMatrix();
      bubInst.setMatrixAt(i, dummy.matrix);
    }
    bubInst.instanceMatrix.needsUpdate = true;
  }

  // Synchronous WebGL render
  renderer.render(scene, camera);
}

// ---------------------------------------------------------------------------
// Expose deterministic capture hook + live Scroll mode
// ---------------------------------------------------------------------------
window.__renderFrame = (p, t) => renderAt(p, t);
window.__sceneReady = false;

await document.fonts.ready;
renderAt(0, 0);
window.__sceneReady = true;

if (!CAPTURE_MODE) {
  let targetP = 0;
  let curP = 0;
  const onScroll = () => {
    const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    targetP = clamp01(window.scrollY / maxScroll);
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  renderer.setAnimationLoop(() => {
    curP += (targetP - curP) * 0.14;
    renderAt(curP, curP * DURATION);
  });
}
