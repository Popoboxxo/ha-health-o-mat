"""Buttons: Quick-Drinks, Custom-Buchung, Undo, BP-Speichern, Wohlbefinden."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import areas, logic
from .const import (
    DEFAULT_QUICK_DRINKS,
    DOMAIN,
    OPTION_SYMPTOM_CUSTOM,
    SYMPTOM_DEFAULT_INTENSITY,
    SYMPTOM_INTENSITY_MAX,
    SYMPTOM_INTENSITY_MIN,
)
from .entity import HealthOMatEntity, signal_refresh


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    store = hass.data[DOMAIN]["shared"]["store"]
    active = areas.active_areas(entry.options)

    entities: list = []
    if active[areas.AREA_DRINK]:
        entities.extend(
            [
                CustomDrinkButton(coord, entry, store),
                UndoDrinkButton(coord, entry, store),
            ]
        )
        # Quick-Drinks aus entry.options (editierbar, Fund F1); Fallback auf Defaults
        quick_drinks = entry.options.get("quick_drinks") or DEFAULT_QUICK_DRINKS
        for i in range(len(quick_drinks)):
            entities.append(QuickDrinkButton(coord, entry, store, i))
    if active[areas.AREA_BP]:
        entities.append(SaveReadingButton(coord, entry, store))
    if active[areas.AREA_WELLBEING]:
        from .const import WELLBEING_STATES

        for status in WELLBEING_STATES:
            entities.append(WellbeingButton(coord, entry, store, status))
    if active[areas.AREA_SYMPTOMS]:
        entities.append(SymptomLogButton(coord, entry, store))
        entities.append(SymptomClearButton(coord, entry, store))
    async_add_entities(entities)


class HealthOMatButton(HealthOMatEntity, ButtonEntity):
    def __init__(self, coordinator, entry, store, key: str) -> None:
        super().__init__(coordinator, entry, key)
        self._store = store

    @property
    def _data(self) -> dict:
        # Lesezugriff auf die aktive Sicht (voided Einträge ausgeblendet);
        # die Schreibpfade (_book/press) bleiben unverändert.
        return self._store.active_entry(self._entry.entry_id)

    async def _book(self, ml: int, drink_type: str, src: str) -> None:
        await self._store.add_drink(
            self._entry.entry_id,
            dt_util.now().isoformat(),
            ml,
            drink_type,
            src,
            audit_limit=logic.audit_limit_from_options(self._entry.options),
        )
        signal_refresh(self.hass, self._entry.entry_id)


class QuickDrinkButton(HealthOMatButton):
    """Vorgefertigter Getränke-Button (Label + ml aus Options-Konfiguration).

    Bewusst kein translation_key: das Label ist Freitext aus der
    nutzerdefinierten quick_drinks-Config (z. B. "Kaffee 200ml"), keine
    vom Code fest vergebene Bezeichnung — dafür gibt es nichts zu
    übersetzen (Audit-Finding M-8).
    """

    _attr_icon = "mdi:cup-water"

    def __init__(self, coordinator, entry, store, index: int) -> None:
        super().__init__(coordinator, entry, store, f"button_quick_{index}")
        quick_drinks = entry.options.get("quick_drinks") or DEFAULT_QUICK_DRINKS
        qd = quick_drinks[index]
        self._index = index  # slot index; stable, already part of the unique_id
        self._ml = int(qd.get("ml", 200))
        self._label = str(qd.get("label") or f"Quick {index + 1}")
        self._icon = str(qd.get("icon") or "mdi:cup-water")
        self._attr_name = self._label
        self._attr_icon = self._icon

    @property
    def suggested_object_id(self) -> str | None:
        """Object-id stem for new registrations (REQ-HOM-130, A-5).

        Only the entity part: HA still prefixes the device name because
        `has_entity_name = True`. Fresh installs therefore register the same
        ids the migration produces for existing ones.
        """
        return f"quick_drink_{self._index + 1}"

    async def async_press(self) -> None:
        await self._book(self._ml, self._label, "quick_button")


class CustomDrinkButton(HealthOMatButton):
    """Bucht die Menge aus number.…_eigene_menge_ml."""

    _attr_translation_key = "book_custom"
    _attr_icon = "mdi:plus-circle-outline"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, store, "button_book_custom")

    async def async_press(self) -> None:
        ml = int(self._entry.runtime_data.custom_amount_ml or 0)
        if ml <= 0:
            raise HomeAssistantError("Eigenmenge ist 0 — erst Menge eintragen")
        await self._book(ml, "Eigen", "custom_button")


class UndoDrinkButton(HealthOMatButton):
    """Entfernt die letzte Getränkebuchung."""

    _attr_translation_key = "undo_drink"
    _attr_icon = "mdi:undo-variant"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, store, "button_undo_drink")

    async def async_press(self) -> None:
        removed = await self._store.remove_last_drink(
            self._entry.entry_id,
            audit_limit=logic.audit_limit_from_options(self._entry.options),
        )
        if not removed:
            raise HomeAssistantError("Keine Getränke zum Entfernen")
        signal_refresh(self.hass, self._entry.entry_id)


class SaveReadingButton(HealthOMatButton):
    """Übernimmt die BP-Eingabefelder als neue Messung (Blutdruck-Manager)."""

    _attr_translation_key = "save_reading"
    _attr_icon = "mdi:content-save-check"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, store, "button_save_reading")

    async def async_press(self) -> None:
        inputs = self._store.inputs(self._entry.entry_id)
        sys_v = inputs.get("sys")
        dia_v = inputs.get("dia")
        pulse_v = inputs.get("pulse")
        if not sys_v or not dia_v:
            raise HomeAssistantError("Erst Systolisch und Diastolisch eintragen")
        note = self._store.pending_note(self._entry.entry_id)
        await self._store.add_reading(
            self._entry.entry_id,
            dt_util.now().isoformat(),
            int(sys_v),
            int(dia_v),
            int(pulse_v) if pulse_v else None,
            note,
            "button",
            audit_limit=logic.audit_limit_from_options(self._entry.options),
        )
        await self._store.clear_inputs(self._entry.entry_id)
        signal_refresh(self.hass, self._entry.entry_id)


class WellbeingButton(HealthOMatButton):
    """Meldet „Wie geht es dir?" und setzt den Select-Status."""

    def __init__(self, coordinator, entry, store, status: dict) -> None:
        super().__init__(coordinator, entry, store, f"button_wellbeing_report_{status['key']}")
        self._status = status
        self._attr_translation_key = f"report_{status['key']}"
        self._attr_icon = str(status["icon"])

    @property
    def extra_state_attributes(self) -> dict:
        return {"status": self._status["key"], "emoji": self._status["emoji"]}

    async def async_press(self) -> None:
        await self._store.set_wellbeing(
            self._entry.entry_id,
            self._status["key"],
            dt_util.now().isoformat(),
            audit_limit=logic.audit_limit_from_options(self._entry.options),
        )
        signal_refresh(self.hass, self._entry.entry_id)


def build_wellbeing_buttons(hass, entry, store):
    """Zehn Melden-Buttons (einer pro Status) für Wohlbefinden."""
    from .const import WELLBEING_STATES

    coord = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    return [WellbeingButton(coord, entry, store, status) for status in WELLBEING_STATES]


class HealthOMatSymptomButton(HealthOMatButton):
    """Basis für die Symptom-Schnell-Eingabe (REQ-HOM-136)."""

    def _symptoms(self) -> dict:
        return logic.effective_symptoms(self._entry.options.get(OPTION_SYMPTOM_CUSTOM))

    def _picker_key(self) -> str:
        return logic.symptom_picker_key(self._store.inputs(self._entry.entry_id), self._symptoms())

    def _draft_intensity(self, default: int = SYMPTOM_DEFAULT_INTENSITY) -> int:
        raw = self._store.inputs(self._entry.entry_id).get("symptom_intensity")
        try:
            value = int(raw)
        except (TypeError, ValueError):
            return default
        return max(SYMPTOM_INTENSITY_MIN, min(value, SYMPTOM_INTENSITY_MAX))

    async def _report(self, intensity: int) -> None:
        symptom_key = self._picker_key()
        if not symptom_key:
            raise HomeAssistantError("Kein Symptom ausgewählt")
        await self._store.add_symptom(
            self._entry.entry_id,
            dt_util.now().isoformat(),
            symptom_key,
            intensity,
            src="button",
            audit_limit=logic.audit_limit_from_options(self._entry.options),
        )
        signal_refresh(self.hass, self._entry.entry_id)


class SymptomLogButton(HealthOMatSymptomButton):
    """Meldet das gewählte Symptom mit der Entwurfs-Intensität."""

    _attr_translation_key = "symptom_log"
    _attr_icon = "mdi:clipboard-plus-outline"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, store, "button_symptom_log")

    async def async_press(self) -> None:
        await self._report(self._draft_intensity())


class SymptomClearButton(HealthOMatSymptomButton):
    """Beendet das gewählte Symptom explizit (Intensität 0)."""

    _attr_translation_key = "symptom_clear"
    _attr_icon = "mdi:clipboard-check-outline"

    def __init__(self, coordinator, entry, store) -> None:
        super().__init__(coordinator, entry, store, "button_symptom_clear")

    async def async_press(self) -> None:
        await self._report(SYMPTOM_INTENSITY_MIN)
