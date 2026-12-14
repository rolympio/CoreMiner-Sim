#!/bin/sh
# Uso: sh tools/rodar.sh 04   (CM_LANG=en|es para narração em outro idioma)
# Antigo: sh tools/rodar.sh 04  -> normaliza áudios, grava, monta mídia. (API :8000 e interface :5173 no ar)
cd "$(dirname "$0")/.." || exit 1
until mkdir "${TEMP:-/tmp}/coreminer.lock" 2>/dev/null; do sleep 5; done
trap 'rmdir "${TEMP:-/tmp}/coreminer.lock"' EXIT
S=${CM_LANG:+-$CM_LANG}
a=originais/$1$S/audio
for d in $a/s??; do [ -d "$d" ] && mv "$d"/*.mp3 "$d.mp3" && rmdir "$d"; done
rm -rf originais/$1$S/video originais/$1$S/capturas/*
node tools/gravar-$1.mjs && node tools/montar.mjs $1
