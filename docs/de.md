# FinCrime MCP by FinCrime Watchdog

## Schnellstart

Öffne ein Terminal im Projektordner. Mit [uv](https://docs.astral.sh/uv/) und
Python ab Version 3.11 kannst du direkt einen Musterbericht erzeugen.

```sh
uv sync --locked
uv run --no-sync python examples/demo.py
```

Der erste Befehl installiert die Abhängigkeiten. Der zweite startet einen
MCP-Client und einen lokalen Server. Für den Bericht ist kein Netz nötig.

Die „Musterbank AG“ und die „Sparkasse Nordhafen“ stammen als fiktive Namen
aus dem Projekt *AML Synthetic Banks*. Alle Treffer in diesen Übungen sind
erfunden. Der Demomodus nutzt für Länder und Typologien echte Quellen mit
ausgewiesenem Datenstand.

## Drei Übungen

1. **Namensähnlichkeit prüfen.** Suche im Demomodus mit `search_sanctions`
   nach „Musterbank“. Der Treffer steht im Aliasfeld. Vergleiche ihn mit
   dem Namen aus `lookup_lei` für `DEMO00MUSTERBANKXX67`. Welche Angaben
   fehlen für eine eindeutige Zuordnung?
2. **Identitätsmissbrauch erkennen.** Suche mit `search_fraud_warnings` nach
   `musterbank.example`. Die simulierte Warnung betrifft einen Nachahmer.
   Prüfe anschließend mit `search_enforcement` den getrennten Fall „Nordhafen“.
3. **Länderlisten vergleichen.** Frage `get_fatf_status` und `get_country_risk`
   mit `MC` ab. Lies den Stichtag jeder Quelle und beachte angekündigte
   Änderungen. Bei `search_aml_typologies` liefert „Überfakturierung“
   mögliche Anzeichen und eine Frage zu alternativen Erklärungen.

Mit `generate_evidence_report` lassen sich die Recherchen bündeln.
Der [Beispielclient](../examples/demo.py) zeigt die Argumente.
Die [README](../README.md) enthält die Konfiguration für einen MCP-Client.

## Vor der Arbeit mit öffentlichen Daten

- Ohne Startparameter ruft der Server die benötigten öffentlichen Listen ab.
  Mit `uv run --no-sync fincrime-mcp --refresh` kannst du sie vorab laden.
  Nach sechs Stunden aktualisiert der Server die jeweilige Liste bei der
  nächsten Live-Abfrage. Im Modus `--offline` bleiben ältere Stände sichtbar
  und erhalten den Status `partial`.
- Nur die ausdrücklich angegebene LEI oder der bei `lookup_lei` eingegebene
  Firmenname werden im Livebetrieb an GLEIF übermittelt. Auch der verwendete
  KI-Client kann Eingaben und Ergebnisse verarbeiten oder speichern.
- Die FATF- und EU-Listen sind [datierte Momentaufnahmen](countries.md).
  Die FCA-Suche erfasst aktuelle Meldungen des britischen Feeds. Die
  FinCEN-Suche prüft die US-Verfahrensübersicht. Die Sanktionssuche umfasst
  OFAC SDN und UN. Andere Behörden und Listen können weitere Hinweise haben.
- `no_matches` bedeutet, dass es in den durchsuchten Daten keinen Treffer gab.
  Bei `partial` oder `unavailable` prüfe die fehlenden oder veralteten
  Quellen. Auch bei `complete` können Ergebnisse durch das gewählte Limit
  gekürzt sein. Prüfe `truncated` in jedem Abschnitt.

Entscheidungen über Kunden, Transaktionen oder Meldungen erfordern eine
eigenständige fachliche Prüfung der Identität, der aktuellen Quellen und
des Einzelfalls.
