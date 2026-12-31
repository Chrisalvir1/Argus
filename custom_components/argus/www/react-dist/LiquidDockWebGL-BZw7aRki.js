function e(e,t,n){let r=e.createShader(t);return r?(e.shaderSource(r,n),e.compileShader(r),e.getShaderParameter(r,e.COMPILE_STATUS)?r:(e.deleteShader(r),null)):null}function t(t,n=!1){let r=document.createElement(`canvas`);r.className=n?`slide-lens`:`dock-webgl-canvas`,r.setAttribute(`aria-hidden`,`true`);let i=r.getContext(`webgl2`,{alpha:!0,antialias:!0,premultipliedAlpha:!1});if(!i)return null;let a=e(i,i.VERTEX_SHADER,`#version 300 es
in vec2 a_pos;
out vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}`),o=e(i,i.FRAGMENT_SHADER,`#version 300 es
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
}`);if(!a||!o)return null;let s=i.createProgram();if(!s)return null;if(i.attachShader(s,a),i.attachShader(s,o),i.linkProgram(s),i.deleteShader(a),i.deleteShader(o),!i.getProgramParameter(s,i.LINK_STATUS))return i.deleteProgram(s),null;let c=i.createBuffer();i.bindBuffer(i.ARRAY_BUFFER,c),i.bufferData(i.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),i.STATIC_DRAW);let l=i.getAttribLocation(s,`a_pos`);i.enableVertexAttribArray(l),i.vertexAttribPointer(l,2,i.FLOAT,!1,0,0);let u=i.createTexture();i.bindTexture(i.TEXTURE_2D,u),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_WRAP_S,i.CLAMP_TO_EDGE),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_WRAP_T,i.CLAMP_TO_EDGE),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_MIN_FILTER,i.LINEAR),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_MAG_FILTER,i.LINEAR);let d=i.getUniformLocation(s,`u_res`),f=i.getUniformLocation(s,`u_lensCenter`),p=i.getUniformLocation(s,`u_lensHalfSize`),m=i.getUniformLocation(s,`u_lensRadius`),h=i.getUniformLocation(s,`u_tint`),g=i.getUniformLocation(s,`u_dragVel`),_=i.getUniformLocation(s,`u_dragging`);t.prepend(r),n||t.classList.add(`has-webgl-dock`);let v=document.createElement(`canvas`),y=v.getContext(`2d`),b=Math.min(2,window.devicePixelRatio||1),x=1,S=1,C=60,w=60,T=100,E=100,D=0,O=null,k=0,A=[.2,.78,.55],j=0,M=!1,N=()=>{if(M)return;b=Math.min(2,window.devicePixelRatio||1),x=Math.max(1,t.clientWidth),S=Math.max(1,t.clientHeight);let e=Math.round(x*b),n=Math.round(S*b);if((r.width!==e||r.height!==n)&&(r.width=e,r.height=n),!y)return;v.width=e,v.height=n,y.setTransform(b,0,0,b,0,0),y.clearRect(0,0,x,S);let a=y.createLinearGradient(0,0,0,S);a.addColorStop(0,`rgba(26, 38, 56, 0.92)`),a.addColorStop(1,`rgba(13, 21, 35, 0.96)`),y.fillStyle=a,y.fillRect(0,0,x,S),t.querySelectorAll(`.tab`).forEach(e=>{let t=e.offsetLeft+e.offsetWidth/2,n=e.offsetTop+e.offsetHeight/2,r=e.querySelector(`.tab-icon`),i=e.querySelector(`.tab-label`),a=r?.textContent?.trim()||``,o=i?.textContent?.trim()||``,s=e.classList.contains(`active`);y.textAlign=`center`,y.textBaseline=`middle`,a&&(y.font=`18px -apple-system, BlinkMacSystemFont, "Apple Color Emoji", sans-serif`,y.fillStyle=`#ffffff`,y.fillText(a,t,n-9)),o&&(y.font=`700 11px Inter, -apple-system, BlinkMacSystemFont, sans-serif`,y.fillStyle=s?`#ffffff`:`rgba(226, 232, 240, 0.78)`,y.fillText(o,t,n+11,Math.max(40,e.offsetWidth-10)))}),i.bindTexture(i.TEXTURE_2D,u),i.pixelStorei(i.UNPACK_FLIP_Y_WEBGL,1),i.texImage2D(i.TEXTURE_2D,0,i.RGBA,i.RGBA,i.UNSIGNED_BYTE,v),P()},P=()=>{if(M)return;let e=r.width,t=r.height;i.viewport(0,0,e,t),i.useProgram(s);let a=O===null?0:1,o=Math.min(1.8,Math.abs(O===null?D*.08:k)),c=Math.max(24,(T*.5-3)*(1+o*.14))*b,l=Math.max(18,(S*.5-6)*(1-o*.07))*b,u=Math.min(c,l,(n?32:20)*b);i.uniform2f(d,e,t),i.uniform2f(f,C*b,S*.5*b),i.uniform2f(p,c,l),i.uniform1f(m,u),i.uniform3f(h,A[0],A[1],A[2]),i.uniform1f(g,O===null?D*.06:k),i.uniform1f(_,a),i.drawArrays(i.TRIANGLE_STRIP,0,4)},F=()=>{if(M)return;let e=O===null?w:O,t=O===null?.18:.34,n=O===null?.74:.62;D=(D+(e-C)*t)*n,C+=D,T+=(E-T)*.22,P(),O!==null||Math.abs(e-C)>.25||Math.abs(D)>.15||Math.abs(E-T)>.3?j=requestAnimationFrame(F):(C=e,T=E,D=0,P(),j=0)},I=()=>{!j&&!M&&(j=requestAnimationFrame(F))};return{setTarget(e,t,n,r=!1){w=e,E=t,A=n,r?(C=e,T=t,D=0,P()):I()},setDragState(e,t){O=e,k=t,I()},syncScene:N,destroy(){M=!0,j&&cancelAnimationFrame(j),t.classList.remove(`has-webgl-dock`),r.remove(),i.deleteTexture(u),i.deleteBuffer(c),i.deleteProgram(s),n&&i.getExtension(`WEBGL_lose_context`)?.loseContext()}}}export{t as createLiquidDockWebGL};