#!/bin/bash
# Hace una copia cifrada (AES-256) de mis-datos/, donde está todo lo tuyo, y la abre para comprobar que sirve.
# La contraseña la escribes tú: no se guarda en ningún lado. Si la olvidas, nadie puede abrir el respaldo.
# Uso: bash respaldar.sh [carpeta destino]
set -euo pipefail
umask 077
app="$(cd "$(dirname "$0")/.." && pwd)"
origen="${RESPALDO_ORIGEN:-$app/mis-datos}"
destino="${1:-$HOME/Desktop}"
archivo="$destino/Respaldo Mis Finanzas $(date +%Y-%m-%d).dmg"
[ -d "$destino" ] || { echo "No existe la carpeta $destino"; exit 1; }
[ -e "$archivo" ] && { echo "Ya hay un respaldo de hoy: $archivo"; exit 1; }
tmp="$(mktemp -d)"; vol=""
limpiar() { [ -n "$vol" ] && hdiutil detach "$vol" -quiet 2>/dev/null; rm -rf "$tmp"; }
trap limpiar EXIT

echo "Voy a respaldar: $origen"
echo "Escribe una contraseña para el respaldo (mínimo 12 letras; no se ve mientras escribes)."
read -rs -p "Contraseña: " c1; echo
read -rs -p "Otra vez:   " c2; echo
[ "$c1" = "$c2" ] || { echo "No coinciden. No se hizo nada."; exit 1; }
[ ${#c1} -ge 12 ] || { echo "Muy corta. No se hizo nada."; exit 1; }

echo "Cifrando…"
printf %s "$c1" | hdiutil create -quiet -stdinpass -encryption AES-256 -format UDZO -fs APFS \
  -volname "Respaldo Mis Finanzas" -srcfolder "$origen" "$tmp/r.dmg"
echo "Comprobando que se abre y está completo…"
mkdir "$tmp/v"
printf %s "$c1" | hdiutil attach -quiet -stdinpass -readonly -nobrowse -mountpoint "$tmp/v" "$tmp/r.dmg"
vol="$tmp/v"
huellas() { (cd "$1" && find . -type f ! -name .DS_Store ! -path './.*/*' -print0 | sort -z | xargs -0 shasum -a 256); }
huellas "$origen" > "$tmp/a"; huellas "$vol" > "$tmp/b"
if ! diff "$tmp/a" "$tmp/b" > "$tmp/d"; then
  echo "Algo no coincide; no guardé el respaldo. Cierra Mis Finanzas y vuelve a intentarlo."; head -5 "$tmp/d"; exit 1
fi
n=$(wc -l < "$tmp/a" | tr -d ' ')
hdiutil detach "$vol" -quiet; vol=""
mv "$tmp/r.dmg" "$archivo"
echo "Listo: $n archivos, iguales a los originales."
echo "$archivo ($(du -h "$archivo" | cut -f1 | tr -d ' '))"
echo "Ahora cópialo fuera de esta Mac: una USB, un disco o tu nube. Va cifrado."
