// This module is bundled for both Pages and the extracted file:// viewer.
import {
  DirectionalLight, HemisphereLight, Mesh, MeshStandardMaterial, OrthographicCamera,
  PCFShadowMap, PlaneGeometry, Scene, ShadowMaterial, WebGLRenderer
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

window.startPreview = async function (canvas, onLost) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  // Lighting and geometry are fixed. Orbiting does not invalidate the shadow map.
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  canvas.addEventListener('webglcontextlost', onLost, { once: true });

  const scene = new Scene();
  const loader = new GLTFLoader();
  // The ZIP embeds the model in a classic script because browsers restrict file:// fetch.
  const model = window.previewBytes
    ? await loader.parseAsync(Uint8Array.from(atob(window.previewBytes), c => c.charCodeAt(0)).buffer, '')
    : await loader.loadAsync('golden-gate.glb');
  delete window.previewBytes;
  const matte = new MeshStandardMaterial({ color: 0xfff9ee, roughness: 1, flatShading: true });
  model.scene.traverse(part => {
    if (!part.isMesh) return;
    part.material = matte;
    part.castShadow = part.receiveShadow = true;
  });
  scene.add(model.scene);
  const floor = new Mesh(new PlaneGeometry(1, 1), new ShadowMaterial({ opacity: 0.30 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.0002;
  floor.receiveShadow = true;
  scene.add(floor);

  const sun = new DirectionalLight(0xfff4e5, 2.95);
  sun.castShadow = true;
  sun.position.set(-0.45, 0.39, -0.18);
  Object.assign(sun.shadow.camera, {
    left: -0.15, right: 0.15, top: 0.15, bottom: -0.15, near: 0.36, far: 0.9
  });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00012;
  sun.shadow.normalBias = 0.00012;
  const rim = new DirectionalLight(0xdcefff, 0.65);
  rim.position.set(0.45, 0.18, 0.2);
  scene.add(sun, rim, new HemisphereLight(0xf4fbff, 0xb6bfd1, 1.05));

  const camera = new OrthographicCamera(-1, 1, 1, -1, 0.01, 2);
  camera.position.set(0.19, 0.47, 0.68);
  const controls = new OrbitControls(camera, canvas);
  controls.target.set(0, 0.006, 0);
  controls.cursor.copy(controls.target);
  controls.maxTargetRadius = 0.145;
  controls.minZoom = 0.65;
  controls.maxZoom = 12;
  controls.maxPolarAngle = Math.PI / 2 - 0.05;
  controls.zoomToCursor = true;
  controls.update();
  controls.saveState();

  let pending = false;
  function draw() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      if (canvas.clientWidth && canvas.clientHeight) renderer.render(scene, camera);
    });
  }
  function resize() {
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    const aspect = width / height;
    const halfWidth = Math.max(0.155, 0.093 * aspect);
    camera.left = -halfWidth;
    camera.right = halfWidth;
    camera.top = halfWidth / aspect;
    camera.bottom = -camera.top;
    camera.updateProjectionMatrix();
    draw();
  }
  new ResizeObserver(resize).observe(canvas);
  controls.addEventListener('change', draw);
  resize();

  function zoom(multiplier) {
    camera.zoom = Math.min(controls.maxZoom, Math.max(controls.minZoom, camera.zoom * multiplier));
    camera.updateProjectionMatrix();
    draw();
  }
  document.getElementById('reset').onclick = () => controls.reset();
  document.getElementById('closer').onclick = () => zoom(1.3);
  document.getElementById('farther').onclick = () => zoom(1/1.3);
  canvas.addEventListener('keydown', event => {
    const x = Number(event.key === 'ArrowRight') - Number(event.key === 'ArrowLeft');
    const y = Number(event.key === 'ArrowDown') - Number(event.key === 'ArrowUp');
    if (x || y) {
      if (event.shiftKey) controls.pan(28*x, 28*y);
      else {
        controls.rotateLeft(0.12*x);
        controls.rotateUp(0.12*y);
      }
    } else if (['+', '='].includes(event.key)) zoom(1.3);
    else if (event.key === '-') zoom(1/1.3);
    else if (event.key === 'Home') controls.reset();
    else return;
    event.preventDefault();
  });
};
