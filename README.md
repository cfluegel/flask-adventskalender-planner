# Advent Kalender Planner

Planungswerkzeug für einen gemeinschaftlichen Adventskalender: 24 Teilnehmende übernehmen jeweils einen Dezember-Tag und bereiten Geschenke vor. Die Anwendung bildet den organisatorischen Ablauf ab und unterstützt das Orga-Team bei der Koordination.

## Projektüberblick

- **Technologie**: Flask (Blueprint-Struktur), SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF.
- **Datenbank**: SQLite (Standard). Passwörter werden als SHA256-Hash gespeichert.
- **Standarddaten**: Beim ersten Start wird ein `admin`-Account (Passwort `admin`) angelegt, Rollen („Admin“, „Benutzer“) werden erstellt und Adventstage für die Planungsphase generiert.

## Funktionsumfang

- **Öffentliche Startseite** mit Jahresübersicht aller Adventstage (Spalten *Vergeben*/*Hergestellt*) samt Phasen-Badge.
- **Status-Seite** mit Zeitstrahl der vier Projektphasen (Planung, Umsetzung, Verteilung, Auspacken).
- **Benutzerkonto & Login**
  - Login/Logout, Profilseite mit eigenen Stammdaten und zugewiesenen Tagen.
  - Teilnehmer können den Herstellungsstatus ihrer Tage setzen; Admins sehen ihn in der Kalenderübersicht.
  - E-Mail und Mobilnummer sind optional; Passwörter werden bei der Anlage oder Änderung gehasht.
- **Administrator-Funktionen**
  - Dashboard zur Phasensteuerung und Anlage der Adventstage für kommende Jahre. Beim Wechsel erhalten alle benachrichtigungsbereiten Teilnehmenden eine E-Mail; für die Phase „Auspacken“ enthält sie einen zusätzlichen Gruß.
  - Benutzerverwaltung mit Übersicht, Passwort-Generator, Sichtbarkeitstoggle, optionalen Kontaktdaten und Bearbeiten-/Löschen-Aktionen (Schutz eigener und letzter Admin-Accounts).
  - Kalenderübersicht pro Jahr mit farbigen Stati (*Vergeben*/*Hergestellt*), Jahr-Navigation und Formularen zum Zuweisen/Freigeben von Tagen (Standard-Admin ist nicht zuweisbar).

## Projektstruktur

```
app/
  __init__.py          # App-Factory, Initialdaten
  extensions.py        # db, migrate, login_manager, Mail
  mail_service.py      # Asynchrone E-Mail-Helfer (neuer User, Phasenwechsel)
  initial_data.py      # Seed-Logik (Rollen, Admin, Adventstage, Phase)
  models.py            # Role, User, AdventDay, AppSetting
  main/                # Routes, Forms, Templates, Static Assets
migrations/            # Alembic Umgebung & Versionen
run.py                 # Flask Entry Point
config.py              # Config-Klassen (Dev/Prod/Test)
requirements.txt       # Python-Abhängigkeiten
```

## Installation & Setup

1. **Abhängigkeiten installieren**
   ```bash
   pip install -r requirements.txt
   ```

2. **Migrationen anwenden** (legt Tabellen inkl. optionaler E-Mail-Spalte an)
   ```bash
   FLASK_APP=run.py flask db upgrade
   ```

3. **Anwendung starten**
   ```bash
   FLASK_APP=run.py flask run
   ```
   Standard-Port ist `127.0.0.1:5000`.

4. **Login**
   - Benutzername: `admin`
   - Passwort: `admin`

Beim ersten Start werden Adventstage automatisch für das laufende Jahr angelegt (ab 18. Dezember für das Folgejahr). Zusätzliche Jahre können im Admin-Dashboard erzeugt werden.

## Wichtige Hinweise für die Entwicklung

- **Optionale Felder**: E-Mail & Mobilnummer können leer bleiben; Uniqueness-Checks greifen nur bei vergebenen Werten.
- **Jahreslogik**: Adventstage werden pro Jahr verwaltet, Navigation in `/admin/kalender/` erlaubt Wechsel zwischen vorhandenen Jahren.
- **Seed-Logik**: `ensure_initial_data()` läuft bei App-Start, prüft Tabellen und legt fehlende Standarddaten nach.
- **Passwortgenerator**: In der Benutzerverwaltung steht ein 12-stelliges Zufallspasswort (Groß-/Kleinbuchstaben, Ziffern, `-_!+`) zur Verfügung; Anzeige kann umgeschaltet werden.
- **Automatisierte Tests**: `pytest` deckt u. a. Benutzeranlage, Mailversand und Produktionsstatus ab (`tests/test_user_creation.py`).

## E-Mail-Benachrichtigungen

- **Zugangsdaten**: Bei der Benutzeranlage erhalten neue Teilnehmende automatisch eine E-Mail mit Benutzername und Passwort, sofern eine E-Mail-Adresse hinterlegt ist und der Benachrichtigungshaken aktiv ist.
- **Phasenwechsel**: Beim Wechsel der Projektphase informiert die Plattform alle benachrichtigungsbereiten Teilnehmenden. Für die Phase „Auspacken“ wird zusätzlich ein kurzer Gruß versendet.
- **Konfiguration**: SMTP-Parameter werden über Umgebungsvariablen (`MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS/SSL`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER`) gesetzt. In der Testkonfiguration ist der Versand via `MAIL_SUPPRESS_SEND=True` deaktiviert.

## Ausblick / ToDo-Ideen

- Erweiterte Rollen (z. B. Mitorganisierende vs. Teilnehmende).
- Benachrichtigungen oder Exportfunktionen.
- Öffentliche Darstellung einzelner Tage nach Start der Auspackphase.

Feedback und Pull Requests sind willkommen.
