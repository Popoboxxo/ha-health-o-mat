"""Frontend-Anbindung: statische Card-Ressourcen + automatische Registrierung.

Die Integration liefert ihre eigenen Custom-Cards als statische Dateien aus
(`www/health-o-mat-card.js`, `www/health-o-mat-labs-card.js`) und registriert
sie automatisch als Lovelace-Ressourcen — die Karten sind damit ohne manuelles
YAML nutzbar (docs/CONCEPT-UI.md, Abschnitte 5.1/5.3).

Alle Schritte sind idempotent (prozessweiter Marker in
`hass.data[DOMAIN]["shared"]`) und defensiv: ein fehlendes `www/`-Verzeichnis,
ein Lovelace-YAML-Modus oder eine abweichende Lovelace-Datenstruktur brechen
das Setup NIE ab, sondern führen höchstens zu einem Fallback
(`frontend.add_extra_js_url`) bzw. zu einem Warn-Log.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, NamedTuple

from homeassistant.core import HomeAssistant

from .const import DOMAIN

try:  # Frontend/HTTP sind HA-Kernbestandteile; Import bleibt trotzdem tolerant,
    # damit das Integrationspaket auch ohne diese Komponenten importierbar ist.
    from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
    from homeassistant.components.http import StaticPathConfig
except ImportError:  # pragma: no cover - nur ohne HTTP-/Frontend-Komponente
    add_extra_js_url = None  # type: ignore[assignment]
    remove_extra_js_url = None  # type: ignore[assignment]
    StaticPathConfig = None  # type: ignore[assignment]

_LOGGER = logging.getLogger(__name__)

# URL-Präfix, unter dem das Verzeichnis `www/` ausgeliefert wird.
URL_BASE = "/health_o_mat"
CARD_FILENAME = "health-o-mat-card.js"
LABS_CARD_FILENAME = "health-o-mat-labs-card.js"

# Ausgeliefertes Verzeichnis (relativ zum Integrationspaket).
WWW_DIR = Path(__file__).parent / "www"

_MANIFEST_PATH = Path(__file__).parent / "manifest.json"

_VERSION: str | None = None


def integration_version() -> str:
    """Version aus der eigenen `manifest.json` (defensiv, nie eine Exception).

    Fällt auf `"0"` zurück, wenn die Datei fehlt, unlesbar oder ohne
    brauchbaren `version`-Wert ist. Das Ergebnis wird modulweit gecacht.
    """
    global _VERSION
    if _VERSION is None:
        _VERSION = _read_manifest_version()
    return _VERSION


def _read_manifest_version() -> str:
    """`version` aus `manifest.json` lesen; unlesbar → `"0"`."""
    try:
        raw = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
        version = raw.get("version") if isinstance(raw, dict) else None
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        _LOGGER.warning("Health-O-Mat: manifest.json nicht lesbar — Cache-Buster '0'")
        return "0"
    return str(version) if version else "0"


def versioned_url(filename: str) -> str:
    """Card-/Panel-URL mit Cache-Buster `?v=<Integrationsversion>`."""
    return f"{URL_BASE}/{filename}?v={integration_version()}"


CARD_BASE_URL = f"{URL_BASE}/{CARD_FILENAME}"
CARD_URL = versioned_url(CARD_FILENAME)
LABS_CARD_BASE_URL = f"{URL_BASE}/{LABS_CARD_FILENAME}"
LABS_CARD_URL = versioned_url(LABS_CARD_FILENAME)


class _CardSpec(NamedTuple):
    """Eine auszuliefernde Custom-Card: Dedupe-Basis (ohne `?v=`) + versionierte URL."""

    base_url: str
    url: str


# Beide Cards teilen sich EINEN Registrierungsweg und EINEN prozessweiten Marker
# (bewusst eine feste Paar-Liste statt eines Plugin-Registry für genau zwei Dateien).
_CARDS: tuple[_CardSpec, ...] = (
    _CardSpec(CARD_BASE_URL, CARD_URL),
    _CardSpec(LABS_CARD_BASE_URL, LABS_CARD_URL),
)

# Marker im prozessweiten Shared-Bereich (`hass.data[DOMAIN]["shared"]`).
_STATIC_PATH_MARKER = "frontend_static_path"
_CARD_MARKER = "frontend_card_registered"

# Registrierungswege der Card (Wert des `_CARD_MARKER`).
_METHOD_LOVELACE = "lovelace"
_METHOD_EXTRA_JS = "extra_js"


def shared_data(hass: HomeAssistant) -> dict[str, Any]:
    """Prozessweiter Shared-Bereich der Integration (Marker-Ablage)."""
    return hass.data.setdefault(DOMAIN, {}).setdefault("shared", {})


async def async_setup_frontend(hass: HomeAssistant) -> None:
    """Registriert statischen Pfad + Card-Ressourcen genau EINMAL pro HA-Prozess.

    Wird von jedem Config-Entry-Setup aufgerufen; die Marker im Shared-Bereich
    machen wiederholte Aufrufe zu No-ops (keine Doppel-Registrierung).

    Die beiden Schritte haben SEHR unterschiedliche Kosten und sind deshalb
    getrennt aufrufbar (REQ-HOM-137):

    * `async_register_static_path` hängt nur eine Route in den aiohttp-Router —
      reine In-Memory-Arbeit, kein I/O. Sie MUSS im Setup-Pfad bleiben: das
      Panel wird im selben Setup registriert und verweist auf diese URL. Läuft
      die Registrierung im Hintergrund, gibt es ein Fenster, in dem die
      Sidebar das Panel bereits anbietet, die JS-Datei aber noch 404 liefert.
    * `async_register_card_resource` spricht den Lovelace-Ressourcen-Storage
      (ggf. `await resources.async_load()` = I/O) und ist der teure Teil —
      genau der läuft im Hintergrund.
    """
    shared = shared_data(hass)
    await _async_register_static_path(hass, shared)
    await _async_register_card_resource(hass, shared)


async def async_register_static_path(hass: HomeAssistant) -> None:
    """Nur der statische Pfad (billig, in-memory) — im Setup-Pfad aufrufen.

    Getrennt exportiert, weil das Panel-Setup von der ausgelieferten URL
    abhängt: die Route muss stehen, BEVOR die Sidebar das Panel anbietet.
    """
    await _async_register_static_path(hass, shared_data(hass))


async def async_register_card_resources(hass: HomeAssistant) -> None:
    """Nur die Card-Ressourcen (Lovelace-Storage, ggf. I/O) — Hintergrund."""
    await _async_register_card_resource(hass, shared_data(hass))


async def async_unregister_frontend(hass: HomeAssistant) -> None:
    """Rückbau beim Entladen des letzten Entries (defensiv, idempotent).

    Entfernt nur den Fallback (`add_extra_js_url`) — und nur, wenn dieser
    tatsächlich benutzt wurde. Der statische Pfad ist in HA nicht abmeldbar;
    eine als Lovelace-Ressource angelegte Card bleibt bewusst stehen, weil
    bestehende Dashboards sie referenzieren (Entfernen würde sie brechen).
    """
    shared = shared_data(hass)
    if shared.get(_CARD_MARKER) != _METHOD_EXTRA_JS:
        return
    if remove_extra_js_url is not None:
        for card in _CARDS:
            try:
                remove_extra_js_url(hass, card.url)
            except Exception:  # noqa: BLE001 - HA-internes Datenformat, nie unload-kritisch
                _LOGGER.debug("Health-O-Mat: Extra-JS-URL %s war nicht registriert", card.url)
    shared.pop(_CARD_MARKER, None)


async def _async_register_static_path(hass: HomeAssistant, shared: dict[str, Any]) -> None:
    """`www/` unter URL_BASE ausliefern (einmal pro Prozess, selbstheilend)."""
    if shared.get(_STATIC_PATH_MARKER) or StaticPathConfig is None:
        return
    www_dir = WWW_DIR
    if not www_dir.is_dir():
        # Kein Marker setzen: beim nächsten Entry-Setup erneut versuchen, sobald
        # das Verzeichnis (z. B. nach einem Sync ohne HA-Neustart) existiert.
        _LOGGER.warning(
            "Health-O-Mat: %s fehlt — die Custom-Card wird nicht ausgeliefert",
            www_dir,
        )
        return
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(URL_BASE, str(www_dir), cache_headers=True)]
        )
    except Exception:  # noqa: BLE001 - HTTP-Schicht variiert je HA-Version
        _LOGGER.exception(
            "Health-O-Mat: statischer Pfad %s konnte nicht registriert werden", URL_BASE
        )
        return
    shared[_STATIC_PATH_MARKER] = True


async def _async_register_card_resource(hass: HomeAssistant, shared: dict[str, Any]) -> None:
    """Alle Cards als Lovelace-Ressource anlegen, sonst `add_extra_js_url` als Fallback.

    Pro Card wird bevorzugt die Lovelace-Ressource angelegt; scheitert das (z. B.
    YAML-Modus), wird genau diese Card als Extra-JS-Modul geladen. Der Marker
    steht auf `_METHOD_EXTRA_JS`, sobald mindestens eine Card über den Fallback
    läuft — nur dann muss der Rückbau die Extra-JS-URLs wieder entfernen.
    """
    if shared.get(_CARD_MARKER):
        return
    method: str | None = _METHOD_LOVELACE
    for card in _CARDS:
        if await _async_register_lovelace_resource(hass, card.base_url, card.url):
            continue
        if _add_extra_js_url(hass, card.url):
            method = _METHOD_EXTRA_JS
        else:
            method = None
    if method is not None:
        shared[_CARD_MARKER] = method


async def _async_register_lovelace_resource(hass: HomeAssistant, base_url: str, url: str) -> bool:
    """Card in die Lovelace-Ressourcen eintragen. True = registriert/vorhanden.

    Nur im Storage-Modus möglich (YAML-Modus ist nicht schreibbar) — deshalb
    Duck-Typing auf `async_create_item` statt eines harten Imports interner
    Klassen: eine anders strukturierte Lovelace-Datenhaltung führt so zu
    `False` (und damit zum Fallback) statt zu einem Import-/Attributfehler.
    """
    try:
        from homeassistant.components.lovelace.const import LOVELACE_DATA
    except ImportError:  # pragma: no cover - Lovelace ist HA-Kernbestandteil
        return False

    resources = getattr(hass.data.get(LOVELACE_DATA), "resources", None)
    if resources is None or not hasattr(resources, "async_create_item"):
        return False
    try:
        if not getattr(resources, "loaded", True):
            await resources.async_load()
            resources.loaded = True
        items = resources.async_items() or []
        existing = next((item for item in items if _is_card_resource(item, base_url)), None)
        if existing is not None:
            # Dedupe: bereits vorhanden (auch durch HACS-Plugin). Bestands-
            # Ressourcen ohne aktuellen Cache-Buster (`?v=…`) werden auf die
            # versionierte URL nachgezogen, sonst bliebe alter JS-Cache bei
            # Upgrades hängen (die Dedupe matcht bewusst ohne Query-Teil).
            await _async_refresh_card_resource_url(resources, existing, url)
            return True
        await resources.async_create_item({"res_type": "module", "url": url})
    except Exception:  # noqa: BLE001 - Lovelace/Dashboard-Storage ist optional
        _LOGGER.exception("Health-O-Mat: Lovelace-Ressource %s nicht anlegbar", url)
        return False
    return True


async def _async_refresh_card_resource_url(resources: Any, item: Any, url: str) -> None:
    """Bestehende Card-Ressource auf die aktuelle versionierte URL aktualisieren.

    Defensiv: fehlt `async_update_item`/`id` oder schlägt das Update fehl, bleibt
    die vorhandene Ressource unverändert (nie unload-/setup-kritisch).
    """
    if item.get("url") == url:
        return
    update = getattr(resources, "async_update_item", None)
    item_id = item.get("id")
    if update is None or item_id is None:
        return
    try:
        await update(item_id, {"url": url})
    except Exception:  # noqa: BLE001 - Ressourcen-Storage variiert je HA-Version
        _LOGGER.debug("Health-O-Mat: Lovelace-Ressource %s nicht aktualisierbar", item_id)


def _is_card_resource(item: Any, base_url: str) -> bool:
    """True, wenn ein Lovelace-Ressourcen-Eintrag die Card unter `base_url` ist.

    Der Query-Teil (`?v=…`) wird vor dem Vergleich abgeschnitten — dadurch sind
    die unversionierte und die versionierte URL dieselbe Card (Dedupe bleibt intakt).
    """
    if not isinstance(item, dict):
        return False
    url = item.get("url")
    if not isinstance(url, str):
        return False
    return url.split("?", 1)[0].rstrip("/") == base_url


def _add_extra_js_url(hass: HomeAssistant, url: str) -> bool:
    """Fallback: Card als Extra-JS-Modul laden (nur wenn Frontend geladen ist)."""
    if add_extra_js_url is None:
        return False
    try:
        add_extra_js_url(hass, url)
    except Exception:  # noqa: BLE001 - Frontend nicht (oder anders) initialisiert
        _LOGGER.warning(
            "Health-O-Mat: Custom-Card %s konnte nicht als Extra-JS registriert werden", url
        )
        return False
    return True
