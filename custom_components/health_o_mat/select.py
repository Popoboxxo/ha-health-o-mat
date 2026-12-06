"""Select: „Wie geht es dir?" mit 10 Smileys (manuell setzbar)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import areas, logic
from .const import (
    DOMAIN,
    OPTION_SYMPTOM_CUSTOM,
    OPTION_SYMPTOM_FAVORITES,
    OPTION_SYMPTOM_HIDDEN,
    WELLBEING_IMAGES_OPTION,
    WELLBEING_STATES,
)
from .entity import HealthOMatEntity, signal_refresh


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    store = hass.data[DOMAIN]["shared"]["store"]
    active = areas.active_areas(entry.options)
    if active[areas.AREA_WELLBEING]:
        async_add_entities([WellbeingSelect(coord, entry, store)])
    if active[areas.AREA_SYMPTOMS]:
        async_add_entities([SymptomPickerSelect(coord, entry, store)])


class WellbeingSelect(HealthOMatEntity, SelectEntity):
    """„Wie geht es dir?" — Status per Select oder Melden-Button.

    Options sind die rohen Status-Keys (very_bad…great); die Anzeige wird
    über translations (entity.select.wellbeing.state.*) lokalisiert.
    """

    _attr_translation_key = "wellbeing"
    _attr_icon = "mdi:emoticon-outline"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, "select_wellbeing_state")
        self._store = store
        self._attr_options = [s["key"] for s in WELLBEING_STATES]
        self._by_key = {s["key"]: s for s in WELLBEING_STATES}

    @property
    def _data(self) -> dict:
        # Aktive Sicht: voided Wohlbefinden-Meldungen steuern den Zustand nicht.
        return self._store.active_entry(self._entry.entry_id)

    @property
    def current_option(self) -> str | None:
        return (self._data.get("wellbeing") or {}).get("status")

    async def async_select_option(self, option: str) -> None:
        if option not in self._by_key:
            return
        await self._store.set_wellbeing(
            self._entry.entry_id,
            option,
            dt_util.now().isoformat(),
            audit_limit=logic.audit_limit_from_options(self._entry.options),
        )
        signal_refresh(self.hass, self._entry.entry_id)

    @property
    def extra_state_attributes(self) -> dict:
        wb = self._data.get("wellbeing") or {}
        status_key = wb.get("status")
        status = self._by_key.get(status_key, {})
        images = logic.normalize_wellbeing_images(self._entry.options.get(WELLBEING_IMAGES_OPTION))
        history = self._data.get("wellbeing_history", [])[-10:]
        return {
            "label": status.get("label"),
            "emoji": status.get("emoji"),
            "image": images.get(status_key),
            "score": logic.wellbeing_score(status_key),
            "scale_max": len(WELLBEING_STATES),
            "reported_at": wb.get("ts"),
            "history_json": __import__("json").dumps(history, ensure_ascii=False),
        }


class SymptomPickerSelect(HealthOMatEntity, SelectEntity):
    """Symptom-Auswahl für die Schnell-Eingabe (REQ-HOM-136).

    Der gewählte Key liegt in `store.inputs["symptom_picker"]` (bereits
    persistiertes Dict, kein Schema-Bump) — dadurch überlebt die Auswahl einen
    Neustart, genau wie die Blutdruck-Eingabefelder (REQ-HOM-104).
    """

    _attr_translation_key = "symptom_picker"
    _attr_icon = "mdi:clipboard-pulse-outline"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, "select_symptom_picker")
        self._store = store

    def _symptoms(self) -> dict:
        return logic.effective_symptoms(self._entry.options.get(OPTION_SYMPTOM_CUSTOM))

    def _picker_options(self) -> list[str]:
        """Auswahl-Sicht: Favoriten zuerst, ausgeblendete Symptome raus.

        `hidden`/`favorites` sind reine Anzeige-Optionen (REQ-HOM-136); die
        Auflösung eines gespeicherten Keys bleibt davon unberührt.
        """
        options = self._entry.options
        return logic.symptom_picker_options(
            options.get(OPTION_SYMPTOM_CUSTOM),
            options.get(OPTION_SYMPTOM_HIDDEN),
            options.get(OPTION_SYMPTOM_FAVORITES),
        )

    @property
    def options(self) -> list[str]:
        return self._picker_options()

    @property
    def current_option(self) -> str | None:
        """The selected symptom, constrained to what the picker OFFERS.

        Home Assistant requires `current_option` to be one of `options`
        (the select platform validates exactly that). Resolving the stored key
        against the FULL catalog would report a value the entity does not
        offer as soon as its symptom is hidden, so the stored key is resolved
        against the picker view and falls back to the first visible option.
        """
        symptoms = self._symptoms()
        offered = self._picker_options()
        stored = logic.symptom_picker_key(self._store.inputs(self._entry.entry_id), symptoms)
        if stored in offered:
            return stored
        return offered[0] if offered else None

    async def async_select_option(self, option: str) -> None:
        # The base class already rejects an option outside `options`; keep the
        # explicit check so the intent survives a refactor of `options`.
        if option not in self._picker_options():
            raise HomeAssistantError(f"Unbekanntes Symptom: {option}")
        await self._store.set_inputs(self._entry.entry_id, "symptom_picker", option)
        signal_refresh(self.hass, self._entry.entry_id)
