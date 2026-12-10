function e(e,t,n){let r=e.createShader(t);return r?(e.shaderSource(r,n),e.compileShader(r),e.getShaderParameter(r,e.COMPILE_STATUS)?r:(e.deleteShader(r),null)):null}function t(t){let n=document.createElement(`canvas`);n.className=`dock-webgl-canvas`,n.setAttribute(`aria-hidden`,`true`);let r=n.getContext(`webgl2`,{alpha:!0,antialias:!0,premultipliedAlpha:!1});if(!r)return null;let i=e(r,r.VERTEX_SHADER,`#version 300 es
in vec2 a_pos;
out vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}`),a=e(r,r.FRAGMENT_SHADER,`#version 300 es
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
}`);if(!i||!a)return null;let o=r.createProgram();if(!o||(r.attachShader(o,i),r.attachShader(o,a),r.linkProgram(o),!r.getProgramParameter(o,r.LINK_STATUS)))return null;let s=r.createBuffer();r.bindBuffer(r.ARRAY_BUFFER,s),r.bufferData(r.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),r.STATIC_DRAW);let c=r.getAttribLocation(o,`a_pos`);r.enableVertexAttribArray(c),r.vertexAttribPointer(c,2,r.FLOAT,!1,0,0);let l=r.createTexture();r.bindTexture(r.TEXTURE_2D,l),r.texParameteri(r.TEXTURE_2D,r.TEXTURE_WRAP_S,r.CLAMP_TO_EDGE),r.texParameteri(r.TEXTURE_2D,r.TEXTURE_WRAP_T,r.CLAMP_TO_EDGE),r.texParameteri(r.TEXTURE_2D,r.TEXTURE_MIN_FILTER,r.LINEAR),r.texParameteri(r.TEXTURE_2D,r.TEXTURE_MAG_FILTER,r.LINEAR);let u=r.getUniformLocation(o,`u_res`),d=r.getUniformLocation(o,`u_lensCenter`),f=r.getUniformLocation(o,`u_lensHalfSize`),p=r.getUniformLocation(o,`u_lensRadius`),m=r.getUniformLocation(o,`u_tint`),h=r.getUniformLocation(o,`u_dragVel`),g=r.getUniformLocation(o,`u_dragging`);t.prepend(n),t.classList.add(`has-webgl-dock`);let _=document.createElement(`canvas`),v=_.getContext(`2d`),y=Math.min(2,window.devicePixelRatio||1),b=1,x=1,S=60,C=60,w=100,T=100,E=0,D=null,O=0,k=[.2,.78,.55],A=0,j=!1,M=()=>{if(j)return;y=Math.min(2,window.devicePixelRatio||1),b=Math.max(1,t.clientWidth),x=Math.max(1,t.clientHeight);let e=Math.round(b*y),i=Math.round(x*y);if((n.width!==e||n.height!==i)&&(n.width=e,n.height=i),!v)return;_.width=e,_.height=i,v.setTransform(y,0,0,y,0,0),v.clearRect(0,0,b,x);let a=v.createLinearGradient(0,0,0,x);a.addColorStop(0,`rgba(26, 38, 56, 0.92)`),a.addColorStop(1,`rgba(13, 21, 35, 0.96)`),v.fillStyle=a,v.fillRect(0,0,b,x),t.querySelectorAll(`.tab`).forEach(e=>{let t=e.offsetLeft+e.offsetWidth/2,n=e.offsetTop+e.offsetHeight/2,r=e.querySelector(`.tab-icon`),i=e.querySelector(`.tab-label`),a=r?.textContent?.trim()||``,o=i?.textContent?.trim()||``,s=e.classList.contains(`active`);v.textAlign=`center`,v.textBaseline=`middle`,a&&(v.font=`18px -apple-system, BlinkMacSystemFont, "Apple Color Emoji", sans-serif`,v.fillStyle=`#ffffff`,v.fillText(a,t,n-9)),o&&(v.font=`700 11px Inter, -apple-system, BlinkMacSystemFont, sans-serif`,v.fillStyle=s?`#ffffff`:`rgba(226, 232, 240, 0.78)`,v.fillText(o,t,n+11,Math.max(40,e.offsetWidth-10)))}),r.bindTexture(r.TEXTURE_2D,l),r.pixelStorei(r.UNPACK_FLIP_Y_WEBGL,1),r.texImage2D(r.TEXTURE_2D,0,r.RGBA,r.RGBA,r.UNSIGNED_BYTE,_),N()},N=()=>{if(j)return;let e=n.width,t=n.height;r.viewport(0,0,e,t),r.useProgram(o);let i=D===null?0:1,a=Math.min(1.8,Math.abs(D===null?E*.08:O)),s=Math.max(24,(w*.5-3)*(1+a*.14))*y,c=Math.max(18,(x*.5-6)*(1-a*.07))*y,l=Math.min(s,c,20*y);r.uniform2f(u,e,t),r.uniform2f(d,S*y,x*.5*y),r.uniform2f(f,s,c),r.uniform1f(p,l),r.uniform3f(m,k[0],k[1],k[2]),r.uniform1f(h,D===null?E*.06:O),r.uniform1f(g,i),r.drawArrays(r.TRIANGLE_STRIP,0,4)},P=()=>{if(j)return;let e=D===null?C:D,t=D===null?.18:.34,n=D===null?.74:.62;E=(E+(e-S)*t)*n,S+=E,w+=(T-w)*.22,N(),D!==null||Math.abs(e-S)>.25||Math.abs(E)>.15||Math.abs(T-w)>.3?A=requestAnimationFrame(P):(S=e,w=T,E=0,N(),A=0)},F=()=>{!A&&!j&&(A=requestAnimationFrame(P))};return{setTarget(e,t,n,r=!1){C=e,T=t,k=n,r?(S=e,w=t,E=0,N()):F()},setDragState(e,t){D=e,O=t,F()},syncScene:M,destroy(){j=!0,A&&cancelAnimationFrame(A),t.classList.remove(`has-webgl-dock`),n.remove(),r.deleteTexture(l),r.deleteBuffer(s),r.deleteProgram(o)}}}export{t as createLiquidDockWebGL};