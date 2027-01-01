# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Resultado de exp-5 (31/12/2026)

- El usuario flasheo `boot-pettyl-4.9-exp-5-raw.img` y despues flasheo `dump-pstore.zip` desde OrangeFox sin dejar arrancar Android. OrangeFox mostro `Marcadores PT49 encontrados: console-ramoops: PT49S`.
- El `console-ramoops` real tenia **22 bytes** con el contenido completo `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\n` (la salida antigua de OrangeFox solo ensenaba la primera marca).
- **Interpretacion:** el TZ acepto el salto (`scm_elexec_call`, FID `0x0200010f`), aboot cargo el `Image` en `0x80080000` y el kernel arm64 ejecuto **todo `head.S`** (`S P E B T C V H K`) hasta el salto a `start_kernel`. El cuelgue esta entre `K` y el registro de la consola pstore, es decir en `start_kernel`/`setup_arch` temprano o antes de que ramoops registre la consola; no es un fallo de TZ/SCM, carga, tamano ni DTB inicial.
- Otros archivos capturados: `annotate-ramoops-0` (783 bytes; `ABOOT.GIT=MBM-NG-VBE.C2-0-g015553c`, `PROV.GIT=581faf1d`, `POWERUPREASON: 0x00100000`, `Last boot reason: hardware_reset`), `dmesg.txt` (63082 bytes, log de OrangeFox con kernel 3.18.115), `info.txt` (3067 bytes) y `ls-output.txt` (solo `console-ramoops` y `annotate-ramoops-0`; no habia `dmesg-ramoops-0`).
- El fallo justo despues de `K` ya ocurre en C, asi que `head.S` no puede acotarlo mas. Por eso se prepara **exp-6** con checkpoints en C.

## Que cambia en exp-6 (01/01/2027)

- Nuevo parche `patches/0004-arm64-early-c-checkpoints.patch`:
  - Cabecera `arch/arm64/include/asm/pettyl_marks.h` con el helper `__pettyl_mark_write`, `pettyl_mark_phys(ch)` y `pettyl_mark_va(ch)`.
  - Usa el mismo buffer y formato que exp-5: cabecera `DBGC` (`0x43474244`) en `0xae020000`, `start=0` en `+4`, `size` en `+8`, datos `PT49` en `+12`; cada marca anade `ch + '\n'`, actualiza `size` y limpia con `dc civac` + `dsb sy` todas las lineas de cache tocadas.
  - Antes de `cpu_uninstall_idmap()` escribe por el alias fisico `0xae020000` (idmap activo). Tras `paging_init()` escribe por `__va(0xae020000)` (linear map ya activo).
  - Si `start != 0` (ramoops ya tomo el buffer y su consola esta activa), no escribe para no interferir con el anillo circular; en ese caso el log de pstore ya recibe los `printk`.
  - Llamadas en `arch/arm64/kernel/setup.c` (`setup_arch`) e `init/main.c` (`start_kernel`, `rest_init`, `do_initcalls`, `kernel_init`, `kernel_init_freeable`).
- `tools/make_dump_pstore_zip.py`: el zip sigue copiando `/sys/fs/pstore` y diagnostico a `/sdcard/pstore-4.9/` y `/cache/pstore-4.9/`, pero ahora muestra en pantalla la secuencia completa de marcadores (`tr -d '\000\r' | tr '\n' ' ' | head -c 300`) en lugar de solo `PT49S`.
- `.github/workflows/build-49.yml` aplica `patches/0004-...` y usa `exp-6` como etiqueta por defecto; `BUILD-INFO.txt` registra `patch_0004=0004-arm64-early-c-checkpoints.patch`.

## Artefacto y hashes (exp-6)

Artefacto `pettyl-4.9-exp-6` del run [53203789341](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53203789341) (seccion **Artifacts**, artifact id `18427358150`; no es una release). Commit `e63af7f3259060dea1e926edc96283f7a05e493d`.

| Archivo | Tamano | SHA-256 |
|---|---|---|
| `boot-pettyl-4.9-exp-6-raw.img` (probar primero) | 16777216 | `08270b567d2dffed32a6175ed808ff790f2b57291a62cf625b3822f34a4adfea` |
| `boot-pettyl-4.9-exp-6-gz.img` (alternativa) | 16777216 | `710e0ce0f08d867551f15ab5eb5eee2a0302f763a8bf905169b14c595f757b8c` |
| `dump-pstore.zip` (usar este, no el de exp-5) | 1353 | `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` |
| `Image` (crudo, dentro de la raw) | 1886232 | `586d2b0aee292062f6c2354ad4905f430c6d48425caa9362b0f76de4717d6b23` |
| `Image.gz` | 831985 | `aeca607e1bbdb6d8866531e46ad2cb9f6bf7a540fb47dd6bf2599f54b7f0bbca` |
| `dt.img` (QCDT v3) | 210944 | `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a` |

- `Image` de exp-6: 1886232 bytes, `ARMd` en `0x38`, `text_offset=0x80000`, `image_size=2125824`, `flags=0xa`; `gzip -dc Image.gz` coincide con `Image`.
- Limites: 15493120 bytes de empaquetado en la `boot.img` de 16 MiB y 54001664 bytes de solape real de aboot; muy por debajo.
- La cabecera, el ramdisk (SHA-256 `03dfaf435d82a2a40349f41bd2fc020e19edd2bb11a971e3d46baf4f6cfd9b1e`) y la cmdline siguen siendo los del stock; `kernel_addr` en cabecera sigue siendo `0x80008000` porque aboot lo ignora y carga en `0x80080000`.
- `SHA256SUMS` del artefacto verificado completo sin discrepancias. El `dt.img` y el DTB (`d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`) son identicos a exp-5/full-min.

## Procedimiento (sin comandos en OrangeFox)

1. Antes de empezar, asegurate de que la particion `boot` no tiene exp-5: si aun esta, restaurar primero RC5 o stock (ver seccion final) o simplemente flashea exp-6 encima. Descargar el artefacto `pettyl-4.9-exp-6` del run [53203789341](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53203789341) y verificar los SHA-256 de la tabla contra `SHA256SUMS`. Descargar tambien `dump-pstore.zip` de **este** artefacto (el de exp-5 solo muestra `PT49S`).
2. Tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`. Tener OrangeFox recovery instalado en la particion `recovery`.
3. Flashear la variante cruda:
   - Desde OrangeFox: **Install** -> **Install Image** -> elegir `boot-pettyl-4.9-exp-6-raw.img` -> particion destino **Boot** -> deslizar para confirmar.
   - O por fastboot si hay PC:

     ```bash
     adb reboot bootloader
     fastboot flash boot boot-pettyl-4.9-exp-6-raw.img
     fastboot reboot
     ```

   Si el telefono no arranca con la cruda, repetir con `boot-pettyl-4.9-exp-6-gz.img` siguiendo los mismos pasos.
4. Esperar 1-2 minutos en el logo de Motorola. No dejar arrancar Android ni flashear RC5/stock todavia (eso pisaria la evidencia de ramoops).
5. Forzar bootloader manteniendo **Volumen Abajo + Power** hasta que aparezca el menu; elegir **Recovery mode** (Volumen Abajo para moverse, Power para seleccionar) para entrar a OrangeFox. OrangeFox arranca su propio kernel 3.18.115 desde `recovery` y lee la RAM reservada que dejo exp-6.
6. En OrangeFox: **Install** -> elegir `dump-pstore.zip` (el de exp-6, en la tarjeta interna o por OTG) -> deslizar para flashear. Si OrangeFox pide comprobar firma del zip, desactivar esa opcion. No hace falta terminal ni comandos. Esperar el mensaje `dump-pstore 4.9: fin`; la pantalla mostrara la secuencia completa de marcadores `PT49...` encontrada.
7. El zip deja los archivos en `/sdcard/pstore-4.9/` (tarjeta interna, visible luego desde Android) y copia de respaldo en `/cache/pstore-4.9/`. Salir de OrangeFox a **Bootloader** y flashear la RC5 o el stock (desde OrangeFox **Install Image** o por fastboot):

   ```bash
   fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
   # o
   fastboot flash boot boot-stock-original.img           # stock
   fastboot reboot
   ```

8. Ya en Android, enviar el contenido de `/sdcard/pstore-4.9/`: como minimo `console-ramoops`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt` y `ls-output.txt`. Se puede copiar la carpeta desde el administrador de archivos o con `adb pull /sdcard/pstore-4.9`. Si `/sdcard/pstore-4.9/` no existe o esta vacia, revisar `/cache/pstore-4.9/` desde OrangeFox (su administrador de archivos o `adb pull /cache/pstore-4.9`).

## Interpretacion de los marcadores `PT49`

`console-ramoops` (o `dmesg-ramoops-0`) debe contener texto que empieza por `PT49`, por ejemplo `PT49S\nP\nE\n...`. Orden completo de marcas en exp-6:

**Asm (`head.S`, parche 0002):**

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

**C con alias fisico (idmap activo):**

| Marca | Momento |
|---|---|
| `a` | Entrada en `start_kernel` |
| `b` | Tras `set_task_stack_end_magic(&init_task)` |
| `c` | Tras `smp_setup_processor_id()` + `debug_objects_early_init()` |
| `d` | Tras `cgroup_init_early()` |
| `e` | Tras `local_irq_disable()` |
| `f` | Tras `boot_cpu_init()` + `page_address_init()` |
| `g` | Tras `pr_notice(linux_banner)`, antes de `setup_arch()` |
| `h` | Entrada en `setup_arch()`, antes de `pr_info("Boot CPU...")` |
| `i` | Tras `early_fixmap_init()` + `early_ioremap_init()` |
| `j` | Tras `setup_machine_fdt(__fdt_pointer)` |
| `k` | Tras `parse_early_param()` |
| `l` | Tras `local_async_enable()`, antes de `cpu_uninstall_idmap()` |

**C con VA lineal (`__va(0xae020000)`, tras `paging_init`):**

| Marca | Momento |
|---|---|
| `m` | Tras `paging_init()` |
| `n` | Tras `acpi_table_upgrade()` + `acpi_boot_table_init()` |
| `o` | Tras `unflatten_device_tree()` |
| `p` | Tras `bootmem_init()` |
| `q` | Tras `kasan_init()` + `request_standard_resources()` + `early_ioremap_reset()` |
| `r` | Tras `psci_dt_init()`/`psci_acpi_init()` + `cpu_read_bootcpu_ops()` |
| `s` | Tras `smp_init_cpus()` + `smp_build_mpidr_hash()` |
| `t` | Al final de `setup_arch()`, tras `init_random_pool()` |
| `u` | En `start_kernel`, tras `setup_arch()` |
| `v` | Tras `setup_command_line()`..`boot_cpu_hotplug_init()` |
| `w` | Tras `build_all_zonelists()` + `page_alloc_init()` |
| `x` | Tras `jump_label_init()` + `parse_early_param()` + `parse_args()` |
| `y` | Tras `setup_log_buf()`..`trap_init()` |
| `z` | Tras `mm_init()` |
| `0` | Tras `sched_init()`..`idr_init_cache()` (antes de `workqueue_init_early`) |
| `1` | Tras `workqueue_init_early()`..`radix_tree_init()` |
| `2` | Tras `timekeeping_init()` + `time_init()` |
| `3` | Tras `random_init()`..`call_function_init()` (antes de `local_irq_enable`) |
| `4` | Tras `local_irq_enable()` + `kmem_cache_init_late()` |
| `5` | Tras `console_init()` |
| `6` | Tras `locking_selftest()` |
| `7` | Tras `ftrace_init()`, antes de `rest_init()` |
| `8` | Entrada en `rest_init()` |
| `9` | Tras `complete(&kthreadd_done)` |
| `W` | Entrada en `kernel_init()`, antes de `kernel_init_freeable()` |
| `X` | En `kernel_init_freeable()`, tras `cad_pid`, antes de `smp_prepare_cpus()` |
| `G` | Inicio del nivel `early` de `do_initcalls()` |
| `I` | Inicio del nivel `core` de `do_initcalls()` |
| `J` | Inicio del nivel `postcore` de `do_initcalls()` |
| `L` | Inicio del nivel `arch` de `do_initcalls()` |
| `M` | Inicio del nivel `subsys` de `do_initcalls()` |
| `N` | Inicio del nivel `fs` de `do_initcalls()` |
| `O` | Inicio del nivel `device` de `do_initcalls()` (aqui suele sondear `ramoops`) |
| `Q` | Inicio del nivel `late` de `do_initcalls()` |
| `Y` | Tras `page_alloc_init_late()`, antes de `do_basic_setup()` |
| `Z` | Tras `do_basic_setup()` (incluye `do_initcalls()`) |
| `U` | Final de `kernel_init_freeable()` |
| `A` | En `kernel_init()`, tras `kernel_init_freeable()` |
| `D` | En `kernel_init()`, tras `free_initmem()`, `mark_readonly()`, `system_state = SYSTEM_RUNNING` y `rcu_end_inkernel_boot()` |
| `F` | En `kernel_init()`, antes de `run_init_process()` |

Orden esperado completo: `S P E B T C V H K a b c d e f g h i j k l m n o p q r s t u v w x y z 0 1 2 3 4 5 6 7 8 9 W X G I J L M N O Q Y Z U A D F`.

- La ultima marca indica hasta donde llego el kernel; el fallo esta entre esa marca y la siguiente (o en el propio siguiente paso si la marca siguiente no llego a escribirse).
- Si la secuencia se queda en `O` o despues, o deja de crecer al llegar a `O`, es posible que `ramoops_probe` ya haya tomado el buffer: en cuanto `start != 0`, el helper C deja de anadir marcas para no corromper el anillo de la consola pstore. En ese caso el buffer contiene el log de consola del kernel 4.9 y hay que leer su texto (puede incluir lineas de `dmesg`, drivers o un panic).
- Si aparece `PT49` y la primera marca es `K` (sin `a`), el fallo esta en la entrada misma de `start_kernel` (salto/stack/VA) o en la primera escritura; si aparece `a` pero no `b`, esta en `set_task_stack_end_magic`; etc.
- Si `console-ramoops` existe pero **no contiene `PT49`**, el kernel 4.9 no llego a ejecutar `stext` (TZ/SCM, carga o DTB); en exp-5/exp-6 eso ya esta descartado salvo regresion.
- Si no hay `console-ramoops` y solo aparece `annotate-ramoops-0`, revisar `dmesg.txt` e `info.txt` para ver si el kernel 3.18 de OrangeFox probo `persistent_ram`/`ramoops`.

## Volver a la RC5 o al stock

- Desde OrangeFox: **Install** -> **Install Image** -> elegir `boot-kenkernel-ttl-magisk30.7.img` (RC5) o `boot-stock-original.img` -> particion **Boot**.
- O por fastboot:

  ```bash
  fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
  # o
  fastboot flash boot boot-stock-original.img           # stock
  ```

## Que reportar

- Que variante se flasheo (`-raw.img` o `-gz.img`) y cuanto tiempo se quedo en el logo.
- Si OrangeFox mostro `dump-pstore 4.9: fin` y la secuencia de marcadores `PT49...` que enseno en pantalla.
- Archivos de `/sdcard/pstore-4.9/` (o `/cache/pstore-4.9/`): `console-ramoops`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt`, `ls-output.txt`.
- Cualquier mensaje visible en OrangeFox o en `dmesg.txt` sobre `ramoops`, `persistent_ram` o `pstore`.
