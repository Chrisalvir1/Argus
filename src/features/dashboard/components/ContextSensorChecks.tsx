import { formatContextTimestamp } from '../zone-context';
import { useEffect, useRef, useState } from 'react';

type Mode = 'guided' | 'free';
type Session = {
  entry_id: string;
  zone_id?: string;
  mode: Mode;
  active: boolean;
  current_sensor?: string;
  step_phase?: 'activate' | 'close' | 'verified' | 'complete';
  all_sensors: string[];
  tested_sensors: Record<string, unknown>;
  tested_count: number;
  total_sensors: number;
  skipped_sensors: string[];
  reason?: string;
};
type Diagnosis = {
  entity_id: string;
  category: 'correct' | 'attention' | 'unverifiable' | 'informational';
  state: string | null;
  battery: number | null;
  battery_low?: boolean | null;
  availability?: 'available' | 'unavailable';
  last_changed?: string | null;
  physical_test_kind: string | null;
};

function errorMessage(error: unknown) {
  if (error && typeof error === 'object' && 'message' in error) return String(error.message);
  return String(error);
}

const CONTACT_CLASSES = ['door', 'window', 'garage_door', 'opening'];
const ACTIVITY_CLASSES = ['motion', 'occupancy', 'vibration'];

export function ContextSensorChecks({ panel, entryId, zones, zone, online, states, canStart, visible, diagnostic, choose, scopeLabel }: {
  panel: any;
  states?: Record<string, any>;
  entryId: string;
  zones: { id: string; area?: string; number?: number; entity_ids?: string[] }[];
  zone?: { id: string; area?: string; number?: number; entity_ids?: string[] };
  online: boolean;
  canStart: boolean;
  visible: boolean;
  diagnostic: boolean;
  choose: boolean;
  scopeLabel?: string;
}) {
  const [mode, setMode] = useState<Mode | null>('guided');
  const [session, setSession] = useState<Session | null>(null);
  const [rows, setRows] = useState<Diagnosis[] | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [connectionError, setConnectionError] = useState('');
  const [subscribed, setSubscribed] = useState(false);
  const request = useRef(false);
  const revision = useRef(0);
  const connection = panel._hass?.connection;
  const admin = Boolean(panel._isAdmin);

  useEffect(() => {
    setSubscribed(false);
    setConnectionError('');
    if (!online || !admin || !connection || !entryId) return;
    let active = true;
    let unsubscribe: (() => void) | undefined;
    Promise.resolve(connection.subscribeMessage((event: Session) => {
      if (active && event.entry_id === entryId) {
        revision.current++;
        setSession(event);
      }
    }, { type: 'argus/subscribe_walk_test', entry_id: entryId })).then(async (stop) => {
      if (!active) { stop(); return; }
      unsubscribe = stop;
      const before = revision.current;
      const status = await panel._send('argus/get_walk_test_status', { entry_id: entryId });
      if (!active) return;
      if (before === revision.current) setSession(status.active || status.reason ? status : null);
      setSubscribed(true);
    }).catch((err: unknown) => { if (active) setConnectionError(errorMessage(err)); });
    return () => { active = false; unsubscribe?.(); };
  }, [admin, connection, entryId, online, panel]);

  const diagnosisSignature = JSON.stringify(zones.flatMap(item => item.entity_ids || []).map(id => [id, (states || panel._hass?.states)?.[id]]));
  useEffect(() => {
    if ((!diagnostic && !choose) || !online || !entryId) return;
    let active = true;
    setRows(null);
    setError('');
    panel._send('argus/sensor_diagnosis', { entry_id: entryId }).then((result: Diagnosis[]) => {
      if (active) setRows(result);
    }).catch((err: unknown) => { if (active) setError(errorMessage(err)); });
    return () => { active = false; };
  }, [diagnostic, choose, diagnosisSignature, entryId, online, panel, zone?.id]);

  async function operate(command: string, data: object) {
    if (request.current || !online || !subscribed || !admin) return;
    request.current = true;
    setBusy(true);
    setError('');
    const before = revision.current;
    try {
      const result = await panel._send('argus/' + command, { entry_id: entryId, ...data });
      if (before === revision.current) setSession(result);
      setMode('guided');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      request.current = false;
      setBusy(false);
    }
  }

  if (!visible || (!diagnostic && !choose && !(admin && session))) return null;
  const entity = (id: string) => (states || panel._hass?.states)?.[id];
  const allowedIds = new Set((zone ? [zone] : zones).flatMap(item => item.entity_ids || []));
  const scopedRows = rows && rows.filter(row => allowedIds.has(row.entity_id));
  const compatible = scopedRows?.filter(row => row.physical_test_kind).length;
  const stateLabel = (row: Diagnosis) => {
    const current = entity(row.entity_id);
    if (current?.attributes?.device_class === 'timestamp' && row.state) {
      return `Dato informativo · ${formatContextTimestamp(row.state, panel._hass?.language || 'es', panel._hass?.config?.time_zone) || 'fecha no disponible'}`;
    }
    if (row.category === 'unverifiable' || unavailable(row.entity_id)) return 'Estado no disponible';
    if (row.state === "on" || row.state === "off") {
      const deviceClass = current?.attributes?.device_class;
      if (ACTIVITY_CLASSES.includes(deviceClass)) return row.state === 'on' ? 'Actividad detectada' : 'Sin actividad';
      if (CONTACT_CLASSES.includes(deviceClass)) return row.state === 'on' ? 'Abierto' : 'Cerrado';
      return row.state === 'on' ? 'Activo' : 'Inactivo';
    }
    return row.state || "Estado desconocido";
  };
  const argusLang = typeof window !== 'undefined' ? (window as any)._argusLang : undefined;
  const isEn = argusLang === 'en' || (!argusLang && String(panel?._hass?.language || '').toLowerCase().startsWith('en'));
  const bi = (es: string, en: string) => (isEn ? en : es);
  const name = (id: string) => entity(id)?.attributes?.friendly_name || id;
  const zoneName = (item?: typeof zone) => item ? `${bi('Zona', 'Zone')} ${item.number ?? ''}${item.area ? ' · ' + item.area : ''}` : bi('Todas las zonas', 'All zones');
  const unavailable = (id: string) => !entity(id) || ['unknown', 'unavailable', 'offline'].includes(entity(id).state);
  const connectionLabel = (row: Diagnosis) => unavailable(row.entity_id) || row.availability === 'unavailable' ? bi('Sin conexión', 'Offline') : bi('Disponible', 'Available');
  const batteryLabel = (row: Diagnosis) => {
    if (row.battery !== null) return `${row.battery_low ? bi('Batería baja', 'Low battery') : bi('Batería', 'Battery')} · ${row.battery}%`;
    if (row.battery_low === true) return bi('Batería baja · porcentaje no informado', 'Low battery · percentage not reported');
    if (row.battery_low === false) return bi('Batería en estado normal · porcentaje no informado', 'Battery normal · percentage not reported');
    return bi('Batería: sin datos en Home Assistant', 'Battery: no data in Home Assistant');
  };
  const openedSince = (row: Diagnosis) => {
    const current = entity(row.entity_id);
    if (row.state !== 'on' || !CONTACT_CLASSES.includes(current?.attributes?.device_class)) return null;
    const changed = row.last_changed || current?.last_changed;
    const formatted = changed && formatContextTimestamp(changed, panel._hass?.language || (isEn ? 'en' : 'es'), panel._hass?.config?.time_zone);
    return formatted ? `${bi('Abierto desde', 'Open since')} ${formatted} · ${bi('continúa abierto', 'still open')}` : bi('Abierto · hora de apertura no disponible', 'Open · opening time unavailable');
  };
  const disabled = busy || !online || !subscribed;
  const current = session?.current_sensor;
  const currentClass = current && entity(current)?.attributes?.device_class;
  const instruction = session?.step_phase === 'close' ? bi('Apertura detectada. Ahora cierra el contacto.', 'Opening detected. Now close the contact.')
    : session?.step_phase === 'verified' ? bi('Sensor comprobado.', 'Sensor verified.')
    : currentClass === 'motion' || currentClass === 'occupancy' ? bi('Camina frente al sensor de movimiento.', 'Walk in front of the motion sensor.')
    : currentClass === 'vibration' ? bi('Activa el sensor de vibración.', 'Trigger the vibration sensor.')
    : bi('Abre el contacto y vuelve a cerrarlo.', 'Open the contact and close it again.');
  return <div className="context-tools" style={{ minWidth: 0, overflowWrap: 'anywhere' }}>
    {!online && <small role="status">{bi('Conexión perdida. Esperando confirmación del servidor.', 'Connection lost. Waiting for server confirmation.')}</small>}
    {error && <small role="alert">{error}</small>}
    {choose && connectionError && <small role="alert">{bi('No se pudo conectar la sesión de prueba', 'Could not connect test session')}: {connectionError}</small>}
    {diagnostic && <div aria-live="polite">
      <strong>{bi('Sensores', 'Sensors')} · {scopeLabel || zoneName(zone)}</strong>
      <p className="small">{bi('Estados recibidos de Home Assistant.', 'States received from Home Assistant.')}</p>
      {rows && <small role="status">{scopedRows?.length || 0} {bi('sensores en esta selección.', 'sensors in this selection.')}</small>}
      {!rows && !error && online && <div>{bi('Consultando sensores…', 'Querying sensors…')}</div>}
      {rows && scopedRows?.length === 0 && <p role="status">{bi('No hay entidades configuradas en esta zona.', 'No entities configured in this zone.')}</p>}
      {rows && scopedRows?.length !== 0 && scopedRows?.every(row => row.category === 'informational') && <p role="status">{bi('Solo hay datos informativos en esta selección. No hay contactos ni detectores de seguridad que permitan confirmar abierto o cerrado.', 'Only informational data in this selection. No security contacts or detectors to confirm open or closed.')}</p>}
      {rows && scopedRows?.map(row => (
        <div className="context-sensor-row" key={row.entity_id}>
          <strong>{name(row.entity_id)}</strong>
          <small>{zones.filter(item => item.entity_ids?.includes(row.entity_id)).map(zoneName).join(', ')}</small>
          <small className="context-sensor-status">{stateLabel(row)} · {connectionLabel(row)}</small>
          <small>{batteryLabel(row)}</small>
          {openedSince(row) && <details><summary>{bi('Más información', 'More info')}</summary><small>{openedSince(row)}</small></details>}
          {row.category === 'informational' && <small>{bi('Esta entidad no es un contacto ni un detector; su estado no indica si la zona está abierta o cerrada.', 'This entity is not a contact or detector; its state does not indicate whether the zone is open or closed.')}</small>}
          {row.category === 'attention' && <small>{bi('Revisar batería.', 'Check battery.')}</small>}

        </div>
      ))}
    </div>}
    {admin && choose && !session?.active && <div>
      <strong>{bi('Prueba física', 'Physical test')} · {zoneName(zone)}</strong>
      <p>{bi('Comprobar los sensores en el lugar. Abre y cierra los contactos o activa los detectores durante la sesión.', 'Check sensors on site. Open and close contacts or trigger detectors during the session.')}</p>
      <p role="status">{compatible === undefined ? bi('Consultando compatibilidad…', 'Checking compatibility…') : compatible ? `${compatible} ${bi('sensores disponibles para prueba física', 'sensors available for physical test')}` : bi('Esta zona no tiene sensores compatibles con prueba física.', 'This zone has no sensors compatible with physical testing.')}</p>
      {Boolean(compatible) && <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        <button type="button" aria-pressed={mode === 'guided'} onClick={() => setMode('guided')}>{bi('Guiada', 'Guided')}</button>
        <button type="button" aria-pressed={mode === 'free'} onClick={() => setMode('free')}>{bi('Libre', 'Free')}</button>
      </div>}
      {Boolean(compatible) && <p>{bi('Guiada: sigue cada paso. Libre: prueba los sensores en cualquier orden.', 'Guided: follow each step. Free: test sensors in any order.')}</p>}
      {!canStart && <p role="status">{bi('Desarma Argus y cancela cualquier armado pendiente antes de iniciar una prueba física.', 'Disarm Argus and cancel any pending arming before starting a physical test.')}</p>}
      {!subscribed && online && !connectionError && <p role="status">{bi('Conectando con la sesión de pruebas de Home Assistant…', 'Connecting to Home Assistant test session…')}</p>}
      {mode && compatible ? <p>{bi('Modalidad seleccionada', 'Selected mode')}: {mode === 'guided' ? bi('Guiada', 'Guided') : bi('Libre', 'Free')}.</p> : null}
      {Boolean(compatible) && <button type="button" disabled={disabled || !mode || !canStart}
        onClick={() => void operate('start_walk_test', { mode, zone_id: zone?.id })}>{busy ? bi('Iniciando prueba…', 'Starting test…') : bi('Iniciar prueba', 'Start test')}</button>}
    </div>}
    {admin && session?.all_sensors && <div>
      <strong>{session.mode === 'guided' ? bi('Prueba guiada', 'Guided test') : bi('Prueba libre', 'Free test')} · {zoneName(zones.find(item => item.id === session.zone_id))}</strong>
      <div role="status">{session.tested_count} {bi('de', 'of')} {session.total_sensors} {bi('sensores comprobados.', 'sensors verified.')}
        {!session.active && (session.reason === 'expired' ? bi(' Sesión expirada.', ' Session expired.') : session.reason === 'cancelled' ? bi(' Sesión cancelada.', ' Session cancelled.') : session.tested_count === session.total_sensors ? bi(' Prueba completada.', ' Test completed.') : bi(' Resultado parcial.', ' Partial result.'))}
      </div>
      {session.active && current && <div role="status"><strong>{name(current)}</strong><div>{unavailable(current) ? bi('Sensor no disponible.', 'Sensor unavailable.') : instruction}</div></div>}
      {session.all_sensors.map(id => <div key={id} className="context-sensor-row">{name(id)} · {
        session.tested_sensors[id] ? 'Detectado' : session.skipped_sensors.includes(id) ? 'Omitido de la prueba'
          : unavailable(id) ? 'No disponible' : session.active ? 'Pendiente' : 'No comprobado'
      }</div>)}
      {session.active && <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        {current && <>
          <button type="button" disabled={disabled || session.step_phase !== 'verified'} onClick={() => void operate('walk_test_step', { action: 'continue' })}>Continuar</button>
          <button type="button" disabled={disabled} onClick={() => void operate('walk_test_step', { action: 'retry' })}>Reintentar</button>
          <button type="button" disabled={disabled} onClick={() => void operate('walk_test_step', { action: 'skip' })}>Omitir paso</button>
        </>}
        <button type="button" disabled={disabled} onClick={() => void operate('stop_walk_test', { cancel: true })}>Cancelar prueba</button>
        <button type="button" disabled={disabled} onClick={() => void operate('stop_walk_test', {})}>Finalizar prueba</button>
      </div>}
      {!session.active && <button type="button" onClick={() => setSession(null)}>Cerrar resultado</button>}
    </div>}
  </div>;
}
