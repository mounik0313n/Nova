(() => {
  const canvas = document.getElementById('bg-canvas');
  const width = () => window.innerWidth;
  const height = () => window.innerHeight;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(width(), height());

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, width() / height(), 0.1, 1000);
  camera.position.z = 120;

  // Points cloud
  const COUNT = 16000;
  const positions = new Float32Array(COUNT * 3);
  const colors = new Float32Array(COUNT * 3);
  for (let i = 0; i < COUNT; i++) {
    const phi = Math.acos(2 * Math.random() - 1);
    const theta = 2 * Math.PI * Math.random();
    const r = 30 + Math.pow(Math.random(), 2) * 240;
    const idx = i * 3;
    positions[idx] = Math.sin(phi) * Math.cos(theta) * r;
    positions[idx + 1] = Math.sin(phi) * Math.sin(theta) * r * 0.45;
    positions[idx + 2] = Math.cos(phi) * r * 0.6;
    const hue = 180 + Math.random() * 60;
    const c = new THREE.Color(`hsl(${hue},70%,60%)`);
    colors[idx] = c.r; colors[idx + 1] = c.g; colors[idx + 2] = c.b;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const mat = new THREE.PointsMaterial({ size: 1.4, vertexColors: true, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending });
  const points = new THREE.Points(geo, mat);
  scene.add(points);

  // subtle fog and ambient light
  scene.fog = new THREE.FogExp2(0x05060a, 0.0009);

  let t0 = performance.now();
  let pulse = 0;

  function resize(){
    const w = width(); const h = height();
    renderer.setSize(w, h);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }

  window.addEventListener('resize', resize);

  // expose pulse function to UI
  window.scenePulse = (amt = 1) => { pulse = Math.max(pulse, amt); };

  function animate(now){
    const dt = (now - t0) / 1000; t0 = now;
    const pos = geo.attributes.position.array;
    const N = pos.length / 3;
    const sway = Math.sin(now * 0.0006) * 0.4;
    for(let i=0;i<N;i++){
      const idx = i*3;
      const x = pos[idx], y = pos[idx+1], z = pos[idx+2];
      pos[idx+1] = y + Math.sin((x+now*0.001)*0.0009) * 0.12 * (1 + pulse);
    }
    geo.attributes.position.needsUpdate = true;

    // camera slow drift
    camera.position.x = Math.sin(now * 0.0002) * 12;
    camera.position.y = Math.cos(now * 0.00018) * 6;
    camera.lookAt(0, 0, 0);

    // pulse decay
    if(pulse > 0) pulse *= 0.92;

    // subtle rotation of points group for cinematic feel
    points.rotation.y += 0.0006 + 0.0004 * Math.sin(now * 0.0003);

    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }

  requestAnimationFrame(animate);
})();
