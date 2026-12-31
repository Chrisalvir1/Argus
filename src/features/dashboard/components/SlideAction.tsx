import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { isSlideTouchMode } from '../../safety/slide-action';

export function slideTranslation(clientX: number, trackLeft: number, grabOffset: number, inset: number, max: number): number {
  return Math.max(0, Math.min(clientX - trackLeft - grabOffset - inset, max));
}

export function slideReachedEnd(position: number, max: number): boolean {
  // The action is intentionally strict: releasing close to the end never
  // arms, disarms, or triggers SOS. `slideTranslation` clamps a true end
  // position to `max`, so this still works with mouse, touch and fullscreen.
  return max > 0 && position >= max;
}

// Keep requests scoped to the panel across React unmounts and remounts.
const requests = new WeakMap<object, Map<string, Promise<unknown>>>();

export async function runSlideCommand(panel: object, entry: string, kind: string, send: () => unknown) {
  const pending = requests.get(panel) ?? new Map<string, Promise<unknown>>();
  requests.set(panel, pending);
  const key = JSON.stringify([entry, kind]);
  if (pending.has(key)) return pending.get(key);
  const request = Promise.resolve().then(send);
  pending.set(key, request);
  try {
    return await request;
  } finally {
    pending.delete(key);
  }
}

type Props = {
  panel: any;
  entryId: string;
  revision: string;
  disabled: boolean;
  kind: 'disarm' | 'sos';
  label: string;
  icon: React.ReactNode;
  touchLabel?: string;
  activeSos?: boolean;
  onConfirm: () => unknown;
};

/** React owns the complete slider subtree so state renders cannot detach an active pointer gesture. */
export function SlideAction({ panel, entryId, revision, disabled, kind, label, icon, touchLabel, activeSos = false, onConfirm }: Props) {
  const trackRef = useRef<HTMLDivElement>(null);
  const thumbRef = useRef<HTMLDivElement>(null);
  const activePointer = useRef<number | null>(null);
  const grabOffset = useRef(0);
  const baseLeft = useRef(4);
  const maxPosition = useRef(1);
  const geometry = useRef<DOMRect | null>(null);
  const [progress, setProgress] = useState(0);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const touchMode = isSlideTouchMode(panel);
  const lens = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const host = lens.current;
    if (!host || touchMode || disabled) return;
    const media = matchMedia('(prefers-reduced-motion: reduce), (forced-colors: active), (prefers-contrast: more)');
    let dispose: (() => void) | undefined;
    let generation = 0;
    const sync = async () => {
      const token = ++generation;
      dispose?.();
      dispose = undefined;
      if (media.matches || panel.matches?.('.argus-perf-essential,.argus-contrast-high,[argus-contrast="high"]')
          || panel._argusPerfProfile === 'essential' || panel.dataset?.argusPerf === 'essential') return;
      try {
        const { createLiquidDockWebGL } = await import('../../dock/LiquidDockWebGL');
        if (token !== generation || !host.isConnected) return;
        const controller = createLiquidDockWebGL(host, true);
        if (!controller) return;
        const canvas = host.querySelector('canvas')!;
        const lost = (event: Event) => {
          event.preventDefault();
          host.hidden = true;
        };
        const restored = () => { host.hidden = false; void sync(); };
        canvas.addEventListener('webglcontextlost', lost);
        canvas.addEventListener('webglcontextrestored', restored);
        dispose = () => {
          canvas.removeEventListener('webglcontextlost', lost);
          canvas.removeEventListener('webglcontextrestored', restored);
          controller.destroy();
          host.hidden = false;
        };
        controller.syncScene();
        controller.setTarget(host.clientWidth / 2, host.clientWidth,
          kind === 'disarm' ? [0.12, 0.94, 0.61] : [1, 0.16, 0.2], true);
      } catch {
        if (token === generation) dispose?.();
      }
    };
    const observer = new MutationObserver(sync);
    observer.observe(panel, { attributes: true, attributeFilter: ['argus-contrast', 'data-argus-perf'] });
    media.addEventListener('change', sync);
    void sync();
    return () => {
      generation++;
      media.removeEventListener('change', sync);
      observer.disconnect();
      dispose?.();
    };
  }, [panel, kind, touchMode, disabled]);

  useEffect(() => {
    const host = lens.current;
    if (!host?.querySelector('canvas') || host.hidden) return;
    let cancelled = false;
    let stop: (() => void) | undefined;
    void import('motion/mini').then(({ animate }) => {
      if (cancelled || !host.isConnected || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      const animation = animate(host, {
        transform: dragging ? 'scale(1.1,0.94)' : ['scale(0.96,1.04)', 'scale(1.025,0.985)', 'scale(1)'],
      }, { duration: dragging ? 0.12 : 0.34 });
      stop = () => animation.stop();
    }).catch(() => {});
    return () => { cancelled = true; stop?.(); };
  }, [dragging]);

  const reset = () => {
    const id = activePointer.current;
    activePointer.current = null;
    const track = trackRef.current;
    if (id !== null && track?.hasPointerCapture(id)) track.releasePointerCapture(id);
    setProgress(0);
    setDragging(false);
  };

  useLayoutEffect(() => {
    reset();
    const cancel = () => { if (activePointer.current !== null) reset(); };
    const interrupt = (e: PointerEvent) => {
      if (activePointer.current !== e.pointerId) cancel();
    };
    window.addEventListener('blur', cancel);
    window.addEventListener('resize', cancel);
    window.addEventListener('pointerdown', interrupt, true);
    document.addEventListener('visibilitychange', cancel);
    return () => {
      window.removeEventListener('blur', cancel);
      window.removeEventListener('resize', cancel);
      window.removeEventListener('pointerdown', interrupt, true);
      document.removeEventListener('visibilitychange', cancel);
    };
  }, [panel, entryId, revision, touchMode, disabled]);

  const commit = async () => {
    if (busy || disabled || !entryId || panel._hass?.connected === false) return;
    reset();
    setBusy(true);
    try {
      await runSlideCommand(panel, entryId, kind, onConfirm);
    } catch {
      console.error('Argus slide action failed');
    } finally {
      setBusy(false);
    }
  };

  const update = (clientX: number) => {
    const track = trackRef.current;
    const start = geometry.current;
    if (!track || !start || !Number.isFinite(clientX)) return reset();
    const rect = track.getBoundingClientRect();
    if (rect.width !== start.width || rect.left !== start.left ||
        rect.height !== start.height || rect.top !== start.top) return reset();
    const next = slideTranslation(clientX, rect.left, grabOffset.current, baseLeft.current, maxPosition.current);
    setProgress(next);
    if (slideReachedEnd(next, maxPosition.current)) void commit();
  };

  const onPointerDown = (event: React.PointerEvent<HTMLDivElement>) => {
    if (disabled || !event.isPrimary || activePointer.current !== null || touchMode || busy || event.button !== 0 || !(event.target as HTMLElement).closest('.argus-sta-thumb')) return;
    const track = trackRef.current;
    const thumb = thumbRef.current;
    if (!track || !thumb) return;
    event.preventDefault();
    const trackRect = track.getBoundingClientRect();
    const thumbRect = thumb.getBoundingClientRect();
    baseLeft.current = Number.parseFloat(getComputedStyle(thumb).left) || 4;
    maxPosition.current = track.clientWidth - thumb.offsetWidth - baseLeft.current;
    if (maxPosition.current <= 0) return;
    geometry.current = trackRect;
    grabOffset.current = event.clientX - thumbRect.left;
    activePointer.current = event.pointerId;

    setDragging(true);
    try { track.setPointerCapture(event.pointerId); } catch { reset(); }
  };

  const onPointerMove = (event: React.PointerEvent<HTMLDivElement>) => {
    if (activePointer.current !== event.pointerId) return;
    if (event.cancelable) event.preventDefault();
    update(event.clientX);
  };

  const onPointerUp = (event: React.PointerEvent<HTMLDivElement>) => {
    if (activePointer.current !== event.pointerId) return;
    update(event.clientX);
    if (activePointer.current == null) return; // reached the end and committed
    // A partial drag must always return to the start and do nothing. This is
    // especially important for destructive SOS / disarm actions.
    reset();
  };

  const onPointerCancel = (event: React.PointerEvent<HTMLDivElement>) => {
    if (activePointer.current === event.pointerId) reset();
  };

  const onKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (!event.repeat && !busy && activePointer.current === null && (event.key === 'Enter' || event.key === ' ')) {
      event.preventDefault();
      commit();
    }
  };

  const trackClass = [
    'argus-sta-track', `argus-sta-track--${kind}`,
    dragging ? 'is-dragging' : '',
    activeSos ? 'sos-pulsing sos-active' : '',
  ].filter(Boolean).join(' ');
  const english = panel._getCurrentLangCode?.() === 'en';
  const accessibleLabel = busy
    ? (kind === 'disarm' ? (english ? 'Requesting disarm…' : 'Solicitando desarmado…') : (english ? 'Processing SOS…' : 'Procesando SOS…'))
    : touchMode ? (touchLabel || label) : label;

  return <div className={`argus-sta-wrap argus-sta-wrap--${kind}${kind === 'disarm' ? ' sta-armed' : ''}${touchMode ? ' sta-mode-touch' : ''}${activeSos ? ' sos-active' : ''}`}>
    <div
      ref={trackRef}
      className={trackClass}
      role="button"
      tabIndex={disabled ? -1 : 0}
      aria-disabled={disabled || busy}
      aria-label={accessibleLabel}
      aria-busy={busy || undefined}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerCancel={onPointerCancel}
      onLostPointerCapture={onPointerCancel}
      onKeyDown={onKeyDown}
      onClick={touchMode && !busy ? commit : undefined}
    >
      <div className="argus-sta-fill" style={{ width: touchMode ? undefined : `${progress + (thumbRef.current?.offsetWidth || 56) + baseLeft.current}px` }} />
      <div ref={thumbRef} className="argus-sta-thumb" style={{ transform: touchMode ? undefined : `translateX(${progress}px)` }} aria-hidden="true"><span ref={lens} className="argus-slide-lens" />{icon}</div>
      <span className="argus-sta-label" style={{ opacity: touchMode ? 1 : Math.max(0, 1 - (progress / Math.max(1, maxPosition.current)) * 1.8) }}>
        {touchMode && <span className="argus-sta-touch-icon" aria-hidden="true">{icon}</span>}
        <span>{accessibleLabel}</span>
      </span>
    </div>
  </div>;
}
