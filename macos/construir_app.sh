#!/bin/zsh
# Construye "Mis Finanzas.app" dentro de esta carpeta. Arrástrala al Dock.
# Uso: ./construir_app.sh
# Si mueves la carpeta a otro lado, vuelve a correr este script.
set -e
MACOS="${0:A:h}"
APP_DIR="${MACOS:h}"
DEST="$APP_DIR/Mis Finanzas.app"
TMP="${TMPDIR:-/tmp}/misfinanzas-build"
rm -rf "$TMP" && mkdir -p "$TMP/AppIcon.iconset"

mkdir -p "$APP_DIR/mis-datos/data"
echo "Dibujando ícono..."
swiftc -O "$MACOS/icono.swift" -o "$TMP/icono" 2> >(grep -v xcrun_db >&2)
"$TMP/icono" "$TMP/icono.png"
for s in 16 32 128 256 512; do
  sips -z $s $s "$TMP/icono.png" --out "$TMP/AppIcon.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$TMP/icono.png" --out "$TMP/AppIcon.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$TMP/AppIcon.iconset" -o "$TMP/AppIcon.icns"

echo "Armando la app..."
rm -rf "$DEST"
mkdir -p "$DEST/Contents/MacOS" "$DEST/Contents/Resources"
cp "$TMP/AppIcon.icns" "$DEST/Contents/Resources/"
# Binario, no script: a un script macOS le niega Documentos sin preguntar (ver lanzador.swift).
sed "s|__APP_DIR__|$APP_DIR|" "$MACOS/lanzador.swift" > "$TMP/main.swift"
swiftc -O "$TMP/main.swift" -o "$DEST/Contents/MacOS/MisFinanzas" 2> >(grep -v xcrun_db >&2)
cat > "$DEST/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Mis Finanzas</string>
  <key>CFBundleDisplayName</key><string>Mis Finanzas</string>
  <key>CFBundleIdentifier</key><string>local.misfinanzas.app</string>
  <key>CFBundleExecutable</key><string>MisFinanzas</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSDocumentsFolderUsageDescription</key><string>Aquí están tus estados de cuenta y la base de datos de Mis Finanzas.</string>
</dict>
</plist>
EOF
xattr -cr "$DEST"
codesign --force --sign - "$DEST"   # firma local: identifica a la app ante macOS
echo "Listo: $DEST"
