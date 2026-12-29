"""Powiązania lekcji kursów z tematami w narzędziach na subdomenach (ramka „Przećwicz w narzędziach” w lekcji).

LINKS[slug kursu][slug lekcji] = lista (narzędzie, ścieżka po adresie narzędzia, etykieta).
Ścieżki to adresy hash obsługiwane przez narzędzia:
  code-lab         #/<cpp|csharp|python>/<id tematu>          (src/App.jsx: linkFromHash)
  web-academy      #/<js|php>/lesson/<id lekcji>
  web-dev-academy  #/modul/<id modułu>
  algorithm-lab    #/zadanie/<id zadania>, #/sciezka            (src/App.jsx: linkFromHash)
  sql-playground   #/zadania/<temat>, #/przyklady/<id grupy>   (src/components/CheatSheet.jsx)
  inf03            #/arkusze, #/sql, #/pisemny, #/analiza, #/arkusz/<id arkusza>   (js/app.js: TRASY)
  net-lab          #/lekcja/l1…l9, #/zadanie/t1…t8, #/arkusz/a1…a10, #/zadania, #/modul/<id modułu>   (src/link.ts)
  schema-lab, byte-war – bez adresów tematów (link do strony głównej).
Po zmianie id tematu w narzędziu popraw ten plik. Kolejność tematów w narzędziach jest dopasowana do kolejności lekcji.
"""

TOOLS = {
    'code-lab': {'name': 'Code Lab', 'url': 'https://code-lab.szybkie-kursiki.pl/', 'icon': 'fa-laptop-code', 'color': 'blue',
                 'desc': 'materiały i zadania z automatycznymi testami, kod uruchamiany w przeglądarce'},
    'web-academy': {'name': 'Web Academy', 'url': 'https://web-academy.szybkie-kursiki.pl/', 'icon': 'fa-code', 'color': 'amber',
                    'desc': 'lekcje JavaScript i PHP z edytorem, konsolą i zadaniami sprawdzanymi automatycznie'},
    'web-dev-academy': {'name': 'Web Dev Academy', 'url': 'https://web-dev-academy.szybkie-kursiki.pl/', 'icon': 'fa-paintbrush', 'color': 'rose',
                        'desc': 'moduły HTML i CSS z podglądem na żywo i zadaniami'},
    'algorithm-lab': {'name': 'Algorithm Lab', 'url': 'https://algorithm-lab.szybkie-kursiki.pl/', 'icon': 'fa-diagram-project', 'color': 'violet',
                      'desc': 'układanie schematów blokowych, symulacja krok po kroku i testy'},
    'sql-playground': {'name': 'SQL Playground', 'url': 'https://sql-playground.szybkie-kursiki.pl/', 'icon': 'fa-database', 'color': 'green',
                       'desc': 'zapytania na prawdziwym serwerze MySQL, własna baza sklepu i zadania'},
    'schema-lab': {'name': 'Schema Lab', 'url': 'https://schema-lab.szybkie-kursiki.pl/', 'icon': 'fa-sitemap', 'color': 'teal',
                   'desc': 'rysowanie tabel i relacji, skrypt CREATE TABLE generuje się sam'},
    'byte-war': {'name': 'Byte War', 'url': 'https://byte-war.szybkie-kursiki.pl/', 'icon': 'fa-gamepad', 'color': 'slate',
                 'desc': 'gra z informatyki – misje do rozegrania na kampanii'},
    'inf03': {'name': 'Egzamin INF.03', 'url': 'https://inf03.szybkie-kursiki.pl/', 'icon': 'fa-file-pen', 'color': 'violet',
              'desc': 'arkusze CKE z edytorem PHP i bazą w przeglądarce, trener SQL i testy pisemne'},
    'net-lab': {'name': 'NetLab', 'url': 'https://net-lab.szybkie-kursiki.pl/', 'icon': 'fa-network-wired', 'color': 'blue',
                'desc': 'symulator sieci i ćwiczenia do egzaminu INF.02, sprawdzane automatycznie'},
}

# --- tytuły tematów w narzędziach (jak w narzędziach) ---
CPP = {'k01': 'Podstawowe elementy języka C++', 'k02': 'Instrukcje warunkowe i wyboru', 'k03': 'Pętle programowe', 'k04': 'Typ wyliczeniowy',
       'k05': 'Zmienne wskaźnikowe', 'k06': 'Zmienne dynamiczne', 'k07': 'Tablice statyczne', 'k08': 'Tablice i wskaźniki',
       'k09': 'Tablice dynamiczne i wektory', 'k10': 'Pętla foreach', 'k11': 'C-napisy', 'k12': 'Łańcuchy typu string', 'k13': 'Struktury',
       'k14': 'Unie', 'k15': 'Funkcje', 'k16': 'Funkcje rekurencyjne', 'k17': 'Funkcje przeciążone', 'k18': 'Funkcje inline',
       'k19': 'Funkcje matematyczne', 'k20': 'Funkcje znakowe', 'k21': 'Konwersja typu danych', 'k22': 'Funkcje we/wy',
       'o01': 'Klasy i obiekty', 'o02': 'Konstruktory i destruktory', 'o03': 'Enkapsulacja (hermetyzacja)', 'o04': 'Składowe statyczne',
       'o05': 'Dziedziczenie', 'o06': 'Polimorfizm', 'k23': 'Klasy abstrakcyjne a interfejsy', 'o08': 'Kompozycja i agregacja',
       'o09': 'Przeciążanie operatorów'}
CS = {'cs01': 'Podstawowe elementy języka C#', 'cs02': 'Instrukcje warunkowe i wyboru', 'cs03': 'Pętle programowe', 'cs04': 'Typ wyliczeniowy',
      'cs05': 'Typy wartościowe i referencyjne', 'cs06': 'Pamięć, null i Garbage Collector', 'cs07': 'Tablice', 'cs08': 'Tablice jako referencje',
      'cs09': 'Listy (List<T>)', 'cs10': 'Pętla foreach', 'cs11': 'Znaki, char[] i StringBuilder', 'cs12': 'Łańcuchy typu string',
      'cs13': 'Struktury', 'cs14': 'Krotki (tuple)', 'cs15': 'Metody', 'cs16': 'Metody rekurencyjne', 'cs17': 'Przeciążanie metod',
      'cs18': 'Wyrażenia lambda i delegaty', 'cs19': 'Klasa Math', 'cs20': 'Metody typu char', 'cs21': 'Konwersja typów',
      'cs22': 'Wejście i wyjście konsoli', 'cs23': 'Klasy i obiekty', 'cs24': 'Konstruktory', 'cs25': 'Hermetyzacja i właściwości',
      'cs26': 'Składowe statyczne', 'cs27': 'Dziedziczenie', 'cs28': 'Polimorfizm', 'cs29': 'Klasy abstrakcyjne i interfejsy',
      'cs30': 'Kompozycja i agregacja', 'cs31': 'Przeciążanie operatorów'}
PY = {'py01': 'Podstawowe elementy języka Python', 'py02': 'Instrukcje warunkowe i wyboru', 'py03': 'Pętle programowe', 'py04': 'Typ wyliczeniowy',
      'py05': 'Zmienne i referencje', 'py06': 'Pamięć, None i odśmiecanie', 'py07': 'Listy jako tablice', 'py08': 'Wycinki i kopiowanie list',
      'py09': 'Listy dynamiczne', 'py10': 'Pętla for-each', 'py11': 'Znaki i kody', 'py12': 'Napisy (str)', 'py13': 'Słowniki i struktury danych',
      'py14': 'Krotki (tuple)', 'py15': 'Funkcje', 'py16': 'Funkcje rekurencyjne', 'py17': 'Argumenty domyślne i *args', 'py18': 'Funkcje lambda',
      'py19': 'Moduł math', 'py20': 'Metody znakowe', 'py21': 'Konwersja typów i wyjątki', 'py22': 'Wejście i wyjście', 'py23': 'Klasy i obiekty',
      'py24': 'Konstruktor __init__', 'py25': 'Hermetyzacja i właściwości', 'py26': 'Atrybuty i metody klasy', 'py27': 'Dziedziczenie',
      'py28': 'Polimorfizm', 'py29': 'Klasy abstrakcyjne i interfejsy', 'py30': 'Kompozycja i agregacja',
      'py31': 'Metody specjalne (przeciążanie operatorów)'}
JS = {'js-wprowadzenie': 'Wprowadzenie do JavaScript', 'js-zmienne': 'Zmienne — let, const, var', 'js-typy': 'Typy danych',
      'js-operatory': 'Operatory', 'js-if': 'Instrukcje warunkowe', 'js-switch': 'Instrukcja wyboru switch', 'js-ternary': 'Operator trójargumentowy ?:',
      'js-petle': 'Pętle for, while, do…while', 'js-funkcje': 'Funkcje', 'js-stringi': 'Ciągi znaków', 'js-tablice': 'Tablice',
      'js-obiekty': 'Obiekty', 'js-iterowanie': 'Iterowanie po tablicach', 'js-array': 'Obiekt Array', 'js-wbudowane': 'Funkcje i obiekty wbudowane',
      'js-math': 'Obiekt Math', 'js-date': 'Obiekt Date', 'js-window': 'Obiekty window i document', 'js-dom': 'DOM — Document Object Model',
      'js-append': 'Tworzenie i dodawanie elementów', 'js-zdarzenia': 'Obsługa zdarzeń', 'js-formularze': 'Formularze i wyrażenia regularne',
      'js-zaawansowane': 'localStorage i obsługa błędów', 'js-async': 'Asynchroniczność i fetch', 'js-klasy': 'Klasy i programowanie obiektowe',
      'js-projekt': 'Projekt końcowy — lista zadań (To-Do)'}
PHP = {'php-wprowadzenie': 'Wprowadzenie — jak działa serwer', 'php-osadzanie': 'Osadzanie PHP w HTML', 'php-zmienne': 'Zmienne i stałe',
       'php-operatory': 'Operatory', 'php-warunki': 'Instrukcje warunkowe', 'php-petle': 'Pętle', 'php-tablice': 'Tablice',
       'php-szablony': 'Naprzemienne bloki PHP i HTML', 'php-funkcje': 'Funkcje', 'php-wbudowane': 'Funkcje wbudowane',
       'php-include': 'include, require i struktura projektu', 'php-pliki': 'Obsługa plików', 'php-formularze': 'Obsługa formularzy',
       'php-cookies': 'Pliki cookies', 'php-sesje': 'Sesje — logowanie i wylogowanie', 'php-bazy': 'Bazy danych — wprowadzenie',
       'php-pdo': 'Biblioteka PDO i SQL Injection', 'php-debugowanie': 'Testy i debugowanie', 'php-phpdoc': 'Komentarze i dokumentacja (PHPDoc)',
       'php-zaawansowane': 'Programowanie obiektowe (OOP)', 'php-api': 'JSON, API i wysyłanie e-maili', 'php-projekt': 'Projekt końcowy — notatnik z logowaniem'}
WD = {'h-wstep': 'Jak działa strona internetowa', 'h-szkielet': 'Szkielet dokumentu HTML', 'h-atrybuty': 'Znaczniki i ich atrybuty',
      'h-head': 'Sekcja head', 'h-narzedzia': 'Edytor, pliki, ścieżki i DevTools', 'h-tekst': 'Tekst i odsyłacze', 'h-listy': 'Listy',
      'h-grafika': 'Grafika: formaty, responsywność i SVG', 'h-tabele': 'Tabele', 'h-blokowe': 'Elementy blokowe i liniowe',
      'h-body': 'Sekcja body: nagłówki i znaczniki semantyczne', 'h-formularze': 'Formularze', 'h-multimedia': 'Multimedia',
      'h-dostepnosc': 'Dostępność, SEO i walidacja', 'c-wprowadzenie': 'Wprowadzenie do CSS', 'c-selektory': 'Selektory',
      'c-kaskada': 'Kaskada, specyficzność i dziedziczenie', 'c-kolory': 'Kolory i jednostki', 'c-typografia': 'Tekst i typografia',
      'c-pudelkowy': 'Model pudełkowy (Box Model)', 'c-tla': 'Tła i obramowanie', 'c-pozycjonowanie': 'Pozycjonowanie elementów',
      'c-pseudo': 'Pseudoklasy i pseudoelementy', 'c-flexbox': 'Flexbox', 'c-grid': 'CSS Grid', 'c-responsywnosc': 'Responsywność i media queries',
      'c-animacje': 'Animacje i przejścia', 'c-zaawansowane': 'Zaawansowane techniki', 'c-formularze': 'Stylowanie formularzy i tabel',
      'c-nowoczesny': 'Nowoczesny CSS i organizacja kodu', 'p-portfolio': 'Projekt finałowy: Twoje portfolio'}
ALG = {'pole-prostokata': 'Pole prostokąta', 'parzystosc': 'Parzysta czy nieparzysta?', 'suma-1-n': 'Suma liczb od 1 do n',
       'silnia': 'Silnia (wersja z pętlą)', 'fibonacci': 'Ciąg Fibonacciego (wersja z pętlą)', 'liczba-pierwsza': 'Czy liczba jest pierwsza?',
       'dzielniki': 'Wszystkie dzielniki', 'doskonala': 'Liczba doskonała', 'nwd': 'NWD – algorytm Euklidesa',
       'nww': 'NWW – najmniejsza wspólna wielokrotność', 'binarny': 'Zamiana na system dwójkowy', 'suma-cyfr': 'Suma cyfr liczby',
       'horner': 'Schemat Hornera', 'potega': 'Potęgowanie w pętli', 'maksimum': 'Element maksymalny', 'minimum-pozycja': 'Minimum i jego pozycja',
       'zliczanie': 'Zliczanie wystąpień', 'wyszukiwanie': 'Wyszukiwanie liniowe', 'wyszukiwanie-binarne': 'Wyszukiwanie binarne',
       'sortowanie': 'Sortowanie bąbelkowe', 'sortowanie-wybieranie': 'Sortowanie przez wybieranie', 'heron': 'Pierwiastek metodą Herona',
       'palindrom': 'Palindrom liczbowy', 'odwracanie': 'Odwracanie liczby'}
SQL_TOPICS = {'select': 'SELECT, WHERE, ORDER BY', 'functions': 'Funkcje', 'group': 'Grupowanie', 'join': 'Złączenia',
              'subquery': 'Podzapytania', 'ddl': 'Struktura tabel', 'modify': 'INSERT / UPDATE / DELETE', 'users': 'Użytkownicy i prawa'}
SQL_EX = {'struktura': 'Podgląd struktury bazy', 'select': 'SELECT — podstawy', 'where': 'Filtrowanie (WHERE)', 'order-by': 'Sortowanie (ORDER BY)',
          'tekst': 'Funkcje tekstowe', 'liczby': 'Funkcje liczbowe', 'daty': 'Funkcje daty i czasu', 'warunkowe': 'Funkcje warunkowe',
          'grupowanie': 'Agregacja i grupowanie', 'join': 'Złączenia (JOIN)', 'podzapytania': 'Podzapytania', 'union': 'Łączenie wyników (UNION)',
          'ddl': 'Struktura tabel (CREATE / ALTER / DROP)', 'insert': 'Dodawanie danych (INSERT)', 'update': 'Zmiana danych (UPDATE)',
          'delete': 'Usuwanie danych (DELETE)', 'uzytkownicy': 'Użytkownicy i uprawnienia'}


def cpp(*ids):
    return [('code-lab', f'#/cpp/{i}', f'C++: {CPP[i]}') for i in ids]


def cs(*ids):
    return [('code-lab', f'#/csharp/{i}', f'C#: {CS[i]}') for i in ids]


def py(*ids):
    return [('code-lab', f'#/python/{i}', f'Python: {PY[i]}') for i in ids]


def js(*ids):
    return [('web-academy', f'#/js/lesson/{i}', JS[i]) for i in ids]


def php(*ids):
    return [('web-academy', f'#/php/lesson/{i}', PHP[i]) for i in ids]


def wd(*ids):
    return [('web-dev-academy', f'#/modul/{i}', WD[i]) for i in ids]


def alg(*ids):
    return [('algorithm-lab', f'#/zadanie/{i}', ALG[i]) for i in ids]


def sqlz(*ids):
    return [('sql-playground', f'#/zadania/{i}', f'Zadania: {SQL_TOPICS[i]}') for i in ids]


def sqlp(*ids):
    return [('sql-playground', f'#/przyklady/{i}', f'Przykłady: {SQL_EX[i]}') for i in ids]


def schema(label='Zaprojektuj tabele i relacje'):
    return [('schema-lab', '', label)]


def game(mission):
    return [('byte-war', '', f'Misja „{mission}”')]


NET = {
    'l1': 'Lekcja „Pierwsze kroki”', 'l2': 'Lekcja „Okablowanie”', 'l3': 'Lekcja „Adresacja IPv4 i ping”', 'l4': 'Lekcja „Diagnostyka i tablica MAC”',
    'l5': 'Lekcja „Usługi serwera: DHCP, DNS, HTTP”', 'l6': 'Lekcja „Sieci wirtualne VLAN”', 'l7': 'Lekcja „Routing między sieciami”',
    'l8': 'Lekcja „Wi-Fi, NAT i dostęp do Internetu”', 'l9': 'Lekcja „Projekty i tryb egzaminu”',
    't1': 'Zadanie 1: LAN z przełącznikiem', 't2': 'Zadanie 2: dwa komputery bezpośrednio', 't3': 'Zadanie 3: serwer DHCP, DNS i HTTP',
    't4': 'Zadanie 4: VLAN-y', 't5': 'Zadanie 5: Router-on-a-Stick', 't6': 'Zadanie 6: Wi-Fi i Internet', 't7': 'Zadanie 7: ruter SOHO',
    't8': 'Zadanie 8: serwer i drukarka',
    'a1': 'Arkusz A1: VLAN, DNS i WWW', 'a2': 'Arkusz A2: DHCP na serwerze', 'a3': 'Arkusz A3: Wi-Fi i laptop', 'a4': 'Arkusz A4: przekierowanie portów',
    'a5': 'Arkusz A5: adresacja /28', 'a6': 'Arkusz A6: VLAN 10 i 20', 'a7': 'Arkusz A7: dobór kabli', 'a9': 'Arkusz A9: VLAN i Wi-Fi', 'a10': 'Arkusz A10: pełny egzamin',
    'zadania': 'Panel zadań: „Znajdź błąd”',
    'cabling': 'Moduł „Okablowanie”', 'addressing': 'Moduł „Adresacja”', 'winserver': 'Moduł „Windows Server”', 'linux': 'Moduł „Terminal Linux”',
    'scripts': 'Moduł „Skrypty bash i .cmd”', 'hardware': 'Moduł „Identyfikacja podzespołów”', 'assembly': 'Moduł „Montaż komputera”', 'cost': 'Moduł „Kosztorys”',
}


def net(*ids, label=None):
    def path(i):
        if i == 'zadania':
            return '#/zadania'
        if i[1:].isdigit():
            return f"#/{ {'l': 'lekcja', 't': 'zadanie', 'a': 'arkusz'}[i[0]]}/{i}"
        return f'#/modul/{i}'
    return [('net-lab', path(i), label or NET[i]) for i in ids]


EX_SHEETS = [('inf03', '#/arkusze', 'Arkusze praktyczne INF.03')]
EX_SQL = [('inf03', '#/sql', 'Trener SQL: zapytania z arkuszy')]

ALG_PATH = [('algorithm-lab', '#/sciezka', 'Ścieżka nauki: algorytmy liniowe, warunkowe i pętle')]

LINKS = {
    'kurs-html': {
        'wprowadzenie': wd('h-wstep'),
        'pierwsza-strona': wd('h-szkielet'),
        'znaczniki-oraz-ich-atrybuty': wd('h-atrybuty') + game('Kod Strony'),
        'sekcja-naglowka-strony': wd('h-head'),
        'dev-tools-oraz-praca-z-przegladarka': wd('h-narzedzia'),
        'tekst-i-odsylacze': wd('h-tekst'),
        'listy': wd('h-listy'),
        'wstawianie-grafiki': wd('h-grafika'),
        'tabele': wd('h-tabele'),
        'elementy-blokowe': wd('h-blokowe'),
        'struktura-strony-internetowej': wd('h-body'),
        'formularze': wd('h-formularze'),
        'multimedia': wd('h-multimedia'),
        'dostepnosc-seo-i-walidacja': wd('h-dostepnosc'),
        'projekt-koncowy': wd('p-portfolio'),
    },
    'kurs-css': {
        'wprowadzenie': wd('c-wprowadzenie'),
        'selektory': wd('c-selektory'),
        'kaskada-specyficznosc-i-dziedziczenie': wd('c-kaskada'),
        'kolory-i-jednostki': wd('c-kolory') + game('Mikser RGB'),
        'tekst-i-typografia': wd('c-typografia'),
        'model-pudelkowy': wd('c-pudelkowy'),
        'tla-i-obramowania': wd('c-tla'),
        'pozycjonowanie-elementow': wd('c-pozycjonowanie'),
        'pseudoklasy-i-pseudoelementy': wd('c-pseudo'),
        'flexbox': wd('c-flexbox'),
        'grid-layout-dodatek': wd('c-grid'),
        'responsywnosc-i-media-queries': wd('c-responsywnosc'),
        'animacje-i-przejscia': wd('c-animacje'),
        'zaawansowane-techniki': wd('c-zaawansowane'),
        'formularze-i-tabele': wd('c-formularze'),
        'organizacja-i-dobre-praktyki': wd('c-nowoczesny'),
        'projekt-koncowy': wd('p-portfolio'),
    },
    'podstawy-python': {
        'wprowadzenie': py('py01'),
        'zmienne': py('py01'),
        'operatory': py('py01'),
        'funkcje-wbudowane': py('py22', 'py19'),
        'instrukcje-warunkowe': py('py02') + alg('parzystosc'),
        'petle': py('py03') + alg('suma-1-n'),
        'ciagi-znakow': py('py12', 'py11', 'py20'),
        'listy': py('py07', 'py08', 'py09', 'py10', 'py05'),
        'krotki-i-zakresy': py('py14'),
        'slowniki': py('py13'),
        'funkcje': py('py15', 'py17', 'py18', 'py16'),
        'obsluga-wyjatkow': py('py21'),
        'moduly-i-srodowisko-wirtualne': py('py19', 'py04'),
    },
    'programowanie-obiektowe-python': {
        'wprowadzenie': py('py23'),
        'atrybuty-i-metody': py('py23', 'py24'),
        'hermetyzacja': py('py25'),
        'dziedziczenie': py('py27'),
        'polimorfizm': py('py28', 'py31'),
        'zaawansowane-techniki': py('py29', 'py26'),
        'oop-w-praktyce': py('py30'),
    },
    'bazy-danych': {
        'wprowadzenie': sqlp('struktura', 'select'),
        'projektowanie-baz-danych': schema() + game('Architekt Relacji'),
        'zapytania-wybierajace-dql': sqlp('select') + sqlz('select'),
        'warunki-w-zapytaniach': sqlp('where') + sqlz('select'),
        'sortowanie': sqlp('order-by') + sqlz('select'),
        'funkcje-wbudowane': sqlp('tekst', 'liczby', 'daty', 'warunkowe') + sqlz('functions'),
        'agregacja-i-grupowanie': sqlp('grupowanie') + sqlz('group'),
        'zlaczenia-w-zapytaniach': sqlp('join') + sqlz('join'),
        'podzapytania': sqlp('podzapytania', 'union') + sqlz('subquery'),
        'polecenia-ddl': sqlp('ddl') + sqlz('ddl') + schema('Zaprojektuj tabele i pobierz skrypt CREATE TABLE'),
        'polecenia-dml': sqlp('insert', 'update', 'delete') + sqlz('modify'),
        'administrowanie': sqlp('uzytkownicy') + sqlz('users'),
        'podstawy-bezpieczenstwa': sqlz('users'),
        'projekt-koncowy': schema(),
    },
    'kurs-javascript': {
        'wprowadzenie': js('js-wprowadzenie'),
        'zmienne': js('js-zmienne'),
        'typy-danych': js('js-typy'),
        'operatory': js('js-operatory'),
        'instrukcje-warunkowe': js('js-if'),
        'instrukcja-wyboru': js('js-switch'),
        'operator-trojargumentowy': js('js-ternary'),
        'petle': js('js-petle'),
        'funkcje': js('js-funkcje'),
        'ciagi-znakow': js('js-stringi'),
        'tablice': js('js-tablice', 'js-array'),
        'obiekty': js('js-obiekty'),
        'iterowanie-po-tablicach': js('js-iterowanie'),
        'funkcje-wbudowane': js('js-wbudowane', 'js-math', 'js-date'),
        'obiekt-window-i-document': js('js-window'),
        'dom': js('js-dom', 'js-append'),
        'obsluga-zdarzen': js('js-zdarzenia', 'js-formularze'),
        'projekt-koncowy': js('js-zaawansowane', 'js-projekt'),
    },
    'kurs-php': {
        'wprowadzenie': php('php-wprowadzenie'),
        'osadzanie-skryptu-php-w-kodzie-html': php('php-osadzanie', 'php-szablony'),
        'zmienne-i-stale-w-php': php('php-zmienne'),
        'operatory': php('php-operatory'),
        'instrukcje-warunkowe': php('php-warunki'),
        'petle': php('php-petle'),
        'tablice': php('php-tablice'),
        'funkcje-w-php': php('php-funkcje'),
        'funkcje-wbudowane': php('php-wbudowane'),
        'obsluga-plikow': php('php-pliki', 'php-include'),
        'obsluga-formularzy': php('php-formularze'),
        'obsluga-formularzy-cz-2': php('php-formularze'),
        'pliki-cookies': php('php-cookies'),
        'sesje': php('php-sesje'),
        'bazy-danych-w-php': php('php-bazy'),
        'biblioteka-pdo': php('php-pdo'),
        'testy-i-debugowanie': php('php-debugowanie', 'php-phpdoc'),
        'projekt-koncowy': php('php-projekt', 'php-zaawansowane'),
    },
    'programowanie-obiektowe-c': {
        'podstawowe-elementy-jezyka-c': cpp('k01'),
        'zmienne-typy-i-operatory': cpp('k01'),
        'instrukcje-warunkowe-i-wyboru': cpp('k02'),
        'petle-programowe': cpp('k03'),
        'funkcje': cpp('k15'),
        'funkcje-przeciazone': cpp('k17'),
        'funkcje-inline': cpp('k18'),
        'funkcje-rekurencyjne': cpp('k16'),
        'tablice-statyczne': cpp('k07'),
        'petla-foreach': cpp('k10'),
        'c-napisy': cpp('k11'),
        'lancuchy-typu-string': cpp('k12'),
        'funkcje-znakowe': cpp('k20'),
        'funkcje-matematyczne': cpp('k19'),
        'konwersja-typu-danych': cpp('k21'),
        'typ-wyliczeniowy': cpp('k04'),
        'struktury': cpp('k13'),
        'c-unie': cpp('k14'),
        'zmienne-wskaznikowe': cpp('k05'),
        'tablice-i-wskazniki': cpp('k08'),
        'zmienne-dynamiczne': cpp('k06'),
        'tablice-dynamiczne-i-wektory': cpp('k09'),
        'funkcje-wewy': cpp('k22'),
        'klasy-i-obiekty': cpp('o01', 'o03', 'o04'),
        'konstruktory-i-destruktory': cpp('o02'),
        'dziedziczenie': cpp('o05'),
        'polimorfizm-i-funkcje-wirtualne': cpp('o06'),
        'roznice-miedzy-klasami-abstrakcyjnymi-a-interfejsami': cpp('k23'),
        'przeciazanie-operatorow': cpp('o09'),
        'projekt-koncowy': cpp('o08'),
    },
    'podstawy-programowania-c': {
        'wprowadzenie-do-jezyka-c': cs('cs01'),
        'wprowadzanie-i-wyprowadzanie-danych-na-konsole': cs('cs22'),
        'typy-danych-zmienne-stale-i-konwersja-typow': cs('cs01', 'cs21'),
        'operatory-w-jezyku-c': cs('cs01'),
        'instrukcje-warunkowe': cs('cs02'),
        'petle-w-jezyku-c': cs('cs03'),
        'metody-tworzenie-i-wywolywanie': cs('cs15'),
        'przeciazanie-metod': cs('cs17'),
        'metody-rekurencyjne': cs('cs16'),
        'klasa-math': cs('cs19'),
        'tablice-w-jezyku-c': cs('cs07'),
        'tablice-jako-referencje': cs('cs08'),
        'petla-foreach': cs('cs10'),
        'listy-list-t': cs('cs09'),
        'wyrazenia-lambda-i-delegaty': cs('cs18'),
        'typy-lancuchowe': cs('cs12'),
        'metody-typu-char': cs('cs20'),
        'znaki-char-i-stringbuilder': cs('cs11'),
        'struktury-i-typy-wyliczeniowe': cs('cs13', 'cs04'),
        'krotki-tuple': cs('cs14'),
        'typy-wartosciowe-i-referencyjne-ref-i-out': cs('cs05'),
        'pamiec-null-i-garbage-collector': cs('cs06'),
        'klasy': cs('cs23'),
        'konstruktory': cs('cs24'),
        'hermetyzacja-i-wlasciwosci': cs('cs25'),
        'skladowe-statyczne': cs('cs26'),
        'dziedzicznie': cs('cs27'),
        'polimorfizm': cs('cs28'),
        'klasy-abstrakcyjne-i-interfejsy-w-praktyce': cs('cs29'),
        'interfejsy': cs('cs29'),
        'kompozycja-i-agregacja': cs('cs30'),
        'przeciazanie-operatorow': cs('cs31'),
    },
    'algorytmika': {
        'algorytm-i-schemat-blokowy': ALG_PATH + alg('pole-prostokata', 'parzystosc', 'suma-1-n'),
        'liczby-pierwsze-i-dzielniki': alg('liczba-pierwsza', 'dzielniki', 'doskonala') + game('Łowca Pierwszych'),
        'nwd-i-nww': alg('nwd', 'nww'),
        'systemy-liczbowe': alg('binarny', 'suma-cyfr') + game('Binarny Reaktor'),
        'schemat-hornera-i-potegowanie': alg('horner', 'potega'),
        'rekurencja': alg('silnia', 'fibonacci') + py('py16') + cpp('k16'),
        'wyszukiwanie-liniowe': alg('maksimum', 'minimum-pozycja', 'zliczanie', 'wyszukiwanie'),
        'wyszukiwanie-binarne': alg('wyszukiwanie-binarne'),
        'sortowanie-proste': alg('sortowanie', 'sortowanie-wybieranie') + game('Sortownia'),
        'metoda-polowienia': alg('heron'),
        'algorytmy-na-tekstach': alg('palindrom', 'odwracanie') + py('py12'),
        'stos-kolejka-onp': py('py09'),
    },
    'inf-03': {
        'inkscape-obrobka-o-tworzenie-grafiki-wektorowej': game('Piksel czy Wektor?'),
        'mysql-tworzenie-struktury-bazy-danych': schema() + sqlp('ddl') + sqlz('ddl') + EX_SQL,
        'mysql-proste-wyszukiwanie-select': sqlp('select') + sqlz('select') + EX_SQL,
        'mysql-wyszukiwanie-z-warunkami-where': sqlp('where') + sqlz('select') + EX_SQL,
        'mysql-sortowanie-order-by': sqlp('order-by') + sqlz('select') + EX_SQL,
        'grupowanie-group-by-i-having': sqlp('grupowanie') + sqlz('group') + EX_SQL,
        'zlaczenia-w-zapytaniach-join': sqlp('join') + sqlz('join') + EX_SQL,
        'mysql-funkcje-wbudowane': sqlp('tekst', 'daty') + sqlz('functions') + EX_SQL,
        'mysql-zarzadzanie-uzytkownikami-i-uprawnienia': sqlp('uzytkownicy') + sqlz('users'),
        'html-szkielet-strony-i-semantyka-html': wd('h-szkielet', 'h-body'),
        'html-formularze': wd('h-formularze') + EX_SHEETS,
        'css-box-model-tekst-tlo-i-kolory': wd('c-pudelkowy', 'c-typografia', 'c-tla'),
        'css-uklad-strony-layout': wd('c-flexbox', 'c-grid') + EX_SHEETS,
        'javascript-dom-pobieranie-i-zmiana-elementow': js('js-dom'),
        'javascript-zdarzenia-i-walidacja-formularza': js('js-zdarzenia', 'js-formularze') + EX_SHEETS,
        'javascript-obliczenia-string-i-math': js('js-stringi', 'js-math'),
        'php-polaczenie-z-baza-i-select': php('php-bazy') + EX_SHEETS,
        'php-dodawanie-danych-do-bazy': php('php-formularze', 'php-bazy') + EX_SHEETS,
        'php-pelna-strona-z-logika': php('php-szablony', 'php-include') + EX_SHEETS,
        'mysql-najtrudniejsze-zadania-egzaminacyjne': sqlz('subquery', 'join') + EX_SQL,
        'javascript-najtrudniejsze-zadania-egzaminacyjne': EX_SHEETS,
        'php-najtrudniejsze-zadania-egzaminacyjne': EX_SHEETS,
    },
    'linux': {
        'terminal-twoje-glowne-narzedzie': net('linux'),
        'architektura-i-uprawnienia': net('linux', label='Moduł „Terminal Linux”: użytkownicy i uprawnienia'),
        'sieci-i-praca-zdalna': net('linux', label='Moduł „Terminal Linux”: konfiguracja sieci') + net('l1'),
        'automatyzacja-bash-scripting': net('scripts'),
    },
    'podstawy-informatyki': {
        'elementy-i-funkcje-systemu-komputerowego': net('assembly'),
        'parametry-urzadzen-techniki-komputerowej': net('hardware'),
    },
    'inf-02': {
        'egzamin-inf-02': net('l1'),
        'podzespoly-i-montaz-komputera': net('assembly'),
        'identyfikacja-podzespolow': net('hardware'),
        'kosztorys-w-arkuszu': net('cost'),
        'okablowanie-sieciowe': net('cabling', 'l2'),
        'adresacja-ipv4': net('l3', 'addressing'),
        'podzial-na-podsieci': net('addressing', 'a5'),
        'przelacznik-i-siec-lan': net('t1', 't2', 'l4'),
        'ruter-wan-lan-nat': net('t7', 'a4'),
        'siec-wi-fi': net('l8', 't6', 'a3'),
        'vlan-i-trunk': net('l6', 't4', 'a1', 'a6'),
        'routing': net('l7', 't5'),
        'dhcp-dns-www': net('l5', 't3', 'a2'),
        'drukarka-sieciowa': net('t8'),
        'diagnostyka-sieci': net('zadania', 'l4'),
        'windows-stacja-robocza': net('scripts'),
        'windows-server-active-directory': net('winserver'),
        'windows-server-udzialy-gpo': net('winserver'),
        'linux-serwer': net('linux'),
        'skrypty-bash-cmd': net('scripts'),
        'powtorka-czesc-pisemna': net('assembly', 'hardware', 'addressing'),
        'probny-arkusz': net('l9', 'a9', 'a10'),
    },
}


def links_for(course_slug, lesson_slug):
    """Lista narzędzi z linkami dla lekcji: [{name, url, icon, color, desc, links: [{url, label}]}] w kolejności pierwszego wystąpienia."""
    out = {}
    for tool, path, label in LINKS.get(course_slug, {}).get(lesson_slug, []):
        t = TOOLS[tool]
        entry = out.setdefault(tool, {**t, 'id': tool, 'links': []})
        entry['links'].append({'url': t['url'] + path, 'label': label})
    return list(out.values())
