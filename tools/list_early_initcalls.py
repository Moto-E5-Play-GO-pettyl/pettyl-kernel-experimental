#!/usr/bin/env python3
"""Lista las entradas de .initcallearly.init de un vmlinux ELF64.

El kernel ejecuta esas entradas en do_pre_smp_initcalls() (init/main.c),
entre __initcall_start y __initcall0_start. En exp-9 cada llamada va
precedida por una marca de tres caracteres "!NN" en console-ramoops
(prefijo '!' y dos digitos base 36: 0-9, a-z), de modo que la ultima marca
"!NN" tras la marca suelta '!' identifica la early_initcall que se cuelga.
La linea '!' sola sigue siendo la marca de workqueue_init() completado.

Uso: python3 tools/list_early_initcalls.py vmlinux > early-initcalls.txt

Salida: lineas '#' de cabecera y filas TSV con
  marca  indice  funcion  simbolo_entrada  direccion
donde 'marca' es el token "!NN" que escribe el kernel para ese indice
(decimal en la columna indice). Solo usa la biblioteca estandar de Python.
"""

import argparse
import struct
import sys

ELF_MAGIC = b"\x7fELF"
ELFCLASS64 = 2
ELFDATA2LSB = 1
ELFDATA2MSB = 2
ET_EXEC = 2
EM_AARCH64 = 183

SHT_SYMTAB = 2
SHT_PROGBITS = 1
SHF_ALLOC = 0x2
PT_LOAD = 1

STT_NOTYPE = 0
STT_OBJECT = 1
STT_FUNC = 2

# Debe coincidir con idx_chars[] de do_pre_smp_initcalls() en init/main.c.
IDX_CHARS = "0123456789abcdefghijklmnopqrstuvwxyz"
IDX_BASE = len(IDX_CHARS)


class ElFError(Exception):
    pass


class Elf64:
    def __init__(self, data):
        self.data = data
        if len(data) < 64 or data[:4] != ELF_MAGIC:
            raise ElFError("no es un ELF valido")
        ei_class = data[4]
        ei_data = data[5]
        if ei_class != ELFCLASS64:
            raise ElFError("solo se admite ELF64 (clase %d)" % ei_class)
        if ei_data == ELFDATA2LSB:
            self.endian = "<"
        elif ei_data == ELFDATA2MSB:
            self.endian = ">"
        else:
            raise ElFError("endianness desconocida (%d)" % ei_data)

        (self.e_type, self.e_machine, _e_version, self.e_entry,
         self.e_phoff, self.e_shoff, _e_flags, _e_ehsize,
         self.e_phentsize, self.e_phnum, self.e_shentsize,
         self.e_shnum, self.e_shstrndx) = struct.unpack_from(
            self.endian + "HHIQQQIHHHHHH", data, 16)

        self.sections = self._read_sections()
        self.segments = self._read_segments()

    def _read_sections(self):
        sections = []
        if self.e_shoff == 0 or self.e_shnum == 0:
            return sections
        if self.e_shentsize < 64:
            raise ElFError("e_shentsize invalido (%d)" % self.e_shentsize)
        fmt = self.endian + "IIQQQQIIQQ"
        for i in range(self.e_shnum):
            off = self.e_shoff + i * self.e_shentsize
            if off + 64 > len(self.data):
                raise ElFError("tabla de secciones truncada")
            (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size,
             sh_link, sh_info, _sh_addralign, sh_entsize) = struct.unpack_from(
                fmt, self.data, off)
            sections.append({
                "index": i,
                "name_off": sh_name,
                "type": sh_type,
                "flags": sh_flags,
                "addr": sh_addr,
                "offset": sh_offset,
                "size": sh_size,
                "link": sh_link,
                "info": sh_info,
                "entsize": sh_entsize,
            })
        return sections

    def _read_segments(self):
        segments = []
        if self.e_phoff == 0 or self.e_phnum == 0:
            return segments
        if self.e_phentsize < 56:
            raise ElFError("e_phentsize invalido (%d)" % self.e_phentsize)
        fmt = self.endian + "IIQQQQQQ"
        for i in range(self.e_phnum):
            off = self.e_phoff + i * self.e_phentsize
            if off + 56 > len(self.data):
                raise ElFError("tabla de segmentos truncada")
            (p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz,
             p_memsz, p_align) = struct.unpack_from(fmt, self.data, off)
            segments.append({
                "type": p_type,
                "flags": p_flags,
                "offset": p_offset,
                "vaddr": p_vaddr,
                "paddr": p_paddr,
                "filesz": p_filesz,
                "memsz": p_memsz,
                "align": p_align,
            })
        return segments

    def read_vaddr(self, vaddr, size):
        for seg in self.segments:
            if seg["type"] != PT_LOAD:
                continue
            if (seg["vaddr"] <= vaddr and
                    vaddr + size <= seg["vaddr"] + seg["filesz"]):
                off = seg["offset"] + (vaddr - seg["vaddr"])
                if off + size > len(self.data):
                    raise ElFError("lectura fuera del archivo en 0x%x" % vaddr)
                return self.data[off:off + size]
        for sec in self.sections:
            if not (sec["flags"] & SHF_ALLOC) or sec["type"] != SHT_PROGBITS:
                continue
            if (sec["addr"] <= vaddr and
                    vaddr + size <= sec["addr"] + sec["size"]):
                off = sec["offset"] + (vaddr - sec["addr"])
                if off + size > len(self.data):
                    raise ElFError("lectura fuera del archivo en 0x%x" % vaddr)
                return self.data[off:off + size]
        raise ElFError("direccion virtual 0x%x no mapeada en el ELF" % vaddr)

    def symbols(self):
        symtab = None
        for sec in self.sections:
            if sec["type"] == SHT_SYMTAB:
                symtab = sec
                break
        if symtab is None:
            raise ElFError("el ELF no tiene tabla .symtab")
        strtab_sec = None
        for sec in self.sections:
            if sec["index"] == symtab["link"]:
                strtab_sec = sec
                break
        if strtab_sec is None:
            raise ElFError("symtab sin strtab asociada (sh_link invalido)")
        strtab = self.data[strtab_sec["offset"]:
                           strtab_sec["offset"] + strtab_sec["size"]]
        entsize = symtab["entsize"] or 24
        if entsize < 24:
            raise ElFError("sh_entsize de symtab invalido (%d)" % entsize)
        count = symtab["size"] // entsize
        base = symtab["offset"]
        out = []
        for i in range(count):
            off = base + i * entsize
            if off + 24 > len(self.data):
                raise ElFError("symtab truncada")
            st_name, st_info, st_other, st_shndx, st_value, st_size = \
                struct.unpack_from(self.endian + "IBBHQQ", self.data, off)
            if st_name == 0 or st_name >= len(strtab):
                continue
            end = strtab.find(b"\x00", st_name)
            if end < 0:
                end = len(strtab)
            name = strtab[st_name:end].decode("utf-8", "replace")
            if not name:
                continue
            out.append({
                "name": name,
                "type": st_info & 0xf,
                "bind": st_info >> 4,
                "shndx": st_shndx,
                "value": st_value,
                "size": st_size,
            })
        return out


def find_symbol(symbols, name):
    matches = [s for s in symbols if s["name"] == name]
    if not matches:
        raise ElFError("no se encontro el simbolo %s en .symtab" % name)
    return matches[0]["value"]


def list_early_initcalls(path):
    data = open(path, "rb").read()
    elf = Elf64(data)
    if elf.e_machine != EM_AARCH64:
        print("# AVISO: e_machine=%d (se esperaba EM_AARCH64=%d)" %
              (elf.e_machine, EM_AARCH64), file=sys.stderr)
    if elf.e_type != ET_EXEC:
        print("# AVISO: e_type=%d (se esperaba ET_EXEC=%d)" %
              (elf.e_type, ET_EXEC), file=sys.stderr)

    symbols = elf.symbols()
    start = find_symbol(symbols, "__initcall_start")
    end = find_symbol(symbols, "__initcall0_start")
    if end <= start:
        raise ElFError("__initcall0_start (0x%x) no es mayor que "
                       "__initcall_start (0x%x)" % (end, start))
    total = end - start
    if total % 8 != 0:
        raise ElFError("rango __initcall_start..__initcall0_start no es "
                       "multiplo de 8 (%d bytes)" % total)
    count = total // 8

    func_by_addr = {}
    any_by_addr = {}
    entry_by_addr = {}
    for sym in symbols:
        name = sym["name"]
        if name.startswith("$"):
            continue
        addr = sym["value"]
        if (start <= addr < end and name.startswith("__initcall_") and
                name.endswith("early")):
            entry_by_addr.setdefault(addr, name)
        if sym["type"] == STT_FUNC and not name.startswith("__initcall_"):
            func_by_addr.setdefault(addr, name)
        if not name.startswith("__initcall_"):
            any_by_addr.setdefault(addr, name)

    print("# early_initcalls de %s" % path)
    print("# rango .initcallearly.init: __initcall_start=0x%x "
          "__initcall0_start=0x%x (%d bytes, %d entradas)" %
          (start, end, total, count))
    print("# marca: token '!NN' que escribe do_pre_smp_initcalls() antes de "
          "cada initcall (init/main.c, exp-9); prefijo '!' y dos digitos "
          "base 36 (0-9, a-z); '!' solo es workqueue_init() completado")
    print("# indice: orden de ejecucion; funcion: destino del puntero; "
          "simbolo_entrada: simbolo __initcall_*; direccion: destino")
    print("# marca\tindice\tfuncion\tsimbolo_entrada\tdireccion")
    if count > IDX_BASE * IDX_BASE:
        print("# AVISO: %d entradas superan %d (%d^2); el kernel usara "
              "'!??' como marca" % (count, IDX_BASE * IDX_BASE, IDX_BASE),
              file=sys.stderr)

    for i in range(count):
        entry_addr = start + i * 8
        raw = elf.read_vaddr(entry_addr, 8)
        target = struct.unpack(elf.endian + "Q", raw)[0]
        func = func_by_addr.get(target)
        if func is None:
            func = any_by_addr.get(target, "?0x%x" % target)
        entry = entry_by_addr.get(entry_addr, "-")
        if i < IDX_BASE * IDX_BASE:
            mark = "!" + IDX_CHARS[i // IDX_BASE] + IDX_CHARS[i % IDX_BASE]
        else:
            mark = "!??"
        print("%s\t%d\t%s\t%s\t0x%x" %
              (mark, i, func, entry, target))


def main():
    parser = argparse.ArgumentParser(
        description="Lista las early_initcall (.initcallearly.init) de un "
                    "vmlinux ELF64 y su marca de indice '!NN' de exp-9.")
    parser.add_argument("vmlinux", help="ruta al vmlinux ELF64")
    args = parser.parse_args()
    try:
        list_early_initcalls(args.vmlinux)
    except (ElFError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
