<p align="center">
  <img src="documentation/assets/BugLab_Header_hell.png" alt="BugLab: Debugging Toolkit for WoW Forever">
</p>

# README.md

[![latest](https://img.shields.io/github/v/release/N3zr0k/BugLab?include_prereleases&sort=date&label=latest)](https://github.com/N3zr0k/BugLab/releases) [![last push](https://img.shields.io/github/last-commit/N3zr0k/BugLab/main?label=last%20push)](https://github.com/N3zr0k/BugLab/commits/main) [![CI](https://img.shields.io/github/actions/workflow/status/N3zr0k/BugLab/ci.yml?branch=main&label=CI)](https://github.com/N3zr0k/BugLab/actions/workflows/ci.yml)

BugLab ist ein modulares Debugging- und Analysewerkzeug für World-of-Warcraft-Addon-Entwickler (WoW Forever / Classic-Beta-Client und Retail; ein gemeinsamer TOC mit `## Interface: 120105, 16001`).

## Module

| Modul | Aufgabe | Status |
|---|---|---|
| Console | Debug-Meldungen aller Addons sammeln, filtern (Quelle, Stufe, Zeitraum, Suche) und darstellen; Historie, eigenes Chatfenster `BugLab` mit den Reitern `BugLab:Debug` und `BugLab:Probes`, BugSack-Symbol (Rechtsklick leert, rot bei Lua-Fehlern) | Alpha |
| Inspector | UI-Frames und Texturen unter der Maus wählen, Eigenschaften, Hierarchie und Zustände ansehen und live ändern (auch Blizzard-Elemente, abschaltbar), Änderungen als Lua-Code ausgeben, Textur-Editor mit Ausschnitt und Maske | Alpha |
| Gallery | Texturen und Atlanten als Vorschau durchsuchen, Ausschnitt im Textur-Editor des Inspectors | Alpha |
| Probe | Von Addons angemeldete Tests (Probes) starten, stoppen oder einmal ausführen, eigenes Probe-Log | Alpha |
| Database | SavedVariables geladener Addons als Baum ansehen (nur lesend), suchen, als Lua-Text mit Syntaxfärbung kopieren; Variablen lassen sich von Hand eintragen | Alpha |

## Installation

Den Ordner `BugLab` in `Interface/AddOns` des Spielclients kopieren.

## Bedienung

- `/buglab` oder `/bl` öffnet bzw. schließt das BugLab-Fenster (Reiter Console, Inspector, Gallery, Probe, Database; Reiter deaktivierter Module sind ausgeblendet, Probe erscheint, sobald ein Addon eine Probe anmeldet).
- `/buglab pick` wählt ein Element im Inspector, `/buglab probe` listet Probes auf, startet und beendet sie.
- Minimap-Button: Linksklick öffnet das Fenster, Rechtsklick die Einstellungen, Ziehen verschiebt ihn. Ein Eintrag im Addon-Menü an der Minimap öffnet das Fenster ebenfalls.
- Strg+Umschalt+Alt+R lädt die Oberfläche neu (wie `/reload`); unter Allgemein abschaltbar.
- `/buglab help` bzw. `/buglab hilfe` listet alle Befehle.
- Die Einstellungen (Übersicht, Allgemein, Profile) liegen unter Spiel-Menü > Optionen > AddOns > {BugLab}. Dort stehen unter anderem Debug-Ausgabe, Aufbewahrung der Historie, Drosselung, Schriftgröße des Chatfensters je Log und die Freigabe von Blizzard-Elementen im Inspector.

## Für Addon-Entwickler

BugLab ist optional: Addons prüfen nur, ob das globale Objekt `BugLab` existiert.

- Logging: `BugLab:GetLogger("MeinAddon")` mit `Debug/Info/Warn/Error/Fatal`, `Dump` und `Announce`; optional eigener Name und eigene Farben (`documentation/CONSOLE_API.md`, Prompt zum Weitergeben: `documentation/CONSOLE_API_PROMPT.md`).
- Probes: `BugLab:RegisterProbe(...)` meldet Tests mit Parametern an, die BugLab als Oberfläche anzeigt (`documentation/PROBE_API.md`).
- Aufbau und interne Schnittstellen: `documentation/DEVELOPER.md`.

Der Entwicklungsstand steht im `CHANGELOG.md`. Alle Module sind Alpha: ingame noch nicht vollständig getestet, unter Retail bisher gar nicht. Dort ist die Option "Blizzard-Elemente im Inspector ändern" standardmäßig aus.

## Lizenz

Alle Rechte vorbehalten, siehe `LICENSE`. Enthaltene Libraries (Ace3) stehen unter ihren eigenen Lizenzen.
