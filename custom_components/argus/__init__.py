"""Argus Home Hub integration lifecycle."""
from __future__ import annotations
import logging
from pathlib import Path
import shutil
import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from . import const, output_profiles, personalization, rest_api, websocket_api
from .const import DOMAIN,PLATFORMS,CONF_ARMING_VOICE_ENABLED,CONF_ARMING_VOICE_TTS,CONF_ARMING_VOICE_PLAYERS,CONF_ARMING_VOICE_MESSAGE_START,CONF_ARMING_VOICE_MESSAGE_REMAINING,CONF_ARMING_VOICE_MESSAGE_LAST,CONF_ARMING_VOICE_MESSAGE_COMPLETE,CONF_ARMING_VOICE_MESSAGE_ARMED,CONF_ARMING_VOICE_MESSAGE_CANCELLED,CONF_ARMING_VOICE_MESSAGE_TRIGGERED,CONF_ARMING_VOICE_MESSAGE_ADDITIONAL_TRIGGERED,CONF_ARMING_VOICE_MESSAGE_ALARM_SENSOR_CLOSED
from .homekit_runtime import install_homekit_runtime
from .arming_transition_runtime import install_arming_transition_runtime
from .media_websocket import install as install_media_websocket
from .panel import async_register_panel
from .safety_runtime import install_safety_runtime
from .sensor_state_runtime import install_sensor_state_runtime
from .storage import (
    async_load_ui_data, async_migrate_pin_credentials, async_restore_pin_limiters,
    async_save_ui_data,
)
from .trigger_voice import install_trigger_voice
_LOGGER=logging.getLogger(__name__);_WS_REGISTERED_KEY=f"{DOMAIN}_ws_registered"
_VOICE_KEYS={"enabled":CONF_ARMING_VOICE_ENABLED,"tts_entity":CONF_ARMING_VOICE_TTS,"media_players":CONF_ARMING_VOICE_PLAYERS,"message_start":CONF_ARMING_VOICE_MESSAGE_START,"message_remaining":CONF_ARMING_VOICE_MESSAGE_REMAINING,"message_last":CONF_ARMING_VOICE_MESSAGE_LAST,"message_complete":CONF_ARMING_VOICE_MESSAGE_COMPLETE,"message_armed":CONF_ARMING_VOICE_MESSAGE_ARMED,"message_cancelled":CONF_ARMING_VOICE_MESSAGE_CANCELLED,"message_triggered":CONF_ARMING_VOICE_MESSAGE_TRIGGERED,"message_additional_triggered":CONF_ARMING_VOICE_MESSAGE_ADDITIONAL_TRIGGERED,"message_alarm_sensor_closed":CONF_ARMING_VOICE_MESSAGE_ALARM_SENSOR_CLOSED}
_VOICE_SCHEMA=vol.Schema({vol.Optional("enabled"):bool,vol.Optional("tts_entity"):str,vol.Optional("media_players"):[str],vol.Optional("message_start"):str,vol.Optional("message_remaining"):str,vol.Optional("message_last"):str,vol.Optional("message_complete"):str,vol.Optional("message_armed"):str,vol.Optional("message_cancelled"):str,vol.Optional("message_triggered"):str,vol.Optional("message_additional_triggered"):str,vol.Optional("message_alarm_sensor_closed"):str,vol.Optional("message_disarmed"):str,vol.Optional("message_rules"):dict},extra=vol.ALLOW_EXTRA)
CONFIG_SCHEMA=vol.Schema({vol.Optional(DOMAIN):vol.Schema({vol.Optional("arming_voice"):_VOICE_SCHEMA},extra=vol.ALLOW_EXTRA)},extra=vol.ALLOW_EXTRA)
_BRAND_SETUP_KEY = f"{DOMAIN}_brand_setup_started"
def _load_yaml_voice(hass,config):
 raw=(config.get(DOMAIN) or {}).get("arming_voice") or {};domain_data=hass.data.setdefault(DOMAIN,{});domain_data["arming_voice_yaml"]={_VOICE_KEYS[key]:value for key,value in raw.items() if key in _VOICE_KEYS};raw_rules=raw.get("message_rules") if isinstance(raw.get("message_rules"),dict) else {};domain_data["arming_voice_yaml_rules"]={(_VOICE_KEYS.get(k,k)):v for k,v in raw_rules.items() if isinstance(v,dict)}

def _schedule_brand_assets(hass: HomeAssistant) -> None:
    """Prepare optional branding cache without delaying panel registration."""
    data = hass.data.setdefault(DOMAIN, {})
    if not data.get(_BRAND_SETUP_KEY):
        data[_BRAND_SETUP_KEY] = True
        hass.async_create_task(_ensure_brand_assets_and_cache(hass))
async def _ensure_brand_assets_and_cache(hass: HomeAssistant) -> None:
    """Ensure brand assets are present and clear any stale 404 cache."""
    try:
        root_dir = Path(__file__).parent
        brand_dir = root_dir / "brand"
        www_brand_dir = root_dir / "www" / "brand"

        def _sync():
            if not brand_dir.exists():
                brand_dir.mkdir(parents=True, exist_ok=True)
            for src_dir in (www_brand_dir, root_dir):
                if src_dir.exists():
                    for candidate in ("icon.png", "dark_icon.png", "logo.png", "dark_logo.png"):
                        src_file = src_dir / candidate
                        dest_file = brand_dir / candidate
                        if src_file.is_file() and not dest_file.is_file():
                            shutil.copy2(src_file, dest_file)
            for cache_base in (
                Path(hass.config.path(".cache", "brands")),
                Path(hass.config.path(".storage", "brands")),
            ):
                target = cache_base / "integrations" / DOMAIN
                if target.exists():
                    shutil.rmtree(target, ignore_errors=True)

        await hass.async_add_executor_job(_sync)

        from homeassistant.loader import async_get_custom_components
        custom_components = await async_get_custom_components(hass)
        if integration := custom_components.get(DOMAIN):
            if hasattr(integration, "_top_level_files"):
                integration._top_level_files.add("brand")
            integration.__dict__["has_branding"] = True
    except Exception as err:
        _LOGGER.debug("Brand assets setup check: %s", err)

async def async_setup(hass:HomeAssistant,config:dict)->bool:
    hass.data.setdefault(DOMAIN,{});_load_yaml_voice(hass,config);install_homekit_runtime(hass);install_safety_runtime();install_arming_transition_runtime();install_trigger_voice();install_sensor_state_runtime();_schedule_brand_assets(hass);await async_register_panel(hass);_async_register_websocket_once(hass);return True
def _async_register_websocket_once(hass):
    if hass.data[DOMAIN].get(_WS_REGISTERED_KEY):return
    install_media_websocket(websocket_api);websocket_api.async_register_websocket_api(hass);personalization.async_register_personalization_api(hass);output_profiles.async_register_output_profiles_api(hass);output_profiles.install_output_profile_runtime();rest_api.async_register_rest_api(hass);hass.data[DOMAIN][_WS_REGISTERED_KEY]=True
from .presence import PresenceManager
async def async_setup_entry(hass:HomeAssistant,entry:ConfigEntry)->bool:
    from .voice_settings import resolve_voice_settings
    await async_migrate_pin_credentials(hass, entry)
    await async_restore_pin_limiters(hass, entry.entry_id)
    voice_ui = await async_load_ui_data(hass, entry.entry_id)
    voice, missing, _ = resolve_voice_settings(
        websocket_api._VOICE_FIELDS, entry.data, entry.options,
        hass.data.get(DOMAIN, {}).get("arming_voice_yaml", {}), voice_ui.get("arming_voice", {}))
    if missing:
        await async_save_ui_data(hass, {"arming_voice": voice}, entry.entry_id)
    hass.data.setdefault(DOMAIN,{});install_homekit_runtime(hass);install_safety_runtime();install_arming_transition_runtime();install_trigger_voice();install_sensor_state_runtime();_schedule_brand_assets(hass);await async_register_panel(hass);pm=PresenceManager(hass,entry.entry_id);await pm.async_setup();ui_data=await async_load_ui_data(hass,entry.entry_id);hass.data[DOMAIN].setdefault("arming_voice_ui",{})[entry.entry_id]=ui_data.get("arming_voice",{});hass.data[DOMAIN][entry.entry_id]={"config":entry.data,"presence_manager":pm};_async_register_websocket_once(hass);entry.async_on_unload(entry.add_update_listener(async_reload_entry));await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS);_LOGGER.info("Argus integration starting (version %s)",const.VERSION);return True
async def async_reload_entry(hass,entry):await hass.config_entries.async_reload(entry.entry_id)
async def async_unload_entry(hass,entry):
 ok=await hass.config_entries.async_unload_platforms(entry,PLATFORMS)
 if ok:
  data=hass.data[DOMAIN].pop(entry.entry_id,None)
  if data and "presence_manager" in data:data["presence_manager"].async_unload()
 return ok
