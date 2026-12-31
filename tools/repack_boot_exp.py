#!/usr/bin/env python3
"""Inspecciona y reempaqueta boot.img de pettyl con kernel y DTB nuevos.

Formato stock de Motorola Moto E5 Play Go (pettyl, Android 8.1):
  pagina de cabecera (2048 B)
  kernel   (Image arm64 crudo o Image.gz, alineado a page_size)
  ramdisk  (gzip, alineado a page_size)
  second   (vacio, second_size = 0)
  dt       (QCDT v3, dt_size en el campo offset 40 del header v0)
  resto    (relleno 0xFF hasta el tamano stock de 16 MiB)

El reempaquetado conserva la cabecera stock salvo kernel_size y dt_size,
la cmdline y el ramdisk; sustituye kernel y dt y rellena el resto con 0xFF
(sin la firma Motorola original, invalida al cambiar el kernel).

Ademas valida el kernel arm64 (magic ARMd en 0x38, text_offset 0x80000,
paginas de 4 KiB) y comprueba el limite de tamano del Image crudo (o
descomprimido si es gzip) para que deploy_kernel de aboot no lo rechace:
  - la boot.img de 16 MiB debe caber con las secciones alineadas;
  - el rango [0x80080000, 0x80080000 + align_up(image, 2048)) no debe
    solapar las direcciones que fija aboot para ARM64: ramdisk 0x83600000
    y tags/DTB 0x83400000 (ignora las de la cabecera stock).
"""

import argparse
import gzip
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

MAGIC = b"ANDROID!"
HDR = struct.Struct("<10I")  # offsets 8..48
ARM64_MAGIC = b"ARMd"
ARM64_MAGIC_OFFSET = 0x38
ARM64_HEADER_MIN = 0x40
TEXT_OFFSET_ESPERADO = 0x80000
PAGE_SIZE_ESPERADO = 2048

# Direcciones que fija aboot (update_ker_tags_rdisk_addr) para un kernel
# ARM64, ignorando kernel_addr/ramdisk_addr/tags_addr de la cabecera stock:
# kernel_addr = get_ddr_start() + 0x80000, ramdisk = +0x3600000, tags = +0x3400000.
ABOOT_DDR_START = 0x80000000
ABOOT_KERNEL_ADDR = ABOOT_DDR_START + 0x80000
ABOOT_RAMDISK_ADDR = ABOOT_DDR_START + 0x3600000
ABOOT_TAGS_ADDR = ABOOT_DDR_START + 0x3400000


def align_up(value, page):
    return (value + page - 1) // page * page


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_boot(data):
    if len(data) < 2048 or data[:8] != MAGIC:
        raise ValueError("no es una imagen boot ANDROID! valida")
    (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr,
     second_size, second_addr, tags_addr, page_size,
     dt_size, os_version) = HDR.unpack_from(data, 8)
    if page_size != PAGE_SIZE_ESPERADO:
        raise ValueError("page_size inesperado: %d" % page_size)
    if second_size != 0:
        raise ValueError("second_size inesperado: %d" % second_size)

    kernel_off = page_size
    ramdisk_off = kernel_off + align_up(kernel_size, page_size)
    second_off = ramdisk_off + align_up(ramdisk_size, page_size)
    dt_off = second_off + align_up(second_size, page_size)
    dt_end = dt_off + dt_size
    if dt_end > len(data):
        raise ValueError("la imagen es mas corta que sus secciones declaradas")

    header_page = data[:page_size]
    cmdline = header_page[64:576].split(b"\0", 1)[0].decode("ascii", "replace")
    return {
        "header_page": header_page,
        "kernel_size": kernel_size,
        "kernel_addr": kernel_addr,
        "ramdisk_size": ramdisk_size,
        "ramdisk_addr": ramdisk_addr,
        "second_size": second_size,
        "second_addr": second_addr,
        "tags_addr": tags_addr,
        "page_size": page_size,
        "dt_size": dt_size,
        "os_version": os_version,
        "cmdline": cmdline,
        "kernel_off": kernel_off,
        "ramdisk_off": ramdisk_off,
        "second_off": second_off,
        "dt_off": dt_off,
        "dt_end": dt_end,
        "kernel": data[kernel_off:kernel_off + kernel_size],
        "ramdisk": data[ramdisk_off:ramdisk_off + ramdisk_size],
        "dt": data[dt_off:dt_off + dt_size],
        "trailing": data[dt_end:],
    }


def parse_arm64_image(raw, label="Image"):
    """Valida la cabecera de un Image arm64 (Linux 4.9, 4 KiB, little-endian)."""
    if len(raw) < ARM64_HEADER_MIN:
        raise ValueError("%s demasiado corto para cabecera arm64: %d bytes" %
                         (label, len(raw)))
    magic = raw[ARM64_MAGIC_OFFSET:ARM64_MAGIC_OFFSET + 4]
    if magic != ARM64_MAGIC:
        raise ValueError("%s sin magic arm64 ARMd en 0x38 (hay %r)" %
                         (label, magic))
    text_offset = struct.unpack_from("<Q", raw, 8)[0]
    header_size = struct.unpack_from("<Q", raw, 16)[0]
    flags = struct.unpack_from("<Q", raw, 24)[0]
    if text_offset != TEXT_OFFSET_ESPERADO:
        raise ValueError("%s: text_offset 0x%x inesperado (se esperaba 0x%x)" %
                         (label, text_offset, TEXT_OFFSET_ESPERADO))
    if flags & 1:
        raise ValueError("%s: Image big-endian no soportada (flags=0x%x)" %
                         (label, flags))
    page_flag = (flags >> 1) & 0x3
    if page_flag != 1:
        raise ValueError("%s: el Image no usa paginas de 4 KiB (flags=0x%x)" %
                         (label, flags))
    return {
        "magic": magic.decode("ascii"),
        "text_offset": text_offset,
        "header_image_size": header_size,
        "flags": flags,
    }


def decode_kernel(kernel, label="kernel"):
    """Devuelve el Image crudo y su cabecera; acepta Image o Image.gz."""
    if not kernel:
        raise ValueError("kernel vacio")
    compressed = kernel[:2] == b"\x1f\x8b"
    if compressed:
        try:
            raw = gzip.decompress(kernel)
        except (OSError, EOFError, zlib.error) as exc:
            raise ValueError("kernel gzip invalido: %s" % exc)
    else:
        raw = kernel
    info = parse_arm64_image(raw, label)
    info["compressed"] = compressed
    info["raw_size"] = len(raw)
    info["raw_sha256"] = sha256(raw)
    return raw, info


def compute_limits(boot_file_size, stock, dt_size):
    """Calcula el limite de Image crudo/descomprimido que acepta boot.img/aboot."""
    page = stock["page_size"]
    ramdisk_aligned = align_up(stock["ramdisk_size"], page)
    dt_aligned = align_up(dt_size, page)
    max_boot_aligned = boot_file_size - page - ramdisk_aligned - dt_aligned
    if max_boot_aligned <= 0:
        raise ValueError("el ramdisk y el dt no dejan hueco para el kernel")
    max_boot_raw = (max_boot_aligned // page) * page

    # deploy_kernel coloca el Image en ABOOT_KERNEL_ADDR y valida que su
    # tamano alineado no pise el ramdisk ni el DTB en las direcciones que
    # fija aboot (no las de la cabecera stock). Solo cuentan las direcciones
    # por encima de la del kernel.
    kernel_addr = ABOOT_KERNEL_ADDR
    overlap_aligned = None
    for other in (ABOOT_RAMDISK_ADDR, ABOOT_TAGS_ADDR):
        if other > kernel_addr:
            gap = other - kernel_addr
            if overlap_aligned is None or gap < overlap_aligned:
                overlap_aligned = gap
    if overlap_aligned is None:
        raise ValueError("no se pudo calcular el limite de solape de aboot")
    max_overlap_raw = (overlap_aligned // page) * page
    return {
        "page_size": page,
        "ramdisk_size": stock["ramdisk_size"],
        "ramdisk_aligned": ramdisk_aligned,
        "dt_size": dt_size,
        "dt_aligned": dt_aligned,
        "max_boot_aligned": max_boot_aligned,
        "max_boot_raw": max_boot_raw,
        "header_kernel_addr": "0x%08x" % stock["kernel_addr"],
        "aboot_kernel_addr": "0x%08x" % ABOOT_KERNEL_ADDR,
        "aboot_ramdisk_addr": "0x%08x" % ABOOT_RAMDISK_ADDR,
        "aboot_tags_addr": "0x%08x" % ABOOT_TAGS_ADDR,
        "overlap_aligned": overlap_aligned,
        "max_overlap_raw": max_overlap_raw,
        "max_raw": min(max_boot_raw, max_overlap_raw),
    }


def cmd_inspect(args):
    data = Path(args.image).read_bytes()
    info = parse_boot(data)
    limits = compute_limits(len(data), info, info["dt_size"])
    summary = {
        "file": str(args.image),
        "file_size": len(data),
        "file_sha256": sha256(data),
        "header_page_sha256": sha256(info["header_page"]),
        "kernel_size": info["kernel_size"],
        "kernel_addr": "0x%08x" % info["kernel_addr"],
        "kernel_sha256": sha256(info["kernel"]),
        "ramdisk_size": info["ramdisk_size"],
        "ramdisk_addr": "0x%08x" % info["ramdisk_addr"],
        "ramdisk_sha256": sha256(info["ramdisk"]),
        "second_size": info["second_size"],
        "second_addr": "0x%08x" % info["second_addr"],
        "tags_addr": "0x%08x" % info["tags_addr"],
        "page_size": info["page_size"],
        "dt_size": info["dt_size"],
        "os_version": "0x%08x" % info["os_version"],
        "cmdline": info["cmdline"],
        "kernel_off": info["kernel_off"],
        "ramdisk_off": info["ramdisk_off"],
        "dt_off": info["dt_off"],
        "dt_end": info["dt_end"],
        "trailing_size": len(info["trailing"]),
        "dt_sha256": sha256(info["dt"]),
        "max_raw_image_limit": {
            "max_raw_image_size": limits["max_raw"],
            "max_boot_raw": limits["max_boot_raw"],
            "max_overlap_raw": limits["max_overlap_raw"],
            "max_boot_aligned": limits["max_boot_aligned"],
            "overlap_aligned": limits["overlap_aligned"],
            "header_kernel_addr": limits["header_kernel_addr"],
            "aboot_kernel_addr": limits["aboot_kernel_addr"],
            "aboot_ramdisk_addr": limits["aboot_ramdisk_addr"],
            "aboot_tags_addr": limits["aboot_tags_addr"],
        },
    }
    try:
        raw, arm64 = decode_kernel(info["kernel"], "kernel")
    except ValueError as exc:
        summary["kernel_format"] = "no-arm64"
        summary["kernel_arm64_error"] = str(exc)
    else:
        summary["kernel_format"] = "arm64-gzip" if arm64["compressed"] else "arm64-raw"
        summary["kernel_compressed_size"] = info["kernel_size"]
        summary["kernel_raw_size"] = arm64["raw_size"]
        summary["kernel_raw_sha256"] = arm64["raw_sha256"]
        summary["image_magic"] = arm64["magic"]
        summary["image_text_offset"] = "0x%x" % arm64["text_offset"]
        summary["image_header_size"] = arm64["header_image_size"]
        summary["image_flags"] = "0x%x" % arm64["flags"]
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def cmd_repack(args):
    stock_data = Path(args.stock).read_bytes()
    stock = parse_boot(stock_data)
    kernel = Path(args.kernel).read_bytes()
    dt = Path(args.dt).read_bytes()
    if not dt:
        raise ValueError("dt vacio")
    if len(dt) < 12 or dt[:4] != b"QCDT":
        raise ValueError("el dt no es una imagen QCDT valida")

    raw_image, arm64 = decode_kernel(kernel, "kernel")
    limits = compute_limits(len(stock_data), stock, len(dt))
    if arm64["compressed"]:
        # El gzip ocupa el hueco de la boot.img; el descomprimido solo debe
        # caber en la RAM hasta el DTB/ramdisk que fija aboot.
        if len(kernel) > limits["max_boot_raw"]:
            raise ValueError(
                "kernel gzip (%d bytes) no cabe en la boot.img de 16 MiB "
                "(maximo %d bytes)" % (len(kernel), limits["max_boot_raw"]))
        if arm64["raw_size"] > limits["max_overlap_raw"]:
            raise ValueError(
                "Image descomprimido (%d bytes) supera el solape real de aboot "
                "(%d bytes)" % (arm64["raw_size"], limits["max_overlap_raw"]))
    elif arm64["raw_size"] > limits["max_raw"]:
        raise ValueError(
            "Image crudo/descomprimido (%d bytes) supera el maximo empaquetable "
            "(%d bytes): boot 16 MiB=%d, solape aboot=%d" %
            (arm64["raw_size"], limits["max_raw"], limits["max_boot_raw"],
             limits["max_overlap_raw"]))

    page = stock["page_size"]
    new_header = bytearray(stock["header_page"])
    struct.pack_into("<I", new_header, 8, len(kernel))
    struct.pack_into("<I", new_header, 40, len(dt))

    out = bytearray()
    out += new_header
    out += kernel
    out += b"\0" * (align_up(len(kernel), page) - len(kernel))
    out += stock["ramdisk"]
    out += b"\0" * (align_up(len(stock["ramdisk"]), page) - len(stock["ramdisk"]))
    out += dt
    out += b"\0" * (align_up(len(dt), page) - len(dt))

    target = len(stock_data)
    if len(out) > target:
        raise ValueError("la imagen reempaquetada (%d) supera el tamano stock (%d)" %
                         (len(out), target))
    out += b"\xff" * (target - len(out))
    out = bytes(out)

    new = parse_boot(out)
    if new["kernel"] != kernel:
        raise AssertionError("el kernel reempaquetado no coincide")
    if new["ramdisk"] != stock["ramdisk"]:
        raise AssertionError("el ramdisk cambio")
    if new["dt"] != dt:
        raise AssertionError("el dt reempaquetado no coincide")
    for field in ("kernel_addr", "ramdisk_size", "ramdisk_addr", "second_size",
                  "second_addr", "tags_addr", "page_size", "os_version"):
        if new[field] != stock[field]:
            raise AssertionError("campo de cabecera alterado: %s" % field)
    if new["header_page"][:8] != stock["header_page"][:8]:
        raise AssertionError("magic alterado")
    if new["header_page"][12:40] != stock["header_page"][12:40]:
        raise AssertionError("cabecera alterada entre kernel_size y dt_size")
    if new["header_page"][44:] != stock["header_page"][44:]:
        raise AssertionError("cabecera alterada despues de dt_size")
    if new["cmdline"] != stock["cmdline"]:
        raise AssertionError("cmdline alterada")

    # Verificacion final sobre la imagen ya empaquetada.
    _, check = decode_kernel(new["kernel"], "kernel empaquetado")
    if check["raw_sha256"] != arm64["raw_sha256"]:
        raise AssertionError("el Image cambia al empaquetar")

    Path(args.output).write_bytes(out)
    print("OK: %s" % args.output)
    print("  tamano: %d bytes (relleno 0xFF: %d bytes)" %
          (len(out), len(out) - new["dt_end"]))
    print("  kernel: %d bytes%s sha256 %s" %
          (len(kernel), " (gzip)" if arm64["compressed"] else "", sha256(kernel)))
    print("  Image crudo: %d bytes sha256 %s (magic %s, text_offset 0x%x, flags 0x%x, header image_size %d)" %
          (arm64["raw_size"], arm64["raw_sha256"], arm64["magic"],
           arm64["text_offset"], arm64["flags"], arm64["header_image_size"]))
    print("  limite Image crudo: %d bytes (boot 16 MiB: %d; solape aboot real: %d)" %
          (limits["max_raw"], limits["max_boot_raw"], limits["max_overlap_raw"]))
    print("  direcciones aboot: kernel %s, ramdisk %s, tags %s (cabecera stock kernel %s)" %
          (limits["aboot_kernel_addr"], limits["aboot_ramdisk_addr"],
           limits["aboot_tags_addr"], limits["header_kernel_addr"]))
    print("  ramdisk: %d bytes sha256 %s (identico al stock)" %
          (new["ramdisk_size"], sha256(new["ramdisk"])))
    print("  dt: %d bytes sha256 %s" % (new["dt_size"], sha256(new["dt"])))
    print("  cmdline: %s" % new["cmdline"])
    print("  sha256 imagen: %s" % sha256(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("inspect", help="muestra campos y hashes de una boot.img")
    p.add_argument("image")
    p.set_defaults(func=cmd_inspect)
    p = sub.add_parser("repack", help="sustituye kernel y dt de la boot.img stock")
    p.add_argument("stock")
    p.add_argument("kernel")
    p.add_argument("dt")
    p.add_argument("output")
    p.set_defaults(func=cmd_repack)
    args = parser.parse_args()
    try:
        args.func(args)
    except (ValueError, AssertionError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
