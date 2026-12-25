"""Limit nieudanych logowań. Cała pracownia ma jeden adres IP, więc sam adres nigdy nikogo nie blokuje:

- para login + IP: po 5 błędach 30 s przerwy, po 10 błędach 5 min,
- login z dowolnych adresów: po 60 błędach 5 min,
- IP z ponad 150 błędami (zgadywanie wielu loginów): login, na którym już była pomyłka, musi poczekać;
  uczeń, który od razu wpisze dobre hasło, wchodzi normalnie.
Okno liczenia to 15 minut. Zapis próby idzie przed sprawdzeniem hasła, więc równoległe próby nie omijają limitu.
"""
from datetime import timedelta

from django.db.models import Max
from django.utils import timezone
from django.utils.crypto import salted_hmac

from contact.ratelimit import client_ip

from .models import LoginFailure

WINDOW = timedelta(minutes=15)
SHORT, LONG = timedelta(seconds=30), timedelta(minutes=5)


def _hmac(kind, value):
    return salted_hmac(f"students.login.{kind}", value, algorithm="sha256").hexdigest()


def _keys(request, login):
    ip = str(client_ip(request))
    return {"pair_key": _hmac("pair", f"{login}|{ip}"), "login_key": _hmac("login", login), "ip_key": _hmac("ip", ip)}


def begin(request, login):
    """(próba, 0) albo (None, ile sekund czekać)."""
    now = timezone.now()
    LoginFailure.objects.filter(created_at__lte=now - WINDOW).delete()
    keys = _keys(request, login)
    pair = LoginFailure.objects.filter(pair_key=keys["pair_key"])
    tried = pair.count()
    delay, last_of = None, pair
    if tried >= 10:
        delay = LONG
    elif tried >= 5:
        delay = SHORT
    elif LoginFailure.objects.filter(login_key=keys["login_key"]).count() >= 60:
        delay, last_of = LONG, LoginFailure.objects.filter(login_key=keys["login_key"])
    elif tried and LoginFailure.objects.filter(ip_key=keys["ip_key"]).count() >= 150:
        delay = LONG
    if delay:
        left = (last_of.aggregate(m=Max("created_at"))["m"] + delay - now).total_seconds()
        if left > 0:
            return None, int(left) + 1
    return LoginFailure.objects.create(**keys), 0


def succeeded(attempt):
    LoginFailure.objects.filter(pair_key=attempt.pair_key).delete()
