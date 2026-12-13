# Bugfixes

## 0.1.61-beta.1
- **Capture.lua:19 "attempt to index local 'text' (a secret string value, while execution tainted by 'BugLab')"** (Retail):
  Der Chat-Hook las auch Zeilen, die das Spiel als geheimen Wert (secret string) führt, und zerlegte sie mit `gsub`.
  Behebung: Geheime Werte werden mit `issecretvalue` erkannt und übersprungen (Chatzeilen, Fehlertexte, Adapter-Argumente);
  der Hook läuft in `pcall`, damit nie ein Fehler in den Aufrufer zurückgegeben wird.
## 0.1.58-beta.1
- **Minimiertes Chatfenster nach /reload:** Der Käfer saß an der falschen Stelle, und das Fenster war nach dem Neuladen wieder offen.
  Ursache: Die Position wurde mit Bezugspunkt und Versatz relativ zum Chatfenster gelesen, aber relativ zum Bildschirm wieder gesetzt.
  Außerdem setzt Blizzard Chatfenster beim Login selbst zurück und hat dabei den gemerkten Zustand überschrieben.
  Behebung: Die Position wird jetzt absolut (links/unten in Bildschirmeinheiten) gespeichert, das Ziehen übernimmt BugLab selbst,
  und "wiederhergestellt" gilt nur noch nach einem eigenen Klick auf den Käfer. Das Minimieren wird nach dem Login mehrfach versucht (sofort, nach 2 und 5 Sekunden).
## 0.1.12-alpha.1
- **`BugLab:Debug` überschrieben:** Die Kurzformen der Log-API (`BugLab:Debug/Info/Warn/Error/Fatal`) ersetzten die interne
  Diagnose-Funktion `BugLab:Debug` aus `Core.lua`. Der Aufruf in `Compartment.lua` hätte dadurch eine falsche Zeile
  geloggt statt eine Debugmeldung zu drucken. Die Kurzformen gibt es jetzt nur noch am Logger (`log:Warn(...)`).

## 0.1.11-alpha.1
- **Console.lua:187 "attempt to call a nil value"** beim Öffnen der Console-Seite.
  Ursache: `Desaturate` und `Button` waren als lokale Funktionen weiter unten definiert als ihre erste Verwendung,
  Lua las deshalb eine nicht vorhandene globale Variable.
  Behebung: Definitionen nach oben verschoben. `tests/run_addon.py` prüft jetzt in allen Addon-Dateien, dass lokale
  Funktionen und Variablen nicht vor ihrer Definition benutzt werden (der Teststub hatte den Fehler zuvor verdeckt).
