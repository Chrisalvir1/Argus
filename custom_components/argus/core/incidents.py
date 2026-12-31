"""Argus Correlated Incident Engine & Command Center Helper."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import os
import uuid
from typing import Any, Dict, List, Optional


_compare = None
_native = os.getenv("ARGUS_NATIVE_CORE") == "1"
if _native:
    from argus_shadow import compare_v1 as _compare
elif os.getenv("ARGUS_SHADOW_COMPARE") == "1":
    try:
        from argus_shadow import compare_v1 as _compare
    except ImportError:
        pass


class IncidentSeverity(str, Enum):
    CRITICAL = "critical"  # Life safety: Smoke, Gas, CO, SOS/Panic
    HIGH = "high"          # Confirmed multi-sensor intrusion
    MEDIUM = "medium"      # Single sensor intrusion during armed state
    LOW = "low"            # Minor anomaly / unconfirmed signal


class IncidentStatus(str, Enum):
    OPEN = "open"
    CONFIRMED = "confirmed"
    FALSE_ALARM = "false_alarm"
    RESOLVED = "resolved"


LIFE_SAFETY_CLASSES = {"smoke", "gas", "co", "carbon_monoxide", "fire", "heat", "safety"}


@dataclass
class IncidentEvent:
    sensor_id: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    area_id: str = "default_area"
    state_value: str = "on"
    device_class: Optional[str] = None


@dataclass
class Incident:
    id: str
    title: str
    first_sensor: str
    sensor_sequence: List[IncidentEvent] = field(default_factory=list)
    area_id: str = "default_area"
    severity: IncidentSeverity = IncidentSeverity.MEDIUM
    confidence_score: float = 0.5
    status: IncidentStatus = IncidentStatus.OPEN
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    executed_actions: List[Dict[str, Any]] = field(default_factory=list)
    pending_actions: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    closed_at: Optional[str] = None
    closed_reason: Optional[str] = None

    def add_sensor_event(self, event: IncidentEvent) -> None:
        if any(previous.sensor_id == event.sensor_id for previous in self.sensor_sequence):
            return
        self.sensor_sequence.append(event)
        self.updated_at = datetime.now(timezone.utc).isoformat()
        # Increase confidence score with multi-sensor sequence
        count = len(self.sensor_sequence)
        if count >= 3:
            self.confidence_score = max(self.confidence_score, 0.98)
            if self.severity == IncidentSeverity.MEDIUM:
                self.severity = IncidentSeverity.HIGH
        elif count == 2:
            self.confidence_score = max(self.confidence_score, 0.85)
            if self.severity == IncidentSeverity.MEDIUM:
                self.severity = IncidentSeverity.HIGH


class IncidentEngine:
    """Deterministic Multi-Sensor Incident Correlator."""

    def __init__(self, correlation_window_seconds: int = 60, *, retention_limit: int = 1024) -> None:
        self.correlation_window = correlation_window_seconds
        self.retention_limit = max(1, retention_limit)
        self.shadow_checks = 0
        self.shadow_errors = 0
        self._latest: dict[tuple[str, str | None], tuple[datetime, Incident]] = {}
        self.active_incidents: Dict[str, Incident] = {}
        self._keys: dict[str, tuple[str, str | None]] = {}

    def _retain(self, key: tuple[str, str | None], incident: Incident) -> None:
        self.active_incidents[incident.id] = incident
        self._keys[incident.id] = key
        if len(self.active_incidents) > self.retention_limit:
            oldest = next(iter(self.active_incidents))
            self.active_incidents.pop(oldest)
            oldest_key = self._keys.pop(oldest)
            previous = self._latest.get(oldest_key)
            if previous and previous[1].id == oldest:
                del self._latest[oldest_key]

    def process_sensor_event(
        self, event: IncidentEvent, mode: str = "armed_away"
    ) -> Incident:
        """Process incoming sensor signal, correlate or create new incident."""
        dev_cls = (event.device_class or "").lower()

        critical = dev_cls in LIFE_SAFETY_CLASSES or "panic" in event.sensor_id or "sos" in event.sensor_id
        # An emergency must never absorb an intrusion or another emergency.
        key = (event.area_id, event.sensor_id if critical else None)
        previous = self._latest.get(key)
        try:
            instant = datetime.fromisoformat(event.timestamp)
            if instant.tzinfo is None:
                instant = None
        except (ValueError, TypeError):
            instant = None

        if previous and instant is not None:
            start, incident = previous
            elapsed = (instant - start).total_seconds()
            if incident.status in (IncidentStatus.OPEN, IncidentStatus.CONFIRMED):
                if critical and incident.sensor_sequence[0] == event:
                    return incident
                within = 0 <= elapsed <= self.correlation_window
                if not critical and _compare is not None:
                    seen = any(item.sensor_id == event.sensor_id for item in incident.sensor_sequence)
                    elapsed_us = round(elapsed * 1_000_000)
                    window_us = self.correlation_window * 1_000_000
                    if _native:
                        decision = _compare(elapsed_us, window_us, seen)
                        if decision == "duplicate":
                            return incident
                        within = decision == "append"
                    else:
                        self.shadow_checks += 1
                        expected = ("duplicate" if seen else "append") if within else "new"
                        try:
                            if _compare(elapsed_us, window_us, seen) != expected:
                                self.shadow_errors += 1
                        except Exception:
                            # Shadow comparison must not interrupt processing.
                            self.shadow_errors += 1
                if not critical and within:
                    incident.add_sensor_event(event)
                    return incident

        incident = Incident(
            id=f"inc_{uuid.uuid4().hex}",
            title=(f"Emergencia de Seguridad ({dev_cls or 'SOS'})" if critical
                   else f"Intrusión detectada en {event.area_id}"),
            first_sensor=event.sensor_id,
            sensor_sequence=[event],
            area_id=event.area_id,
            severity=IncidentSeverity.CRITICAL if critical else IncidentSeverity.MEDIUM,
            confidence_score=1.0 if critical else 0.6,
        )
        self._retain(key, incident)
        # Late or malformed messages cannot rewind the current window.
        if instant is not None and (not previous or instant >= previous[0]):
            self._latest[key] = (instant, incident)
        return incident

    def confirm_incident(self, incident_id: str, actor: str) -> Optional[Incident]:
        inc = self.active_incidents.get(incident_id)
        if inc:
            inc.status = IncidentStatus.CONFIRMED
            inc.confidence_score = 1.0
            inc.executed_actions.append({"action": "confirm", "actor": actor, "ts": datetime.now(timezone.utc).isoformat()})
            inc.updated_at = datetime.now(timezone.utc).isoformat()
        return inc

    def mark_false_alarm(self, incident_id: str, actor: str) -> Optional[Incident]:
        inc = self.active_incidents.get(incident_id)
        if inc:
            inc.status = IncidentStatus.FALSE_ALARM
            inc.closed_at = datetime.now(timezone.utc).isoformat()
            inc.closed_reason = f"Marked false alarm by {actor}"
            inc.executed_actions.append({"action": "false_alarm", "actor": actor, "ts": datetime.now(timezone.utc).isoformat()})
        return inc

    def resolve_incident(self, incident_id: str, actor: str, reason: str = "Resolved") -> Optional[Incident]:
        inc = self.active_incidents.get(incident_id)
        if inc:
            inc.status = IncidentStatus.RESOLVED
            inc.closed_at = datetime.now(timezone.utc).isoformat()
            inc.closed_reason = reason
            inc.executed_actions.append({"action": "resolve", "actor": actor, "reason": reason, "ts": datetime.now(timezone.utc).isoformat()})
        return inc
