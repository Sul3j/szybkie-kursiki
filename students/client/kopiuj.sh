#!/bin/sh
# Kopiuje moduł konta do narzędzia: ./kopiuj.sh ~/sql-playground
set -eu
src=$(dirname "$0")
if [ -d "$1/src" ]; then js="$1/src/konto" html="$1/public"   # Vite
else js="$1/js/konto" html="$1"                               # bez buildu (byte-war)
fi
mkdir -p "$js" "$html"
cp "$src/sk-konto.js" "$js/sk-konto.js"
cp "$src/sk-wyloguj.html" "$html/sk-wyloguj.html"
