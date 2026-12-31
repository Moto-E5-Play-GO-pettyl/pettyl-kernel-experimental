#!/usr/bin/env python3
"""Verifica que un .config resuelto por Kconfig cumpla un fragmento.

Uso: check_kconfig_fragment.py <config_resuelto> <fragmento>

Para cada clave del fragmento exige el mismo estado en el .config resuelto:
CONFIG_X=y/m/valor debe aparecer tal cual (o con el mismo valor) y
"# CONFIG_X is not set" debe aparecer como no definido. Falla con codigo 1
indicando todas las diferencias.
"""
import pathlib
import re
import sys

SET_RE = re.compile(r'^(CONFIG_[A-Za-z0-9_]+)=(.*)$')
UNSET_RE = re.compile(r'^# (CONFIG_[A-Za-z0-9_]+) is not set$')


def parse_fragment(text):
    keys = {}
    for raw in text.splitlines():
        line = raw.strip()
        m = SET_RE.match(line)
        if m:
            keys[m.group(1)] = ('set', m.group(2))
            continue
        m = UNSET_RE.match(line)
        if m:
            keys[m.group(1)] = ('unset', None)
    return keys


def parse_config(text):
    keys = {}
    for raw in text.splitlines():
        line = raw.strip()
        m = SET_RE.match(line)
        if m:
            keys[m.group(1)] = ('set', m.group(2))
            continue
        m = UNSET_RE.match(line)
        if m:
            keys[m.group(1)] = ('unset', None)
    return keys


def main():
    if len(sys.argv) != 3:
        sys.exit('Uso: %s <config_resuelto> <fragmento>' % sys.argv[0])
    config = parse_config(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace'))
    frag = parse_fragment(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))

    errors = []
    for key, want in frag.items():
        got = config.get(key)
        if got != want:
            if want[0] == 'set':
                expected = '%s=%s' % (key, want[1])
            else:
                expected = '# %s is not set' % key
            if got is None:
                actual = '<ausente>'
            elif got[0] == 'set':
                actual = '%s=%s' % (key, got[1])
            else:
                actual = '# %s is not set' % key
            errors.append('%s: se esperaba "%s" y hay "%s"' % (key, expected, actual))

    if errors:
        for err in errors:
            print('FALLO:', err)
        sys.exit(1)
    print('OK: %d claves del fragmento verificadas en el .config resuelto' % len(frag))


if __name__ == '__main__':
    main()
