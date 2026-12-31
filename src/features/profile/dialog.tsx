import React from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { animate, motionValue } from 'motion';

type Phase = 'closed' | 'opening' | 'open' | 'closing';

export interface ProfileDialogController {
  element: HTMLElement;
  isOpen(): boolean;
  toggle(): void;
  open(): void;
  close(): void;
  dispose(): void;
}

const controllers = new WeakMap<HTMLElement, ProfileDialogController>();
const STYLE_ID = 'argus-profile-dialog-react-styles';

const STYLES = `
.argus-profile-dialog-root{position:fixed;inset:0;z-index:2147483000;pointer-events:none;margin:0;padding:0;border:0;background:transparent;width:auto;height:auto;overflow:visible}
.argus-profile-dialog-layer{position:absolute;top:var(--profile-top,80px);right:var(--profile-right,16px);width:max-content;max-width:calc(100vw - 24px);pointer-events:none}
#profile-dropdown.argus-profile-settings{position:relative!important;inset:auto!important;display:flex!important;flex-direction:column!important;box-sizing:border-box!important;width:min(340px,calc(100vw - 32px))!important;min-width:0!important;max-width:calc(100vw - 32px)!important;max-height:min(78vh,720px)!important;max-height:min(78dvh,720px)!important;overflow:auto!important;overscroll-behavior:contain!important;padding:16px!important;margin:0!important;border-radius:24px!important;color:#f1f5f9!important;background:linear-gradient(145deg,rgba(255,255,255,.14) 0%,rgba(255,255,255,.04) 40%,rgba(45,212,191,.05) 100%),rgba(10,18,28,.88)!important;border:1px solid rgba(255,255,255,.24)!important;box-shadow:0 18px 42px -10px rgba(0,0,0,.62),inset 0 1px 0 rgba(255,255,255,.32)!important;backdrop-filter:blur(28px) saturate(185%)!important;-webkit-backdrop-filter:blur(28px) saturate(185%)!important;transform-origin:var(--profile-origin-x,100%) var(--profile-origin-y,0px)!important}
#profile-dropdown.argus-profile-settings>div:first-of-type>div:first-child{box-sizing:border-box!important;padding-right:42px!important}
#profile-dropdown .profile-card-tile{min-width:0!important;max-width:100%!important;border-radius:16px!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.14)!important}
#profile-dropdown select,#profile-dropdown .profile-btn,#profile-dropdown #btn-dropdown-switch-user{box-sizing:border-box!important;min-width:0!important;max-width:100%!important;border-radius:14px!important;color:#f1f5f9!important}
#profile-dropdown select.glass-control{width:100%!important;height:auto!important;min-height:42px!important;padding:10px 36px 10px 12px!important;border-radius:14px!important;border:1px solid rgba(255,255,255,.22)!important;background-color:rgba(255,255,255,.08)!important;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12' fill='none'%3E%3Cpath d='M3 4.5L6 7.5L9 4.5' stroke='%23e2e8f0' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:right 12px center!important;color:#f1f5f9!important;appearance:none!important;-webkit-appearance:none!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
#profile-dropdown select.glass-control option{background:#0d1422;color:#f1f5f9}
#profile-dropdown .profile-choices{display:grid;gap:7px;margin:4px 0 10px;min-width:0}
#profile-dropdown .profile-choice{display:flex!important;align-items:center;justify-content:space-between;gap:10px;width:100%;min-height:44px;padding:10px 12px!important;border-radius:14px!important;border:1px solid rgba(255,255,255,.18)!important;background:linear-gradient(135deg,rgba(255,255,255,.10),rgba(255,255,255,.04))!important;color:#eef5fa!important;font-size:13px!important;line-height:1.4;text-align:left;white-space:normal;cursor:pointer}
#profile-dropdown .profile-choice[aria-pressed="true"]{border-color:#69d8bd!important;background:rgba(52,168,143,.16)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.12)}
#profile-dropdown .profile-choice:focus-visible{outline:3px solid #76b7ff;outline-offset:2px}
#profile-dropdown .profile-card-tile{display:grid!important;grid-template-columns:minmax(0,1fr)!important;gap:12px!important;padding:14px!important}
#profile-dropdown .profile-card-tile>div:last-child{flex-wrap:wrap!important;min-width:0;gap:8px!important}
#profile-dropdown .profile-card-tile .profile-btn{min-height:40px;padding:9px 14px!important;flex:1 1 auto}
#profile-dropdown .user-badge{border-radius:10px!important}
.argus-profile-dialog-layer.is-closed{display:none!important;visibility:hidden;pointer-events:none}
.argus-profile-dialog-layer.is-opening,.argus-profile-dialog-layer.is-open{pointer-events:auto}
.argus-profile-dialog-layer.is-closed #profile-dropdown{opacity:0!important;transform:scale(.06)!important;pointer-events:none!important}
.argus-profile-dialog-layer.is-opening #profile-dropdown{will-change:transform,opacity;pointer-events:auto!important}
.argus-profile-dialog-layer.is-open #profile-dropdown{pointer-events:auto!important}
.argus-profile-dialog-layer.is-closing #profile-dropdown{will-change:transform,opacity;pointer-events:none!important}
.argus-profile-dialog-close{position:absolute;top:10px;right:10px;z-index:2;display:grid!important;place-items:center!important;box-sizing:border-box!important;width:36px!important;height:36px!important;min-width:36px!important;min-height:36px!important;padding:0!important;border:1px solid rgba(255,255,255,.2)!important;border-radius:50%!important;background:rgba(255,255,255,.1)!important;color:#fff!important;line-height:0!important;font-size:0!important;cursor:pointer;touch-action:manipulation}
.argus-profile-dialog-close svg{display:block;width:14px;height:14px;overflow:visible}
@media(max-width:600px),(max-width:900px) and (orientation:portrait){
 .argus-profile-dialog-layer{position:fixed;inset:0;display:grid;place-items:center;box-sizing:border-box;width:auto;max-width:none;padding:max(16px,env(safe-area-inset-top)) max(12px,env(safe-area-inset-right)) max(16px,env(safe-area-inset-bottom)) max(12px,env(safe-area-inset-left));isolation:isolate}
 .argus-profile-dialog-layer.is-opening,.argus-profile-dialog-layer.is-open{pointer-events:auto}
 .argus-profile-dialog-layer::before{content:"";position:absolute;inset:0;z-index:-1;background:rgba(2,6,14,.65);opacity:var(--profile-backdrop-opacity,0)}
 #profile-dropdown.argus-profile-settings{width:min(340px,100%)!important;max-width:100%!important;max-height:min(88vh,900px)!important;max-height:min(88dvh,900px)!important;padding:16px!important;border-radius:24px!important}
}
@media(prefers-reduced-motion:reduce){.argus-profile-dialog-layer #profile-dropdown{animation:none!important;transition:none!important}.argus-profile-dialog-layer.is-closed #profile-dropdown{transform:none!important}}
`;

type ChoiceProps = { nativeProps: Record<string, unknown>; children: React.ReactNode[]; choices: Array<{value: string; label: string}>; initial: string };
function ProfileChoices({nativeProps, children, choices, initial}: ChoiceProps) {
  const [selected, setSelected] = React.useState(initial);
  const select = React.useRef<HTMLSelectElement>(null);
  const isEn = typeof window !== 'undefined' && (window as any)._argusLang === 'en';
  return <div className="profile-choices" role="group" aria-label={String(nativeProps['aria-label'] || (isEn ? 'Preference' : 'Preferencia'))}>
    <select {...nativeProps} ref={select} defaultValue={initial} style={{display: 'none'}} aria-hidden="true" tabIndex={-1}>{children}</select>
    {choices.map(choice => <button key={choice.value} type="button" className="profile-choice" aria-pressed={selected === choice.value} onClick={() => {
      if (!select.current || select.current.disabled) return;
      select.current.value = choice.value;
      setSelected(choice.value);
      select.current.dispatchEvent(new Event('change', {bubbles: true}));
    }}><span>{choice.label}</span><span aria-hidden="true">{selected === choice.value ? '✓' : ''}</span></button>)}
  </div>;
}

const BOOLEAN_ATTRIBUTES = new Set(['allowfullscreen', 'autofocus', 'checked', 'disabled', 'hidden', 'multiple', 'readonly', 'required', 'selected']);
const REACT_ATTRIBUTE_NAMES: Record<string, string> = { tabindex: 'tabIndex', maxlength: 'maxLength', minlength: 'minLength', colspan: 'colSpan', rowspan: 'rowSpan', autofocus: 'autoFocus', readonly: 'readOnly', allowfullscreen: 'allowFullScreen' };

function reactStyle(element: HTMLElement): React.CSSProperties {
  const result: Record<string, string> = {};
  for (let index = 0; index < element.style.length; index += 1) {
    const property = element.style.item(index);
    const key = property.startsWith('--') ? property : property.replace(/-([a-z])/g, (_, letter: string) => letter.toUpperCase());
    result[key] = element.style.getPropertyValue(property).trim();
  }
  return result;
}

/** Convert the existing safe profile template into React-owned controls and elements. */
function renderSettingsMarkup(markup: string): React.ReactNode {
  const parsed = new DOMParser().parseFromString(`<div data-profile-content="">${markup}</div>`, 'text/html');
  const root = parsed.body.firstElementChild;
  if (!root) return null;

  const renderNode = (node: Node, key: number): React.ReactNode => {
    if (node.nodeType === Node.TEXT_NODE) return node.textContent;
    if (!(node instanceof HTMLElement)) return null;
    const props: Record<string, unknown> = { key };
    if (node.tagName === 'SELECT') props.defaultValue = (node as HTMLSelectElement).value;
    for (const attribute of Array.from(node.attributes)) {
      if (attribute.name === 'style') props.style = reactStyle(node);
      else if (attribute.name === 'class') props.className = attribute.value;
      else if (attribute.name === 'for') props.htmlFor = attribute.value;
      else if (node.tagName === 'OPTION' && attribute.name === 'selected') continue;
      else if (BOOLEAN_ATTRIBUTES.has(attribute.name)) props[REACT_ATTRIBUTE_NAMES[attribute.name] || attribute.name] = true;
      else props[REACT_ATTRIBUTE_NAMES[attribute.name] || attribute.name] = attribute.value;
    }
    const children = Array.from(node.childNodes).map(renderNode);
    if (node.tagName === 'SELECT' && ['dropdown-lang-select', 'dropdown-shield-select', 'dropdown-contrast-select', 'dropdown-gesture-select', 'dropdown-clock-select', 'dropdown-visual-select'].includes(node.id)) {
      const select = node as HTMLSelectElement;
      return <ProfileChoices key={key} nativeProps={props} initial={select.value} choices={Array.from(select.options).map(option => ({value: option.value, label: option.text}))}>{children}</ProfileChoices>;
    }
    return React.createElement(node.tagName.toLowerCase(), props, ...children);
  };

  return Array.from(root.childNodes).map(renderNode);
}

function installStyles(shadow: ShadowRoot): void {
  let style = shadow.getElementById(STYLE_ID) as HTMLStyleElement | null;
  if (!style) {
    style = document.createElement('style');
    style.id = STYLE_ID;
    shadow.appendChild(style);
  }
  style.textContent = STYLES;
}

function DialogView({ html, phase, onClose, onOpened, onClosed, top, right }: { html: string; phase: Phase; onClose: () => void; onOpened: () => void; onClosed: () => void; top: number; right: number }) {
  const mobile = typeof window !== 'undefined' && window.matchMedia('(max-width: 600px), (max-width: 900px) and (orientation: portrait)').matches;
  const dialogRef = React.useRef<HTMLDivElement>(null);
  const settings = React.useMemo(() => renderSettingsMarkup(html), [html]);
  React.useEffect(() => {
    if (phase !== 'opening') return;
    const first = dialogRef.current?.querySelector<HTMLElement>('select:not(:disabled),input:not(:disabled),button:not(:disabled),a[href]');
    first?.focus({ preventScroll: true });
  }, [phase]);
  React.useLayoutEffect(() => {
    const dialog = dialogRef.current;
    const shadow = dialog?.getRootNode() as ShadowRoot | undefined;
    const trigger = shadow?.querySelector<HTMLElement>('.argus-card-profile-trigger, .hero-profile-pill[aria-expanded="true"]');
    if (!dialog || !trigger || phase === 'closed') return;
    const triggerRect = trigger.getBoundingClientRect();
    // The dialog's bounding rect includes its animated scale. Use its layout
    // offsets to keep the origin stable throughout opening and closing.
    const layerRect = dialog.parentElement!.getBoundingClientRect();
    dialog.style.setProperty('--profile-origin-x', `${triggerRect.left + triggerRect.width / 2 - layerRect.left - dialog.offsetLeft}px`);
    dialog.style.setProperty('--profile-origin-y', `${triggerRect.top + triggerRect.height / 2 - layerRect.top - dialog.offsetTop}px`);
  }, [phase, top, right]);
  const progress = React.useMemo(() => motionValue(0), []);
  const savedVelocity = React.useRef(0);
  React.useLayoutEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const apply = (value: number) => {
      const scale = 0.88 + 0.12 * value;
      dialog.style.transform = value === 1 ? 'none' : `scale(${scale})`;
      dialog.style.opacity = String(Math.max(0, Math.min(1, value * 1.35)));
      dialog.parentElement?.style.setProperty('--profile-backdrop-opacity', String(Math.max(0, Math.min(1, value))));
    };
    if (phase === 'closed' || phase === 'open') {
      progress.jump(phase === 'open' ? 1 : 0);
      savedVelocity.current = 0;
      apply(progress.get());
      return;
    }
    const opening = phase === 'opening';
    apply(progress.get());
    const unsubscribe = progress.on('change', apply);
    const spring = animate(progress, opening ? 1 : 0, {
      type: 'spring',
      stiffness: 230,
      damping: opening ? 15 : 19,
      velocity: savedVelocity.current,
      restDelta: 0.003,
      restSpeed: 0.025,
      onComplete: opening ? onOpened : onClosed,
    });
    return () => {
      savedVelocity.current = progress.getVelocity();
      unsubscribe();
      spring.stop();
    };
  }, [phase, progress, onOpened, onClosed]);

  const layerClass = `argus-profile-dialog-layer is-${phase}`;
  return <div
    className={layerClass}
    style={{ ['--profile-top' as any]: `${top}px`, ['--profile-right' as any]: `${right}px` }}
    onClick={event => { if (event.target === event.currentTarget) onClose(); }}
    onKeyDown={event => {
      if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); onClose(); return; }
      if (event.key === 'Tab' && mobile) {
        const focusable = [...(dialogRef.current?.querySelectorAll<HTMLElement>('button:not(:disabled),input:not(:disabled),select:not(:disabled),a[href],summary') || [])]
          .filter(control => control.tabIndex >= 0 && control.getClientRects().length > 0 && !control.closest('[inert]'));
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        const shadowActive = (dialogRef.current?.getRootNode() as ShadowRoot | undefined)?.activeElement;
        if (event.shiftKey && shadowActive === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && shadowActive === last) { event.preventDefault(); first.focus(); }
      }
    }}
  >
    <div
      ref={dialogRef}
      id="profile-dropdown"
      className="argus-profile-settings"
      role="dialog"
      aria-modal={mobile ? 'true' : undefined}
      aria-label={(window as any)._argusLang === 'en' ? 'Profile settings' : 'Ajustes del perfil'}
      aria-hidden={phase === 'closed' ? 'true' : undefined}
      tabIndex={-1}
    >
      <button type="button" className="argus-profile-dialog-close" aria-label={(window as any)._argusLang === 'en' ? 'Close settings' : 'Cerrar ajustes'} onClick={onClose}>
        <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="m3 3 10 10M13 3 3 13" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>
      </button>
      <div>{settings}</div>
    </div>
  </div>;
}

export function disposeProfileDialog(container: HTMLElement): void {
  controllers.get(container)?.dispose();
  controllers.delete(container);
}

/** Rehomes the existing settings markup into a React-owned, responsive dialog shell. */
export function mountProfileDialog(source: HTMLElement): ProfileDialogController {
  const container = source.parentElement?.parentElement;
  const shadow = source.getRootNode() as ShadowRoot;
  if (!container || !(shadow instanceof ShadowRoot)) throw new Error('Profile dialog requires a connected shadow-root host');
  disposeProfileDialog(container);
  installStyles(shadow);

  const html = source.innerHTML;
  const host = document.createElement('div');
  host.className = 'argus-profile-dialog-root';
  if (typeof host.showPopover === 'function') host.popover = 'manual';
  source.remove();
  shadow.appendChild(host);
  const root: Root = createRoot(host);
  let phase: Phase = 'closed';
  let disposed = false;
  let element: HTMLElement | null = null;
  let positionFrame = 0;
  const profilePill = container.querySelector<HTMLElement>('.hero-profile-pill');
  const getTrigger = () => shadow.querySelector<HTMLElement>('.argus-card-profile-trigger') ?? profilePill;

  const position = () => {
    const rect = getTrigger()?.getBoundingClientRect();
    return {
      top: rect ? Math.min(window.innerHeight - 24, rect.bottom + 12) : 80,
      right: rect ? Math.max(12, window.innerWidth - rect.right) : 16
    };
  };

  const render = (next: Phase) => {
    if (disposed) return;
    phase = next;
    if (host.popover === 'manual') {
      if (phase === 'closed') host.hidePopover();
      else if (!host.matches(':popover-open')) host.showPopover();
    }
    const { top, right } = position();
    const view = <DialogView html={html} phase={phase} top={top} right={right} onClose={() => controller.close()} onOpened={finishOpen} onClosed={finishClose} />;
    // The first mount must expose the preserved control IDs to the HA bridge.
    // Subsequent changes can be batched by React instead of blocking a frame.
    if (!element) flushSync(() => root.render(view));
    else root.render(view);
    element = host.querySelector('#profile-dropdown');
    const expanded = String(phase === 'opening' || phase === 'open');
    profilePill?.setAttribute('aria-expanded', expanded);
    getTrigger()?.setAttribute('aria-expanded', expanded);
  };

  const reposition = (event: Event) => {
    if (phase === 'closed' || phase === 'closing' || phase === 'opening') return;
    if (event.composedPath().includes(host)) return;
    if (positionFrame) return;
    positionFrame = window.requestAnimationFrame(() => { positionFrame = 0; render(phase); });
  };
  const finishOpen = () => { if (phase === 'opening') render('open'); };
  const finishClose = () => {
    if (phase !== 'closing') return;
    render('closed');
    const trigger = getTrigger();
    const active = shadow.activeElement;
    if (!active || active === trigger || element?.contains(active)) trigger?.focus({ preventScroll: true });
  };

  const controller: ProfileDialogController = {
    get element() { return element!; },
    isOpen: () => phase === 'opening' || phase === 'open',
    open: () => {
      if (disposed || phase === 'open' || phase === 'opening') return;
        window.cancelAnimationFrame(positionFrame);
      positionFrame = 0;
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { render('open'); return; }
      render('opening');
    },
    close: () => {
      if (disposed || phase === 'closed' || phase === 'closing') return;
        window.cancelAnimationFrame(positionFrame); positionFrame = 0;
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { render('closed'); getTrigger()?.focus({ preventScroll: true }); return; }
      render('closing');
    },
    toggle: () => controller.isOpen() ? controller.close() : controller.open(),
    dispose: () => {
      if (disposed) return;
      disposed = true;
        window.cancelAnimationFrame(positionFrame);
      window.removeEventListener('resize', reposition);
      window.removeEventListener('scroll', reposition, true);
      getTrigger()?.setAttribute('aria-expanded', 'false');
      root.unmount();
      host.remove();
    }
  };

  render('closed');
  window.addEventListener('resize', reposition);
  window.addEventListener('scroll', reposition, true);
  controllers.set(container, controller);
  return controller;
}
