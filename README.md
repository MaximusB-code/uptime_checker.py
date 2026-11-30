Ein schnelles, multithreaded Kommandozeilen-Tool (CLI) in reinem Python zur Überwachung der Erreichbarkeit von Websites, HTTP-Statuscodes und Antwortzeiten – inklusive optionalem JSON-Export.

---

## Hauptfunktionen & Technische Highlights

* **Parallele Ausführung:** Nutzt `concurrent.futures.ThreadPoolExecutor`, um Netzwerk-Anfragen gleichzeitig durchzuführen und die Gesamtlaufzeit im Vergleich zu sequenziellen Prüfungen erheblich zu verkürzen.
* **Präzise Latenzmessung:** Misst exakte Antwortzeiten in Millisekunden mithilfe von `time.perf_counter()`.
* **Keine externen Abhängigkeiten:** Vollständig mit der Python-Standardbibliothek entwickelt (`urllib.request`, `concurrent.futures`, `argparse`, `dataclasses`, `json`).
* **Fehlertolerante Verarbeitung:** Fängt HTTP-Fehler (`4xx`/`5xx`), DNS-Fehler (`URLError`) und Zeitüberschreitungen (Timeouts) sauber ab und kategorisiert sie, ohne den gesamten Prüflauf abzubrechen.