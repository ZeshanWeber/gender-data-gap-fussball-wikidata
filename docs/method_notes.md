# Method Notes

Diese Datei sammelt methodische Entscheidungen für die Studienarbeit.

## Warum Wikidata als Ausgangspunkt?

Die Stichprobe wird aus Wikidata gezogen, damit die Datengrundlage nicht aus einer externen Rangliste wie dem Ballon d'Or stammt. Wikidata ermöglicht außerdem eine strukturierte Messung von Datenfülle und Datenvollständigkeit.

## Warum P106 und P641?

Für die Kandidatenlisten werden Personen genutzt, die in Wikidata als `association football player` (`P106 = Q937857`) erfasst sind und deren Sport `association football` (`P641 = Q2736`) ist. Der zusätzliche Sportfilter wurde aufgenommen, weil eine erste Kandidatenabfrage fachlich unsaubere Treffer aus anderen Sportarten enthielt. Die Kombination erhöht die Präzision der Stichprobe.

## Warum Kandidatenabfrage und Wikidata-Detailvariablen getrennt sind?

Die Kandidatenlisten können sehr groß sein. Deshalb ruft `01_get_wikidata_candidates.py` nur die Informationen ab, die für die Stichprobenziehung nötig sind. Erst nach der Ziehung der finalen Stichprobe lädt `03_get_wikidata_variables.py` die Detailvariablen für H1 und H3. Das reduziert die Last auf den Wikidata Query Service und macht die Pipeline stabiler.

## Warum nur Personen mit deutschsprachigem Wikipedia-Artikel?

Für die Forschungsfrage werden neben Wikidata auch deutschsprachige Wikipedia-Artikel und deren Seitenaufrufe analysiert. Personen ohne deutschsprachigen Artikel können deshalb nicht in die Artikeltext- und Pageview-Analyse aufgenommen werden.

Limitation: Dadurch untersucht das Projekt Unterschiede innerhalb der vorhandenen Wikipedia-Repräsentation. Der mögliche Gender-Data-Gap, dass bestimmte Spielerinnen gar keinen Artikel haben, wird nur indirekt sichtbar.

## Warum N = 100 je Gruppe?

Eine geschlechterbalancierte Stichprobe von 100 Fußballspielerinnen und 100 Fußballspielern ist deutlich größer als die ursprüngliche Pitch-Stichprobe und bleibt zugleich für eine Studienarbeit mit automatisierter Artikel- und API-Analyse gut handhabbar.

## Warum keine Ballon-d'Or-Stichprobe?

Eine Ballon-d'Or-Stichprobe ist sehr klein, stark auf Spitzenspieler:innen fokussiert und durch mediale Bekanntheit vorselektiert. Die neue Stichprobe ist breiter und stärker datenquellenbasiert.

## Warum H1 als Datenfülle statt nur Basisvollständigkeit?

Der zunächst geplante Basis-Vollständigkeitsindex aus Geburtsdatum, Geburtsort, Staatsangehörigkeit, Position und Team zeigt einen Deckeneffekt: Fast alle Einträge erreichen 100 Punkte. Deshalb wird H1 primär über `statement_count` und `sitelink_count` ausgewertet. Der Basisindex bleibt als Ergänzung erhalten.

## Warum keine reine Keyword-Frequenzanalyse?

Die ursprüngliche Keyword-Frequenzanalyse war für seltene körper- oder aussehenbezogene Begriffe wenig aussagekräftig. Die neue Analyse kombiniert strukturierte Wikidata-Merkmale, Pageviews und eine regelbasierte binäre Codierung von Familien-/Privatbezug.

## Warum H3 nicht gerichtet formuliert wird?

Die erste Fassung erwartete, dass Frauenartikel häufiger Familien- oder Privatbezüge enthalten. Die Daten zeigten jedoch keine Bestätigung dieser Richtung. Deshalb wird H3 in der finalen Fassung als Unterschiedshypothese formuliert: Der Anteil von Familien-/Privatbezug kann sich zwischen den Gruppen unterscheiden.

## Warum Begriffe wie Freund/Freundin entfernt wurden?

Eine Kontextprüfung der automatisch gefundenen Familienbegriffe zeigte, dass `Freund` und `Freundin` häufig unspezifisch verwendet werden, etwa als Bekannte oder Weggefährten. Diese Begriffe wurden deshalb aus der finalen Codierung entfernt, um False Positives zu reduzieren.

## Warum Pageviews 2025?

Das Kalenderjahr 2025 ist ein abgeschlossener Zeitraum. Dadurch verändern sich die Zahlen nicht täglich und die Analyse bleibt besser reproduzierbar.

## Warum Artikellänge nicht als Hauptergebnis?

Artikellänge hängt stark von Bekanntheit, Alter der Karriere, Medieninteresse und Bearbeitungsgeschichte ab. Sie kann zur Qualitätskontrolle genutzt werden, wird aber nicht als zentrale Hypothese verwendet.

## Reflexion Geschlechtskategorien

Die Analyse nutzt die in Wikidata erfassten Kategorien weiblich und männlich. Nichtbinäre oder anders codierte Personen werden in diesem binären Vergleich nicht abgebildet. Das muss im Diskussionsteil reflektiert werden.
