"""Plain speech rules. This module formats reports; it makes no alarm decisions."""
from __future__ import annotations

STATES = {'open', 'closed', 'unavailable', 'battery_low', 'recently_closed', 'recently_opened'}
DETAIL_MODES = {'zones_only', 'sensors_only', 'zones_and_sensors', 'phrase_only'}
ACTIVE = {'on', 'open', 'opening', 'unlocked', 'motion', 'detected', 'active', 'triggered', 'vibration', 'recording'}
IDLE = {'off', 'closed', 'locked', 'clear', 'idle', 'standby'}


def validate_rules(value, message_keys, zone_ids):
    if not isinstance(value, dict) or set(value) - set(message_keys):
        raise ValueError('Aviso no válido')
    result = {}
    for key, rule in value.items():
        if not isinstance(rule, dict) or set(rule) - {'zone_ids', 'states', 'detail_mode', 'sensor_ids'}:
            raise ValueError('Configuración de aviso no válida')
        selected, states = rule.get('zone_ids'), rule.get('states', [])
        detail_mode = rule.get('detail_mode')
        sensor_ids = rule.get('sensor_ids')
        if selected is not None and (not isinstance(selected, list) or len(selected) > 100 or any(not isinstance(z, str) or z not in zone_ids for z in selected)):
            raise ValueError('Selecciona zonas existentes')
        if not isinstance(states, list) or len(states) > len(STATES) or any(not isinstance(s, str) or s not in STATES for s in states):
            raise ValueError('Estado de aviso no válido')
        if detail_mode is not None and (not isinstance(detail_mode, str) or detail_mode not in DETAIL_MODES):
            raise ValueError('Nivel de detalle no válido')
        if sensor_ids is not None and (not isinstance(sensor_ids, list) or len(sensor_ids) > 500 or any(not isinstance(s, str) or not s for s in sensor_ids)):
            raise ValueError('Sensores de aviso no válidos')
        cleaned = {'zone_ids': None if selected is None else list(dict.fromkeys(selected)), 'states': list(dict.fromkeys(states))}
        if detail_mode is not None:
            cleaned['detail_mode'] = detail_mode
        if sensor_ids is not None:
            cleaned['sensor_ids'] = list(dict.fromkeys(sensor_ids))
        result[key] = cleaned
    return result


import re

_KEEP_UPPER = frozenset({'TV', 'AC', 'CO', 'CO2', 'LED', 'UPS', 'SOS', 'HA', 'PIN', 'USB', 'IP', 'NVR', 'DVR'})
_ENTITY_TOKEN_RE = re.compile(
    r'\b(?:binary_sensor|sensor|lock|cover|input_boolean|alarm_control_panel|switch|light)\.[a-z0-9_]+\b',
    re.IGNORECASE,
)


def _spoken_entity_name(entity, entity_id: str) -> str:
    attrs = getattr(entity, 'attributes', {}) if entity is not None else {}
    raw = str(attrs.get('friendly_name') or '').strip()
    if not raw:
        return entity_id
    if raw != entity_id:
        raw = raw.replace(entity_id, ' ').strip()
    stripped = _ENTITY_TOKEN_RE.sub(' ', raw).strip()
    if stripped:
        raw = stripped
    elif '.' in raw and ' ' not in raw:
        raw = raw.split('.', 1)[1]
    words = raw.replace('_', ' ').split()
    if len(words) > 1 and words[0].casefold() == words[1].casefold():
        words = words[1:]
    out = []
    for word in words:
        alpha = ''.join(ch for ch in word if ch.isalpha())
        if len(alpha) >= 2 and alpha.isupper() and word.upper() not in _KEEP_UPPER:
            out.append(word[0].upper() + word[1:].lower())
        else:
            out.append(word)
    return ' '.join(out) or entity_id


def _join_list(items, spanish):
    items = [str(item) for item in items if item]
    if len(items) < 2:
        return items[0] if items else ''
    conj = 'y' if spanish else 'and'
    if len(items) == 2:
        return f'{items[0]} {conj} {items[1]}'
    return f"{', '.join(items[:-1])} {conj} {items[-1]}"


def _build_zones_only_message(phrase, filters, zones, entities, *, eligible=None, closed=(), opened=(), spanish=True):
    """Smart zone-level summary: only announce newly closed zones and remaining open zones."""
    open_zones = []
    just_closed_zones = []
    just_opened_zones = []
    unavailable_zones = []
    for zone in zones:
        zone_id = zone.get('id')
        if zone_id == '__mode_sensors__':
            continue
        zone_label = str(zone.get('area') or '').strip()
        zone_name = f"{'Zona de ' if spanish else 'Zone '}{zone_label}" if zone_label else f"{'Zona ' if spanish else 'Zone '}{zone.get('number') or zone_id}"
        eids = [eid for eid in zone.get('entity_ids', []) if eligible is None or eid in eligible]
        if not eids:
            continue
        any_open = False
        any_unavail = False
        any_closed_transition = False
        any_opened_transition = False
        for eid in eids:
            entity = entities.get(eid)
            state = str(getattr(entity, 'state', 'unavailable')).lower()
            available = state not in {'unknown', 'unavailable', 'offline'}
            security = eid.startswith(('binary_sensor.', 'lock.', 'cover.'))
            if not available:
                any_unavail = True
            elif security and state in ACTIVE:
                any_open = True
                if eid in opened:
                    any_opened_transition = True
            elif security and state in IDLE and eid in closed:
                any_closed_transition = True
        if any_open:
            open_zones.append(zone_name)
        if any_unavail and 'unavailable' in filters:
            unavailable_zones.append(zone_name)
        if any_closed_transition and not any_open and 'recently_closed' in filters:
            just_closed_zones.append(zone_name)
        if any_opened_transition and 'recently_opened' in filters:
            just_opened_zones.append(zone_name)

    parts = []
    if just_closed_zones:
        label = _join_list(just_closed_zones, spanish)
        if spanish:
            parts.append(f"{label} {'cerrada' if len(just_closed_zones) == 1 else 'cerradas'}")
        else:
            parts.append(f"{label} closed")
    if just_opened_zones and 'open' not in filters:
        label = _join_list(just_opened_zones, spanish)
        parts.append(f"{label} {'abierta' if spanish else 'opened'}")
    if 'open' in filters:
        if open_zones:
            label = _join_list(open_zones, spanish)
            n = len(open_zones)
            if spanish:
                parts.append(f"{f'Falta {label}' if n == 1 else f'Faltan {n} zonas: {label}'}")
            else:
                parts.append(f"{f'{label} left' if n == 1 else f'{n} zones left: {label}'}")
        else:
            parts.append('Todas las zonas cerradas' if spanish else 'All zones closed')
    if unavailable_zones:
        label = _join_list(unavailable_zones, spanish)
        parts.append(f"{'Sin conexión' if spanish else 'Offline'}: {label}")

    summary = '. '.join(parts) + '.' if parts else ('No hay novedades en las zonas seleccionadas.' if spanish else 'No updates in the selected zones.')
    phrase = str(phrase or '').strip()
    return (phrase.rstrip('. ') + '. ' if phrase else '') + summary


def _build_sensors_only_message(phrase, filters, zones, entities, *, eligible=None, closed=(), opened=(), important_sensors=None, spanish=True):
    """Natural sensor-only summary without mentioning zone names or counts."""
    seen = set()
    open_names = []
    closed_names = []
    just_closed_names = []
    just_opened_names = []
    unavail_names = []
    low_battery_names = []
    for zone in zones:
        for entity_id in zone.get('entity_ids', []):
            if entity_id in seen or (eligible is not None and entity_id not in eligible):
                continue
            if important_sensors is not None and entity_id not in important_sensors:
                continue
            seen.add(entity_id)
            entity = entities.get(entity_id)
            state = str(getattr(entity, 'state', 'unavailable')).lower()
            attrs = getattr(entity, 'attributes', {})
            name = _spoken_entity_name(entity, entity_id)
            available = state not in {'unknown', 'unavailable', 'offline'}
            security = entity_id.startswith(('binary_sensor.', 'lock.', 'cover.'))
            battery = attrs.get('battery_level', attrs.get('battery'))
            battery = battery if type(battery) in (int, float) and 0 <= battery <= 100 else None
            low = attrs.get('battery_low') is True or (battery is not None and battery <= 20)
            if 'unavailable' in filters and not available:
                unavail_names.append(name)
            if 'open' in filters and available and security and state in ACTIVE:
                open_names.append(name)
            if 'closed' in filters and available and security and state in IDLE:
                closed_names.append(name)
            if 'recently_closed' in filters and available and security and state in IDLE and entity_id in closed:
                just_closed_names.append(name)
            if 'recently_opened' in filters and available and security and state in ACTIVE and entity_id in opened:
                just_opened_names.append(name)
            if 'battery_low' in filters and low:
                low_battery_names.append(f'{name} ({battery}%)' if battery is not None else name)

    parts = []
    if just_closed_names:
        joined = _join_list(just_closed_names, spanish)
        if spanish:
            parts.append(f"{joined} {'cerrado' if len(just_closed_names) == 1 else 'cerrados'}")
        else:
            parts.append(f'{joined} closed')
    if just_opened_names and 'open' not in filters:
        joined = _join_list(just_opened_names, spanish)
        if spanish:
            parts.append(f"{joined} {'fue abierto' if len(just_opened_names) == 1 else 'fueron abiertos'}")
        else:
            parts.append(f'{joined} opened')
    if 'open' in filters:
        if open_names:
            n = len(open_names)
            joined = _join_list(open_names, spanish)
            if 'recently_closed' in filters:
                parts.append(
                    (f'Falta {joined}' if n == 1 else f'Faltan {n} sensores: {joined}')
                    if spanish else
                    (f'Left: {joined}' if n == 1 else f'{n} sensors left: {joined}')
                )
            else:
                parts.append(
                    (f'{joined} está abierto' if n == 1 else f'{joined} abiertos')
                    if spanish else
                    (f'{joined} is open' if n == 1 else f'{joined} open')
                )
        elif 'recently_closed' in filters or seen:
            parts.append('Todos los sensores cerrados' if spanish else 'All sensors closed')
    if closed_names and 'recently_closed' not in filters:
        n = len(closed_names)
        joined = _join_list(closed_names, spanish)
        parts.append((f'1 sensor cerrado: {joined}' if n == 1 else f'{n} sensores cerrados: {joined}') if spanish else (f'1 closed sensor: {joined}' if n == 1 else f'{n} closed sensors: {joined}'))
    if unavail_names:
        n = len(unavail_names)
        joined = _join_list(unavail_names, spanish)
        parts.append((f'1 sensor sin conexión: {joined}' if n == 1 else f'{n} sensores sin conexión: {joined}') if spanish else (f'1 offline sensor: {joined}' if n == 1 else f'{n} offline sensors: {joined}'))
    if low_battery_names:
        n = len(low_battery_names)
        joined = _join_list(low_battery_names, spanish)
        parts.append((f'1 sensor con batería baja: {joined}' if n == 1 else f'{n} sensores con batería baja: {joined}') if spanish else (f'1 low-battery sensor: {joined}' if n == 1 else f'{n} low-battery sensors: {joined}'))

    summary = '. '.join(parts) + '.' if parts else ('Todos los sensores seleccionados están en orden.' if spanish else 'All selected sensors are normal.')
    phrase = str(phrase or '').strip()
    return (phrase.rstrip('. ') + '. ' if phrase else '') + summary


def build_rule_message(phrase, rule, zones, entities, *, mode='', eligible=None, closed=(), opened=(), lang='es'):
    """Count matching sensors once, using current HA states and explicit transitions."""
    selected = rule.get('zone_ids')
    filters = set(rule.get('states', []))
    detail_mode = rule.get('detail_mode') or 'sensors_only'
    important_sensors = set(rule.get('sensor_ids')) if isinstance(rule.get('sensor_ids'), list) else None
    spanish = lang == 'es'
    if detail_mode == 'phrase_only' or not filters:
        return str(phrase or '').strip()
    filtered_zones = [
        zone for zone in zones
        if zone.get('enabled', True) is not False
        and (selected is None or zone.get('id') in selected)
        and (not mode or mode == 'disarmed' or mode in zone.get('modes', []))
    ]
    if detail_mode == 'zones_only':
        return _build_zones_only_message(
            phrase, filters, filtered_zones, entities,
            eligible=eligible, closed=closed, opened=opened, spanish=spanish,
        )
    if detail_mode == 'sensors_only':
        return _build_sensors_only_message(
            phrase, filters, filtered_zones, entities,
            eligible=eligible, closed=closed, opened=opened,
            important_sensors=important_sensors, spanish=spanish,
        )
    seen = set()
    matched_zones = set()
    descriptions = []
    for zone in filtered_zones:
        for entity_id in zone.get('entity_ids', []):
            if entity_id in seen or (eligible is not None and entity_id not in eligible):
                continue
            if important_sensors is not None and entity_id not in important_sensors:
                continue
            seen.add(entity_id)
            entity = entities.get(entity_id)
            state = str(getattr(entity, 'state', 'unavailable')).lower()
            attrs = getattr(entity, 'attributes', {})
            available = state not in {'unknown', 'unavailable', 'offline'}
            security = entity_id.startswith(('binary_sensor.', 'lock.', 'cover.'))
            battery = attrs.get('battery_level', attrs.get('battery'))
            battery = battery if type(battery) in (int, float) and 0 <= battery <= 100 else None
            low = attrs.get('battery_low') is True or (battery is not None and battery <= 20)
            labels = []
            for condition, es, en in [
                ('unavailable' in filters and not available, 'sin conexión', 'unavailable'),
                ('open' in filters and available and security and state in ACTIVE, 'abierto o activo', 'open or active'),
                ('closed' in filters and available and security and state in IDLE, 'cerrado o inactivo', 'closed or idle'),
                ('recently_closed' in filters and available and security and state in IDLE and entity_id in closed, 'se acaba de cerrar', 'just closed'),
                ('recently_opened' in filters and available and security and state in ACTIVE and entity_id in opened, 'se acaba de abrir', 'just opened'),
                ('battery_low' in filters and low, 'batería baja', 'low battery'),
            ]:
                if condition:
                    labels.append(es if spanish else en)
            if not labels:
                continue
            if 'battery_low' in filters and low and battery is not None:
                labels.append(f'{battery}%')
            zone_id = zone.get('id')
            if zone_id != '__mode_sensors__':
                matched_zones.add(zone_id)
            zone_name = zone.get('area') or zone.get('number') or zone_id
            name = _spoken_entity_name(entity, entity_id)
            prefix = '' if zone_id == '__mode_sensors__' else f"{'Zona' if spanish else 'Zone'} {zone_name}, "
            descriptions.append(f"{prefix}{name}: {', '.join(labels)}")
    count = len(descriptions)
    if count:
        if spanish:
            z_word = 'zona' if len(matched_zones) == 1 else 'zonas'
            s_word = 'sensor' if count == 1 else 'sensores'
            summary = f"{len(matched_zones)} {z_word}, {count} {s_word}. "
        else:
            z_word = 'zone' if len(matched_zones) == 1 else 'zones'
            s_word = 'sensor' if count == 1 else 'sensors'
            summary = f'{len(matched_zones)} {z_word}, {count} {s_word}. '
        summary += '. '.join(descriptions)
    else:
        summary = 'No hay novedades en las zonas seleccionadas.' if spanish else 'No updates in the selected zones.'
    if count and not matched_zones:
        summary = (f"{count} {'sensor' if count == 1 else 'sensores'}: " if spanish else f"{count} {'sensor' if count == 1 else 'sensors'}: ") + '. '.join(descriptions)
    phrase = str(phrase or '').strip()
    return (phrase.rstrip('. ') + '. ' if phrase else '') + summary
