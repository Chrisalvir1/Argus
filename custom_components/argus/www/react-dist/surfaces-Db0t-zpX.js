var e=`.modal-back.open > .modal,.lang-modal-back.open > .lang-modal-card,.walk-test-modal-back.open > .walk-test-modal-card,[role="dialog"]:not([hidden]):not(#profile-dropdown),.argus-widget__options[open] > .argus-widget__menu,.context-verification-dialog:not([hidden]),.argus-dashboard__visibility,.user-card,.argus-liquid-dock .tab.active,.console-hud,.context-call,.mode-section-card,.argus-connection-pill,.argus-widget__edit-header`;function t(t){let n=t.shadowRoot,r=document.createElement(`style`);r.textContent=`
:host(:not(.argus-contrast-high):not(.argus-perf-essential)) :is(
  .argus-widget__menu,.argus-profile-settings,.modal-back.open > .modal,
  .walk-test-modal-card,.lang-modal-card,.context-call,.context-verification-dialog,
  .mode-section-card,.user-card,.argus-dashboard__visibility,form[aria-modal=true]
) {
  background-image:linear-gradient(145deg,rgba(211,239,255,.085),transparent 44%,rgba(152,195,235,.035));
  outline:1px solid rgba(197,229,255,.13);
  outline-offset:-1px;
}
@supports (backdrop-filter:blur(1px)) {
  :host(:not(.argus-contrast-high):not(.argus-perf-essential)) :is(
    .argus-widget__menu,.context-call,.argus-dashboard__visibility
  ) {backdrop-filter:saturate(145%) blur(14px);-webkit-backdrop-filter:saturate(145%) blur(14px)}
}
:where(button,summary,[role=button],input,select):focus-visible {
  outline:3px solid var(--primary-color,#79ddff)!important;outline-offset:3px!important;
}
@media(prefers-reduced-motion:reduce){
  :is(.argus-sta-thumb,.argus-sta-fill,.argus-sta-label,.argus-widget,.modal,.tab-bubble,.user-card,.argus-profile-settings,.console-hud,.argus-connection-pill) {
    animation:none!important;transition:none!important
  }
}`,n.append(r);let i=matchMedia(`(prefers-reduced-motion: reduce), (forced-colors: active)`),a=/* @__PURE__ */ new Map,o=/* @__PURE__ */ new Set,s=0,c=!1,l=0,u=()=>!c&&!document.hidden&&!i.matches&&!t.matches(`.argus-perf-essential,.argus-contrast-high,[data-argus-perf="essential"]`);function d(){l++,cancelAnimationFrame(s),o.clear(),s=0,a.forEach(e=>e()),a.clear()}async function f(){s=0;let n=Array.from(o);o.clear();let r=l;if(!u())return;let{animate:i}=await import(`./mini-DmDJrRkZ.js`);if(u()&&l===r)for(let r of n){if(!r.isConnected||!r.matches(e)||r.closest(`[hidden],[aria-hidden=true]`)||a.has(r)||r.style.scale||r.closest(`.argus-widget--active`))continue;let n=i(r,{scale:[.985,1.003,1]},{duration:t.classList.contains(`argus-perf-light`)?.12:.22}),o=()=>{n.cancel(),r.style.removeProperty(`scale`),a.delete(r)};a.set(r,o),n.then(()=>{a.get(r)===o&&o()},()=>a.delete(r))}}function p(t){if(!(o.size>=16)&&(t.matches(e)&&o.add(t),t.childElementCount))for(let n of t.querySelectorAll(e)){if(o.size>=16)break;o.add(n)}}let m=new MutationObserver(e=>{if(!r.isConnected&&t.isConnected&&n.append(r),u()){for(let t of e)if(t.type===`childList`)for(let e of t.addedNodes)e instanceof HTMLElement&&p(e);else if(t.target instanceof HTMLElement){let e=t.target;if(t.attributeName===`class`){if(!e.matches(`.modal-back,.walk-test-modal-back,.lang-modal-back,.tab`))continue;let n=e.classList.contains(`tab`)?`active`:`open`;if(!e.classList.contains(n)||t.oldValue?.split(/\s+/).includes(n))continue}else if(!e.matches(`details,.context-verification-dialog,.argus-connection-pill,[role=dialog]`))continue;p(e)}o.size&&!s&&(s=requestAnimationFrame(()=>void f().catch(d)))}});m.observe(n,{subtree:!0,childList:!0,attributeOldValue:!0,attributeFilter:[`class`,`hidden`,`open`,`data-online`]});let h=new MutationObserver(()=>{u()||d()});return h.observe(t,{attributeFilter:[`class`,`data-argus-perf`,`argus-contrast`]}),i.addEventListener(`change`,d),document.addEventListener(`visibilitychange`,d),()=>{c=!0,m.disconnect(),h.disconnect(),i.removeEventListener(`change`,d),document.removeEventListener(`visibilitychange`,d),d(),r.remove()}}export{t as mountSurfaces};