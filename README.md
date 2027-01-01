# pettyl-kernel-experimental

> **EXPERIMENTAL - no usar en produccion.** Proyecto separado de `KenKernel` y `KenMendez-boot` para portar un kernel Linux mas nuevo al **Motorola Moto E5 Play Go** (`pettyl`, MSM8917, Android 10 / LineageOS 17.1) y habilitar Droidspaces completo.

## Estado actual (01/01/2027)

- **Fase 0 completada:** la RC3 de `KenMendez-boot` (antes `Moto-boot`, `v1.0.0-ttl-rc3`) funciona en hardware real: kernel 3.18.71 + TTL fix de VirtualAP + soporte Droidspaces + Magisk v30.7. Droidspaces funciona en modo **Privilegiado**; `Unprivileged` no esta disponible porque Linux 3.18 no tiene cgroup v2. La RC4 corrigio el panic al detener contenedores y la RC5 (`v1.0.0-ttl-rc5`, 22 assets) corrige TUN/TAP con el symlink `/dev/net/tun -> ../tun`; el usuario confirmo en hardware que TUN/TAP funciona.
- **Fase 1 completada:** investigacion de bases y decision registrada en [`docs/DECISIONES.md`](docs/DECISIONES.md):
  - **Base primaria: Linux 4.9.337** desde el arbol Moto (`Bomb-Projects/kernel_motorola_msm8937` rama `15.0`, commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`), complementado con `Mi-Thorium/kernel_msm-4.9` y las DTS de `Moto-Thorium/kernel_devicetree_motorola-msm8937`.
  - **Segunda etapa: Linux 4.19.325** (seguir `Bomb-Projects/kernel_motorola_msm8937@4.19-WIP` y `Mi-Thorium/kernel_msm-4.19`), cuando el Moto 4.19 este mas maduro.
  - **Primer gate obligatorio:** validar que el bootloader de `pettyl` arranca un kernel **arm64** (las bases 4.9/4.19 son arm64; el stock es arm32) antes de invertir en bring-up.
- **Fase 2 (en curso; gate probado hasta `l` de `setup_arch` en exp-6; exp-7 con fixmap persistente en compilacion):** overlay de DTS/defconfig de `pettyl` en `overlay/`, parches en `patches/`, fragmentos Kconfig en `fragments/` y herramientas en `tools/`.
  - **exp-3 (run 52915044088, commit `0051eb8`):** compilo `msm8917-pettyl-p0.dtb` (207026 bytes), `Image.gz` (13595627 bytes) y `boot-pettyl-4.9-exp.img` (16 MiB, SHA-256 `e13d35c4f27b30d75fc29e3ce6290bb64153e1bd7fa44c5a0b75a5df76c32083`), con 90 claves de Droidspaces y touch/ramoops. **Rechazado en hardware:** al flashearlo el telefono se quedo 10 minutos en el logo de Motorola y hubo que volver a RC5; no dejo logs utiles. Causa: el `Image` descomprimido de exp-3 medía 40112640 bytes y `deploy_kernel` de `aboot` lo cargaba en `0x80008000`, solapando el ramdisk en `0x81000000` (hueco maximo 16744448 bytes). exp-3 no arranco por tamano, no por ser arm64. (Analisis posterior de `aboot`: para ARM64 la carga real es en `0x80080000`, ramdisk `0x83600000` y tags `0x83400000`; ver `docs/ARRANQUE-ABOOT-ARM64.md`.)
  - **exp-4 gate (run [53007927473](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53007927473), commit `ca79095`):** perfil `gate` minimo (`tinyconfig` + `fragments/pettyl-gate.fragment`, 36 claves validadas) con `PSTORE`, `PSTORE_RAM` y `PSTORE_CONSOLE` para capturar el arranque temprano sin UART. Genera `Image` crudo de **1886232 bytes** (SHA-256 `8514e42dce6202d432aa12f6b926542fb5c241c88ab3684475d549e60286e08d`) e `Image.gz` de 830816 bytes; ambos caben de sobra bajo el limite de 15493120 bytes. Artefacto `pettyl-4.9-exp-4` (no es release) con dos imagenes de 16 MiB: `boot-pettyl-4.9-exp-4-raw.img` (SHA-256 `b1bff682e58927591f9dbfec9f0cedf7f4ba31410fa7c505adaa8b245f350707`, probar primero) y `boot-pettyl-4.9-exp-4-gz.img` (SHA-256 `b84ba97427da5da13d3a2cbd93c782ebe18fede18cd34ceca782452e77f3a515`, alternativa comprimida). **Probado en hardware (31/12/2026):** ambas variantes se quedan en el logo de Motorola unos 5 minutos sin arrancar; al volver a RC5/Android, `/sys/fs/pstore` solo mostro `annotate-ramoops-0`, lo que no descarta que 4.9 hubiera dejado log (pudo pisarse al arrancar Android).
  - El perfil `full` conserva la configuracion de exp-3 para cuando pase el gate. Bring-up: touch focaltech `focaltech,5x06` (`CONFIG_TOUCHSCREEN_FT5X06=y`), `SERIAL_MSM`/`SERIAL_MSM_CONSOLE`, y `ramoops` adaptado a propiedades estandar de 4.9 (`reg=0xae000000`, `0x60000`, `record-size=0x3f800`, `console-size=0x40000`, sin `pmsg-size` ni `annotate-size`) para que la RC5/stock pueda leer `/sys/fs/pstore/console-ramoops*`.
  - **exp-5 gate (run [53024080020](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53024080020), commit `5eb75d8`):** anade el parche `patches/0002-arm64-head-pettyl-early-checkpoints.patch` (checkpoints `PT49` en `head.S` escritos en la consola de ramoops `0xae020000`, con mapeo identidad extra de `0xae000000` tras activar la MMU) y `dump-pstore.zip` (zip flashable para OrangeFox que copia `/sys/fs/pstore` y diagnostico a `/sdcard/pstore-4.9/` y `/cache/pstore-4.9/`, sin comandos manuales). Artefacto `pettyl-4.9-exp-5` (no es release): `boot-pettyl-4.9-exp-5-raw.img` SHA-256 `27ea91b3c5de046ce13533b270d0f278cf66df1bbedf0f9ebac5d79412411b09`, `boot-pettyl-4.9-exp-5-gz.img` SHA-256 `55a0ec54603cb57fad733ca584ab07e3241ba8a76d8e9b14739925961f1e3208`, `dump-pstore.zip` SHA-256 `74d150549d56f8f4b6acefbb1f85104d711f80d1213d549a93a69183a501b045`; `Image` SHA-256 `591883fcdc794cf71f64a687431dfcca8e116194366d9a169f1685a0d2b8f315`. **Probado en hardware (31/12/2026):** `console-ramoops` contiene `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\n` (22 bytes); el TZ acepta el salto, aboot carga en `0x80080000` y el kernel arm64 ejecuta todo `head.S` hasta `start_kernel`. El fallo esta entre `K` y el registro de la consola pstore, no en TZ/SCM/carga/DTB. Pasos e interpretacion en [`docs/PRUEBA-GATE-ARM64.md`](docs/PRUEBA-GATE-ARM64.md); analisis de `aboot`/`sbl1`/SCM en [`docs/ARRANQUE-ABOOT-ARM64.md`](docs/ARRANQUE-ABOOT-ARM64.md).
  - **exp-6 gate (run [53203789341](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53203789341), commit `e63af7f`, exitoso):** anade `patches/0004-arm64-early-c-checkpoints.patch` (helper `arch/arm64/include/asm/pettyl_marks.h` + marcas en `setup_arch`, `start_kernel`, `rest_init`, `do_initcalls`, `kernel_init` y `kernel_init_freeable`, por alias fisico antes de `cpu_uninstall_idmap` y por `__va` tras `paging_init`) y mejora `dump-pstore.zip` para mostrar la secuencia completa de marcas. Artefacto `pettyl-4.9-exp-6` (no es release): `boot-pettyl-4.9-exp-6-raw.img` SHA-256 `08270b567d2dffed32a6175ed808ff790f2b57291a62cf625b3822f34a4adfea`, `boot-pettyl-4.9-exp-6-gz.img` SHA-256 `710e0ce0f08d867551f15ab5eb5eee2a0302f763a8bf905169b14c595f757b8c`, `dump-pstore.zip` SHA-256 `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65`, `Image` SHA-256 `586d2b0aee292062f6c2354ad4905f430c6d48425caa9362b0f76de4717d6b23` (1886232 bytes), `Image.gz` SHA-256 `aeca607e1bbdb6d8866531e46ad2cb9f6bf7a540fb47dd6bf2599f54b7f0bbca` (831985 bytes). **Probado en hardware (01/01/2027):** `console-ramoops` tiene 46 bytes con `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\na\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk\nl\n`; la ultima marca es `l` (tras `local_async_enable()`, antes de `cpu_uninstall_idmap()`). Causa probable del corte: el rango de ramoops `0xae000000`..`0xae060000` es `no-map` en el DTB, `map_mem()` no lo mapea en el linear map y la marca `m` de exp-6 usaba `__va(0xae020000)`, lo que pudo provocar una translation fault aunque `paging_init()` terminase bien.
  - **exp-7 gate (en cola de compilacion):** actualiza `patches/0004-arm64-early-c-checkpoints.patch` para dejar de usar `__va` tras `paging_init()` y escribir con una ventana fixmap persistente creada una sola vez con `early_memremap(0xae020000, PAGE_SIZE)` (`pettyl_mark_map_addr`, global no `__initdata` en `setup_arch`); la ventana sobrevive a `paging_init()` porque `map_kernel()` copia la entrada PGD de fixmap y no se libera. Anade marcas detalladas en `arm64_memblock_init()` (`+ - , . / : ;`), `paging_init()` (`< > # ? @ [ ^ ] _ {`) y `setup_arch` entre `l` y `m` (`( ) * =`); `m` y posteriores usan la ventana fixmap. Etiqueta por defecto `exp-7`. Pendiente de run, verificacion y prueba fisica.
  - **full-min (run [53032868151](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53032868151), commit `4d8ec5b`, exitoso):** perfil `full-min` para kernel 4.9 de bring-up Android 10 + Droidspaces con `Image` <= 16744448 bytes; usa `fragments/pettyl-fullmin.fragment` (166 claves), `patches/0003-usb-stub-bam-disable-enable-static-inline.patch` y `CONFIG_LEDS_TRIGGERS=y`; valida 45 claves criticas (I2C/FT5X06, LEDS_CLASS/WLED, SECURITY_NETWORK/SELinux, display/KGSL, eMMC/ext4/f2fs/ICE/PFK, USB/ADB, Droidspaces y TTL fix). Resultado: `Image` de **12609560 bytes** (margen 4134888 bajo el limite), `Image.gz` de 5481645 bytes, `Image` SHA-256 `c69dc92b...`, `Image.gz` `971eebf1...`, `dt.img` `e3e7196a...`; artefacto `pettyl-4.9-exp-fullmin` con `boot-pettyl-4.9-exp-fullmin.img` (gz, SHA-256 `5f1dc5a53b6eef931295554f8a29c5fa824ca3555b5946b55529f17fc7fffea6`) y `boot-pettyl-4.9-exp-fullmin-raw.img` (crudo, SHA-256 `b5b4151aab059e11dba5d21ed86faa118ed0325fc1316bd459f23f2d435f2e0f`). **Pendiente de prueba fisica.** En fase A no incluye WiFi/BT/NFC, audio, camara, sensores, datos moviles ni modulos de kernel.
- **Este repositorio todavia no publica release ni imagenes estables.** El artefacto de CI es solo para el gate arm64 y puede no arrancar.

Documentacion:

- [`docs/ESTADO.md`](docs/ESTADO.md)
- [`docs/PLAN.md`](docs/PLAN.md)
- [`docs/PRUEBA-GATE-ARM64.md`](docs/PRUEBA-GATE-ARM64.md)
- [`docs/INVESTIGACION-BASES.md`](docs/INVESTIGACION-BASES.md)
- [`docs/INVENTARIO-PETTYL.md`](docs/INVENTARIO-PETTYL.md)
- [`docs/REQUISITOS-DROIDSPACES.md`](docs/REQUISITOS-DROIDSPACES.md)
- [`docs/DECISIONES.md`](docs/DECISIONES.md)

## Objetivo

Portar Linux 4.9.337 (con 4.19 como segunda etapa) al `pettyl` para conseguir:

- cgroup v2, `CONFIG_CGROUP_PIDS`, cgroup namespace y `CONFIG_USER_NS` -> Droidspaces con contenedores no privilegiados y `--pids-limit`.
- Backports oficiales de Droidspaces (`droidspaces-backports`): `userns_raw_socket` (red de contenedores no privilegiados) y serie de systemd 258+ (16 parches en 4.9; 11 en 4.19). La New mount API no se backporta: Droidspaces 7.2+ la emula por seccomp.
- Mantener el TTL fix de VirtualAP (`CONFIG_NETFILTER_XT_TARGET_HL=y`), Magisk y la funcionalidad de telefono (Wi-Fi, RIL, audio, camara, sensores, carga).

No se busca sustituir a `KenKernel` 3.18 ni a la RC3/RC5 actual: es un proyecto **experimental y paralelo**.

## Relacion con los proyectos actuales

- `KenKernel` (3.18.71): estable, no se toca desde aqui.
- `KenMendez-boot` (renombrado desde `Moto-boot`): conserva las releases RC1 a RC5; no se reutilizan sus tags ni assets.
- `VirtualAP`: se mantiene el TTL fix (`CONFIG_NETFILTER_XT_TARGET_HL=y`).
- `pettyl-rom`: fuente del arbol de dispositivo y blobs de referencia; no se modifica.

Las pruebas de este port se publicaran como prereleases separadas y claramente marcadas como experimentales.

## Advertencia

Un kernel en port puede causar bootloop, perder llamadas, Wi-Fi, camara o datos. Antes de probar cualquier build experimental:

1. Conservar `boot-stock-original.img` y un backup de la particion `boot`.
2. Tener claro como volver a la RC5 o al stock por fastboot/recovery.
3. No usar el telefono como unico dispositivo si se depende de el.
