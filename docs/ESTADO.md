# Estado del proyecto

Actualizado: 01/01/2027

## Resumen

| Fase | Estado | Notas |
|------|--------|-------|
| Fase 0: base 3.18 + RC3/RC4/RC5 | Completada | RC3, RC4 y RC5 probadas en hardware; Droidspaces en modo Privilegiado funciona; RC5 confirma TUN/TAP funcional |
| Fase 1: investigacion de bases | Completada | Elegida base 4.9.337; 4.19 como segunda etapa; ver `DECISIONES.md` |
| Fase 2: bring-up minimo | En curso (exp-5 probado: llega a `start_kernel`; exp-6 probado: hasta `l`; exp-7 probado: 68 marcas hasta `X` de `kernel_init_freeable`, `paging_init` y fixmap persistente superados; exp-8 con marcas finas `X`->`Y` compilado y verificado, pendiente prueba fisica; full-min compilado) | exp-3 rechazado por solape de memoria; exp-4 minimo se cuelga en el logo sin log visible; exp-5 anade checkpoints `PT49` en `head.S` y `dump-pstore.zip` y demuestra que el TZ/aboot arrancan el kernel arm64 hasta `start_kernel`; exp-6 anade checkpoints en C (`start_kernel`, `setup_arch`, `rest_init`, initcalls) y la prueba real llega hasta `l` (46 bytes en `console-ramoops`); exp-7 cambia `__va` por fixmap persistente y detalla `arm64_memblock_init`/`paging_init`; full-min compila con `Image` de 12609560 bytes (<=16744448) |
| Fase 3: funcionalidad Android 10 + Droidspaces | Pendiente | |
| Fase 4: pruebas y prerelease experimental | Pendiente | |

## Fase 0 (referencia)

- Kernel actual estable: `KenKernel` 3.18.71 (`v1.0.3-KenKernel`).
- Release de 3.18 en `KenMendez-boot` (antes `Moto-boot`): `v1.0.0-ttl-rc3` (probada en hardware), `v1.0.0-ttl-rc4` (corrige el panic al detener contenedores) y `v1.0.0-ttl-rc5` (22 assets, prerelease, corrige TUN/TAP con el symlink `/dev/net/tun -> ../tun`; confirmada por el usuario en hardware con TUN/TAP funcional).
- Imagen recomendada para probar Droidspaces en 3.18: `boot-kenkernel-ttl-magisk30.7.img` de la RC5.
- Confirmado en telefono: arranca, backend de Droidspaces se instala, kernel `3.18.71-KenKernel`.
- Limitacion confirmada en la app: `Unprivileged: Not available. This kernel has no cgroup v2.`
- Modo disponible: **Privilegiado** (con todas las opciones de Droidspaces para 3.18).

## Fase 1 (completada)

- Inventario de piezas de `pettyl`: `docs/INVENTARIO-PETTYL.md`.
- Requisitos de Droidspaces en 3.18/4.x y backports: `docs/REQUISITOS-DROIDSPACES.md`.
- Comparativa de bases candidatas: `docs/INVESTIGACION-BASES.md`.
- Decision de base: `docs/DECISIONES.md` (ADR-002 y ADR-005).

## Fase 2 (en curso)

### Build inicial exp-1 (run `52852399474`, commit `4921ee8`)

- Base fijada: `Bomb-Projects/kernel_motorola_msm8937` rama `15.0`, commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`.
- Overlay en `overlay/`: `msm8917-pettyl-p0.dts`, `msm8917-pettyl.dtsi`, `msm8917-pettyl-common.dtsi`, paneles TXD/HLT adaptados a `vddio_disp`/`vsp_disp`/`vsn_disp`, `batterydata-je30-atl.dtsi` y `pettyl_defconfig`.
- `msm8917-pettyl-p0.dtb`: 205795 bytes; `dt.img` QCDT v3: 210944 bytes; `Image.gz`: 13415779 bytes; `boot-pettyl-4.9-exp.img` (16 MiB) SHA-256 `f05b605edf7fb97c0f5d69087f73cb6766afbe005be98c324b9d93d99c4fbdd9`.
- Limitaciones de exp-1: `CONFIG_ANDROID_PARANOID_NETWORK=y`, sin opciones Droidspaces (PID_NS, SYSVIPC, POSIX_MQUEUE, CGROUP_PIDS, CGROUP_DEVICE, CGROUP_NET_PRIO, CFS_BANDWIDTH, DEVTMPFS, VETH, NF_TABLES, MACVLAN, IPv6 NAT, ADDRTYPE, IP_SET), sin touch ft5x06 y ramoops con propiedades `android,ramoops-*` que el driver de 4.9 no entiende.

### Build exp-3 (run `52915044088`, commit `0051eb8`)

- Fragmentos Kconfig aplicados y validados por CI contra el `.config` resuelto:
  - `fragments/droidspaces.fragment`: 90 claves (obligatorias MUST, recomendadas y firewall/TTL). Incluye `ANDROID_PARANOID_NETWORK=n`, `USER_NS=y`, `PID_NS=y`, `UTS_NS=y`, `IPC_NS=y`, `SYSVIPC=y`, `POSIX_MQUEUE=y`, `CGROUP_DEVICE=y`, `CGROUP_PIDS=y`, `CGROUP_NET_PRIO=y`, `CFS_BANDWIDTH=y`, `DEVTMPFS=y`, `VETH=y`, `NF_TABLES=y`, `MACVLAN=y`, NAT IPv6 y `NETFILTER_XT_TARGET_HL=y`.
  - `fragments/pettyl-bringup.fragment`: 3 claves (`TOUCHSCREEN_FT5X06`, `SERIAL_MSM`, `SERIAL_MSM_CONSOLE`).
- Notas de Kconfig 4.9: no existe `CONFIG_DEVPTS_MULTIPLE_INSTANCES` (newinstance de devpts es incondicional desde 4.7); no existe `CONFIG_NETFILTER_XT_TARGET_MASQUERADE` (se usan `IP_NF_TARGET_MASQUERADE` e `IP6_NF_TARGET_MASQUERADE`); el netlink de conntrack es `NF_CT_NETLINK`; no existe `FW_LOADER_COMPRESS`; `NETFILTER_XT_MATCH_OWNER` queda desactivado.
- Touch: nodo `focaltech@38` con `compatible = "focaltech,5x06"` en `msm8917-pettyl-common.dtsi` (reguladores `pm8937_l10` y `pm8937_l5`, pines 64/65), enlazado a `ft5x06_ts.c`.
- Logs: se quita `ramoops-annotate-size` del nodo reservado y se reescribe el nodo `ramoops` de `soc` con `reg` y propiedades estandar (`record-size`, `console-size`, `pmsg-size`) para que lo entienda `fs/pstore/ram.c` de 4.9. La zona `0xae000000` y el offset de consola coinciden con 3.18, por lo que un kernel 3.18 (RC5/stock/OrangeFox) que arranque justo despues puede leer `/sys/fs/pstore/console-ramoops` como `old_log`; si se deja arrancar Android, el buffer puede sobrescribirse o consumirse antes de leerlo.
- `msm8917-pettyl-p0.dtb`: 207026 bytes; `dt.img` SHA-256 `f8f1d225a84cb9b3b77d3f72c5111688301a63fc31e293e507cf4fdff11e9b0d`.
- `Image.gz`: 13595627 bytes, SHA-256 `b2f3bfb686149db32342cbb52dc9ee5355382ad1b62d8879ffe1c6a33743b8ee` (crece ~180 KB respecto a exp-1; quedan ~1.8 MB libres en la boot.img de 16 MiB).
- `boot-pettyl-4.9-exp.img`: 16 MiB, cabecera/ramdisk/cmdline stock, kernel 4.9 y QCDT nuevos; SHA-256 `e13d35c4f27b30d75fc29e3ce6290bb64153e1bd7fa44c5a0b75a5df76c32083`.
- Artefacto CI: `pettyl-4.9-exp-3` en el run `52915044088` (no es release). El `SHA256SUMS` de exp-3 incluye una linea de `Image.gz` que no se subio al artefacto; el workflow ya se corrigio para copiar `Image.gz` a `dist/`.
- **Resultado fisico de exp-3:** el usuario lo flasheo y el telefono se quedo 10 minutos en el logo de Motorola; volvio a fastboot y restauro la RC5. No hubo logs utiles (`/sys/fs/pstore` solo tenia `annotate-ramoops-0` vacio).
- **Causa del fallo de exp-3:** `deploy_kernel` de `aboot` carga el kernel en `kernel_addr=0x80008000` y comprueba solape usando el tamano real (o descomprimido en ruta gzip) alineado a pagina, no `image_size` de la cabecera arm64. El `Image` descomprimido de exp-3 ocupaba 40112640 bytes y el ramdisk empieza en `0x81000000`; el hueco maximo sin solape es 16744448 bytes (y el limite de empaquetado en 16 MiB es 15493120 bytes). exp-3 se solapaba con el ramdisk, asi que nunca llego a ejecutarse.

### Build exp-4 gate (run `53007927473`, commit `ca79095`)

- Perfil `gate` (`profile=gate` en `.github/workflows/build-49.yml`): `make ARCH=arm64 tinyconfig` + `fragments/pettyl-gate.fragment` + `olddefconfig`; 36 claves verificadas contra el `.config` resuelto.
- Objetivo: kernel 4.9 arm64 minimo que quepa en el hueco de `deploy_kernel` y que registre pstore/ramoops para dejar evidencia aunque no haya display, touch ni UART.
- Configuracion resuelta relevante: `CONFIG_ARM64=y`, `SMP=y`, `NR_CPUS=4`, `ARCH_QCOM=y`, `MMI_DTB=y`, `COMMON_CLK_MSM=y`, `DEBUG_FS=y`, `REGULATOR=y`, `RESET_CONTROLLER=y`, `PSTORE=y`, `PSTORE_RAM=y`, `PSTORE_CONSOLE=y`, `PSTORE_LZ4_COMPRESS=y`, `MISC_FILESYSTEMS=y`; `RANDOMIZE_BASE`, `LTO_CLANG`, `MODULES`, `COMPAT`, `DEBUG_INFO`, `KALLSYMS`, `DEBUG_ALIGN_RODATA`, `PSTORE_PMSG` y `PSTORE_RAM_ANNOTATION_APPEND` desactivados.
- Ajustes necesarios en el fragmento gate por dependencias que el codigo Moto 4.9 usa sin guardas: `CONFIG_SUSPEND=y` (smp.c), `CONFIG_NO_HZ_IDLE=y` (fair.c/NO_HZ_COMMON), `CONFIG_SCHED_WALT=y` (fair.c), `CONFIG_BUG=y` (walt.c/`__WARN_printf`), `CONFIG_COMMON_CLK_MSM=y` (clk_* que necesita PM_OPP/clock_ops), `CONFIG_DEBUG_FS=y` + `CONFIG_REGULATOR=y` + `CONFIG_RESET_CONTROLLER=y` (dependencias de COMMON_CLK_MSM) y `CONFIG_FUTEX=y` (selecciona el invisible `RT_MUTEXES`, usado por clock-rpm.c).
- DTB `msm8917-pettyl-p0.dtb`: 206984 bytes, SHA-256 `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`; `dt.img` QCDT v3: 210944 bytes, SHA-256 `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a`.
- `Image` crudo: 1886232 bytes, SHA-256 `8514e42dce6202d432aa12f6b926542fb5c241c88ab3684475d549e60286e08d`; cabecera `ARMd` en `0x38`, `text_offset=0x80000`, `flags=0xa`, `image_size=2125824`.
- `Image.gz`: 830816 bytes, SHA-256 `e2b3141b82c3d65dd7c9efa63c1746c76f233fde1b663e575246e07392360776`; descomprime exactamente al `Image` anterior.
- Limites calculados por `tools/repack_boot_exp.py`: 15493120 bytes (16 MiB con ramdisk/dt) y 16744448 bytes (solape con `aboot`). El `Image` crudo de exp-4 queda muy por debajo de ambos.
- Artefacto CI `pettyl-4.9-exp-4` (run `53007927473`, artifact id `18346599263`; no es release):
  - `boot-pettyl-4.9-exp-4-raw.img`, 16 MiB: `kernel_size=1886232`, SHA-256 `b1bff682e58927591f9dbfec9f0cedf7f4ba31410fa7c505adaa8b245f350707` (probar primero).
  - `boot-pettyl-4.9-exp-4-gz.img`, 16 MiB: `kernel_size=830816` (gzip), SHA-256 `b84ba97427da5da13d3a2cbd93c782ebe18fede18cd34ceca782452e77f3a515` (alternativa si `aboot` no arranca la ruta cruda).
  - Ambos conservan cabecera, ramdisk (SHA-256 `03dfaf435d82a2a40349f41bd2fc020e19edd2bb11a971e3d46baf4f6cfd9b1e`) y cmdline del stock, con el kernel 4.9 y el `dt.img` nuevos. `SHA256SUMS` verificado completo sin discrepancias.
- ramoops: ambos nodos (`/reserved-memory/ramoops_mem` y `/soc/ramoops`) usan `reg=0xae000000`, tamano `0x60000`, `record-size=0x3f800` (4.9 lo redondea a `0x20000`), `console-size=0x40000`, sin `pmsg-size` ni `annotate-size`. Layout resultante: dump en `0xae000000` (0x20000), consola en `0xae020000` (0x40000), total `0x60000`; no toca `0xae060000` (zona annotate de 3.18).
- **Resultado fisico de exp-4 (31/12/2026):** el usuario flasheo `boot-pettyl-4.9-exp-4-raw.img` y `boot-pettyl-4.9-exp-4-gz.img`; con ambos el telefono se quedo en el logo de Motorola unos 5 minutos y no arranco. Despues volvio a fastboot, restauro la RC5 y arranco Android; `/sys/fs/pstore` solo mostro `annotate-ramoops-0`. Ese resultado no es concluyente: arrancar RC5/Android pudo sobrescribir o consumir el buffer de ramoops antes de leerlo.

### Build exp-5 gate con checkpoints y dump-pstore (run `53024080020`, commit `5eb75d8`)

- **Hallazgos de aboot (31/12/2026):** desensamblado de `aboot.img` y `sbl1.img` reales; detalle en [`docs/ARRANQUE-ABOOT-ARM64.md`](ARRANQUE-ABOOT-ARM64.md).
  - `get_ddr_start()` devuelve `0x80000000` (tabla SMEM de particiones de RAM).
  - Para ARM64, `update_ker_tags_rdisk_addr()` ignora `kernel_addr`/`ramdisk_addr`/`tags_addr` de la cabecera y fija `kernel_addr=0x80080000`, `ramdisk_addr=0x83600000`, `tags_addr=0x83400000`. `deploy_kernel()` copia el `Image` (descomprimido si es gzip) a `0x80080000` y detecta `ARMd` en `+0x38`. Por tanto la cabecera `kernel_addr=0x80008000` de exp-4 no era la causa del fallo.
  - `boot_linux()` llama a `scm_elexec_call(0x80080000, 0x83400000)`, que rellena `el1_system_param` en `0x8f701000` (`+0x00` DTB, `+0x48` entrada) y ejecuta `scm_call2` con FID `0x0200010f`, arginfo `0x12`, buffer `0x8f701000`, tamano `0x50` (o la ruta legacy `scm_call(1, 0xf, ...)` si `is_scm_armv8_support()` es 0). Si el SMC retorna, imprime `Failed to jump to kernel` y entra en `ASSERT(0)` en `platform/msm_shared/scm.c:1092`.
  - SBL1 arranca QSEE/TZ en AArch64 (`qsee_jump_func` con modo 2 -> `boot_switch_to_aarch64` en `0x220570`), evidencia estructural de TZ AArch64; falta confirmar en el TZ de pettyl que `0x0200010f` este disponible (sonda LKM o particion `tz`).
- **Camino de exp-5:** mismo perfil `gate` y mismas direcciones de carga que exp-4, mas:
  - `patches/0002-arm64-head-pettyl-early-checkpoints.patch`: macro `pettyl_mark` en `head.S` que escribe en la consola de ramoops (`0xae020000`) cabecera `DBGC` + datos `PT49S\n...` con checkpoints `S,P,E,B,T,C,V,H,K`; mapeo identidad extra de 2 MiB en `0xae000000` para poder escribir tras activar la MMU.
  - `tools/make_dump_pstore_zip.py`: genera `dump-pstore.zip` (flashable OrangeFox/TWRP con `#MAGISK`), copia `/sys/fs/pstore/*` y diagnostico a `/sdcard/pstore-4.9/` y `/cache/pstore-4.9/` sin comandos manuales.
  - `tools/repack_boot_exp.py`: limite de solape con direcciones reales de aboot: `max_raw` = 15493120 bytes (limite de la boot.img de 16 MiB con el dt de 210944 bytes); solape aboot = 54001664 bytes (tags `0x83400000` - kernel `0x80080000`).
- Parche 0002 aplicado limpiamente en CI (`Applied patch arch/arm64/kernel/head.S cleanly`); las instrucciones del checkpoint (`mov x9, #0xae020000`, `mov w10, #0x4244`, `movk w10, #0x4347`, ...) estan presentes en el `Image` de exp-5.
- Artefacto CI `pettyl-4.9-exp-5` (run `53024080020`, artifact id `18354970793`, commit `5eb75d8f50d8c2486735c75012212250384a9681`; no es release):
  - `Image`: 1886232 bytes, SHA-256 `591883fcdc794cf71f64a687431dfcca8e116194366d9a169f1685a0d2b8f315`; `ARMd`, `text_offset=0x80000`, `flags=0xa`, `image_size=2125824`.
  - `Image.gz`: 830740 bytes, SHA-256 `bd5dabdc2bf5bda962a27d1ac09ff7f2ebb1fe101621012842a61cae51b115db`; descomprime exactamente al `Image` anterior.
  - `dt.img`: 210944 bytes, SHA-256 `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a`; `msm8917-pettyl-p0.dtb`: 206984 bytes, SHA-256 `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`.
  - `boot-pettyl-4.9-exp-5-raw.img`: 16 MiB, SHA-256 `27ea91b3c5de046ce13533b270d0f278cf66df1bbedf0f9ebac5d79412411b09`; `boot-pettyl-4.9-exp-5-gz.img`: 16 MiB, SHA-256 `55a0ec54603cb57fad733ca584ab07e3241ba8a76d8e9b14739925961f1e3208`. Ambos con cabecera, ramdisk y cmdline stock.
  - `dump-pstore.zip`: 1353 bytes, SHA-256 `74d150549d56f8f4b6acefbb1f85104d711f80d1213d549a93a69183a501b045`; `SHA256SUMS` verificado completo.
- **Resultado fisico de exp-5 (31/12/2026):** el usuario flasheo `boot-pettyl-4.9-exp-5-raw.img`, entro a OrangeFox sin arrancar Android y flasheo `dump-pstore.zip`. OrangeFox mostro `Marcadores PT49 encontrados: console-ramoops: PT49S` (su version del zip solo ensenaba la primera marca). El `console-ramoops` recibido tenia 22 bytes con el contenido completo `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\n`.
  - **Conclusion:** el TZ acepto el salto (`scm_elexec_call`, FID `0x0200010f`), aboot cargo el `Image` en `0x80080000` y el kernel arm64 ejecuto **todo `head.S`** (`S P E B T C V H K`) hasta el salto a `start_kernel`. El cuelgue esta entre `K` y el registro de la consola pstore, es decir en `start_kernel`/`setup_arch` temprano o antes de que ramoops registre su consola. No es fallo de TZ/SCM, carga, tamano ni DTB inicial.
  - Otros archivos: `annotate-ramoops-0` (783 B; `ABOOT.GIT=MBM-NG-VBE.C2-0-g015553c`, `Last boot reason: hardware_reset`), `dmesg.txt` (63082 B, OrangeFox 3.18.115), `info.txt` (3067 B) y `ls-output.txt` (solo `console-ramoops` y `annotate-ramoops-0`; sin `dmesg-ramoops-0`).
- El `dump-pstore.zip` de exp-5 solo mostraba `PT49S` porque filtraba con `grep -o 'PT49[A-Z]'`; exp-6 lo corrige para mostrar la secuencia completa. Pasos e interpretacion en [`docs/PRUEBA-GATE-ARM64.md`](PRUEBA-GATE-ARM64.md).

### Build full-min (perfil `full-min`, run `53032868151`, commit `4d8ec5b`)

- Objetivo: kernel 4.9 de bring-up Android 10 + Droidspaces con `Image` crudo/descomprimido <= 16744448 bytes (`0xFF8000`), partiendo del analisis de tamano del `Image` full de exp-3 (40112640 bytes). El limite real de solape con `aboot` es 54001664 bytes y el de la `boot.img` de 16 MiB para `Image` crudo es 15493120 bytes; por eso `full-min` se empaqueta como `Image.gz` y conserva el limite objetivo de 16744448 bytes.
- `fragments/pettyl-fullmin.fragment` (166 claves) se aplica despues de `pettyl_defconfig`, `pettyl-bringup.fragment` y `droidspaces.fragment`: `-Os`, sin `DEBUG_ALIGN_RODATA`, `KALLSYMS`, `MODULES`, `DEBUG_INFO`, `IKCONFIG`, `FTRACE`/BPF/perf; sin WiFi/BT/NFC, audio/techpack, camara/media, sensores ni telemetria; recortes de red (conservando el contrato Droidspaces y el TTL fix con `IP_NF_MANGLE=y` + `NETFILTER_XT_TARGET_HL=y`), FS, QCOM, USB/HID e input; conserva SELinux, ICE/PFK, f2fs/ext4, display/MDSS/KGSL, WLED/I2C, touch FT5X06, eMMC, RIL basico y carga/termica.
- Dependencias ocultas corregidas durante la validacion real de Kconfig (en `full` las activaban selects de drivers que `full-min` apaga):
  - `CONFIG_I2C=y`: `TOUCHSCREEN_FT5X06` e `I2C_MSM_V2` dependen de I2C; en `full` lo activaban selects de otros drivers tactiles.
  - `CONFIG_NEW_LEDS=y` y `CONFIG_LEDS_CLASS=y`: en `full` los seleccionaban camara/HID; sin ellos quedaban ocultos `LEDS_QPNP_WLED` (backlight del panel) y el resto de LEDs.
  - `CONFIG_SECURITY_NETWORK=y`: en `full` lo seleccionaba `SECURITY_SMACK`; al apagar Smack se apagaban `SECURITY_SELINUX` y `NETWORK_SECMARK`.
  - Se quitaron del fragmento `NF_CONNTRACK_SECMARK` y `NETFILTER_XT_TARGET_SECMARK` (ocultos, ya desactivados).
- `.github/workflows/build-49.yml`: admite el perfil `full-min`; valida los tres fragmentos y 45 claves criticas del bring-up ademas de prohibir opciones pesadas; compila `Image` + `Image.gz`, verifica que `gzip -dc Image.gz` coincide con `Image`, empaqueta `Image.gz`, registra `dist/size-report.txt`, sube `Image`, `Image.gz`, `vmlinux`, `System.map`, config y fragmentos; tras publicar el artefacto falla si `Image` > 16744448 bytes.
- `tools/repack_boot_exp.py`: para kernels comprimidos (`Image.gz`) valida que el gzip quepa en la `boot.img` de 16 MiB y que el `Image` descomprimido no supere el solape real de `aboot` (54001664 bytes), en lugar de aplicar el limite de 15493120 bytes al descomprimido.
- Ajustes tras los primeros intentos de compilacion (runs `53030112640`, `53030865225`, `53031538223` y `53032266572`, todos fallidos):
  - `CONFIG_LEDS_TRIGGERS=y`: el codigo Moto de `drivers/leds` usa los campos de triggers de `struct led_classdev`/`led_trigger` siempre que `LEDS_CLASS=y`; con `LEDS_TRIGGERS=n` fallaba `led-core.c`.
  - `patches/0003-usb-stub-bam-disable-enable-static-inline.patch`: con `CONFIG_USB_BAM=n` los encabezados `include/linux/usb/msm_hsusb.h` e `include/linux/usb_bam.h` definian stubs no-`static` (`msm_do_bam_disable_enable`, `usb_bam_alloc_fifos`, `usb_bam_free_fifos`, `get_qdss_bam_info`), causando redefinicion en `drivers/usb/gadget/composite.c` y simbolos duplicados en el enlazado. El parche los deja `static inline` y guarda `msm_do_bam_disable_enable` con la macro comun `MSM_DO_BAM_DISABLE_ENABLE_STUB`.
- **Resultado (run [53032868151](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53032868151), commit `4d8ec5b`, exito):**
  - `Image` crudo: **12609560 bytes** (`0xC06E18`), 4134888 bytes por debajo del limite `16744448` (`0xFF8000`); SHA-256 `c69dc92b37710800c9626babc54231be2d01ef864aef79f637c55cedbd2e707d`.
  - `Image.gz`: **5481645 bytes**, SHA-256 `971eebf1c9005bcd2fb11b300f630adf3c54e84c05bf4f707c3ea6ba0ffd5b58`; `gzip -dc Image.gz` coincide byte a byte con `Image`.
  - Cabecera arm64: `magic=ARMd`, `text_offset=0x80000`, `image_size=13295616`, `flags=0xa`; `CONFIG_LOCALVERSION="-pettyl-fullmin"`.
  - `dt.img` QCDT: 210944 bytes, SHA-256 `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a`; `msm8917-pettyl-p0.dtb`: 206984 bytes, SHA-256 `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`.
  - `boot-pettyl-4.9-exp-fullmin.img` (kernel `Image.gz`, 16 MiB): SHA-256 `5f1dc5a53b6eef931295554f8a29c5fa824ca3555b5946b55529f17fc7fffea6`.
  - `boot-pettyl-4.9-exp-fullmin-raw.img` (kernel `Image` crudo, 16 MiB, tambien cabe): SHA-256 `b5b4151aab059e11dba5d21ed86faa118ed0325fc1316bd459f23f2d435f2e0f`.
  - Artefacto de CI `pettyl-4.9-exp-fullmin` (id `18358690329`), no es release; incluye `Image`, `Image.gz`, `vmlinux`, `System.map`, `pettyl_fullmin.config`, fragmentos, `size-report.txt`, `dt.img`, `dump-pstore.zip` y `SHA256SUMS`. Verificados `SHA256SUMS`, tamano de `Image` y descompresion de `Image.gz`.

### Build exp-6 gate con checkpoints en C (run `53203789341`, commit `e63af7f`)

- Objetivo: acotar el cuelgue entre `start_kernel` y el registro de la consola pstore, ya que exp-5 demostro que `head.S` llega completo a `start_kernel` (`PT49S..K`).
- Nuevo parche `patches/0004-arm64-early-c-checkpoints.patch`:
  - `arch/arm64/include/asm/pettyl_marks.h`: helper `__pettyl_mark_write(addr, ch)` con la misma cabecera `DBGC`/`PT49` en `0xae020000` (`sig=0x43474244`, `start=0`, `size`, datos en `+12`); anade `ch + '\n'`, actualiza `size` y hace `dc civac` (mas `dsb sy`) de todas las lineas de cache tocadas. Si `start != 0` (ramoops ya tomo el buffer) no escribe para no corromper el anillo. Expone `pettyl_mark_phys(ch)` (alias fisico) y `pettyl_mark_va(ch)` (`__va`).
  - `arch/arm64/kernel/setup.c`: marcas `h` a `l` por alias fisico (`h` entrada de `setup_arch`, `i` tras `early_fixmap_init`/`early_ioremap_init`, `j` tras `setup_machine_fdt`, `k` tras `parse_early_param`, `l` tras `local_async_enable` antes de `cpu_uninstall_idmap`) y `m` a `t` por `__va` tras `paging_init` (`m` paging_init, `n` ACPI, `o` unflatten, `p` bootmem_init, `q` kasan/resources/ioremap_reset, `r` psci+cpu_read_bootcpu_ops, `s` smp_init_cpus, `t` final tras `init_random_pool`).
  - `init/main.c`: `start_kernel` con `a`..`g` por alias fisico y `u`..`z`, `0`..`7` por `__va`; `rest_init` con `8` y `9`; `kernel_init` con `W`, `A`, `D`, `F`; `kernel_init_freeable` con `X`, `Y`, `Z`, `U`; `do_initcalls` con `G I J L M N O Q` al inicio de cada nivel (early, core, postcore, arch, subsys, fs, device, late). Detalle completo del orden e interpretacion en [`docs/PRUEBA-GATE-ARM64.md`](PRUEBA-GATE-ARM64.md).
- `tools/make_dump_pstore_zip.py`: `dump-pstore.zip` ahora muestra en pantalla la secuencia completa de marcadores (volcado filtrado de 300 bytes) en lugar de solo `PT49S`.
- `.github/workflows/build-49.yml`: aplica `patches/0004-...` y registra `patch_0004=0004-arm64-early-c-checkpoints.patch` en `BUILD-INFO.txt`; etiqueta por defecto `exp-6`.
- **Resultado (run [53203789341](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53203789341), commit `e63af7f3259060dea1e926edc96283f7a05e493d`, exito; artifact id `18427358150`; no es release):**
  - `Image`: 1886232 bytes, SHA-256 `586d2b0aee292062f6c2354ad4905f430c6d48425caa9362b0f76de4717d6b23`; `ARMd`, `text_offset=0x80000`, `image_size=2125824`, `flags=0xa`.
  - `Image.gz`: 831985 bytes, SHA-256 `aeca607e1bbdb6d8866531e46ad2cb9f6bf7a540fb47dd6bf2599f54b7f0bbca`; `gzip -dc Image.gz` coincide con `Image`.
  - `boot-pettyl-4.9-exp-6-raw.img`: 16 MiB, SHA-256 `08270b567d2dffed32a6175ed808ff790f2b57291a62cf625b3822f34a4adfea` (probar primero).
  - `boot-pettyl-4.9-exp-6-gz.img`: 16 MiB, SHA-256 `710e0ce0f08d867551f15ab5eb5eee2a0302f763a8bf905169b14c595f757b8c` (alternativa).
  - `dump-pstore.zip`: 1353 bytes, SHA-256 `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` (usar este; el de exp-5 no muestra la secuencia completa).
  - `dt.img`: 210944 bytes, SHA-256 `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a`; `msm8917-pettyl-p0.dtb`: 206984 bytes, `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`.
  - `BUILD-INFO.txt` registra `profile=gate`, `label=exp-6`, `patch_0004=0004-arm64-early-c-checkpoints.patch`; `SHA256SUMS` verificado completo.
- **Resultado fisico de exp-6 (01/01/2027):** el usuario flasheo `boot-pettyl-4.9-exp-6-raw.img`, entro a OrangeFox sin arrancar Android y flasheo el `dump-pstore.zip` de exp-6. El `console-ramoops` recibido tenia **46 bytes**: `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\na\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk\nl\n`. La ultima marca es `l` (tras `local_async_enable()`, antes de `cpu_uninstall_idmap()`); `m` no llega a aparecer.
  - `annotate-ramoops-0` (783 bytes) confirma `MBM_VERSION: 0x0000bec2`, RAM Samsung de 1024 MB (`MR5:0x01, MR6:0x06, MR7:0x00, MR8:0x1F`). `dmesg.txt` (62979 bytes) e `info.txt` (3067 bytes) son de OrangeFox 3.18.115, no del kernel 4.9; no aparecio `dmesg-ramoops-0`.
  - **Causa probable del corte en `l`:** el DTB declara `/reserved-memory/ramoops_mem_region` con `compatible="ramoops"` y `no-map` para `0xae000000`..`0xae060000` (ademas de `/soc/ramoops`). `arm64_memblock_init()` llama `early_init_fdt_scan_reserved_mem()`, que marca ese rango como `MEMBLOCK_NOMAP`; `map_mem()` omite las regiones `nomap`, por lo que `__va(0xae020000)` queda sin mapear tras `paging_init()`. La marca `m` de exp-6 era la primera que usaba `pettyl_mark_va('m')` (`__va`) y pudo provocar una translation fault aunque `paging_init()` terminase bien. No se puede concluir que el fallo este dentro de `paging_init()`.
  - Por eso se prepara **exp-7** con una ventana fixmap persistente y marcas detalladas entre `l` y `m`; pasos e interpretacion actualizados en [`docs/PRUEBA-GATE-ARM64.md`](PRUEBA-GATE-ARM64.md).

### Build exp-7 gate con fixmap persistente y marcas detalladas (run `53207841313`, commit `fef7b1d`)

- Objetivo: eliminar la dependencia de `__va(0xae020000)` (no mapeada por ser `no-map`), mantener las marcas activas mas alla de `paging_init()` y acotar el tramo `l` -> `m` dentro de `arm64_memblock_init()` y `paging_init()`.
- `patches/0004-arm64-early-c-checkpoints.patch` (actualizado, mismo nombre):
  - `arch/arm64/include/asm/pettyl_marks.h`: `pettyl_marks_fixmap_init()` llama una sola vez a `early_memremap(0xae020000, PAGE_SIZE)` (tras `early_fixmap_init()`/`early_ioremap_init()`) y guarda el VA en `pettyl_mark_map_addr`; `pettyl_mark_map(ch)` escribe en esa direccion con `__pettyl_mark_write`, sin volver a llamar a `early_memremap` (codigo `.init.text`). `pettyl_mark_phys(ch)` se conserva para las marcas previas a la ventana. La ventana no se libera: `map_kernel()` copia la entrada PGD de `FIXADDR_START` desde `init_mm` y `bm_pte`/`bm_pmd`/`bm_pud` estan en `.bss`, asi que sobrevive a `paging_init()` y `free_initmem()`. Unico efecto secundario: el aviso `check_early_ioremap_leak` en `late_initcall` si se llega tan lejos.
  - `arch/arm64/kernel/setup.c`: define `unsigned long pettyl_mark_map_addr;` (no `__initdata`) e inicializa la ventana justo tras `early_ioremap_init()`. `h` por alias fisico; `i`..`l` por fixmap; nuevas marcas `(` tras `cpu_uninstall_idmap()`, `)` tras `xen_early_init()`, `*` tras `efi_init()`, `=` tras `arm64_memblock_init()`; `m`..`t` por fixmap.
  - `arch/arm64/mm/init.c` (`arm64_memblock_init`): `+` entrada, `-` tras fijar `memstart_addr`, `,` tras reservar kernel/initrd, `.` tras `early_init_fdt_scan_reserved_mem()`, `/` tras `high_memory`, `:` tras `dma_contiguous_reserve()`, `;` tras `memblock_allow_resize()`.
  - `arch/arm64/mm/mmu.c` (`paging_init`): `<` entrada, `>` tras `early_pgtable_alloc()`, `#` tras `pgd_set_fixmap()`, `?` tras `map_kernel()`, `@` tras `map_mem()`, `[` tras el primer `cpu_replace_ttbr1()`, `^` tras `memcpy(swapper_pg_dir, pgd, PGD_SIZE)`, `]` tras el segundo `cpu_replace_ttbr1()`, `_` tras `pgd_clear_fixmap()`, `{` al final.
  - `init/main.c`: las marcas `a`..`g` siguen por alias fisico; `u`..`z`, `0`..`7`, `8`, `9`, `W`, `A`, `D`, `F`, `X`, `Y`, `Z`, `U` y los niveles `G I J L M N O Q` pasan a `pettyl_mark_map`.
- Total: 82 marcas en tiempo de ejecucion (9 de `head.S` + 73 C: 65 llamadas explicitas + 8 niveles de `do_initcalls`), por debajo del limite `PETTYL_MARK_MAX=0x100` (cabecera `DBGC` + `PT49` + 2 bytes por marca; 4 + 2*82 = 168 bytes).
- `.github/workflows/build-49.yml`: aplica el `0004` actualizado y usa `exp-7` como etiqueta por defecto (mismo `patch_0004=0004-arm64-early-c-checkpoints.patch` en `BUILD-INFO.txt`).
- **Resultado (run [53207841313](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53207841313), commit `fef7b1d8586a9428af5b655b7c5dd46f3fbd2ffc`, exito; artifact id `18427369758`; no es release):**
  - Parche `0004` aplicado limpio sobre los cinco archivos (`pettyl_marks.h`, `setup.c`, `mm/init.c`, `mm/mmu.c`, `init/main.c`).
  - `Image`: 1886232 bytes, SHA-256 `d9afe8f92aea04f5283ca56239723ca03742b366e342e2c0147f2142e958cef0`; `ARMd`, `text_offset=0x80000`, `image_size=0x207000` (`2125824`), `flags=0xa`.
  - `Image.gz`: 832920 bytes, SHA-256 `256f485b705b2b10c471121a57c5263e4d42fafd63447cc7c40e3be34c1fa51f`; `gzip -dc Image.gz` coincide con `Image`.
  - `boot-pettyl-4.9-exp-7-raw.img`: 16 MiB, SHA-256 `b3dc425862b99f77c5517a1de4b72409d665ea4921dc3baff3a147cf45b7e5de` (probar primero).
  - `boot-pettyl-4.9-exp-7-gz.img`: 16 MiB, SHA-256 `84d5a945b99d563d4856d6f32ac6515f6e00e5f86368b13acfaf6761820d5e76` (alternativa).
  - `dump-pstore.zip`: 1353 bytes, SHA-256 `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` (identico al de exp-6, generacion reproducible).
  - `dt.img`: 210944 bytes, SHA-256 `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a`; `msm8917-pettyl-p0.dtb`: 206984 bytes, SHA-256 `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae` (iguales a exp-5/exp-6/full-min).
  - `BUILD-INFO.txt` registra `profile=gate`, `label=exp-7`, `patch_0004=0004-arm64-early-c-checkpoints.patch`; `SHA256SUMS` verificado completo sin discrepancias.
- **Resultado fisico de exp-7 (02/01/2027):** el usuario flasheo `boot-pettyl-4.9-exp-7-raw.img`, capturo pstore con el `dump-pstore.zip` de exp-7 desde OrangeFox y envio los archivos. El `console-ramoops` recibido tiene **140 bytes** (SHA-256 `762c30ca53a083fd31294e9fe68793e6de9ff8cce7236a4cc814733c157747c6`) y **68 marcas** validas en el orden esperado: `PT49S..K`, `a..l`, `( ) * + - , . / : ; = < > # ? @ [ ^ ] _ {`, `m..t`, `u..z`, `0..7`, `8`, `9`, `W`, `X`; ultima marca **`X`** (escrita en `kernel_init_freeable()` tras `cad_pid = get_pid(task_pid(current))`). Faltan las 14 marcas siguientes: `Y G I J L M N O Q Z U A D F`.
  - **Interpretacion:** la ventana fixmap persistente sobrevivio a `paging_init()` y a los dos cambios de TTBR1 (la hipotesis de exp-6 era correcta: el corte en `l` era la escritura por `__va` sin mapear). Se completaron `setup_arch`, `mm_init`, `sched_init`, `timekeeping`, `console_init`, `rest_init` (con `kthreadd`) y `kernel_init_freeable` hasta `cad_pid`. El cuelgue esta ahora entre `X` e `Y`, es decir en `smp_prepare_cpus(setup_max_cpus)`, `workqueue_init()`, `do_pre_smp_initcalls()`, `lockup_detector_init()`, `smp_init()`, `sched_init_smp()` o `page_alloc_init_late()`.
  - **Datos relacionados:** `annotate-ramoops-0` salio de 0 bytes porque OrangeFox 3.18 descarto la anotacion de 4.9 (`persistent_ram_annotation_merge: discarded 71` en `dmesg.txt`); `dmesg.txt` (65403 bytes) e `info.txt` (3068 bytes) son del recovery 3.18.115 y confirman el flasheo de `/sdcard/Download/Kernel/pettyl-4.9-exp-7/dump-pstore.zip`. No hay `dmesg-ramoops-0` porque `ramoops_probe` (initcall de nivel `device`, marca `O`) aun no se ha ejecutado. El DTB de exp-7 declara las CPUs con `enable-method = "psci"` y `/psci` `compatible = "arm,psci-1.0"`, `method = "smc"`; `smp_init()` arranca las secundarias con PSCI `CPU_ON` por SMC.
- Por eso se prepara **exp-8** con marcas finas entre `X` e `Y`.

### Build exp-8 gate con marcas finas entre `X` e `Y` (run `53266123666`, commit `4bd6744`, exitoso; pendiente prueba fisica)

- Objetivo: acotar el tramo `X` -> `Y` de `kernel_init_freeable()` (`smp_prepare_cpus`, `workqueue_init`, `do_pre_smp_initcalls`, `lockup_detector_init`, `smp_init`, `sched_init_smp`, `page_alloc_init_late`) y, dentro de `smp_init()`, el arranque de cada CPU secundaria y la llamada PSCI `CPU_ON` (`boot_secondary`).
- `patches/0004-arm64-early-c-checkpoints.patch` (actualizado, mismo nombre):
  - `init/main.c`: nuevas marcas `R` tras `smp_prepare_cpus()`, `!` tras `workqueue_init()`, `$` tras `do_pre_smp_initcalls()`, `%` tras `lockup_detector_init()`, `&` tras `smp_init()` y `}` tras `sched_init_smp()`; se conserva `Y` tras `page_alloc_init_late()`.
  - `kernel/smp.c`: include condicional de `<asm/pettyl_marks.h>` solo en `CONFIG_ARM64` y macro `PETTYL_SMP_MARK()`; marcas `|` (entrada de `smp_init`), `~` (tras `cpuhp_threads_init`, antes del bucle de CPUs), `\` (tras el bucle, antes de `free_boot_cpu_mask`) y `'` (tras `smp_cpus_done`).
  - `arch/arm64/kernel/smp.c` (`__cpu_up`): `"` antes de `boot_secondary(cpu, idle)` y `` ` `` despues; si el SMC de PSCI `CPU_ON` no retorna, la ultima marca es `"` y no aparece `` ` ``.
- Total: 94 marcas en tiempo de ejecucion (9 de `head.S` + 85 C: 77 llamadas explicitas + 8 niveles de `do_initcalls`), 12 nuevas sin colision con las anteriores; datos = 4 + 2*94 = 192 bytes, por debajo de `PETTYL_MARK_MAX=0x100` (256).
- `.github/workflows/build-49.yml`: usa `exp-8` como etiqueta por defecto (mismo `patch_0004=0004-arm64-early-c-checkpoints.patch` en `BUILD-INFO.txt`).
- **Build (02/01/2027):** workflow `build-49.yml` con `profile=gate label=exp-8` sobre `main` (`4bd67444a47b9d7cd1446685c987d5bf80c74a95`), run [53266123666](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53266123666), exitoso en ~3 min. Artefacto `pettyl-4.9-exp-8` (artifact id `18453026067`, 16000626 bytes; zip SHA-256 `1e3026b63ac7417db17f31465a6758be404f4e6615ab5fd6c227a65eca960df2`), descargado en `C:\OpenCode\.tmp\exp49-work\art\exp-8\` con `SHA256SUMS` verificado sin discrepancias:
  - `Image`: 1886232 bytes, SHA-256 `9d125c47322110c1b336fb8fc4794bba57bdb280e239cdcd1e2046289ed5c546`; `Image.gz`: 833132 bytes, SHA-256 `ff8df387d659ac073b865067e4a7fc40175249815d4e60c33bf91b7c9f5cf795`.
  - `boot-pettyl-4.9-exp-8-raw.img`: 16 MiB, SHA-256 `d8d0a00c4953de6d7191407d1b6ae91277437b7c93e00ff045c19ddbb1febae9` (cabecera con `kernel_size=1886232`, `image_magic=ARMd`, `cmdline` sin cambios respecto a exp-7).
  - `boot-pettyl-4.9-exp-8-gz.img`: 16 MiB, SHA-256 `8b3aa1ba7974a4a0e0752b78603e81c432ec2a7643e1dd3b6380275f0bc757a9` (`kernel_size=833132`, gzip).
  - `dump-pstore.zip`: 1353 bytes, SHA-256 `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` (identico a exp-6/exp-7); `msm8917-pettyl-p0.dtb`: 206984 bytes, SHA-256 `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`; `BUILD-INFO.txt` registra `commit=4bd67444...`, `run_id=53266123666`, `run_number=23`, `label=exp-8`, `profile=gate`, `base_commit=efbb9137...`.
- **Pendiente de prueba fisica:** flashear `boot-pettyl-4.9-exp-8-raw.img` (o `-gz.img`), capturar pstore desde OrangeFox con el `dump-pstore.zip` de exp-8 y enviar `console-ramoops`; la tabla de interpretacion esta en [`docs/PRUEBA-GATE-ARM64.md`](PRUEBA-GATE-ARM64.md).

Pendiente:

1. Gate temprano en hardware con exp-8: el build `53266123666` (`4bd6744`) ya esta compilado y verificado; flashear `boot-pettyl-4.9-exp-8-raw.img` (o `-gz.img`), capturar pstore desde OrangeFox con el `dump-pstore.zip` de exp-8 **sin dejar arrancar Android ni RC5**, y revisar `console-ramoops`/`dmesg-ramoops-0` por la secuencia `PT49`; pasos detallados en `docs/PRUEBA-GATE-ARM64.md`.
2. Segun la ultima marca de exp-8: `X` sin `R` aisla `smp_prepare_cpus`; `R` sin `!`, `workqueue_init`; `!` sin `$`, `do_pre_smp_initcalls`; `$` sin `%`, `lockup_detector_init`; `%` sin `&` aisla `smp_init` (con `|`/`~`/`"`/`` ` ``/`\`/`'` dentro de `smp_init()` y `__cpu_up()`); `&` sin `}` aisla `sched_init_smp`; `}` sin `Y`, `page_alloc_init_late`. Si se queda en `"` sin `` ` ``, la llamada PSCI `CPU_ON` por SMC no retorna y habria que replantear el arranque SMP (por ejemplo `maxcpus=1`/`nosmp` en la cmdline o el protocolo de secundarias de pettyl). Si pasa `Y`, seguir con las marcas `G`..`Q`/`Z`/`U`/`A`/`D`/`F`.
3. Completar bring-up: logs (pantalla/earlycon/pstore), almacenamiento, audio, Wi-Fi/RIL, carga, sensores y verificar touch/display en hardware.
4. Perfil `full-min` 4.9: build `53032868151` completado con `Image` de 12609560 bytes (margen 4134888 bytes). Pendiente prueba fisica con `boot-pettyl-4.9-exp-fullmin.img` (gz) o `boot-pettyl-4.9-exp-fullmin-raw.img` (crudo), preferiblemente despues de validar el gate con exp-8; tras arrancar, continuar con fase B (WiFi/BT, audio, camara, sensores, datos y modulos). El margen disponible permite reactivar modulos o drivers en un siguiente perfil.
5. Backports oficiales de Droidspaces (`userns_raw_socket`, systemd 258+) y validar con `droidspaces check` en hardware cuando el gate arm64 pase.
