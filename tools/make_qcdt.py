#!/usr/bin/env python3
"""Genera un dt.img QCDT v3 para Motorola Moto E5 Play Go (pettyl)."""

import argparse
import struct
import sys
from pathlib import Path

QCDT_MAGIC = b"QCDT"
QCDT_VERSION = 0x103
QCDT_HEADER_SIZE = 0x800
ENTRY_SIZE = 72
ENTRY_NAME = b"pettyl"
MSM_IDS = (303, 308, 309)
SUBTYPES = (0x8000, 0x8100)
BOARD_VARIANT = 0x4a


def align_up(value, align):
    return (value + align - 1) // align * align


def build_qcdt(dtb):
    if len(dtb) < 8 or dtb[:4] != b"\xd0\x0d\xfe\xed":
        raise ValueError("el archivo no es un DTB valido (magic FDT)")
    totalsize = struct.unpack_from(">I", dtb, 4)[0]
    if totalsize < 40 or totalsize > len(dtb):
        raise ValueError("totalsize del DTB invalido: %d (archivo %d)" %
                         (totalsize, len(dtb)))
    dtb = dtb[:totalsize]
    image_size = align_up(totalsize, 0x1000)
    entries = [(msm_id, subtype) for msm_id in MSM_IDS for subtype in SUBTYPES]

    header = bytearray()
    header += QCDT_MAGIC
    header += struct.pack("<II", QCDT_VERSION, len(entries))
    for msm_id, subtype in entries:
        name = ENTRY_NAME[:31]
        name = name + b"\0" * (32 - len(name))
        header += struct.pack(
            "<10I", msm_id, BOARD_VARIANT, subtype, 0, 0, 0, 0, 0,
            QCDT_HEADER_SIZE, image_size)
        header += name
    if len(header) > QCDT_HEADER_SIZE:
        raise ValueError("cabecera QCDT demasiado grande")
    header += b"\0" * (QCDT_HEADER_SIZE - len(header))

    image = bytes(header) + dtb + b"\0" * (image_size - len(dtb))
    return image, totalsize, image_size, entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb", help="DTB compilado (msm8917-pettyl-p0.dtb)")
    parser.add_argument("output", help="dt.img QCDT v3 de salida")
    args = parser.parse_args()
    try:
        dtb = Path(args.dtb).read_bytes()
        image, dtb_size, entry_size, entries = build_qcdt(dtb)
        Path(args.output).write_bytes(image)
    except (ValueError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    print("QCDT v3: %s" % args.output)
    print("  DTB: %d bytes, entrada QCDT: %d bytes (0x%x)" %
          (dtb_size, entry_size, entry_size))
    print("  entradas (%d):" % len(entries))
    for i, (msm_id, subtype) in enumerate(entries):
        print("    [%d] msm-id=%d (0x%x) variant=0x%x subtype=0x%x" %
              (i, msm_id, msm_id, BOARD_VARIANT, subtype))
    print("  offset DTB: 0x%x, tamano total: %d bytes (0x%x)" %
          (QCDT_HEADER_SIZE, len(image), len(image)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
