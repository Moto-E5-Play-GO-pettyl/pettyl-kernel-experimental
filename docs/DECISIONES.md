# Registro de decisiones (ADR)

## ADR-001: proyecto separado y experimental

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** el port a Linux 4.9/4.19 vive en el repositorio separado `Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental`, marcado como experimental. No se modifica `KenKernel` 3.18, `Moto-boot` (archivado), `VirtualAP` ni `pettyl-rom`, ni se reutilizan tags/releases existentes.
- **Motivo:** evitar riesgo sobre la RC3 ya probada en hardware y mantener el trabajo experimental aislado y claramente identificado.

## ADR-002: base primaria Linux 4.9.337; 4.19 como segunda etapa

- **Fecha:** 2026-12-30
- **Estado:** aceptada (sustituye a la version provisional que priorizaba 4.19)
- **Decision:** se arranca el port sobre **Linux 4.9.337** usando `Bomb-Projects/kernel_motorola_msm8937` rama `15.0` commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`, complementado con `Mi-Thorium/kernel_msm-4.9` (`mithorium/a13/wip/moto`, `aadc8487`) y `Moto-Thorium/kernel_devicetree_motorola-msm8937` (`dts/moto8937/stock/master`). Linux 4.19.325 se mantiene como segunda etapa (seguir `Bomb-Projects/kernel_motorola_msm8937@4.19-WIP`, `cf5bd4f1`, y `Mi-Thorium/kernel_msm-4.19@mithorium/a13/master`, `b22b61aa`).
- **Motivo:** el coste dominante es el bring-up Moto; 4.9 tiene arboles Moto que ya arrancan en hermanos MSM89x7 (incluido `nora` MSM8917) y Droidspaces funciona en 4.9 con los backports oficiales (cgroup v2, USER_NS, CGROUP_PIDS, no privilegiados, systemd 258-262 con 16 parches). El Moto 4.19 es un WIP de dic-2026 solo para jeter/aljeter y sin arranque publicado. 4.19 dara cgroup v2 mas completo y menos parches cuando madure.
- **Consecuencia:** la migracion a 4.19 sera mas sencilla porque los arboles 4.9 sirven de fuente de drivers/DTS/config.

## ADR-003: no publicar nada como estable desde este repo

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** cualquier imagen o kernel generado aqui sera experimental, con nombre y notas explicitas. Las builds de CI no sustituyen a `v1.0.0-ttl-rc3` ni a `KenKernel` 3.18.
- **Motivo:** port en desarrollo con riesgo de regresiones y bootloop.

## ADR-004: mantener el TTL fix y Magisk como requisitos

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** el kernel experimental debe conservar `CONFIG_NETFILTER_XT_TARGET_HL=y` (TTL fix de VirtualAP) y seguir siendo compatible con Magisk; Droidspaces se configura con `CONFIG_ANDROID_PARANOID_NETWORK=n`.
- **Motivo:** la RC3 actual ya ofrece esas funciones y el port no debe perderlas.

## ADR-005: gate temprano de arranque arm64

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** antes del bring-up profundo se validara con un build minimo si el bootloader de `pettyl` acepta y arranca un kernel arm64. Las bases 4.9/4.19 son arm64; el kernel stock de pettyl es arm32.
- **Motivo:** los hermanos Motorola MSM89x7 arrancan 4.9 arm64, por lo que es plausible, pero si el bootloader de pettyl lo rechazara habria que replantear la ruta (valorar backport de cgroup v2 a 3.18 o buscar base arm32). Los arboles 4.9/4.19 no tienen ruta arm32 mantenida.

## ADR-006: perfil gate minimo y layout ramoops compartido para exp-4

- **Fecha:** 2026-12-31
- **Estado:** aceptada
- **Decision:** el gate arm64 de 4.9 se compila con un perfil `gate` minimo (`tinyconfig` + `fragments/pettyl-gate.fragment`, sin Droidspaces ni drivers Android) y se empaquetan dos variantes, `boot-pettyl-4.9-exp-4-raw.img` (`Image` crudo, a probar primero) y `boot-pettyl-4.9-exp-4-gz.img` (`Image.gz`, alternativa). El perfil `full` conserva la configuracion de exp-3 para despues del gate. `ramoops` se deja en `0xae000000` con `0x60000` bytes totales, `record-size=0x3f800` (redondeado a `0x20000`), `console-size=0x40000`, sin `pmsg-size` ni `annotate-size`.
- **Motivo:** `deploy_kernel` de `aboot` carga el kernel en `0x80008000` y el ramdisk en `0x81000000`; el `Image` descomprimido de exp-3 (40112640 bytes) solapaba el ramdisk (hueco maximo 16744448 bytes, limite de empaquetado 15493120 bytes) y el telefono se quedo en el bootloader (sin mostrar el logo de Motorola). El `Image` crudo de exp-4 mide 1886232 bytes. El layout de ramoops deja dump en `0xae000000` y consola en `0xae020000` sin invadir `0xae060000` (annotate de 3.18), de modo que RC5/stock pueda leer `/sys/fs/pstore/console-ramoops*` tras el intento con 4.9.
- **Consecuencia:** probar primero la variante cruda para no depender del descompresor gzip de `aboot`; si el telefono no arranca, recuperar logs con RC5/stock y, si hace falta, probar la variante gz. Ningun build de este repo se publica como release estable.

## ADR-007: capturar el log de exp-4 desde OrangeFox recovery

- **Fecha:** 2026-12-31
- **Estado:** aceptada
- **Decision:** tras el cuelgue de exp-4, la evidencia de pstore/ramoops se lee desde OrangeFox recovery (kernel 3.18.115 propio) sin dejar arrancar Android ni volver a flashear RC5/stock. No se cambia aun la imagen exp-4 ni su direccion de carga.
- **Motivo:** bootear RC5/Android despues de exp-4 puede sobrescribir o consumir el buffer de ramoops; el intento anterior solo mostro `annotate-ramoops-0`. OrangeFox tiene `PSTORE_RAM=y`, `PSTORE_CONSOLE=y` y un nodo ramoops compatible en `0xae000000` (dump `0xae000000`/`0x20000`, consola `0xae020000`/`0x40000`). El kernel 3.18 de OrangeFox detecta la firma `DBGC` que dejo 4.9 y guarda el buffer antiguo como `old_log`, exponiendolo en `/sys/fs/pstore/console-ramoops` (o `dmesg-ramoops-0` si hubo panic), sin ejecutar el kernel 4.9 de la particion `boot`.
- **Consecuencia:** si OrangeFox no muestra `console-ramoops` ni `dmesg-ramoops-0`, se descarta que 4.9 haya llegado a inicializar ramoops en ese intento; la siguiente hipotesis a revisar sera la alineacion de carga arm64 (`0x80008000` frente a `0x80080000` con `text_offset=0x80000`) y el camino `scm_elexec_call`/`update_ker_tags_rdisk_addr` de `aboot`.

## ADR-008: checkpoints tempranos en head.S y captura automatica de pstore (exp-5)

- **Fecha:** 2026-12-31
- **Estado:** aceptada (sustituye a la hipotesis de direcciones erroneas de ADR-007 tras el desensamblado de `aboot`)
- **Decision:**
  1. El gate de exp-5 usa el mismo perfil `gate` y las mismas direcciones de carga que exp-4, pero aplica `patches/0002-arm64-head-pettyl-early-checkpoints.patch`: una macro `pettyl_mark idx, ch` en `arch/arm64/kernel/head.S` que escribe en la consola de ramoops (`0xae020000`) una cabecera `persistent_ram_buffer` valida (`DBGC`, `start=0`, `size=6+2*idx`) y datos `PT49` mas una linea por checkpoint. Los checkpoints son `S` (entrada en `stext`), `P` (`preserve_boot_args`), `E` (`el2_setup`), `B` (`set_cpu_boot_mode_flag`), `T` (`__create_page_tables`), `C` (`__cpu_setup`), `V` (MMU activada), `H` (`__primary_switched`) y `K` (antes de `start_kernel`). Para escribir tras activar la MMU, `__create_page_tables` anade un bloque identidad de 2 MiB en `0xae000000` al idmap, compartiendo la entrada PGD de `__idmap_text_start`.
  2. El artefacto incluye `dump-pstore.zip`, generado por `tools/make_dump_pstore_zip.py`, un zip flashable para OrangeFox/TWRP (`updater-script` con `#MAGISK`) que copia todo `/sys/fs/pstore` y diagnostico (`dmesg`, `/proc/version`, `/proc/cmdline`, `/proc/mounts`, listados) a `/sdcard/pstore-4.9/` y como respaldo a `/cache/pstore-4.9/`, sin comandos manuales en recovery.
  3. `tools/repack_boot_exp.py` calcula el limite de solape con las direcciones reales que fija `aboot` para ARM64 (`kernel 0x80080000`, `ramdisk 0x83600000`, `tags 0x83400000`), no con `kernel_addr` de la cabecera stock. La cabecera `boot.img` no se modifica (aboot la ignora para ARM64) y se mantiene `ARMd`, `text_offset=0x80000`, `flags=0xa`.
- **Motivo:** el desensamblado de `aboot` (`docs/ARRANQUE-ABOOT-ARM64.md`) demuestra que exp-4 se cargo en `0x80080000` y que la cabecera era correcta; el fallo esta entre que el TZ rechace el SMC `0x0200010f` (`scm_elexec_call`, assert en `scm.c:1092`) o que el kernel muera muy temprano. Sin log de aboot/UART ni marcador temprano no se pueden distinguir. En la prueba anterior el usuario no pudo introducir comandos en la terminal de OrangeFox, y arrancar Android/RC5 pudo pisar el buffer; el zip elimina ambos problemas.
- **Consecuencia:** si el telefono se cuelga y `console-ramoops` contiene `PT49` con marcas, se sabe exactamente hasta donde llego `head.S`; si no contiene `PT49`, el fallo esta antes de `stext` (SCM/TZ, carga o DTB) y se pasa a la sonda SCM en 3.18 o a inspeccionar la particion `tz`. Si OrangeFox no registra `console-ramoops` ni `dmesg-ramoops-0`, el zip guarda igualmente `dmesg.txt` e `info.txt` para saber si el kernel 3.18 probo `ramoops`.

## ADR-009: perfil `full-min` para bring-up Android 10 + Droidspaces en <=16744448 bytes

- **Fecha:** 2026-12-31
- **Estado:** aceptada
- **Decision:**
  1. Anadir el perfil `full-min` a `.github/workflows/build-49.yml` con `fragments/pettyl-fullmin.fragment` aplicado despues de `pettyl_defconfig`, `pettyl-bringup.fragment` y `droidspaces.fragment`.
  2. Fase A: todo integrado (`=y`, sin modulos), con `-Os`, sin `DEBUG_ALIGN_RODATA` ni `KALLSYMS`/`MODULES`/`DEBUG_INFO`/`IKCONFIG`/tracing/BPF/perf, sin WiFi/BT/NFC, audio, camara/media, sensores ni telemetria; recortes de red/FS/QCOM/USB/HID conservando integro el contrato Droidspaces, el TTL fix (`IP_NF_MANGLE=y` + `NETFILTER_XT_TARGET_HL=y`), SELinux, ICE/PFK, f2fs/ext4, display/MDSS/KGSL/WLED, I2C/touch FT5X06, eMMC, RIL basico y carga/termica.
  3. Activar de forma explicita las dependencias que en `full` cubrian selects de drivers apagados: `CONFIG_I2C=y` (FT5X06), `CONFIG_NEW_LEDS=y` + `CONFIG_LEDS_CLASS=y` (WLED del panel) y `CONFIG_SECURITY_NETWORK=y` (SELinux, antes seleccionado por Smack).
  4. Compilar `Image` + `Image.gz`, verificar que coinciden, empaquetar `Image.gz` (el crudo solo si cabe en la `boot.img` de 16 MiB), subir `Image`, `Image.gz`, `vmlinux`, `System.map`, config, fragmentos y `size-report.txt`, y comprobar el limite de 16744448 bytes en un paso final posterior a la subida del artefacto para no perderlo si se supera.
  5. `tools/repack_boot_exp.py` valida el gzip contra el hueco de la `boot.img` (15493120 bytes) y el `Image` descomprimido contra el solape real de `aboot` (54001664 bytes).
- **Motivo:** el `Image` full de exp-3 medía 40112640 bytes por huecos de `DEBUG_ALIGN_RODATA` (~4.4 MB), `KALLSYMS` (~2.5 MB) y decenas de drivers integrados (`=y`); el usuario pide un kernel 4.9 completo adaptado con tamano ~16744448 bytes y Android 10 + Droidspaces funcional. `full-min` es la fase A de bring-up; WiFi/audio/camara/sensores/datos vuelven en fase B como modulos o builds aparte.
- **Consecuencia:** `full-min` no tendra WiFi, audio, camara, sensores, datos moviles (RMNET) ni modulos de kernel en fase A; Droidspaces funcionara en modo Privilegiado con red interna de contenedores, sin salida a Internet hasta fase B. La validacion Kconfig paso en CI y el build `53032868151` (commit `4d8ec5b`) termino con exito: `Image` de 12609560 bytes (limite 16744448, margen 4134888), `Image.gz` de 5481645 bytes y `boot.img` de 16 MiB empaquetada en variante gz (`5f1dc5a5...`) y raw (`b5b4151a...`). Durante la puesta a punto se anadieron `CONFIG_LEDS_TRIGGERS=y` y el parche `0003-usb-stub-bam-disable-enable-static-inline.patch` (stubs `static inline` de USB BAM sin `CONFIG_USB_BAM`). Queda pendiente la prueba fisica en hardware.

## ADR-010: checkpoints en C y captura completa de marcas (exp-6)

- **Fecha:** 2026-01-01
- **Estado:** aceptada
- **Decision:**
  1. Tras confirmar exp-5 que el kernel arm64 ejecuta `head.S` completo hasta `start_kernel` (`PT49S..K` en `console-ramoops`, 22 bytes), anadir el parche `patches/0004-arm64-early-c-checkpoints.patch` con un helper C en `arch/arm64/include/asm/pettyl_marks.h` que escribe marcas en el mismo buffer `0xae020000` con la misma cabecera `DBGC`/`PT49` y flush de cache (`dc civac` + `dsb sy`).
  2. Escribir por alias fisico (`pettyl_mark_phys`) mientras el idmap siga activo (hasta `local_async_enable()` en `setup_arch`) y por `__va` (`pettyl_mark_va`) tras `paging_init()`; si `start != 0` (ramoops ya tomo el buffer y su consola esta escribiendo) no modificar el buffer.
  3. Instrumentar `setup_arch` (`h`..`t`), `start_kernel` (`a`..`g`, `u`..`7`), `rest_init` (`8`, `9`), `kernel_init` (`W`, `A`, `D`, `F`), `kernel_init_freeable` (`X`, `Y`, `Z`, `U`) y el inicio de cada nivel de `do_initcalls` (`G I J L M N O Q`).
  4. Actualizar `tools/make_dump_pstore_zip.py` para mostrar en pantalla la secuencia completa de marcadores (volcado filtrado de 300 bytes) en lugar de solo la primera coincidencia `PT49[A-Z]`.
- **Motivo:** exp-5 dejo el cuelgue acotado entre la entrada de `start_kernel` y el registro de la consola pstore; `head.S` ya no puede dar mas resolucion y no hay UART ni display en el perfil gate. Las marcas en C permiten localizar el fallo en `start_kernel`/`setup_arch` o, si llega, en `rest_init`/initcalls/`kernel_init`. El zip de exp-5 solo ensenaba `PT49S` y ocultaba el resto de marcas.
- **Consecuencia:** exp-6 (run `53203789341`, commit `e63af7f`) quedo compilado y verificado: `Image` de 1886232 bytes (SHA-256 `586d2b0a...`), `Image.gz` de 831985 bytes, `boot-pettyl-4.9-exp-6-raw.img` SHA-256 `08270b56...`, `-gz.img` SHA-256 `710e0ce0...` y `dump-pstore.zip` SHA-256 `caa6fbd2...`. Resultado fisico (01/01/2027): `console-ramoops` de 46 bytes con `PT49S..K` seguido de `a..l`, ultima marca `l`; el corte tras `l` y la hipotesis de `__va` sin mapear se recogen en ADR-011.

## ADR-011: ventana fixmap persistente y marcas detalladas entre `l` y `m` (exp-7)

- **Fecha:** 2026-01-01
- **Estado:** aceptada
- **Decision:**
  1. Tras la prueba real de exp-6 (`console-ramoops` de 46 bytes, ultima marca `l`), sustituir la escritura por `__va(0xae020000)` por una ventana fija creada una sola vez con `early_memremap(0xae020000, PAGE_SIZE)` tras `early_ioremap_init()` y guardada en el global `pettyl_mark_map_addr` (definido en `arch/arm64/kernel/setup.c`, no `__initdata`).
  2. Mantener `pettyl_mark_phys` solo para las marcas previas a la ventana (`a`..`h`); las demas (`i`..`t`, `main.c` y las nuevas de `arm64_memblock_init`/`paging_init`) usan `pettyl_mark_map()`, que escribe en la direccion fija guardada sin volver a llamar a `early_memremap` (codigo `.init.text`).
  3. No llamar a `early_memunmap`: la ventana ocupa un slot de fixmap; `map_kernel()` copia la entrada PGD de `FIXADDR_START` desde `init_mm` al nuevo PGD y `bm_pte`/`bm_pmd`/`bm_pud` estan en `.bss`, por lo que el mapeo sobrevive a `paging_init()` y a `free_initmem()`. El unico efecto es el aviso `check_early_ioremap_leak` en `late_initcall` si se llega tan lejos.
  4. Anadir marcas detalladas en `setup_arch` entre `l` y `m` (`(` tras `cpu_uninstall_idmap`, `)` tras `xen_early_init`, `*` tras `efi_init`, `=` tras `arm64_memblock_init`), en `arm64_memblock_init` (`+` entrada, `-` tras `memstart_addr`, `,` tras reservar kernel/initrd, `.` tras `early_init_fdt_scan_reserved_mem`, `/` tras `high_memory`, `:` tras `dma_contiguous_reserve`, `;` tras `memblock_allow_resize`) y en `paging_init` (`<` entrada, `>` tras `early_pgtable_alloc`, `#` tras `pgd_set_fixmap`, `?` tras `map_kernel`, `@` tras `map_mem`, `[` tras el primer `cpu_replace_ttbr1`, `^` tras `memcpy(swapper_pg_dir, pgd, PGD_SIZE)`, `]` tras el segundo `cpu_replace_ttbr1`, `_` tras `pgd_clear_fixmap`, `{` al final).
- **Motivo:** el rango de ramoops (`0xae000000`..`0xae060000`) esta declarado `no-map` en `/reserved-memory/ramoops_mem_region` del DTB. `arm64_memblock_init()` llama `early_init_fdt_scan_reserved_mem()`, que marca el rango `MEMBLOCK_NOMAP`, y `map_mem()` omite las regiones `nomap`; por tanto `__va(0xae020000)` no es una direccion valida tras `paging_init()`. La marca `l` es la ultima antes de `cpu_uninstall_idmap()` y la `m` de exp-6 era la primera que usaba `__va`; el corte en `l` pudo deberse a esa translation fault y no a un fallo previo de `paging_init()`. Las marcas adicionales distinguen si el fallo esta en `arm64_memblock_init()`, en `map_kernel()`, en `map_mem()` o en el cambio de TTBR1.
- **Consecuencia:** exp-7 uso el mismo nombre de parche `patches/0004-arm64-early-c-checkpoints.patch` actualizado y etiqueta por defecto `exp-7`; mantuvo 82 marcas en tiempo de ejecucion (9 de `head.S` + 73 C: 65 llamadas explicitas + 8 niveles de `do_initcalls`), por debajo de `PETTYL_MARK_MAX=0x100` (168 bytes de datos). Build `53203789341`/`53207841313`: `Image` de 1886232 bytes (SHA-256 `d9afe8f9...`), `Image.gz` de 832920 bytes (`256f485b...`), `boot-pettyl-4.9-exp-7-raw.img` (`b3dc4258...`), `-gz.img` (`84d5a945...`) y `dump-pstore.zip` (`caa6fbd2...`). **Resultado fisico (02/01/2027):** `console-ramoops` de 140 bytes (SHA-256 `762c30ca...`) con 68 marcas hasta `X`; la ventana fixmap persistente sobrevivio a `paging_init()` y confirmo que el corte en `l` de exp-6 era la escritura por `__va`. El fallo queda entre `X` e `Y` de `kernel_init_freeable()` (ver ADR-012).

## ADR-012: marcas finas entre `X` e `Y` de `kernel_init_freeable()` (exp-8)

- **Fecha:** 2026-01-02
- **Estado:** aceptada
- **Decision:**
  1. Tras la prueba fisica de exp-7 (`console-ramoops` de 140 bytes, 68 marcas, ultima `X` en `kernel_init_freeable()` tras `cad_pid`), instrumentar el tramo `X`->`Y` en `init/main.c`: `R` tras `smp_prepare_cpus()`, `!` tras `workqueue_init()`, `$` tras `do_pre_smp_initcalls()`, `%` tras `lockup_detector_init()`, `&` tras `smp_init()` y `}` tras `sched_init_smp()`; `Y` sigue tras `page_alloc_init_late()`.
  2. Instrumentar `kernel/smp.c` (`smp_init`) con include condicional de `<asm/pettyl_marks.h>` solo en `CONFIG_ARM64` y macro `PETTYL_SMP_MARK()`: `|` (entrada), `~` (tras `cpuhp_threads_init`, antes del bucle de CPUs), `\` (tras el bucle, antes de `free_boot_cpu_mask`) y `'` (tras `smp_cpus_done`).
  3. Instrumentar `arch/arm64/kernel/smp.c` (`__cpu_up`) con `"` antes de `boot_secondary(cpu, idle)` y `` ` `` despues. Asi se distingue si el cuelgue esta en el SMC de PSCI `CPU_ON` (`"` sin `` ` ``) o despues.
  4. Mantener el mismo parche `patches/0004-arm64-early-c-checkpoints.patch`, el mismo helper y el mismo `dump-pstore.zip`; actualizar `.github/workflows/build-49.yml` para usar `exp-8` como etiqueta por defecto.
- **Motivo:** exp-7 supero `paging_init()` y toda la inicializacion temprana hasta `cad_pid`, pero no hay marcas entre `X` (fin tras `cad_pid`) e `Y` (tras `page_alloc_init_late()`). En ese hueco quedan seis llamadas distintas (`smp_prepare_cpus`, `workqueue_init`, `do_pre_smp_initcalls`, `lockup_detector_init`, `smp_init`, `sched_init_smp`) y `page_alloc_init_late`. El DTB declara las CPUs con `enable-method = "psci"` y `/psci` `arm,psci-1.0` con `method = "smc"`, de modo que `smp_init()` puede quedar bloqueado en el SMC de PSCI `CPU_ON` si el firmware de pettyl no lo atiende; tambien podria tratarse de una initcall temprana o de `lockup_detector_init`.
- **Consecuencia:** exp-8 mantiene 94 marcas en tiempo de ejecucion (9 de `head.S` + 85 C: 77 llamadas explicitas + 8 niveles de `do_initcalls`), 12 marcas nuevas sin colision (`R`, `!`, `$`, `%`, `&`, `}`, `|`, `~`, `\`, `'`, `"` y acento grave), datos = 4 + 2*94 = 192 bytes, por debajo de `PETTYL_MARK_MAX=0x100` (256). Segun la ultima marca se aisla la llamada culpable; si el corte esta en `"` sin `` ` ``, habra que replantear el arranque SMP (por ejemplo `maxcpus=1`/`nosmp` en la cmdline para avanzar en UP o revisar el protocolo de secundarias de pettyl). Build `53266123666` (commit `4bd6744`, exitoso, artifact id `18453026067`): `Image` de 1886232 bytes (SHA-256 `9d125c47...`), `Image.gz` de 833132 bytes (`ff8df387...`), `boot-pettyl-4.9-exp-8-raw.img` (`d8d0a00c...`), `-gz.img` (`8b3aa1ba...`), `dump-pstore.zip` (`caa6fbd2...`) y `msm8917-pettyl-p0.dtb` (`d68e6d38...`); `SHA256SUMS` verificado. **Resultado fisico (02/01/2027):** `console-ramoops` de 144 bytes (SHA-256 `c2994204...`) con 70 marcas hasta `!`: `R` y `!` presentes y `$` ausente, por lo que el cuelgue esta dentro de `do_pre_smp_initcalls()` (early initcalls) y no en `smp_init()`/PSCI. Ver ADR-013.

## ADR-013: marcas por `early_initcall` (`!NN`) y lista `early-initcalls.txt` (exp-9)

- **Fecha:** 2026-01-02
- **Estado:** aceptada
- **Decision:**
  1. Tras el resultado real de exp-8 (`console-ramoops` de 144 bytes, 70 marcas hasta `!`, cuelgue dentro de `do_pre_smp_initcalls()`), instrumentar cada `early_initcall` con un token de linea `!NN` (prefijo `!` y dos digitos base 36 `0-9a-z`, indice `alto*36+bajo`) escrito antes de `do_one_initcall(*fn)` en `init/main.c`. La marca suelta `!` sigue siendo el fin de `workqueue_init()` y `$` el fin de `do_pre_smp_initcalls()`. Dos digitos base 36 soportan hasta 1296 entradas, suficiente para las 35 del gate y las 43 de full-min, y evita el limite de 36 de un solo caracter.
  2. Subir `PETTYL_MARK_MAX` de `0x100` a `0x400` y ampliar `arch/arm64/include/asm/pettyl_marks.h` con `__pettyl_mark_append()`, `__pettyl_mark_string()` y `pettyl_mark_map_string()` para escribir tokens de varios caracteres en una linea; la cabecera `DBGC`/`PT49`, el flush de cache y la regla de no escribir si `start != 0` no cambian.
  3. Anadir `tools/list_early_initcalls.py`, que parsea el ELF64 `vmlinux`, recorre `.initcallearly.init` (`__initcall_start`..`__initcall0_start`) y emite `early-initcalls.txt` (TSV `marca`, `indice`, `funcion`, `simbolo_entrada`, `direccion`). `.github/workflows/build-49.yml` ejecuta el script en el perfil `gate`, publica `early-initcalls.txt` y `System.map` en el artefacto y los registra en `BUILD-INFO.txt`; etiqueta por defecto `exp-9`.
  4. El build se publica solo como artefacto de CI `pettyl-4.9-exp-9` (no release); `dump-pstore.zip` no cambia (mismo hash reproducible que exp-6..exp-8).
- **Motivo:** exp-8 dejo el cuelgue justo dentro de `do_pre_smp_initcalls()`, que en 4.9 recorre solo `.initcallearly.init` (`early_initcall`) entre `__initcall_start` y `__initcall0_start`. Las marcas de exp-8 no distinguen entre las 35 early initcalls del gate (43 en full-min); `COMMON_CLK_MSM=y` aporta 24 `_msmclk_init_*` y el indice de un solo caracter (36 valores) resultaba insuficiente. Generar la lista del `vmlinux` real evita suponer orden u optimizaciones del enlazador.
- **Consecuencia:** el parche `0004-arm64-early-c-checkpoints.patch` actualizado (17684 bytes, SHA-256 `e89e97e8...`) aplica limpio sobre la base Bomb. Build `53343040807` (commit `a5b865d9f6aade16df89ca8306c0d4aff3614a71`, exitoso, artifact id `18483453296`, zip de 16100199 bytes): `Image` 1886232 bytes (SHA-256 `41f0aa7d...`), `Image.gz` 833485 bytes (`fab6e7e9...`), `boot-pettyl-4.9-exp-9-raw.img` (`ef49381c...`), `-gz.img` (`f3baf082...`), `early-initcalls.txt` 4125 bytes (`6ff2e594...`), `System.map` 413576 bytes (`71328bdf...`), `dump-pstore.zip` (`caa6fbd2...`), `msm8917-pettyl-p0.dtb` (`d68e6d38...`), `dt.img` (`e3e7196a...`); `SHA256SUMS` verificado. El `vmlinux` del gate tiene 35 early initcalls (`!00`..`!0y`): 10 genericas, 24 `_msmclk_init_*` y `dummy_timer_register`. La ultima marca `!NN` en `console-ramoops` identifica la initcall culpable al cruzarla con `early-initcalls.txt`; si aparecen todos los tokens y falta `$`, el fallo esta al cerrar el bucle; si aparece `$`, se reanuda la interpretacion de exp-8 (`%`, `smp_init`/PSCI, etc.). Queda pendiente la prueba fisica de exp-9.
