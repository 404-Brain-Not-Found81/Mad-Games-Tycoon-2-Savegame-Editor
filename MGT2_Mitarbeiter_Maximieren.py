#!/usr/bin/env python3
"""Mad Games Tycoon 2: Mitarbeiterfaehigkeiten im Spielstand maximieren.

Verwendet ausschliesslich die Python-Standardbibliothek. Die Datei wird nicht
als Ganzes per JSON eingelesen, weil manche Spielstaende nicht standardkonforme
Escape-Sequenzen in den unveraenderten Spieltexten enthalten.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except (ImportError, OSError):
    # Reine Dateipruefungen/Tests sind auch ohne grafische Laufzeit moeglich.
    tk = None
    messagebox = None
    ttk = None


SKILLS = (
    "Spieldesign",
    "Programmierung",
    "Grafikdesign",
    "Musik & Sound",
    "Marketing & Support",
    "Spieletests",
    "Hardware & Technik",
    "Forschung",
)

# Sowohl im geprueften aktuellen Save (24 Float-Werte/Mitarbeiter) als auch
# in aelteren dokumentierten Saves (30) liegen die acht Skills auf 4..11.
SUPPORTED_FLOAT_STRIDES = (24, 30)
SKILL_START = 4
MINIMUM_TARGET = Decimal("100")
MAXIMUM_MANUAL_TARGET = Decimal("1000000")


class SavegameError(Exception):
    """Sicherer Abbruch bei einer unklaren Savegame-Struktur."""


@dataclass(frozen=True)
class Savegame:
    original: bytes
    names: tuple[str, ...]
    values: tuple[bytes, ...]
    float_stride: int
    array_start: int
    array_end: int
    automatic_target: Decimal

    @property
    def count(self) -> int:
        return len(self.names)


@dataclass(frozen=True)
class EmployeeResult:
    number: int
    name: str
    changes: tuple[str, ...]


@dataclass(frozen=True)
class SaveResult:
    backup: Path
    employees: tuple[EmployeeResult, ...]
    changed_employees: int
    changed_skills: int
    file_replaced: bool
    target: Decimal


@dataclass(frozen=True)
class ScreenEntry:
    """Ein eindeutig als Handheld-Bildschirm erkannter Hardwareeintrag."""

    hardware_index: int
    name: str
    tech_level: int
    year: int
    month: int
    unlocked: bool
    available: bool


@dataclass(frozen=True)
class ScreenSavegame:
    original: bytes
    flag_tokens: tuple[bytes, ...]
    array_start: int
    array_end: int
    year_tokens: tuple[bytes, ...]
    year_start: int
    year_end: int
    month_tokens: tuple[bytes, ...]
    month_start: int
    month_end: int
    game_year: int
    game_month: int
    screens: tuple[ScreenEntry, ...]

    @property
    def current_level(self) -> int:
        """Laengste im Save bereits freigegebene Folge ab Stufe 1."""
        level = 0
        for screen in self.screens:
            if not screen.available:
                break
            level += 1
        return level


@dataclass(frozen=True)
class ScreenSaveResult:
    backup: Path
    changed_screens: int
    target_level: int
    file_replaced: bool


@dataclass(frozen=True)
class FeatureEntry:
    feature_index: int
    name: str
    year: int
    month: int
    prerequisite: int | None
    unlocked: bool
    available: bool


@dataclass(frozen=True)
class FeatureSavegame:
    original: bytes
    flag_tokens: tuple[bytes, ...]
    flag_start: int
    flag_end: int
    year_tokens: tuple[bytes, ...]
    year_start: int
    year_end: int
    month_tokens: tuple[bytes, ...]
    month_start: int
    month_end: int
    game_year: int
    game_month: int
    features: tuple[FeatureEntry, ...]


@dataclass(frozen=True)
class FeatureSaveResult:
    backup: Path | None
    unlocked_names: tuple[str, ...]
    file_replaced: bool


def _typed_array_span(data: bytes, key: str) -> tuple[int, int]:
    """Findet das Wertearray genau eines benannten Savegame-Abschnitts."""
    pattern = re.compile(
        rb'"' + re.escape(key.encode("ascii"))
        + rb'"\s*:\s*\{\s*"__type"\s*:\s*"[^"]+"\s*,\s*"value"\s*:\s*\['
    )
    matches = list(pattern.finditer(data))
    if len(matches) != 1:
        raise SavegameError(
            f"Abschnitt '{key}' fehlt oder ist mehrfach vorhanden. "
            "Der Spielstand wurde nicht veraendert."
        )

    start = matches[0].end()
    inside_string = False
    escaped = False
    for position in range(start, len(data)):
        symbol = data[position]
        if inside_string:
            if escaped:
                escaped = False
            elif symbol == ord("\\"):
                escaped = True
            elif symbol == ord('"'):
                inside_string = False
        elif symbol == ord('"'):
            inside_string = True
        elif symbol == ord("]"):
            return start, position

    raise SavegameError(f"Unvollstaendiges Wertearray: {key}.")


def _employee_count(data: bytes) -> int:
    pattern = re.compile(
        rb'"anzCharacter"\s*:\s*\{\s*"__type"\s*:\s*"System.Int32"'
        rb'\s*,\s*"value"\s*:\s*(\d+)\s*\}'
    )
    matches = list(pattern.finditer(data))
    if len(matches) != 1:
        raise SavegameError("'anzCharacter' fehlt oder ist nicht eindeutig.")
    return int(matches[0].group(1))


def _decimal(raw: bytes, field_name: str) -> Decimal:
    try:
        value = Decimal(raw.strip().decode("ascii"))
    except (UnicodeDecodeError, InvalidOperation) as exc:
        raise SavegameError(f"Ungueltiger Zahlenwert bei {field_name}.") from exc
    if not value.is_finite():
        raise SavegameError(f"Nicht-endlicher Zahlenwert bei {field_name}.")
    return value


def _market_skill_maximum(original: bytes) -> Decimal:
    """Optional: bereits vorhandene hoehere Mod-Skills am Arbeitsmarkt erkennen."""
    marker = re.search(
        rb'"anzArbeitsmarkt"\s*:\s*\{\s*"__type"\s*:\s*"System.Int32"'
        rb'\s*,\s*"value"\s*:\s*(\d+)\s*\}', original
    )
    if marker is None:
        return MINIMUM_TARGET
    count = int(marker.group(1))
    if count == 0:
        return MINIMUM_TARGET
    try:
        start, end = _typed_array_span(original, "arbeitsmarkt_F")
        tokens = original[start:end].strip().split(b",")
        if len(tokens) != count * len(SKILLS):
            return MINIMUM_TARGET
        highest = MINIMUM_TARGET
        for token in tokens:
            value = _decimal(token, "Arbeitsmarkt-Skill")
            if value > highest:
                highest = value
        return highest
    except SavegameError:
        # Aeltere Spielstaende koennen ein anderes Arbeitsmarktformat besitzen.
        # Das beeintraechtigt die Bearbeitung der Mitarbeiter nicht.
        return MINIMUM_TARGET


def _read_savegame(path: Path) -> Savegame:
    try:
        original = path.read_bytes()
    except OSError as exc:
        raise SavegameError(f"Spielstand kann nicht gelesen werden: {exc}") from exc

    count = _employee_count(original)
    name_start, name_end = _typed_array_span(original, "characters_S")
    try:
        names = json.loads(b"[" + original[name_start:name_end] + b"]")
    except (ValueError, UnicodeDecodeError) as exc:
        raise SavegameError("Mitarbeiternamen koennen nicht gelesen werden.") from exc

    if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        raise SavegameError("Die Liste der Mitarbeiternamen ist ungueltig.")
    if count != len(names):
        raise SavegameError(
            f"Mitarbeiterzaehlung widerspruechlich: anzCharacter={count}, "
            f"Namen={len(names)}. Keine Aenderung."
        )

    float_start, float_end = _typed_array_span(original, "characters_F")
    array_text = original[float_start:float_end].strip()
    values = tuple(array_text.split(b",")) if array_text else ()

    if count == 0:
        if values:
            raise SavegameError("Keine Mitarbeiter, aber unerwartete Faehigkeitswerte.")
        return Savegame(original, (), (), 24, float_start, float_end, MINIMUM_TARGET)

    if len(values) % count:
        raise SavegameError(
            f"Faehigkeitsarray enthaelt {len(values)} Werte fuer {count} Mitarbeiter."
        )
    stride = len(values) // count
    if stride not in SUPPORTED_FLOAT_STRIDES:
        raise SavegameError(
            f"Unbekanntes Speicherformat ({stride} Float-Felder pro Mitarbeiter). "
            "Aus Sicherheitsgruenden wird nichts veraendert."
        )

    highest = _market_skill_maximum(original)
    for employee in range(count):
        for skill in range(len(SKILLS)):
            position = employee * stride + SKILL_START + skill
            value = _decimal(values[position], f"Mitarbeiter {employee + 1}, {SKILLS[skill]}")
            if value > highest:
                highest = value

    return Savegame(
        original,
        tuple(names),
        values,
        stride,
        float_start,
        float_end,
        highest,
    )


def _format_decimal(value: Decimal) -> str:
    formatted = format(value, "f")
    return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted


def _prepare_changes(save: Savegame, target: Decimal) -> tuple[bytes, tuple[EmployeeResult, ...], int, int]:
    values = list(save.values)
    results: list[EmployeeResult] = []
    changed_employees = 0
    changed_skills = 0

    for employee, name in enumerate(save.names):
        updates: list[str] = []
        for skill, label in enumerate(SKILLS):
            position = employee * save.float_stride + SKILL_START + skill
            old = _decimal(values[position], f"Mitarbeiter {employee + 1}, {label}")
            if old < target:
                values[position] = _format_decimal(target).encode("ascii")
                updates.append(f"{label}: {_format_decimal(old)} → {_format_decimal(target)}")
                changed_skills += 1
        if updates:
            changed_employees += 1
        results.append(EmployeeResult(employee + 1, name, tuple(updates)))

    if changed_skills == 0:
        return save.original, tuple(results), changed_employees, changed_skills

    # Nur das characters_F-Array wird neu zusammengesetzt. Rest: Byte fuer Byte identisch.
    new_data = (
        save.original[:save.array_start]
        + b",".join(values)
        + save.original[save.array_end:]
    )
    return new_data, tuple(results), changed_employees, changed_skills


def _new_backup_path(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = path.with_name(f"{path.name}.{stamp}.bak")
    if backup.exists():
        raise SavegameError("Backup-Dateiname bereits vorhanden. Bitte erneut versuchen.")
    return backup


def _save_changes(path: Path, target: Decimal) -> SaveResult:
    # Jedes Mal neu von der Festplatte lesen; kein Cache, keine Datenbank.
    save = _read_savegame(path)
    modified, employees, changed_employees, changed_skills = _prepare_changes(save, target)
    backup_path = _new_backup_path(path)

    # Ein Backup enthaelt exakt die gerade gelesenen Originalbytes.
    try:
        with backup_path.open("xb") as stream:
            stream.write(save.original)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        raise SavegameError(f"Backup konnte nicht erstellt werden: {exc}") from exc

    if modified == save.original:
        return SaveResult(backup_path, employees, changed_employees, changed_skills, False, target)

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{path.stem}_", suffix=".tmp",
            dir=path.parent, delete=False
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(modified)
            stream.flush()
            os.fsync(stream.fileno())

        # Verhindert das Ueberschreiben einer zwischenzeitlich neu gespeicherten Datei.
        if path.read_bytes() != save.original:
            raise SavegameError(
                "Der Spielstand wurde waehrend der Bearbeitung veraendert. "
                "Original bleibt erhalten; das Backup wurde erstellt."
            )
        os.replace(temporary_path, path)
    except (OSError, SavegameError) as exc:
        if isinstance(exc, SavegameError):
            raise
        raise SavegameError(
            f"Original konnte nicht ueberschrieben werden: {exc}. "
            f"Backup: {backup_path.name}"
        ) from exc
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass

    return SaveResult(backup_path, employees, changed_employees, changed_skills, True, target)


def _screen_array(original: bytes, key: str) -> list:
    """Liest nur ein Hardware-Teilarray, niemals den gesamten Save als JSON."""
    start, end = _typed_array_span(original, key)
    try:
        values = json.loads(b"[" + original[start:end] + b"]")
    except (ValueError, UnicodeDecodeError) as exc:
        raise SavegameError(f"Hardwaredaten '{key}' sind nicht lesbar.") from exc
    if not isinstance(values, list):
        raise SavegameError(f"Ungueltiges Hardwarearray: {key}.")
    return values


def _read_screen_savegame(path: Path) -> ScreenSavegame:
    try:
        original = path.read_bytes()
    except OSError as exc:
        raise SavegameError(f"Spielstand kann nicht gelesen werden: {exc}") from exc

    metadata = {
        key: _screen_array(original, key)
        for key in (
            "hardware_TYP", "hardware_ONLYHANDHELD", "hardware_NAME_GE",
            "hardware_NAME_EN", "hardware_TECH", "hardware_DATE_YEAR",
            "hardware_DATE_MONTH",
        )
    }
    # In diesem Savegame-Format stehen Spieljahr und Spielmonat in globals_int[3:5].
    game_time = _screen_array(original, "globals_int")
    if (len(game_time) < 5 or type(game_time[3]) is not int
            or type(game_time[4]) is not int
            or not (1976 <= game_time[3] <= 2200)
            or not (1 <= game_time[4] <= 12)):
        raise SavegameError("Spieljahr und Spielmonat nicht sicher erkennbar.")
    game_year, game_month = game_time[3:5]

    start, end = _typed_array_span(original, "hardware_UNLOCK")
    flag_tokens = tuple(original[start:end].split(b","))
    if not flag_tokens or any(token.strip() not in (b"true", b"false") for token in flag_tokens):
        raise SavegameError("Die Hardware-Freischaltflags haben ein unbekanntes Format.")
    count = len(flag_tokens)
    if any(len(values) != count for values in metadata.values()):
        raise SavegameError("Die Hardwarearrays haben unterschiedliche Laengen. Keine Aenderung.")

    year_start, year_end = _typed_array_span(original, "hardware_DATE_YEAR")
    month_start, month_end = _typed_array_span(original, "hardware_DATE_MONTH")
    year_tokens = tuple(original[year_start:year_end].split(b","))
    month_tokens = tuple(original[month_start:month_end].split(b","))
    if (len(year_tokens) != count or len(month_tokens) != count
            or any(not re.fullmatch(rb"\s*-?\d+\s*", token)
                   for token in (*year_tokens, *month_tokens))):
        raise SavegameError("Die Datumsfelder der Hardware haben ein unbekanntes Format.")

    screens = []
    for index in range(count):
        hardware_type = metadata["hardware_TYP"][index]
        handheld = metadata["hardware_ONLYHANDHELD"][index]
        german = metadata["hardware_NAME_GE"][index]
        english = metadata["hardware_NAME_EN"][index]
        tech = metadata["hardware_TECH"][index]
        year = metadata["hardware_DATE_YEAR"][index]
        month = metadata["hardware_DATE_MONTH"][index]

        if (type(hardware_type) is not int or type(handheld) is not bool
                or not isinstance(german, str) or not isinstance(english, str)
                or type(tech) is not int or type(year) is not int
                or type(month) is not int):
            raise SavegameError("Unbekannte Hardware-Metadaten. Keine Aenderung.")
        if hardware_type != 9 or not handheld:
            continue
        if "bildschirm" not in german.casefold() and "screen" not in english.casefold():
            raise SavegameError(
                f"Handheld-Hardwaretyp 9 ist kein erkennbarer Bildschirm (Index {index})."
            )
        if not (1 <= month <= 12):
            raise SavegameError(f"Ungueltiger Erscheinungsmonat bei Bildschirm {index}.")
        unlocked = flag_tokens[index].strip() == b"true"
        screens.append(ScreenEntry(index, german, tech, year, month, unlocked,
                                   unlocked and (year, month) <= (game_year, game_month)))

    if not screens:
        raise SavegameError("Keine eindeutig erkennbaren Handheld-Bildschirme gefunden.")
    # Editierte Freigabedaten koennen identisch oder frueher als die Originaldaten sein.
    # Die Technologie-Stufen muessen weiterhin aufsteigend angeordnet sein.
    if any(b.tech_level < a.tech_level
           for a, b in zip(screens, screens[1:])):
        raise SavegameError("Bildschirmgenerationen sind nicht nach Technologie sortiert.")
    return ScreenSavegame(original, flag_tokens, start, end,
                          year_tokens, year_start, year_end,
                          month_tokens, month_start, month_end,
                          game_year, game_month, tuple(screens))


def _replace_int_token(raw: bytes, value: int) -> bytes:
    match = re.fullmatch(rb"(\s*)-?\d+(\s*)", raw)
    if match is None:
        raise SavegameError("Hardware-Datumsfeld hat ein unbekanntes Format.")
    return match.group(1) + str(value).encode("ascii") + match.group(2)


def _prepare_screen_unlocks(save: ScreenSavegame, target_level: int) -> tuple[bytes, int]:
    """Setzt Freischaltflags und macht gewaehlte Buttons zeitlich verfuegbar."""
    if not 1 <= target_level <= len(save.screens):
        raise SavegameError("Die gewaehlte Bildschirmstufe existiert nicht im Savegame.")
    tokens = list(save.flag_tokens)
    years = list(save.year_tokens)
    months = list(save.month_tokens)
    changed = 0
    # Auf das Erscheinungsdatum des ersten Bildschirms vorziehen. So wird
    # auch bei einem Spielstart im Jahr 1976 keine Zukunftssperre aktiv.
    earliest_year, earliest_month = min((item.year, item.month) for item in save.screens)
    if (earliest_year, earliest_month) > (save.game_year, save.game_month):
        raise SavegameError("Selbst die erste Bildschirmgeneration liegt in der Zukunft.")
    for screen in save.screens[:target_level]:
        if screen.available:
            continue
        if not screen.unlocked:
            original_token = tokens[screen.hardware_index]
            match = re.fullmatch(rb"(\s*)false(\s*)", original_token)
            if match is None:
                raise SavegameError("Unerwarteter Wert eines Bildschirm-Freischaltflags.")
            tokens[screen.hardware_index] = match.group(1) + b"true" + match.group(2)
        if (screen.year, screen.month) > (save.game_year, save.game_month):
            years[screen.hardware_index] = _replace_int_token(
                years[screen.hardware_index], earliest_year)
            months[screen.hardware_index] = _replace_int_token(
                months[screen.hardware_index], earliest_month)
        changed += 1
    if not changed:
        return save.original, 0

    # Mehrere nicht benachbarte Teilarrays von hinten nach vorne ersetzen.
    # Alle sonstigen Bytes bleiben unveraendert, auch characters_F.
    replacements = (
        (save.array_start, save.array_end, b",".join(tokens)),
        (save.year_start, save.year_end, b",".join(years)),
        (save.month_start, save.month_end, b",".join(months)),
    )
    modified = save.original
    for start, end, replacement in sorted(replacements, reverse=True):
        modified = modified[:start] + replacement + modified[end:]
    return modified, changed


def _save_screen_unlocks(path: Path, target_level: int) -> ScreenSaveResult:
    """Eigenstaendiger Schreibweg: Mitarbeiter-Bearbeitung bleibt unveraendert."""
    save = _read_screen_savegame(path)  # Bei jedem Klick frisch von der Platte lesen.
    modified, changed = _prepare_screen_unlocks(save, target_level)
    backup_path = _new_backup_path(path)
    try:
        with backup_path.open("xb") as stream:
            stream.write(save.original)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        raise SavegameError(f"Backup konnte nicht erstellt werden: {exc}") from exc

    if not changed:
        return ScreenSaveResult(backup_path, 0, target_level, False)

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{path.stem}_", suffix=".tmp",
            dir=path.parent, delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(modified)
            stream.flush()
            os.fsync(stream.fileno())
        if path.read_bytes() != save.original:
            raise SavegameError(
                "Spielstand wurde waehrend der Bearbeitung geaendert. "
                "Original bleibt erhalten; Backup wurde erstellt."
            )
        os.replace(temporary_path, path)
    except (OSError, SavegameError) as exc:
        if isinstance(exc, SavegameError):
            raise
        raise SavegameError(f"Speichern fehlgeschlagen: {exc}. Backup: {backup_path.name}") from exc
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass

    return ScreenSaveResult(backup_path, changed, target_level, True)


def _read_feature_savegame(path: Path) -> FeatureSavegame:
    """Liest die Gameplay-Features und ihre Freigabedaten direkt aus dem Save."""
    try:
        original = path.read_bytes()
    except OSError as exc:
        raise SavegameError(f"Spielstand kann nicht gelesen werden: {exc}") from exc

    names = _screen_array(original, "gameplayFeatures_NAME_GE")
    prerequisites = _screen_array(original, "gameplayFeatures_NEED_GAMEPLAY_FEATURE")
    time_values = _screen_array(original, "globals_int")
    if (len(time_values) < 5 or type(time_values[3]) is not int
            or type(time_values[4]) is not int
            or not (1976 <= time_values[3] <= 2200)
            or not (1 <= time_values[4] <= 12)):
        raise SavegameError("Spieljahr und Spielmonat nicht sicher erkennbar.")
    game_year, game_month = time_values[3:5]

    flag_start, flag_end = _typed_array_span(original, "gameplayFeatures_UNLOCK")
    year_start, year_end = _typed_array_span(original, "gameplayFeatures_DATE_YEAR")
    month_start, month_end = _typed_array_span(original, "gameplayFeatures_DATE_MONTH")
    flag_tokens = tuple(original[flag_start:flag_end].split(b","))
    year_tokens = tuple(original[year_start:year_end].split(b","))
    month_tokens = tuple(original[month_start:month_end].split(b","))
    count = len(names)
    if (not count or len(flag_tokens) != count or len(year_tokens) != count
            or len(month_tokens) != count or len(prerequisites) != count):
        raise SavegameError("Gameplay-Feature-Arrays sind unvollstaendig oder unterschiedlich lang.")
    if (any(token.strip() not in (b"true", b"false") for token in flag_tokens)
            or any(re.fullmatch(rb"\s*-?\d+\s*", token) is None
                   for token in (*year_tokens, *month_tokens))):
        raise SavegameError("Gameplay-Feature-Freigaben haben ein unbekanntes Format.")

    features = []
    for index, name in enumerate(names):
        year = int(year_tokens[index].strip())
        month = int(month_tokens[index].strip())
        prerequisite = prerequisites[index]
        if (not isinstance(name, str) or not name.strip()
                or not (1976 <= year <= 2200) or not (1 <= month <= 12)
                or type(prerequisite) is not int
                or prerequisite != -1 and not (0 <= prerequisite < count)
                or prerequisite == index):
            raise SavegameError(f"Unbekannte Gameplay-Feature-Daten bei Eintrag {index + 1}.")
        unlocked = flag_tokens[index].strip() == b"true"
        features.append(FeatureEntry(
            index, name, year, month,
            prerequisite if prerequisite != -1 else None,
            unlocked, unlocked and (year, month) <= (game_year, game_month),
        ))

    return FeatureSavegame(
        original, flag_tokens, flag_start, flag_end,
        year_tokens, year_start, year_end,
        month_tokens, month_start, month_end,
        game_year, game_month, tuple(features),
    )


def _required_feature_indices(save: FeatureSavegame, index: int) -> tuple[int, ...]:
    """Ermittelt Vorstufen ohne Datenbank, Cache oder vorberechneten Index."""
    if not 0 <= index < len(save.features):
        raise SavegameError("Das gewaehlte Feature existiert nicht im Spielstand.")
    required: list[int] = []
    visiting: set[int] = set()
    current: int | None = index
    while current is not None:
        if current in visiting:
            raise SavegameError("Zyklische Feature-Voraussetzungen im Spielstand.")
        visiting.add(current)
        required.append(current)
        current = save.features[current].prerequisite
    required.reverse()
    return tuple(required)


def _prepare_feature_unlocks(
    save: FeatureSavegame, index: int
) -> tuple[bytes, tuple[str, ...]]:
    required = _required_feature_indices(save, index)
    flags = list(save.flag_tokens)
    years = list(save.year_tokens)
    months = list(save.month_tokens)
    unlocked_names: list[str] = []

    for required_index in required:
        entry = save.features[required_index]
        if entry.available:
            continue
        if not entry.unlocked:
            match = re.fullmatch(rb"(\s*)false(\s*)", flags[required_index])
            if match is None:
                raise SavegameError("Unbekanntes Feature-Freischaltflag.")
            flags[required_index] = match.group(1) + b"true" + match.group(2)
        if (entry.year, entry.month) > (save.game_year, save.game_month):
            # Spielinterne Freigabe sofort, ohne andere Forschung zu veraendern.
            years[required_index] = _replace_int_token(years[required_index], save.game_year)
            months[required_index] = _replace_int_token(months[required_index], save.game_month)
        unlocked_names.append(entry.name)

    if not unlocked_names:
        return save.original, ()

    modified = save.original
    replacements = (
        (save.flag_start, save.flag_end, b",".join(flags)),
        (save.year_start, save.year_end, b",".join(years)),
        (save.month_start, save.month_end, b",".join(months)),
    )
    for start, end, replacement in sorted(replacements, reverse=True):
        modified = modified[:start] + replacement + modified[end:]
    return modified, tuple(unlocked_names)


def _save_feature_unlock(path: Path, index: int) -> FeatureSaveResult:
    save = _read_feature_savegame(path)  # Jeden Klick aus dem aktuellen Save berechnen.
    modified, unlocked_names = _prepare_feature_unlocks(save, index)
    if not unlocked_names:
        return FeatureSaveResult(None, (), False)

    backup_path = _new_backup_path(path)
    try:
        with backup_path.open("xb") as stream:
            stream.write(save.original)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        raise SavegameError(f"Backup konnte nicht erstellt werden: {exc}") from exc

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{path.stem}_", suffix=".tmp",
            dir=path.parent, delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(modified)
            stream.flush()
            os.fsync(stream.fileno())
        if path.read_bytes() != save.original:
            raise SavegameError(
                "Spielstand wurde waehrend der Bearbeitung geaendert. "
                "Original bleibt erhalten; Backup wurde erstellt."
            )
        os.replace(temporary_path, path)
    except (OSError, SavegameError) as exc:
        if isinstance(exc, SavegameError):
            raise
        raise SavegameError(f"Speichern fehlgeschlagen: {exc}. Backup: {backup_path.name}") from exc
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass

    return FeatureSaveResult(backup_path, unlocked_names, True)


class ScreenUnlockTab:
    """Separates Tab fuer eine stufenweise oder komplette Bildschirmfreischaltung."""

    def __init__(self, notebook: ttk.Notebook, directory: Path) -> None:
        self.notebook = notebook
        self.directory = directory
        self.selected = tk.StringVar()
        self.summary = tk.StringVar(value="Bitte einen Spielstand auswaehlen.")
        self.status = tk.StringVar(value="Spiel vor jeder Bearbeitung vollstaendig beenden.")
        self._save: ScreenSavegame | None = None

        container = ttk.Frame(notebook, padding=16)
        notebook.add(container, text="Handheld-Bildschirme")
        ttk.Label(container, text="Mad Games Tycoon 2 | Handheld-Bildschirme freischalten",
                  style="Main.TLabel").pack(anchor="w")

        file_line = ttk.Frame(container)
        file_line.pack(fill="x", pady=(14, 9))
        ttk.Label(file_line, text="Spielstand:").pack(side="left")
        self.selector = ttk.Combobox(file_line, textvariable=self.selected, state="readonly", width=45)
        self.selector.pack(side="left", padx=(10, 9), fill="x", expand=True)
        self.selector.bind("<<ComboboxSelected>>", self._select_save)
        ttk.Button(file_line, text="Dateien aktualisieren", command=self.refresh).pack(side="left")

        ttk.Label(container, textvariable=self.summary, style="Main.TLabel").pack(
            anchor="w", pady=(8, 12)
        )
        ttk.Label(container,
                  text="'Nächste Stufe' gibt pro Klick genau einen weiteren Bildschirm-Button frei. "
                       "'Alle Stufen' gibt alle verbleibenden Bildschirm-Buttons auf einmal frei.",
                  wraplength=1120, foreground="#555555").pack(anchor="w", pady=(0, 12))

        controls = ttk.Frame(container)
        controls.pack(fill="x", pady=(0, 12))
        self.next_button = ttk.Button(controls, text="NÄCHSTE STUFE FREISCHALTEN",
                                      command=self.unlock_next, state="disabled")
        self.next_button.pack(side="left", padx=(0, 10))
        self.max_button = ttk.Button(controls, text="ALLE STUFEN FREISCHALTEN",
                                     command=self.unlock_all, state="disabled")
        self.max_button.pack(side="left")

        ttk.Separator(container, orient="horizontal").pack(fill="x", pady=(0, 10))
        ttk.Label(container, text="Stufen im ausgewählten Savegame",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        table_frame = ttk.Frame(container)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(table_frame,
                                  columns=("stage", "name", "tech", "date", "state"),
                                  show="headings", selectmode="browse", style="Data.Treeview")
        for column, label, width in (
            ("stage", "Stufe", 80), ("name", "Bildschirm", 450),
            ("tech", "Technologie", 120), ("date", "Spieljahr", 120),
            ("state", "Freischaltung", 170),
        ):
            self.table.heading(column, text=label)
            self.table.column(column, width=width, stretch=column == "name",
                              anchor="center" if column != "name" else "w")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.tag_configure("unlocked", foreground="#21733b")
        self.table.tag_configure("locked", foreground="#666666")

        ttk.Label(container,
                  text="Es werden nur die Bildschirmwerte in hardware_UNLOCK sowie bei Bedarf "
                       "deren hardware_DATE_YEAR und hardware_DATE_MONTH geändert. "
                       "Mitarbeiter, andere Hardware und Forschungswerte bleiben unberührt.",
                  wraplength=1120, foreground="#555555").pack(anchor="w", pady=(10, 7))
        ttk.Separator(container, orient="horizontal").pack(fill="x", pady=(0, 8))
        ttk.Label(container, textvariable=self.status, wraplength=1120).pack(anchor="w")
        self.refresh()

    def _save_paths(self) -> list[Path]:
        return sorted((entry for entry in self.directory.iterdir()
                       if entry.is_file() and entry.name.lower().startswith("savegame")
                       and entry.suffix.lower() in (".sav", ".txt")),
                      key=lambda entry: entry.name.casefold())

    def _selected_path(self) -> Path:
        filename = self.selected.get()
        if not filename or Path(filename).name != filename:
            raise SavegameError("Kein gueltiger Spielstand ausgewaehlt.")
        path = self.directory / filename
        if path not in self._save_paths():
            raise SavegameError("Ausgewaehlter Spielstand befindet sich nicht im Tool-Ordner.")
        return path

    def refresh(self) -> None:
        try:
            filenames = [path.name for path in self._save_paths()]
        except OSError as exc:
            messagebox.showerror("Dateifehler", str(exc), parent=self.notebook.winfo_toplevel())
            return
        previous = self.selected.get()
        self.selector.configure(values=filenames)
        self.selected.set(previous if previous in filenames else (filenames[0] if filenames else ""))
        self._select_save()

    def _select_save(self, _event: object = None) -> None:
        self._save = None
        self.next_button.configure(state="disabled")
        self.max_button.configure(state="disabled")
        rows = self.table.get_children()
        if rows:
            self.table.delete(*rows)
        if not self.selected.get():
            self.summary.set("Keine savegame*.sav / savegame*.txt im Tool-Ordner gefunden.")
            return
        try:
            save = _read_screen_savegame(self._selected_path())
        except SavegameError as exc:
            self.summary.set("Bildschirmdaten konnten nicht zugeordnet werden.")
            self.status.set(str(exc))
            return
        self._save = save
        count = len(save.screens)
        unlocked_count = sum(screen.available for screen in save.screens)
        self.summary.set(
            f"{self.selected.get()} | Aktuelle durchgehende Stufe: {save.current_level}/{count} "
            f"| Für Entwicklung freigegeben: {unlocked_count}/{count} "
            f"| Spielzeit: {save.game_month:02d}/{save.game_year}"
        )
        for stage, screen in enumerate(save.screens, 1):
            state = ("Freigegeben" if screen.available else
                     "Datumsgrenze" if screen.unlocked else "Gesperrt")
            self.table.insert("", "end", values=(
                stage, screen.name, screen.tech_level, f"{screen.month:02d}/{screen.year}",
                state,
            ), tags=("unlocked" if screen.available else "locked",))
        if save.current_level < count:
            self.next_button.configure(state="normal")
        if unlocked_count < count:
            self.max_button.configure(state="normal")
        self.status.set("Bereit. Vor jeder Aenderung Spiel schliessen; .bak-Backup ist automatisch.")

    def unlock_next(self) -> None:
        if self._save is not None and self._save.current_level < len(self._save.screens):
            self._unlock(self._save.current_level + 1)

    def unlock_all(self) -> None:
        if self._save is not None:
            self._unlock(len(self._save.screens))

    def _unlock(self, target_level: int) -> None:
        try:
            path = self._selected_path()
            # Neu laden, damit keine eventuell zwischenzeitlich geaenderten Werte genutzt werden.
            current = _read_screen_savegame(path)
            if not 1 <= target_level <= len(current.screens):
                raise SavegameError("Die gewaehlte Stufe ist nicht vorhanden.")
            changes = sum(not entry.available for entry in current.screens[:target_level])
        except SavegameError as exc:
            messagebox.showerror("Savegame-Fehler", str(exc), parent=self.notebook.winfo_toplevel())
            self._select_save()
            return
        if not messagebox.askyesno(
            "Bildschirmstufen freischalten",
            f"Ist Mad Games Tycoon 2 vollstaendig geschlossen?\n\n"
            f"Ziel: Stufe {target_level} von {len(current.screens)} – "
            f"{current.screens[target_level - 1].name}\n"
            f"Neu freigegebene Entwicklungs-Buttons: {changes}\n"
            "Bereits freigeschaltete Stufen bleiben unveraendert.\n"
            "Es werden Bildschirm-Freischaltflags und ggf. deren Freigabedaten "
            "angepasst. Ein .bak-Backup wird erstellt.",
            parent=self.notebook.winfo_toplevel(),
        ):
            return

        self.status.set("Backup und Bildschirm-Freischaltung laufen …")
        self.notebook.update_idletasks()
        try:
            result = _save_screen_unlocks(path, target_level)
            verified = _read_screen_savegame(path)
            if not all(screen.available for screen in verified.screens[:target_level]):
                raise SavegameError("Nachkontrolle fehlgeschlagen: Entwicklungs-Button noch gesperrt.")
        except (OSError, SavegameError) as exc:
            self.status.set(f"Fehler: {exc}")
            messagebox.showerror("Bearbeitung fehlgeschlagen", str(exc),
                                 parent=self.notebook.winfo_toplevel())
            return
        self._select_save()
        state = "Spielstand aktualisiert" if result.file_replaced else "Bereits freigeschaltet"
        self.status.set(f"{state}. Neue Stufen: {result.changed_screens}. Backup: {result.backup.name}")
        messagebox.showinfo("Bildschirm-Freischaltung abgeschlossen",
                            f"Zielstufe: {result.target_level}/{len(verified.screens)}\n"
                            f"Neu freigeschaltet: {result.changed_screens}\n"
                            f"Backup: {result.backup.name}\n{state}.",
                            parent=self.notebook.winfo_toplevel())


class FeatureUnlockTab:
    """Alle Gameplay-Features anzeigen und per einfachem Zeilenklick freigeben."""

    def __init__(self, notebook: ttk.Notebook, directory: Path) -> None:
        self.notebook = notebook
        self.directory = directory
        self.selected = tk.StringVar()
        self.summary = tk.StringVar(value="Bitte einen Spielstand auswaehlen.")
        self.status = tk.StringVar(value="Spiel vor der Freischaltung vollstaendig beenden.")
        self._refreshing = False

        container = ttk.Frame(notebook, padding=16)
        notebook.add(container, text="Features")
        ttk.Label(container, text="Mad Games Tycoon 2 | Gameplay-Features freischalten",
                  style="Main.TLabel").pack(anchor="w")

        file_line = ttk.Frame(container)
        file_line.pack(fill="x", pady=(14, 9))
        ttk.Label(file_line, text="Spielstand:").pack(side="left")
        self.selector = ttk.Combobox(
            file_line, textvariable=self.selected, state="readonly", width=45,
        )
        self.selector.pack(side="left", padx=(10, 9), fill="x", expand=True)
        self.selector.bind("<<ComboboxSelected>>", self._select_save)
        ttk.Button(file_line, text="Dateien aktualisieren", command=self.refresh).pack(side="left")

        ttk.Label(container, textvariable=self.summary, style="Main.TLabel").pack(
            anchor="w", pady=(8, 10),
        )
        ttk.Label(
            container,
            text="Ein gesperrtes Feature einmal anklicken und die Sicherheitsabfrage "
                 "bestaetigen. Falls erforderlich, werden seine Feature-Vorstufen "
                 "ebenfalls freigeschaltet. Die Freigabe gilt ab dem aktuellen Spielmonat.",
            wraplength=1120, foreground="#555555",
        ).pack(anchor="w", pady=(0, 11))

        table_frame = ttk.Frame(container)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(
            table_frame,
            columns=("number", "name", "date", "requirement", "state"),
            show="headings", selectmode="browse", style="Data.Treeview",
        )
        for column, label, width in (
            ("number", "Nr.", 65),
            ("name", "Gameplay-Feature", 410),
            ("date", "Freigabedatum", 130),
            ("requirement", "Voraussetzung", 265),
            ("state", "Status", 170),
        ):
            self.table.heading(column, text=label)
            self.table.column(
                column, width=width, stretch=column == "name",
                anchor="w" if column in ("name", "requirement") else "center",
            )
        vertical = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=vertical.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.table.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        self.table.tag_configure("available", foreground="#21733b")
        self.table.tag_configure("locked", foreground="#666666")
        # Jeder Zeilenklick wirkt, auch wenn eine vorige Sicherheitsabfrage
        # abgebrochen wurde und dieselbe Zeile erneut angeklickt wird.
        self.table.bind("<ButtonRelease-1>", self.unlock_selected)

        ttk.Label(
            container,
            text="Nur Freischaltflags, Freigabedaten und zwingend benoetigte "
                 "Feature-Vorstufen werden geaendert. Plattformbeschraenkungen, "
                 "Spielprojekte, Mitarbeiter und andere Forschungsbereiche bleiben unveraendert.",
            wraplength=1120, foreground="#555555",
        ).pack(anchor="w", pady=(11, 7))
        ttk.Separator(container, orient="horizontal").pack(fill="x", pady=(0, 8))
        ttk.Label(container, textvariable=self.status, wraplength=1120).pack(anchor="w")
        self.refresh()

    def _save_paths(self) -> list[Path]:
        return sorted(
            (entry for entry in self.directory.iterdir()
             if entry.is_file() and entry.name.lower().startswith("savegame")
             and entry.suffix.lower() in (".sav", ".txt")),
            key=lambda entry: entry.name.casefold(),
        )

    def _selected_path(self) -> Path:
        filename = self.selected.get()
        if not filename or Path(filename).name != filename:
            raise SavegameError("Kein gueltiger Spielstand ausgewaehlt.")
        path = self.directory / filename
        if path not in self._save_paths():
            raise SavegameError("Ausgewaehlter Spielstand befindet sich nicht im Tool-Ordner.")
        return path

    def refresh(self) -> None:
        try:
            filenames = [path.name for path in self._save_paths()]
        except OSError as exc:
            messagebox.showerror("Dateifehler", str(exc), parent=self.notebook.winfo_toplevel())
            return
        previous = self.selected.get()
        self.selector.configure(values=filenames)
        self.selected.set(previous if previous in filenames else (filenames[0] if filenames else ""))
        self._select_save()

    def _select_save(self, _event: object = None) -> None:
        self._refreshing = True
        try:
            rows = self.table.get_children()
            if rows:
                self.table.delete(*rows)
            if not self.selected.get():
                self.summary.set("Keine savegame*.sav / savegame*.txt im Tool-Ordner gefunden.")
                return
            try:
                save = _read_feature_savegame(self._selected_path())
            except SavegameError as exc:
                self.summary.set("Gameplay-Feature-Daten konnten nicht gelesen werden.")
                self.status.set(str(exc))
                return

            available = sum(entry.available for entry in save.features)
            self.summary.set(
                f"{self.selected.get()} | Freigegeben: {available}/{len(save.features)} "
                f"| Spielzeit: {save.game_month:02d}/{save.game_year}"
            )
            for feature in save.features:
                requirement = (
                    save.features[feature.prerequisite].name
                    if feature.prerequisite is not None else "–"
                )
                state = (
                    "Freigegeben" if feature.available else
                    "Datumsgrenze" if feature.unlocked else "Gesperrt"
                )
                self.table.insert(
                    "", "end", iid=str(feature.feature_index),
                    values=(feature.feature_index + 1, feature.name,
                            f"{feature.month:02d}/{feature.year}", requirement, state),
                    tags=("available" if feature.available else "locked",),
                )
            self.status.set(
                "Bereit. Ein gesperrtes Feature anklicken; vor Bearbeitung Spiel schliessen. "
                "Eine .bak-Sicherung wird automatisch erstellt."
            )
        finally:
            self._refreshing = False

    def unlock_selected(self, _event: object = None) -> None:
        if self._refreshing:
            return
        if _event is not None and self.table.identify_region(
            _event.x, _event.y
        ) not in ("cell", "tree"):
            return
        selection = self.table.selection()
        if not selection:
            return
        feature_index = int(selection[0])
        parent = self.notebook.winfo_toplevel()
        try:
            path = self._selected_path()
            current = _read_feature_savegame(path)
            required = _required_feature_indices(current, feature_index)
            missing = [current.features[i].name for i in required
                       if not current.features[i].available]
            if not missing:
                self.status.set(f"Bereits freigegeben: {current.features[feature_index].name}")
                return
        except SavegameError as exc:
            messagebox.showerror("Savegame-Fehler", str(exc), parent=parent)
            self._select_save()
            return

        description = "\n".join(f"• {name}" for name in missing)
        if not messagebox.askyesno(
            "Gameplay-Feature freischalten",
            "Ist Mad Games Tycoon 2 vollstaendig geschlossen?\n\n"
            f"Folgende Features werden freigegeben:\n{description}\n\n"
            "Sie sind ab dem aktuellen Spielmonat freigeschaltet. "
            "Ein .bak-Backup wird erstellt.",
            parent=parent,
        ):
            return

        self.status.set("Backup und Feature-Freischaltung laufen …")
        self.notebook.update_idletasks()
        try:
            result = _save_feature_unlock(path, feature_index)
            verified = _read_feature_savegame(path)
            if not all(verified.features[i].available for i in required):
                raise SavegameError("Nachkontrolle fehlgeschlagen: Feature nicht freigegeben.")
        except (OSError, SavegameError) as exc:
            self.status.set(f"Fehler: {exc}")
            messagebox.showerror("Bearbeitung fehlgeschlagen", str(exc), parent=parent)
            return

        self._select_save()
        backup_name = result.backup.name if result.backup else "Nicht erforderlich"
        self.status.set(
            f"Freigeschaltet: {len(result.unlocked_names)} Feature(s). Backup: {backup_name}"
        )
        messagebox.showinfo(
            "Feature-Freischaltung abgeschlossen",
            f"Neu freigegeben: {len(result.unlocked_names)}\n"
            f"{', '.join(result.unlocked_names)}\n"
            f"Backup: {backup_name}",
            parent=parent,
        )


class SavegameWindow:
    def __init__(self, root: tk.Tk, directory: Path) -> None:
        self.root = root
        self.directory = directory
        self.selected = tk.StringVar()
        self.target = tk.StringVar(value="100")
        self.summary = tk.StringVar(value="Bitte einen Spielstand auswaehlen.")
        self.recognition = tk.StringVar(value="")
        self.status = tk.StringVar(value="Spiel vor der Bearbeitung vollstaendig beenden.")
        self.details = tk.StringVar(value="Mitarbeiter anklicken, um Details zu sehen.")
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.root.title("Mad Games Tycoon 2 – Mitarbeiter, Handheld-Bildschirme und Features")
        self.root.geometry("1190x730")
        self.root.minsize(820, 520)

        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Main.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Data.Treeview", rowheight=25)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)
        container = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(container, text="Mitarbeiter maximieren")

        ttk.Label(container, text="Mad Games Tycoon 2 | Mitarbeiter-Faehigkeiten", style="Main.TLabel").pack(anchor="w")

        select_line = ttk.Frame(container)
        select_line.pack(fill="x", pady=(14, 9))
        ttk.Label(select_line, text="Spielstand:").pack(side="left")
        self.selector = ttk.Combobox(select_line, textvariable=self.selected, state="readonly", width=45)
        self.selector.pack(side="left", padx=(10, 9), fill="x", expand=True)
        self.selector.bind("<<ComboboxSelected>>", self._select_save)
        ttk.Button(select_line, text="Dateien aktualisieren", command=self.refresh).pack(side="left")

        ttk.Label(container, textvariable=self.summary, style="Main.TLabel").pack(anchor="w", pady=(5, 12))
        ttk.Separator(container, orient="horizontal").pack(fill="x")

        edit_line = ttk.Frame(container)
        edit_line.pack(fill="x", pady=(12, 7))
        ttk.Label(edit_line, text="Zielwert:").pack(side="left")
        self.target_entry = ttk.Entry(edit_line, textvariable=self.target, width=14)
        self.target_entry.pack(side="left", padx=(10, 12))
        self.apply_button = ttk.Button(
            edit_line, text="ALLE MITARBEITER MAXIMIEREN", command=self.maximize, state="disabled"
        )
        self.apply_button.pack(side="left")

        ttk.Label(container, textvariable=self.recognition, wraplength=1130).pack(anchor="w", pady=(0, 8))
        ttk.Label(
            container,
            text="Automatisch: mindestens 100; falls in Mitarbeitern oder am Arbeitsmarkt hoehere Skillwerte "
                 "gespeichert sind, deren Hoechstwert. "
                 "Ein nur in einer Moddatei definierter Hoechstwert ist aus der Save-Datei nicht ableitbar "
                 "und kann oben manuell eingetragen werden.",
            wraplength=1120,
            foreground="#555555",
        ).pack(anchor="w", pady=(0, 9))
        ttk.Separator(container, orient="horizontal").pack(fill="x")

        ttk.Label(container, text="Nr.  |  Name Mitarbeiter  |  Verbesserte Werte", font=("Segoe UI", 11, "bold")).pack(
            anchor="w", pady=(11, 8)
        )

        table_frame = ttk.Frame(container)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(
            table_frame, columns=("number", "name", "changes"), show="headings",
            selectmode="browse", style="Data.Treeview",
        )
        self.table.heading("number", text="Nr.")
        self.table.heading("name", text="Name Mitarbeiter")
        self.table.heading("changes", text="Verbesserte Werte")
        self.table.column("number", width=55, minwidth=50, stretch=False, anchor="center")
        self.table.column("name", width=240, minwidth=160, stretch=False)
        self.table.column("changes", width=1280, minwidth=500, stretch=False)
        vertical = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        horizontal = ttk.Scrollbar(table_frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.table.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.table.bind("<<TreeviewSelect>>", self._show_details)

        ttk.Label(container, textvariable=self.details, wraplength=1120).pack(anchor="w", pady=(9, 5))
        ttk.Separator(container, orient="horizontal").pack(fill="x", pady=(5, 8))
        ttk.Label(container, textvariable=self.status, wraplength=1130).pack(anchor="w")

        # Mitarbeiter-Tab und alle vorhandenen Mitarbeiter-Funktionen bleiben bestehen.
        self.screen_tab = ScreenUnlockTab(self.notebook, self.directory)
        self.feature_tab = FeatureUnlockTab(self.notebook, self.directory)

    def _save_paths(self) -> list[Path]:
        return sorted(
            (
                entry for entry in self.directory.iterdir()
                if entry.is_file()
                and entry.name.lower().startswith("savegame")
                and entry.suffix.lower() in (".sav", ".txt")
            ),
            key=lambda entry: entry.name.casefold(),
        )

    def refresh(self) -> None:
        try:
            names = [path.name for path in self._save_paths()]
        except OSError as exc:
            messagebox.showerror("Dateifehler", str(exc), parent=self.root)
            return
        previous = self.selected.get()
        self.selector.configure(values=names)
        if not names:
            self.selected.set("")
            self.summary.set("Keine savegame*.sav / savegame*.txt im Tool-Ordner gefunden.")
            self.apply_button.configure(state="disabled")
            self._clear_table()
            return
        self.selected.set(previous if previous in names else names[0])
        self._select_save()

    def _selected_path(self) -> Path:
        filename = self.selected.get()
        if not filename or Path(filename).name != filename:
            raise SavegameError("Kein gueltiger Spielstand ausgewaehlt.")
        path = self.directory / filename
        if path not in self._save_paths():
            raise SavegameError("Die ausgewaehlte Datei befindet sich nicht im Tool-Ordner.")
        return path

    def _clear_table(self) -> None:
        rows = self.table.get_children()
        if rows:
            self.table.delete(*rows)
        self.details.set("Mitarbeiter anklicken, um Details zu sehen.")

    def _select_save(self, _event: object = None) -> None:
        self.apply_button.configure(state="disabled")
        self._clear_table()
        try:
            path = self._selected_path()
            save = _read_savegame(path)  # Immer frisch einlesen.
        except SavegameError as exc:
            self.summary.set("Spielstand konnte nicht geprueft werden.")
            self.recognition.set(str(exc))
            self.status.set("Keine Aenderungen vorgenommen.")
            return

        self.summary.set(f"{path.name} | Anzahl Mitarbeiter: {save.count}")
        self.target.set(_format_decimal(save.automatic_target))
        self.recognition.set(
            f"Erkannter Zielwert: {_format_decimal(save.automatic_target)}  |  "
            f"8 Faehigkeiten je Mitarbeiter  |  Format: {save.float_stride} Float-Felder/Mitarbeiter"
        )
        self._fill_table(tuple(EmployeeResult(i + 1, name, ()) for i, name in enumerate(save.names)), False)
        self.status.set("Bereit. Spiel vor der Bearbeitung schliessen; Backup wird automatisch erstellt.")
        if save.count:
            self.apply_button.configure(state="normal")

    def _fill_table(self, employees: tuple[EmployeeResult, ...], processed: bool) -> None:
        self._clear_table()
        for employee in employees:
            displayed = (
                "; ".join(employee.changes) if employee.changes else "Bereits maximal – keine Veraenderung"
            ) if processed else "Noch nicht bearbeitet"
            self.table.insert("", "end", values=(employee.number, employee.name, displayed))

    def _show_details(self, _event: object = None) -> None:
        selected = self.table.selection()
        if selected:
            values = self.table.item(selected[0], "values")
            if len(values) == 3:
                self.details.set(f"{values[0]}. {values[1]}: {values[2]}")

    def maximize(self) -> None:
        try:
            path = self._selected_path()
            target = Decimal(self.target.get().strip().replace(",", "."))
            if not target.is_finite() or not (MINIMUM_TARGET <= target <= MAXIMUM_MANUAL_TARGET):
                raise SavegameError("Zielwert muss eine Zahl zwischen 100 und 1000000 sein.")
        except (SavegameError, InvalidOperation) as exc:
            messagebox.showerror("Ungueltige Auswahl", str(exc), parent=self.root)
            return

        if not messagebox.askyesno(
            "Sicherheitsabfrage",
            f"Ist Mad Games Tycoon 2 vollstaendig geschlossen?\n\n"
            f"{path.name}: alle Mitarbeiter auf mindestens {_format_decimal(target)} setzen.\n"
            "Vor dem Ueberschreiben wird ein separates .bak-Backup erstellt.",
            parent=self.root,
        ):
            return

        self.apply_button.configure(state="disabled")
        self.status.set("Backup und Bearbeitung laufen …")
        self.root.update_idletasks()
        try:
            result = _save_changes(path, target)
            # Verifiziert die gespeicherte Datei unmittelbar anhand der Werte.
            verified = _read_savegame(path)
            if verified.count != len(result.employees):
                raise SavegameError("Pruefung fehlgeschlagen: Mitarbeiterzahl hat sich geaendert.")
            for employee in range(verified.count):
                for skill in range(len(SKILLS)):
                    position = employee * verified.float_stride + SKILL_START + skill
                    if _decimal(verified.values[position], "Nachkontrolle") < target:
                        raise SavegameError("Pruefung fehlgeschlagen: Faehigkeitswert zu niedrig.")
        except (OSError, SavegameError) as exc:
            self.status.set(f"Fehler: {exc}")
            messagebox.showerror("Bearbeitung fehlgeschlagen", str(exc), parent=self.root)
            self.apply_button.configure(state="normal")
            return

        self.summary.set(f"{path.name} | Anzahl Mitarbeiter: {verified.count}")
        self.recognition.set(
            f"Verwendeter Zielwert: {_format_decimal(target)}  |  "
            f"Geaenderte Mitarbeiter: {result.changed_employees}  |  "
            f"Geaenderte Faehigkeitswerte: {result.changed_skills}"
        )
        self._fill_table(result.employees, True)
        state = "Original ueberschrieben" if result.file_replaced else "Original bereits maximal und unveraendert"
        self.status.set(f"Fertig: {state}. Backup: {result.backup.name}")
        messagebox.showinfo(
            "Bearbeitung abgeschlossen",
            f"Mitarbeiter: {verified.count}\n"
            f"Verbesserte Mitarbeiter: {result.changed_employees}\n"
            f"Verbesserte Faehigkeitswerte: {result.changed_skills}\n"
            f"Backup: {result.backup.name}\n{state}.",
            parent=self.root,
        )
        self.apply_button.configure(state="normal")


def main() -> None:
    if tk is None:
        raise SystemExit("Tkinter fehlt. Bitte eine vollstaendige Python-3-Installation verwenden.")
    root = tk.Tk()
    SavegameWindow(root, Path(__file__).resolve().parent)
    root.mainloop()


if __name__ == "__main__":
    main()
