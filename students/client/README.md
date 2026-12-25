# Konto ucznia w narzędziach

`sk-konto.js` (moduł ES) i `sk-wyloguj.html` kopiujemy do narzędzi: `./kopiuj.sh ~/sql-playground`.
Poprawki rób tylko tutaj i kopiuj ponownie.

Podłączenie narzędzia:

1. Kod ucznia musi działać w izolacji (np. `sandbox` bez `allow-same-origin`, a gdy to sam podgląd HTML/CSS: bez `allow-scripts`, jak w byte-war). Dopóki tak nie jest, narzędzia nie wolno podłączyć.
2. Skopiuj pliki, w nagłówku wstaw `<sk-konto>`, przy sprawdzaniu zadania wywołaj `account.report(...)`.
3. Klucze szkiców w localStorage poprzedź `account.scope`.
4. Wygeneruj listę zadań `students/catalog/<narzędzie>.json` (`{"id zadania": "opis"}`).
5. Dopisz domenę do `STUDENT_TOOL_ORIGINS` w `app/settings.py` (CORS i adres powrotu).

Zdarzenie: `{ v: 1, id: UUID, tool, task, status: "attempted" | "completed", score, maxScore, check: "auto" | "self", imported }`.
