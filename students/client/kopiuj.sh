#!/bin/sh
# Kopiuje moduł konta do narzędzia z Vite: ./kopiuj.sh ~/sql-playground
set -eu
src=$(dirname "$0")
mkdir -p "$1/src/konto" "$1/public"
cp "$src/sk-konto.js" "$1/src/konto/sk-konto.js"
cp "$src/sk-wyloguj.html" "$1/public/sk-wyloguj.html"
