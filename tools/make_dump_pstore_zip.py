#!/usr/bin/env python3
"""Genera dump-pstore.zip, un zip flashable para OrangeFox/TWRP que copia
/sys/fs/pstore y diagnostico del arranque a /sdcard/pstore-4.9 y /cache/pstore-4.9.

El zip usa el mecanismo estandar de TWRP/OrangeFox: updater-script con la
primera linea "#MAGISK" hace que el recovery ejecute update-binary como
script de shell (argumentos: api, outfd, zip). No requiere comandos manuales
ni ADB: se flashea desde OrangeFox y deja los archivos en la tarjeta interna.

La generacion es reproducible: entradas en orden fijo, timestamps fijos y
permisos fijos.
"""

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

FECHA_ZIP = (1980, 1, 1, 0, 0, 0)

UPDATER_SCRIPT = "#MAGISK\n"

UPDATE_BINARY = r'''#!/sbin/sh
# dump-pstore.zip: captura /sys/fs/pstore y diagnostico a /sdcard/pstore-4.9
# y /cache/pstore-4.9. Para OrangeFox/TWRP (updater-script "#MAGISK").
OUTFD="$2"

ui_print() {
  echo "ui_print $1" >> /proc/self/fd/$OUTFD 2>/dev/null
  echo "ui_print" >> /proc/self/fd/$OUTFD 2>/dev/null
}

SRC=/sys/fs/pstore
TMP=/tmp/pstore-4.9

ui_print "dump-pstore 4.9: capturando pstore"

rm -rf "$TMP"
mkdir -p "$TMP" 2>/dev/null

# Asegurar /sdcard si el recovery no lo monto (fallback a userdata f2fs).
if [ ! -d /sdcard ] || [ ! -w /sdcard ]; then
  mkdir -p /sdcard 2>/dev/null
  mount /sdcard 2>/dev/null
fi
if [ ! -w /sdcard ]; then
  mount -t f2fs /dev/block/bootdevice/by-name/userdata /data 2>/dev/null
  if [ -d /data/media/0 ]; then
    mkdir -p /sdcard 2>/dev/null
    mount --bind /data/media/0 /sdcard 2>/dev/null
  fi
fi
if [ ! -w /sdcard ]; then
  mkdir -p /data/media/0 2>/dev/null
  if [ -d /data/media/0 ]; then
    ln -sf /data/media/0 /sdcard 2>/dev/null
  fi
fi

{
  echo "== date =="
  date 2>&1
  echo "== uptime =="
  cat /proc/uptime 2>&1
  echo "== /proc/version =="
  cat /proc/version 2>&1
  echo "== /proc/cmdline =="
  cat /proc/cmdline 2>&1
  echo "== /proc/mounts =="
  cat /proc/mounts 2>&1
  echo "== ls -la $SRC =="
  ls -la "$SRC" 2>&1
  if [ -d "$SRC" ]; then
    for f in "$SRC"/*; do
      [ -e "$f" ] || continue
      echo "== size $f =="
      wc -c < "$f" 2>&1
    done
  fi
} > "$TMP/info.txt" 2>&1

dmesg > "$TMP/dmesg.txt" 2>&1 || true

if [ -d "$SRC" ]; then
  for f in "$SRC"/*; do
    [ -f "$f" ] || continue
    b=${f##*/}
    cat "$f" > "$TMP/$b" 2>/dev/null || cp -f "$f" "$TMP/$b" 2>/dev/null
  done
fi

ls -l "$TMP" > "$TMP/ls-output.txt" 2>&1

# Destinos: /sdcard (tarjeta interna, visible en Android) y /cache (respaldo).
DEST=""
for base in /sdcard /data/media/0 /cache; do
  [ -d "$base" ] || continue
  mkdir -p "$base/pstore-4.9" 2>/dev/null || continue
  if cp -f "$TMP"/* "$base/pstore-4.9"/ 2>/dev/null; then
    ui_print "Copiado a $base/pstore-4.9"
    [ -z "$DEST" ] && DEST="$base/pstore-4.9"
  else
    ui_print "AVISO: no se pudo copiar a $base/pstore-4.9"
  fi
done

if [ -z "$DEST" ]; then
  ui_print "ERROR: sin destino escribible; archivos solo en $TMP"
else
  ui_print "Archivos:"
  for f in "$TMP"/*; do
    b=${f##*/}
    ui_print "  $b ($(wc -c < "$f" 2>/dev/null) bytes)"
  done
  if grep -l "PT49" "$TMP"/* >/dev/null 2>&1; then
    ui_print "Marcadores PT49 encontrados:"
    for f in $(grep -l "PT49" "$TMP"/* 2>/dev/null); do
      b=${f##*/}
      ui_print "  $b: $(tr -d '\r' < "$f" | grep -o 'PT49[A-Z]' | tr '\n' ' ')"
    done
  else
    ui_print "Sin marcadores PT49 en pstore"
  fi
fi

ui_print "dump-pstore 4.9: fin"
exit 0
'''

ARCHIVOS = (
    ("META-INF/com/google/android/update-binary", UPDATE_BINARY, 0o755),
    ("META-INF/com/google/android/updater-script", UPDATER_SCRIPT, 0o644),
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def crear_zip(salida):
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(salida, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for nombre, contenido, modo in ARCHIVOS:
            datos = contenido.encode("ascii")
            info = zipfile.ZipInfo(nombre, date_time=FECHA_ZIP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100000 | modo) << 16
            zf.writestr(info, datos)
    return salida


def verificar_zip(ruta):
    with zipfile.ZipFile(ruta, "r") as zf:
        mal = zf.testzip()
        if mal is not None:
            raise ValueError("CRC invalido en %s" % mal)
        nombres = zf.namelist()
        esperados = [nombre for nombre, _, _ in ARCHIVOS]
        if nombres != esperados:
            raise ValueError("entradas inesperadas: %r" % (nombres,))
        if zf.read("META-INF/com/google/android/updater-script") != UPDATER_SCRIPT.encode("ascii"):
            raise ValueError("updater-script no coincide")
        script = zf.read("META-INF/com/google/android/update-binary").decode("ascii")
        if not script.startswith("#!/sbin/sh\n"):
            raise ValueError("update-binary sin shebang /sbin/sh")
        info = zf.getinfo("META-INF/com/google/android/update-binary")
        if (info.external_attr >> 16) & 0o777 != 0o755:
            raise ValueError("update-binary sin permiso 755")
    return nombres


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("salida", nargs="?", default="dist/dump-pstore.zip",
                        help="ruta del zip a generar (por defecto dist/dump-pstore.zip)")
    args = parser.parse_args()
    try:
        ruta = crear_zip(args.salida)
        nombres = verificar_zip(ruta)
    except (ValueError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    datos = ruta.read_bytes()
    print("OK: %s (%d bytes) sha256 %s" % (ruta, len(datos), sha256(datos)))
    for nombre in nombres:
        print("  %s" % nombre)
    return 0


if __name__ == "__main__":
    sys.exit(main())
