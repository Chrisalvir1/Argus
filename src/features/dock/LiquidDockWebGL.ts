export interface LiquidDockController {
  setTarget(centerX: number, width: number, tintRgb: [number, number, number], immediate?: boolean): void;
  setDragState(centerX: number | null, velocityX: number): void;
  syncScene(): void;
  destroy(): void;
}

const VERT_SRC = `#version 300 es
in vec2 a_pos;
out vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}`;

const FRAG_SRC = `#version 300 es
precision highp float;

in vec2 v_uv;
out vec4 outColor;

uniform sampler2D u_tex;
uniform vec2 u_res;
uniform vec2 u_lensCenter;
uniform vec2 u_lensHalfSize;
uniform float u_lensRadius;
uniform vec3 u_tint;
uniform float u_dragVel;
uniform float u_dragging;

float sdRoundedBox(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + vec2(r);
  return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;
}

vec2 sdGrad(vec2 p, vec2 b, float r) {
  float e = 1.25;
  float dx = sdRoundedBox(p + vec2(e, 0.0), b, r) - sdRoundedBox(p - vec2(e, 0.0), b, r);
  float dy = sdRoundedBox(p + vec2(0.0, e), b, r) - sdRoundedBox(p - vec2(0.0, e), b, r);
  vec2 g = vec2(dx, dy);
  float len = length(g);
  return len > 1e-4 ? g / len : vec2(0.0);
}

void main() {
  vec2 px = vec2(v_uv.x * u_res.x, (1.0 - v_uv.y) * u_res.y);
  vec2 texUv = vec2(v_uv.x, v_uv.y);
  vec4 baseSample = texture(u_tex, texUv);

  vec2 p = px - u_lensCenter;
  float d = sdRoundedBox(p, u_lensHalfSize, u_lensRadius);

  // Soft ambient shadow outside the convex droplet
  if (d > 0.0) {
    float shadow = exp(-d * 0.11) * (0.28 + u_dragging * 0.12);
    vec3 col = baseSample.rgb * (1.0 - shadow * 0.45);
    outColor = vec4(col, baseSample.a);
    return;
  }

  // Inside the convex SDF droplet
  float depth = clamp(-d / max(1.0, min(u_lensHalfSize.x, u_lensHalfSize.y) * 0.55), 0.0, 1.0);
  vec2 n2 = sdGrad(p, u_lensHalfSize, u_lensRadius);

  // Stronger optical bending near the curved rim, subtle magnification in center
  float rimFactor = pow(1.0 - depth, 1.65);
  float dispMag = (14.0 + u_dragging * 8.0 + min(12.0, abs(u_dragVel) * 9.0)) * rimFactor;
  vec2 centerZoom = -p * 0.055 * (1.0 - rimFactor * 0.5);

  vec2 uvR = clamp((px + centerZoom - n2 * dispMag * 1.14) / u_res, 0.002, 0.998);
  vec2 uvG = clamp((px + centerZoom - n2 * dispMag * 1.00) / u_res, 0.002, 0.998);
  vec2 uvB = clamp((px + centerZoom - n2 * dispMag * 0.86) / u_res, 0.002, 0.998);

  uvR.y = 1.0 - uvR.y;
  uvG.y = 1.0 - uvG.y;
  uvB.y = 1.0 - uvB.y;

  float r = texture(u_tex, uvR).r;
  float g = texture(u_tex, uvG).g;
  float b = texture(u_tex, uvB).b;
  vec3 refracted = vec3(r, g, b);

  // Subtle mode tint + bright Fresnel specular rim + top glass highlight
  float fresnel = pow(1.0 - depth, 3.0);
  float topSheen = smoothstep(0.55, -0.45, p.y / max(1.0, u_lensHalfSize.y)) * 0.24;
  float rimLight = smoothstep(3.5, 0.0, -d) * 0.65;

  vec3 glassCol = mix(refracted, u_tint, 0.22 + (1.0 - rimFactor) * 0.08);
  glassCol += vec3(1.0) * (topSheen + fresnel * 0.34 + rimLight * 0.42);

  // Chromatic caustic edge shimmer
  vec3 prism = vec3(0.35, 0.82, 1.0) * max(0.0, -n2.x) + vec3(0.95, 0.45, 1.0) * max(0.0, n2.x);
  glassCol += prism * rimFactor * (0.28 + u_dragging * 0.25);

  outColor = vec4(clamp(glassCol, 0.0, 1.0), 1.0);
}`;

function compileShader(gl: WebGL2RenderingContext, type: number, src: string): WebGLShader | null {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, src);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

export function createLiquidDockWebGL(dock: HTMLElement, lensOnly = false): LiquidDockController | null {
  const canvas = document.createElement('canvas');
  canvas.className = lensOnly ? 'slide-lens' : 'dock-webgl-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: false });
  if (!gl) return null;

  const vs = compileShader(gl, gl.VERTEX_SHADER, VERT_SRC);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAG_SRC);
  if (!vs || !fs) return null;
  const program = gl.createProgram();
  if (!program) return null;
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    return null;
  }

  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const posLoc = gl.getAttribLocation(program, 'a_pos');
  gl.enableVertexAttribArray(posLoc);
  gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0);

  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);

  const uRes = gl.getUniformLocation(program, 'u_res');
  const uCenter = gl.getUniformLocation(program, 'u_lensCenter');
  const uHalf = gl.getUniformLocation(program, 'u_lensHalfSize');
  const uRad = gl.getUniformLocation(program, 'u_lensRadius');
  const uTint = gl.getUniformLocation(program, 'u_tint');
  const uVel = gl.getUniformLocation(program, 'u_dragVel');
  const uDragging = gl.getUniformLocation(program, 'u_dragging');

  dock.prepend(canvas);
  if (!lensOnly) dock.classList.add('has-webgl-dock');

  const offscreen = document.createElement('canvas');
  const ctx2d = offscreen.getContext('2d');

  let dpr = Math.min(2, window.devicePixelRatio || 1);
  let widthPx = 1;
  let heightPx = 1;

  let curX = 60;
  let targetX = 60;
  let curW = 100;
  let targetW = 100;
  let vx = 0;
  let dragCenterX: number | null = null;
  let dragVel = 0;
  let tint: [number, number, number] = [0.2, 0.78, 0.55];
  let rafId = 0;
  let destroyed = false;

  const syncScene = () => {
    if (destroyed) return;
    dpr = Math.min(2, window.devicePixelRatio || 1);
    widthPx = Math.max(1, dock.clientWidth);
    heightPx = Math.max(1, dock.clientHeight);
    const cw = Math.round(widthPx * dpr);
    const ch = Math.round(heightPx * dpr);
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    if (!ctx2d) return;
    offscreen.width = cw;
    offscreen.height = ch;
    ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx2d.clearRect(0, 0, widthPx, heightPx);

    // Paint subtle dock glass base
    const grad = ctx2d.createLinearGradient(0, 0, 0, heightPx);
    grad.addColorStop(0, 'rgba(26, 38, 56, 0.92)');
    grad.addColorStop(1, 'rgba(13, 21, 35, 0.96)');
    ctx2d.fillStyle = grad;
    ctx2d.fillRect(0, 0, widthPx, heightPx);

    // Paint each tab icon and label into the refraction texture
    const tabs = dock.querySelectorAll<HTMLElement>('.tab');
    tabs.forEach((tab) => {
      const cx = tab.offsetLeft + tab.offsetWidth / 2;
      const cy = tab.offsetTop + tab.offsetHeight / 2;
      const iconEl = tab.querySelector<HTMLElement>('.tab-icon');
      const labelEl = tab.querySelector<HTMLElement>('.tab-label');
      const iconText = iconEl?.textContent?.trim() || '';
      const labelText = labelEl?.textContent?.trim() || '';
      const isActive = tab.classList.contains('active');

      ctx2d.textAlign = 'center';
      ctx2d.textBaseline = 'middle';
      if (iconText) {
        ctx2d.font = '18px -apple-system, BlinkMacSystemFont, "Apple Color Emoji", sans-serif';
        ctx2d.fillStyle = '#ffffff';
        ctx2d.fillText(iconText, cx, cy - 9);
      }
      if (labelText) {
        ctx2d.font = '700 11px Inter, -apple-system, BlinkMacSystemFont, sans-serif';
        ctx2d.fillStyle = isActive ? '#ffffff' : 'rgba(226, 232, 240, 0.78)';
        ctx2d.fillText(labelText, cx, cy + 11, Math.max(40, tab.offsetWidth - 10));
      }
    });

    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, offscreen);
    render();
  };

  const render = () => {
    if (destroyed) return;
    const cw = canvas.width;
    const ch = canvas.height;
    gl.viewport(0, 0, cw, ch);
    gl.useProgram(program);

    const isDragging = dragCenterX !== null ? 1.0 : 0.0;
    const speed = Math.min(1.8, Math.abs(dragCenterX !== null ? dragVel : vx * 0.08));
    const halfW = Math.max(24, (curW * 0.5 - 3) * (1.0 + speed * 0.14)) * dpr;
    const halfH = Math.max(18, (heightPx * 0.5 - 6) * (1.0 - speed * 0.07)) * dpr;
    const radius = Math.min(halfW, halfH, (lensOnly ? 32 : 20) * dpr);

    gl.uniform2f(uRes, cw, ch);
    gl.uniform2f(uCenter, curX * dpr, (heightPx * 0.5) * dpr);
    gl.uniform2f(uHalf, halfW, halfH);
    gl.uniform1f(uRad, radius);
    gl.uniform3f(uTint, tint[0], tint[1], tint[2]);
    gl.uniform1f(uVel, dragCenterX !== null ? dragVel : vx * 0.06);
    gl.uniform1f(uDragging, isDragging);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  };

  const tick = () => {
    if (destroyed) return;
    const goalX = dragCenterX !== null ? dragCenterX : targetX;
    const stiffness = dragCenterX !== null ? 0.34 : 0.18;
    const damping = dragCenterX !== null ? 0.62 : 0.74;
    vx = (vx + (goalX - curX) * stiffness) * damping;
    curX += vx;
    curW += (targetW - curW) * 0.22;
    render();
    if (dragCenterX !== null || Math.abs(goalX - curX) > 0.25 || Math.abs(vx) > 0.15 || Math.abs(targetW - curW) > 0.3) {
      rafId = requestAnimationFrame(tick);
    } else {
      curX = goalX;
      curW = targetW;
      vx = 0;
      render();
      rafId = 0;
    }
  };

  const ensureLoop = () => {
    if (!rafId && !destroyed) rafId = requestAnimationFrame(tick);
  };

  return {
    setTarget(centerX: number, width: number, tintRgb: [number, number, number], immediate = false) {
      targetX = centerX;
      targetW = width;
      tint = tintRgb;
      if (immediate) {
        curX = centerX;
        curW = width;
        vx = 0;
        render();
      } else {
        ensureLoop();
      }
    },
    setDragState(centerX: number | null, velocityX: number) {
      dragCenterX = centerX;
      dragVel = velocityX;
      ensureLoop();
    },
    syncScene,
    destroy() {
      destroyed = true;
      if (rafId) cancelAnimationFrame(rafId);
      dock.classList.remove('has-webgl-dock');
      canvas.remove();
      gl.deleteTexture(tex);
      gl.deleteBuffer(vbo);
      gl.deleteProgram(program);
      if (lensOnly) gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };
}
