/** Entity domains are independent of transport (MQTT, Zigbee, Wi-Fi, etc.). */
export function isModeSensor(entityId: string): boolean {
  return ['binary_sensor', 'sensor', 'lock', 'cover', 'input_boolean'].includes(entityId.split('.')[0]);
}

const SECURITY_BINARY_CLASSES = new Set([
  'door', 'window', 'garage_door', 'opening', 'motion', 'occupancy', 'presence',
  'moving', 'vibration', 'tamper', 'smoke', 'gas', 'carbon_monoxide', 'heat',
  'safety', 'problem', 'moisture', 'lock', 'sound', 'light',
]);

const NON_SECURITY_SENSOR_CLASSES = new Set([
  'battery', 'voltage', 'current', 'power', 'energy', 'signal_strength',
  'timestamp', 'duration', 'temperature', 'humidity', 'illuminance', 'pressure',
  'frequency', 'data_rate', 'data_size', 'monetary', 'distance', 'speed',
  'weight', 'aqi', 'pm25', 'pm10', 'volatile_organic_compounds',
  'apparent_power', 'reactive_power', 'power_factor',
]);

const NON_SECURITY_BINARY_CLASSES = new Set([
  'battery', 'battery_charging', 'connectivity', 'plug', 'power', 'running', 'update',
]);

const DIAGNOSTIC_SUFFIX_RE = /(?:_battery|_bateria|_battery_low|_voltage|_voltaje|_linkquality|_signal_strength|_rssi|_lqi|_identify|_firmware|_update)$/i;

/**
 * Filter out battery, diagnostic, and telemetry entities (common on Matter/Zigbee
 * multi-entity devices) so security pickers show each real sensor cleanly.
 */
export function isSecurityModeEntity(entity: {
  entity_id: string;
  domain?: string;
  device_class?: string | null;
  entity_category?: string | null;
}): boolean {
  if (!isModeSensor(entity.entity_id)) return false;
  const category = String(entity.entity_category || '').toLowerCase();
  if (category === 'diagnostic' || category === 'config') return false;
  const domain = entity.domain || entity.entity_id.split('.')[0];
  const deviceClass = String(entity.device_class || '').toLowerCase();
  if (domain === 'binary_sensor') {
    if (NON_SECURITY_BINARY_CLASSES.has(deviceClass)) return false;
    if (!SECURITY_BINARY_CLASSES.has(deviceClass) && DIAGNOSTIC_SUFFIX_RE.test(entity.entity_id)) return false;
    return true;
  }
  if (domain === 'sensor') {
    if (NON_SECURITY_SENSOR_CLASSES.has(deviceClass)) return false;
    if (DIAGNOSTIC_SUFFIX_RE.test(entity.entity_id)) return false;
    return true;
  }
  return true;
}

export function isAlarmOutput(entityId: string, ownPanels: string[] = []): boolean {
  return !ownPanels.includes(entityId) && ['siren', 'switch', 'light', 'fan', 'input_boolean', 'script', 'alarm_control_panel'].includes(entityId.split('.')[0]);
}
