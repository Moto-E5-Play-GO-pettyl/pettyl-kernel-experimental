# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Que cambia en exp-5 (31/12/2026)

- **exp-4 no arranco** tras 5 minutos en el logo con ninguna de sus dos variantes (`-raw.img` y `-gz.img`), y al volver a Android solo habia `annotate-ramoops-0` en `/sys/fs/pstore`.
- El desensamblado de `aboot.img` aclaro que, para kernels ARM64, `update_ker_tags_rdisk_addr()` **ignora** las direcciones de la cabecera `boot.img` y carga siempre en `kernel_addr=0x80080000`, `ramdisk_addr=0x83600000` y `tags_addr=0x83400000`. El `kernel_addr=0x80008000` de la cabecera de exp-4 no era la causa del fallo; la cabecera arm64 de exp-4 (`ARMd`, `text_offset=0x80000`, `flags=0xa`) ya era correcta. Detalles en [`docs/ARRANQUE-ABOOT-ARM64.md`](ARRANQUE-ABOOT-ARM64.md).
- Quedan dos causas posibles: que el TZ rechace el SMC `0x0200010f` (aboot imprimiria `Failed to jump to kernel` y entraria en `ASSERT` en `scm.c:1092`), o que el kernel 4.9 muera muy temprano tras el salto.
- **exp-5 anade checkpoints tempranos en `arch/arm64/kernel/head.S`** (parche `patches/0002-arm64-head-pettyl-early-checkpoints.patch`). Antes de la MMU (y tras activarla, con un mapeo identidad extra de 2 MiB en `0xae000000`) escriben en la consola de ramoops (`0xae020000`) una cabecera `DBGC` valida y el texto `PT49` seguido de una linea por checkpoint alcanzado. 3.18/OrangeFox y 4.9 leen esa misma cabecera y la exponen como `console-ramoops` (`old_log`).
- **exp-5 incluye `dump-pstore.zip`**, un zip flashable para OrangeFox que copia todo `/sys/fs/pstore` y diagnostico (`dmesg`, `info.txt`) a `/sdcard/pstore-4.9/` y como respaldo a `/cache/pstore-4.9/`. No hace falta escribir comandos en la terminal de OrangeFox.

## Artefacto y hashes

Artefacto `pettyl-4.9-exp-5` del run [53024080020](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53024080020) (seccion **Artifacts**; no es una release). Commit `5eb75d8f50d8c2486735c75012212250384a9681`.

| Archivo | Tamano | SHA-256 |
|---|---|---|
| `boot-pettyl-4.9-exp-5-raw.img` (probar primero) | 16777216 | `27ea91b3c5de046ce13533b270d0f278cf66df1bbedf0f9ebac5d79412411b09` |
| `boot-pettyl-4.9-exp-5-gz.img` (alternativa) | 16777216 | `55a0ec54603cb57fad733ca584ab07e3241ba8a76d8e9b14739925961f1e3208` |
| `dump-pstore.zip` | 1353 | `74d150549d56f8f4b6acefbb1f85104d711f80d1213d549a93a69183a501b045` |
| `Image` (crudo, dentro de la raw) | 1886232 | `591883fcdc794cf71f64a687431dfcca8e116194366d9a169f1685a0d2b8f315` |
| `Image.gz` | 830740 | `bd5dabdc2bf5bda962a27d1ac09ff7f2ebb1fe101621012842a61cae51b115db` |
| `dt.img` (QCDT v3) | 210944 | `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a` |

- `Image` de exp-5: 1886232 bytes, `ARMd` en `0x38`, `text_offset=0x80000`, `flags=0xa`; limite de empaquetado 15493120 bytes y solape real de aboot 54001664 bytes (muy por debajo).
- La cabecera, el ramdisk (SHA-256 `03dfaf435d82a2a40349f41bd2fc020e19edd2bb11a971e3d46baf4f6cfd9b1e`) y la cmdline siguen siendo los del stock; `kernel_addr` en cabecera sigue siendo `0x80008000` porque aboot lo ignora y carga en `0x80080000`.
- `SHA256SUMS` del artefacto verificado completo sin discrepancias.

## Procedimiento (sin comandos en OrangeFox)

1. Descargar el artefacto `pettyl-4.9-exp-5` del run [53024080020](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53024080020) y verificar los SHA-256 de la tabla contra `SHA256SUMS`.
2. Tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`. Tener OrangeFox recovery instalado en la particion `recovery`.
3. Flashear la variante cruda:

   ```bash
   adb reboot bootloader
   fastboot flash boot boot-pettyl-4.9-exp-5-raw.img
   fastboot reboot
   ```

   Si el telefono no arranca con la cruda, repetir con `boot-pettyl-4.9-exp-5-gz.img` siguiendo los mismos pasos.
4. Esperar 1-2 minutos en el logo de Motorola. No dejar arrancar Android ni flashear RC5/stock todavia (eso pisaria la evidencia de ramoops).
5. Forzar bootloader manteniendo **Volumen Abajo + Power** hasta que aparezca el menu; elegir **Recovery mode** (Volumen Abajo para moverse, Power para seleccionar) para entrar a OrangeFox. OrangeFox arranca su propio kernel 3.18.115 desde `recovery` y lee la RAM reservada que dejo exp-5.
6. En OrangeFox: **Install** -> elegir `dump-pstore.zip` (en la tarjeta interna o por OTG) -> deslizar para flashear. Si OrangeFox pide comprobar firma del zip, desactivar esa opcion. No hace falta terminal ni comandos. Esperar el mensaje `dump-pstore 4.9: fin`; la pantalla indicara si encontro marcadores `PT49`.
7. El zip deja los archivos en `/sdcard/pstore-4.9/` (tarjeta interna, visible luego desde Android) y copia de respaldo en `/cache/pstore-4.9/`. Salir de OrangeFox a **Bootloader** y flashear la RC5 o el stock:

   ```bash
   fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
   # o
   fastboot flash boot boot-stock-original.img           # stock
   fastboot reboot
   ```

8. Ya en Android, enviar el contenido de `/sdcard/pstore-4.9/`: como minimo `console-ramoops` (o `console-ramoops-0`), `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt` y `ls-output.txt`. Se puede copiar la carpeta desde el administrador de archivos o con `adb pull /sdcard/pstore-4.9`. Si `/sdcard/pstore-4.9/` no existe o esta vacia, revisar `/cache/pstore-4.9/` desde OrangeFox (su administrador de archivos o `adb pull /cache/pstore-4.9`).

## Interpretacion de los marcadores `PT49`

`console-ramoops` (o `dmesg-ramoops-0`) debe contener texto que empieza por `PT49`, por ejemplo:

```text
PT49K
```

Los checkpoints se escriben en este orden:

| Marca | Momento |
|---|---|
| `S` | Entrada en `stext` (el TZ acepto el salto y aboot cargo el `Image` en `0x80080000`) |
| `P` | Tras `preserve_boot_args` |
| `E` | Tras `el2_setup` (paso a EL1) |
| `B` | Tras `set_cpu_boot_mode_flag` |
| `T` | Tras `__create_page_tables` (incluye el mapeo identidad extra de `0xae000000`) |
| `C` | Tras `__cpu_setup` |
| `V` | Justo despues de activar la MMU (aun en el mapeo identidad) |
| `H` | En `__primary_switched` (ya ejecutando en VA alta) |
| `K` | Justo antes de `start_kernel` (paso a C) |

- Si aparece `PT49` con la ultima marca `X`, el kernel llego hasta ese checkpoint y el fallo esta justo despues (o el telefono se colgo alli). Por ejemplo, `PT49S` indica que entro en `stext` y murio antes de `preserve_boot_args`; `PT49K` indica que llego a `start_kernel` y el fallo esta en el arranque temprano en C.
- Si `console-ramoops` existe pero **no contiene `PT49`**, el kernel 4.9 no llego a ejecutar `stext`. Con el analisis de aboot, la causa mas probable es que el TZ rechazara el SMC `0x0200010f` (aboot imprime `Failed to jump to kernel` y entra en `ASSERT ... platform/msm_shared/scm.c:1092`, luego watchdog/reinicio). Revisar `dmesg.txt` por si OrangeFox no registro el nodo ramoops o si el buffer se corrompio.
- Si no hay `console-ramoops` y solo aparece `annotate-ramoops-0`, revisar `dmesg.txt` e `info.txt` para ver si el kernel 3.18 de OrangeFox probo `persistent_ram`/`ramoops`. Si no lo probo, la evidencia de ramoops de este intento no es concluyente; la siguiente via es la sonda SCM en 3.18 o inspeccionar la particion `tz` (ver [`docs/ARRANQUE-ABOOT-ARM64.md`](ARRANQUE-ABOOT-ARM64.md)).

## Volver a la RC5 o al stock

```bash
fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
# o
fastboot flash boot boot-stock-original.img           # stock
```

## Que reportar

- Que variante se flasheo (`-raw.img` o `-gz.img`) y cuanto tiempo se quedo en el logo.
- Si OrangeFox mostro `dump-pstore 4.9: fin` y si indico marcadores `PT49`.
- Archivos de `/sdcard/pstore-4.9/` (o `/cache/pstore-4.9/`): `console-ramoops*`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt`, `ls-output.txt`.
- Cualquier mensaje visible en OrangeFox o en `dmesg.txt` sobre `ramoops`, `persistent_ram` o `pstore`.
