#!/usr/bin/env python3
"""Fusiona un fragmento de opciones Kconfig en una defconfig de Linux.

Uso: apply_kconfig_fragment.py <defconfig> <fragmento>

Las claves presentes en la defconfig se reemplazan en su sitio (eliminando
duplicados) y las que faltan se anaden al final. El resultado se pasa luego
por Kconfig en la compilacion, que resuelve dependencias y valores por defecto.
"""
import pathlib
import re
import sys

SET_RE = re.compile(r'^(CONFIG_[A-Za-z0-9_]+)=(.*)$')
UNSET_RE = re.compile(r'^# (CONFIG_[A-Za-z0-9_]+) is not set$')


def parse_fragment(text):
    items = {}
    order = []
    for raw in text.splitlines():
        line = raw.strip()
        if SET_RE.match(line):
            key = line.split('=', 1)[0]
            value = line
        elif UNSET_RE.match(line):
            key = UNSET_RE.match(line).group(1)
            value = '# %s is not set' % key
        else:
            continue
        if key not in items:
            order.append(key)
        items[key] = value
    return [(key, items[key]) for key in order]


def key_of(line):
    line = line.strip()
    if SET_RE.match(line):
        return line.split('=', 1)[0]
    m = UNSET_RE.match(line)
    if m:
        return m.group(1)
    return None


def main():
    if len(sys.argv) != 3:
        sys.exit('Uso: %s <defconfig> <fragmento>' % sys.argv[0])
    defconfig = pathlib.Path(sys.argv[1])
    fragment = pathlib.Path(sys.argv[2])

    frag = dict(parse_fragment(fragment.read_text(encoding='utf-8')))
    lines = defconfig.read_text(encoding='utf-8').splitlines()

    out = []
    placed = set()
    for line in lines:
        key = key_of(line)
        if key in frag:
            if key not in placed:
                out.append(frag[key])
                placed.add(key)
        else:
            out.append(line)
    for key, value in frag.items():
        if key not in placed:
            out.append(value)

    defconfig.write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
    print('Fragmento aplicado: %d claves (%d reemplazadas, %d anadidas)'
          % (len(frag), len(placed), len(frag) - len(placed)))


if __name__ == '__main__':
    main()
