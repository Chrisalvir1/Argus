import type { ArgusPanelHost } from '../../core/panel';

const surfaces = [
  '.modal-back.open > .modal', '.lang-modal-back.open > .lang-modal-card',
  '.walk-test-modal-back.open > .walk-test-modal-card', '[role="dialog"]:not([hidden]):not(#profile-dropdown)',
  '.argus-widget__options[open] > .argus-widget__menu',
  '.context-verification-dialog:not([hidden])', '.argus-dashboard__visibility',
  '.user-card', '.argus-liquid-dock .tab.active', '.console-hud', '.context-call',
  '.mode-section-card', '.argus-connection-pill', '.argus-widget__edit-header',
].join(',');

const style = `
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
}`;

// Animate decoration only. HA state, pointer capture and layout never wait on this module.
export function mountSurfaces(panel: ArgusPanelHost) {
  const root = panel.shadowRoot!;
  const sheet = document.createElement('style');
  sheet.textContent = style;
  root.append(sheet);
  const reduce = matchMedia('(prefers-reduced-motion: reduce), (forced-colors: active)');
  const active = new Map<HTMLElement, () => void>();
  const queued = new Set<HTMLElement>();
  let frame = 0;
  let disposed = false;
  let epoch = 0;
  const enabled = () => !disposed && !document.hidden && !reduce.matches &&
    !panel.matches('.argus-perf-essential,.argus-contrast-high,[data-argus-perf="essential"]');
  function clear() {
    epoch++;
    cancelAnimationFrame(frame);
    queued.clear();
    frame = 0;
    active.forEach(cancel => cancel());
    active.clear();
  }
  async function flush() {
    frame = 0;
    const nodes = Array.from(queued);
    queued.clear();
    const generation = epoch;
    if (!enabled()) return;
    const { animate } = await import('motion/mini');
    if (!enabled() || epoch !== generation) return;
    for (const el of nodes) {
      if (!el.isConnected || !el.matches(surfaces) || el.closest('[hidden],[aria-hidden=true]') ||
          active.has(el) || el.style.scale || el.closest('.argus-widget--active')) continue;
      const animation = animate(el,{scale:[.985,1.003,1]}, {duration:panel.classList.contains('argus-perf-light') ? .12 : .22});
      const cancel = () => {
        animation.cancel();
        el.style.removeProperty('scale');
        active.delete(el);
      };
      active.set(el,cancel);
      void animation.then(() => { if (active.get(el) === cancel) cancel(); }, () => active.delete(el));
    }
  }
  function collect(el: HTMLElement) {
    if (queued.size >= 16) return;
    if (el.matches(surfaces)) queued.add(el);
    if (el.childElementCount) {
      for (const child of el.querySelectorAll<HTMLElement>(surfaces)) {
        if (queued.size >= 16) break;
        queued.add(child);
      }
    }
  }
  const observer = new MutationObserver(records => {
    if (!sheet.isConnected && panel.isConnected) root.append(sheet);
    if (!enabled()) return;
    for (const change of records) {
      if (change.type === 'childList') {
        for (const node of change.addedNodes) if (node instanceof HTMLElement) collect(node);
      } else if (change.target instanceof HTMLElement) {
        const el = change.target;
        if (change.attributeName === 'class') {
          if (!el.matches('.modal-back,.walk-test-modal-back,.lang-modal-back,.tab')) continue;
          const flag = el.classList.contains('tab') ? 'active' : 'open';
          if (!el.classList.contains(flag) || change.oldValue?.split(/\s+/).includes(flag)) continue;
        } else if (!el.matches('details,.context-verification-dialog,.argus-connection-pill,[role=dialog]')) continue;
        collect(el);
      }
    }
    if (queued.size && !frame) frame = requestAnimationFrame(() => void flush().catch(clear));
  });
  observer.observe(root,{subtree:true,childList:true,attributeOldValue:true,
    attributeFilter:['class','hidden','open','data-online']});
  const profile = new MutationObserver(() => { if (!enabled()) clear(); });
  profile.observe(panel,{attributeFilter:['class','data-argus-perf','argus-contrast']});
  reduce.addEventListener('change',clear);
  document.addEventListener('visibilitychange',clear);
  return () => {
    disposed = true;
    observer.disconnect();
    profile.disconnect();
    reduce.removeEventListener('change',clear);
    document.removeEventListener('visibilitychange',clear);
    clear();
    sheet.remove();
  };
}
