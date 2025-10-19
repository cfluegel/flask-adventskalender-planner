# Advent Kalender Planner

## Hintergrund

Jedes Jahr suchen wir uns Mitstreiter um einen schönen Adventskalender zu erstellen. Es werden 24 Personen gesucht und diese Personen bekommen jeweils einen Tag von dem Adventskalender. Jeder überlegt sich eine lustige oder interessante Idee für das persönliche Geschenk und beginnt mit den Vorbereitungen 24 Stück davon zu erstellen. Jede Idee ist sehr persönlich und es gibt nur die Vorgabe nicht zu viel Geld aufzuwenden. Ein festes Budget gibt es nicht, aber in der Vergangenheit hat sich ein gedachtes Limit von ca. 5 bis 10 Euro herauskristalisiert. Keiner der Teilnehmer kennt die Zahlen der anderen Teilnehmer.

### Phasen

Die Erstellung eines Kalenders ist in verschiedene Phasen unterteilt.

Planungsphase -> Umsetzungsphase -> Verteilung -> Auspacken

#### Planungsphase

Meist startet diese Phase Anfang September, vielleicht bereits im August. In dieser Phase werden die Teilnehmer gesucht und auf die Tage 1 Dezember bis 24 Dezember verteilt. Die Planer (Administratoren) können ebenfalls einen Tag übernehmen.

#### Umsetzungsphase

In dieser Phase baut, bastelt, kocht, backt oder erstellt 24 gleiche Dinge, damit diese in der späteren Phase (Verteilung) in die Kalender eines jeden Teilnehmers verteilt werden können.

#### Verteilung

In dieser Phase wird von dem Planer (Administator) oder den Planern (Administratoren) die 24 Dinge eines jeden Teilnehmers zu einem Kalender für jeden der 24 Teilnehmer zusammengestellt.

#### Auspacken

In dieser Phase wird, wie es bei einem Adventskalender der Fall ist, Tag für Tag die Überraschungen der Teilnehmer ausgepackt. Einige posten die Tage dann auf Instagram.

## Softwareentwicklung

Die KI unterstütze Entwicklung ist in mehren Phasen unterteilt, aber am Ende soll eine Flask-basierte Webseite herauskommen.

### Erste Phase

- In der Initialisierung soll es einen Standardbenutzer (admin) mit dem Kennwort (admin) in der Datenbank (sqlite) geben.
- Erstelle eine sinnvolle Datenbankstruktur
  - Benutzer und Rollenverwaltung ermöglichen.
    - Am Anfang soll nur zwischen Admin und Benutzer unterschieden werden.
    - Benutzerinformationen sind zunächst:
      - Benutzername
      - Name
      - Vorname
      - E-Mail
      - Handynummer (Mobil)
      - Passwort (SHA256 Hash)
  - Tabelle für die Adventskalendertage aus einem einer eindeutigen ID, Datumsfeld, Verweis auf den Teilnehmer (egal ob Planer oder Teilnehmer)
    - Für die Initialisierung dürfen die Verweise zu den Teilnehmer auch NULL enthalten. Das zeigt an das dort noch kein Teilnehmer gefunden wurde
  - Nutze flask-migration um später weitere Anpassungen an der Datenbankstruktur vornehmen zu können
- Erstelle eine Status Seite auf der die aktuelle Phase in Form eines Phasenplanes damit alle beteilgten den derzeitigen Stand sehen können
- Für die erste Phase (Planungsphase) soll auf der Index Seite eine Übersicht für alle Tage zu sehen sein. Wenn ein Tag vergeben ist dann soll es "verplant" und ansonsten "frei" dargestellt werden (Geheim)
- Navigationsleiste soll folgende Punkte haben:
  - Home (Index) - linksbündig
  - Status (Phasenübersicht) - linksbündig
  - Benutzername (Profilseite) - rechtsbündig
  - Login (Anmeldeseite) - rechtsbündig
    - Ist man angemeldet soll stattdessen Logout zu sehen sein. Das führt dann zu einem abmelden des aktuellen Benutzers
- Farblich soll es sich um die Farben Rot, Grün und Weiß drehen. Gedeckte Farben. 
