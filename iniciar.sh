#!/bin/zsh
# Importa los PDFs nuevos de mis-datos/estados y abre el dashboard.
cd "${0:A:h}"
python3 importar.py && (sleep 1; open "http://127.0.0.1:8765") &
python3 -u servidor.py
