"""Tworzenie kont, hasła startowe i trwałe usuwanie."""
import re
import secrets
from concurrent.futures import ThreadPoolExecutor

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db import transaction

from .models import Student

MAX_ROWS = 60
# Bez znaków, które łatwo pomylić na wydruku (0/o, 1/l/i)
PASSWORD_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"
PASSWORD_LENGTH = 8
WORDS = """
sowa lis bobr wilk rys kuna borsuk jelen sarna zubr losos sum karp okon pstrag delfin foka mors orka rekin krab homar
rak zolw jaszczur gekon kameleon traszka zaba ropucha bocian czapla zuraw labedz kaczka perkoz mewa rybitwa sokol
jastrzab orzel kania puchacz dudek kos drozd szpak wrona kruk kawka sroka sikora wrobel zieba czyzyk gil slowik
jaskolka jerzyk dzieciol papuga tukan pingwin strus kiwi emu panda koala kangur wombat lama alpaka wielblad zyrafa
zebra gepard lampart puma jaguar tygrys lew ocelot manul szop surykatka mangusta wydra gronostaj lasica chomik
wiewiorka jez kret nietoperz ryjowka zajac krolik pika bizon jak muflon kozica renifer tapir leniwiec mrowkojad
klon dab buk jesion brzoza lipa sosna swierk jodla modrzew cis wierzba topola olcha jarzebina kasztan
kometa planeta orbita satelita rakieta saturn jowisz mars neptun merkury wulkan gejzer lodowiec fiord laguna wyspa
bursztyn szafir rubin topaz opal granit bazalt kwarc
""".split()


class RosterError(ValueError):
    """Lista komunikatów, po jednym na błędny wiersz."""


def parse_roster(text, taken_numbers=()):
    """„AG, 12” w każdym wierszu → [(inicjały, numer)]. Albo cała lista jest poprawna, albo nie powstaje żadne konto."""
    rows, errors, seen = [], [], set(taken_numbers)
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"\s*([^\W\d_]{1,4})\s*[,;\t]\s*(\d{1,2})\s*", line.replace(".", ""))
        if not match or int(match[2]) == 0:
            errors.append(f"Wiersz {line_no}: wpisz inicjały (do 4 liter) i numer, np. „AG, 12”.")
            continue
        number = int(match[2])
        if number in seen:
            errors.append(f"Wiersz {line_no}: numer {number} już jest w tej klasie lub powtarza się na liście.")
            continue
        seen.add(number)
        rows.append((match[1].upper(), number))
    if len(rows) > MAX_ROWS:
        errors.append(f"Najwyżej {MAX_ROWS} uczniów naraz.")
    if not rows and not errors:
        errors.append("Wklej co najmniej jeden wiersz.")
    if errors:
        raise RosterError(errors)
    return rows


def new_password():
    return "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(PASSWORD_LENGTH))


def new_passwords(count):
    """[(hasło, hash)]. Hash trwa ok. pół sekundy i zwalnia GIL, więc wątki skracają czekanie przy całej klasie."""
    passwords = [new_password() for _ in range(count)]
    with ThreadPoolExecutor(4) as pool:
        return list(zip(passwords, pool.map(make_password, passwords)))


def new_login():
    users = get_user_model().objects
    for attempt in range(200):
        digits = 2 if attempt < 100 else 4
        login = f"{secrets.choice(WORDS)}{secrets.randbelow(9 * 10 ** (digits - 1)) + 10 ** (digits - 1)}"
        if not users.filter(username=login).exists():
            return login
    raise RuntimeError("Nie udało się wylosować wolnego loginu.")


@transaction.atomic
def create_students(school_class, rows):
    """Zwraca [(uczeń, hasło startowe)]. Hasła nie są nigdzie zapisywane, w bazie zostaje tylko hash."""
    created = []
    for (initials, number), (password, hashed) in zip(rows, new_passwords(len(rows))):
        user = get_user_model().objects.create(username=new_login(), password=hashed)
        created.append((Student.objects.create(
            user=user, school_class=school_class, initials=initials, number=number), password))
    return created


@transaction.atomic
def reset_passwords(students):
    """Nowe hasła startowe. Zmiana hasha unieważnia też wszystkie otwarte sesje ucznia."""
    result = []
    students = list(students)
    for student, (password, hashed) in zip(students, new_passwords(len(students))):
        student.user.password = hashed
        student.user.save(update_fields=["password"])
        student.must_change_password = True
        student.save(update_fields=["must_change_password"])
        result.append((student, password))
    return result


@transaction.atomic
def delete_students(students):
    """Usuwa konto razem z danymi i wszystkimi zdarzeniami (CASCADE od konta Django)."""
    ids = list(students.values_list("user_id", flat=True))
    get_user_model().objects.filter(pk__in=ids, is_staff=False).delete()
    return len(ids)
