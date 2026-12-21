# Synology-Kalender → School Desk App

Die Synology schickt tagsüber stündlich die Termine der nächsten 4 Wochen **verschlüsselt** an GitHub
(`klassenarbeiten-daten/kalender.json`). Übertragen werden nur Titel und Zeit, keine Orte und keine Notizen.
Die Synology bleibt von außen unerreichbar, weil sie Daten nur hinausschickt.
In der App sieht jedes Kind den **Familienkalender und seinen eigenen**.

## 1. Kalender-Schlüssel erzeugen
Am einfachsten am Computer, auf dem du auch die Konfiguration ausfüllst:
1. App im Browser öffnen (https://ntsv2014.github.io/klassenarbeiten/) und als Ingo anmelden.
2. Oben rechts ⚙︎ → Karte **Synology-Kalender** antippen (klappt auf).
3. **🔑 Neuen Kalender-Schlüssel erzeugen** → Abfrage mit OK bestätigen.
   Die rote Meldung „Noch keine Kalenderdaten von der Synology“ ist normal, solange das Skript noch nicht gelaufen ist.
4. **🔑 Schlüssel anzeigen (für die Synology)** → **Kopieren** → in `synology_kalender.conf.json` bei `"schluessel"` einfügen.
5. Auf jedes Handy/iPad bringen (auch deins): **🔗 Schlüssel auf ein Kindergerät bringen** → QR-Code mit dem Gerät scannen.
   Android: Der Link öffnet sich in Chrome, die installierte App übernimmt den Schlüssel automatisch.
   iPad (App auf dem Home-Bildschirm): Link kopieren, in der App ⚙︎ → Synology-Kalender ins Feld einfügen.

Den Schlüssel nur **einmal** erzeugen. Ein neuer Schlüssel macht alle Geräte und die Synology-Konfiguration ungültig.

## 2. Synology-Benutzer nur zum Lesen (empfohlen)
- Systemsteuerung → Benutzer → neuer Benutzer `schooldesk` (langes Passwort, keine Gruppen außer *users*).
- Synology Calendar → beim Familienkalender und bei den Kalendern von Jette und Johannes jeweils **Freigeben → schooldesk → Nur anzeigen**.
- Adressen braucht man nicht: In der Konfiguration stehen die Kalender mit ihrem Namen, wie Synology Calendar sie bei schooldesk unter „Andere Kalender“ zeigt. Das Skript findet sie selbst.
  `--liste` zeigt alle Kalender, die das Skript sieht.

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
  python3 /volume1/homes/ingo/schooldesk/synology_kalender.py --liste > /volume1/homes/ingo/schooldesk/liste.txt 2>&1; python3 /volume1/homes/ingo/schooldesk/synology_kalender.py --test > /volume1/homes/ingo/schooldesk/test.txt 2>&1
  ```
- Aufgabe markieren → **Ausführen** → `test.txt` in der File Station öffnen: Dort steht jeder Termin mit Kalender.
  (Fehlt `python3`, im Paket-Zentrum „Python 3.9“ installieren.)

## 6. Dauerbetrieb
Dieselbe Aufgabe ändern: `--test` und die Umleitung in `test.txt` entfernen,
Zeitplan **täglich**, erste Ausführung **06:00**, Häufigkeit **alle 1 Stunde**, letzte Ausführung **22:00**, unter Aufgabeneinstellungen
„Ausführungsdetails per E-Mail senden – nur bei abnormaler Beendigung“.
Hochgeladen wird nur, wenn sich etwas geändert hat (keine Commit-Flut).

## Neuer Termin aus der App
In „To do“ das Kalender-Symbol neben **Termine** antippen. Die App erstellt eine Termin-Datei.
Die Kalender-App des Handys öffnet sie, dort den Kalender wählen und speichern.
DAVx5 überträgt den Termin zur Synology, sobald das Handy wieder im WLAN zu Hause ist.
