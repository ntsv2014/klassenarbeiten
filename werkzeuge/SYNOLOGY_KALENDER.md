# Synology-Kalender → School Desk App

Die Synology schickt alle 15 Minuten die Termine der nächsten 4 Wochen **verschlüsselt** an GitHub
(`klassenarbeiten-daten/kalender.json`). Übertragen werden nur Titel und Zeit, keine Orte und keine Notizen.
Die Synology bleibt von außen unerreichbar, weil sie Daten nur hinausschickt.
In der App sieht jedes Kind den **Familienkalender und seinen eigenen**.

## 1. Kalender-Schlüssel erzeugen (Handy, 1 Minute)
App → ⚙︎ → **Synology-Kalender** → „🔑 Neuen Kalender-Schlüssel erzeugen“ → „Schlüssel anzeigen“ → kopieren.

## 2. Synology-Benutzer nur zum Lesen (empfohlen)
- Systemsteuerung → Benutzer → neuer Benutzer `schooldesk` (langes Passwort, keine Gruppen außer *users*).
- Synology Calendar → beim Familienkalender und bei den Kalendern von Jette und Johannes jeweils **Freigeben → schooldesk → Nur anzeigen**.
- CalDAV-Adresse je Kalender: Synology Calendar → ⋮ neben dem Kalender → **CalDAV-Konto** (bzw. die Adresse, die DAVx5 benutzt).
  Den Rechner-/Domainnamen darin durch `127.0.0.1` ersetzen, z. B. `https://127.0.0.1:5001/caldav/ingo/abc123/`.

## 3. GitHub-Schlüssel nur für das Daten-Repo
github.com → Settings → Developer settings → **Fine-grained tokens** → Generate new token
- Repository access: **Only select repositories → klassenarbeiten-daten**
- Permissions → Repository → **Contents: Read and write** (sonst nichts)
- Ablauf: 1 Jahr (im Kalender notieren)

## 4. Dateien auf die Synology
Ordner anlegen, z. B. `/volume1/homes/ingo/schooldesk/`, darin:
- `synology_kalender.py` (aus diesem Ordner)
- `synology_kalender.conf.json` (Vorlage: `synology_kalender.conf.beispiel.json`, ausfüllen)

Die Konfiguration enthält Passwörter. Nur für deinen Benutzer lesbar lassen, nicht in einen freigegebenen Ordner legen.

## 5. Testen
Systemsteuerung → **Aufgabenplaner** → Erstellen → Geplante Aufgabe → **Benutzerdefiniertes Skript**
- Benutzer: dein Benutzer · Zeitplan: egal (wird gleich manuell gestartet)
- Skript:
  ```
  python3 /volume1/homes/ingo/schooldesk/synology_kalender.py --test > /volume1/homes/ingo/schooldesk/test.txt 2>&1
  ```
- Aufgabe markieren → **Ausführen** → `test.txt` in der File Station öffnen: Dort steht jeder Termin mit Kalender.
  (Fehlt `python3`, im Paket-Zentrum „Python 3.9“ installieren.)

## 6. Dauerbetrieb
Dieselbe Aufgabe ändern: `--test` und die Umleitung in `test.txt` entfernen,
Zeitplan **täglich, alle 15 Minuten wiederholen**, unter Aufgabeneinstellungen
„Ausführungsdetails per E-Mail senden – nur bei abnormaler Beendigung“.
Hochgeladen wird nur, wenn sich etwas geändert hat (keine Commit-Flut).

## 7. Schlüssel auf die Kindergeräte
App (Eltern) → ⚙︎ → Synology-Kalender → „🔗 Schlüssel auf ein Kindergerät bringen“ → QR-Code scannen.
Bei der installierten App auf dem iPad: Link kopieren und im Kindergerät unter ⚙︎ → Synology-Kalender einfügen.

## Neuer Termin aus der App
In „To do“ das Kalender-Symbol neben **Termine** antippen. Die App erstellt eine Termin-Datei.
Die Kalender-App des Handys öffnet sie, dort den Kalender wählen und speichern.
DAVx5 überträgt den Termin zur Synology, sobald das Handy wieder im WLAN zu Hause ist.
