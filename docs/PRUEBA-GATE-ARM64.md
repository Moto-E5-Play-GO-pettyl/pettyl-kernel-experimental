# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Resultado de exp-5 (31/12/2026)

- El usuario flasheo `boot-pettyl-4.9-exp-5-raw.img` y despues flasheo `dump-pstore.zip` desde OrangeFox sin dejar arrancar Android. OrangeFox mostro `Marcadores PT49 encontrados: console-ramoops: PT49S`.
- El `console-ramoops` real tenia **22 bytes** con el contenido completo `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\n` (la salida antigua de OrangeFox solo ensenaba la primera marca).
- **Interpretacion:** el TZ acepto el salto (`scm_elexec_call`, FID `0x0200010f`), aboot cargo el `Image` en `0x80080000` y el kernel arm64 ejecuto **todo `head.S`** (`S P E B T C V H K`) hasta el salto a `start_kernel`. El cuelgue esta entre `K` y el registro de la consola pstore, es decir en `start_kernel`/`setup_arch` temprano o antes de que ramoops registre la consola; no es un fallo de TZ/SCM, carga, tamano ni DTB inicial.
- Otros archivos capturados: `annotate-ramoops-0` (783 bytes; `ABOOT.GIT=MBM-NG-VBE.C2-0-g015553c`, `PROV.GIT=581faf1d`, `POWERUPREASON: 0x00100000`, `Last boot reason: hardware_reset`), `dmesg.txt` (63082 bytes, log de OrangeFox con kernel 3.18.115), `info.txt` (3067 bytes) y `ls-output.txt` (solo `console-ramoops` y `annotate-ramoops-0`; no habia `dmesg-ramoops-0`).

## Resultado de exp-6 (01/01/2027)

- El usuario flasheo `boot-pettyl-4.9-exp-6-raw.img`, entro a OrangeFox sin arrancar Android y flasheo el `dump-pstore.zip` de exp-6.
- El `console-ramoops` recibido tenia **46 bytes** exactos:

  ```text
  PT49S\nP\nE\nB\nT\nC\nV\nH\nK\na\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk\nl\n
  ```

  (las `\n` son saltos de linea reales; en el archivo se ve una marca por linea).
- La ultima marca es **`l`**, escrita en `setup_arch()` tras `local_async_enable()` y justo antes de `cpu_uninstall_idmap()`. La marca `m` (tras `paging_init()`) no llega a aparecer. El kernel ejecuto completo `head.S` y las marcas C `a`..`l`, asi que el cuelgue ocurre entre `l` y `m`.
- `annotate-ramoops-0` (783 bytes) confirma `MBM_VERSION: 0x0000bec2` y RAM Samsung de 1024 MB (`MR5:0x01, MR6:0x06, MR7:0x00, MR8:0x1F`). `dmesg.txt` (62979 bytes) e `info.txt` (3067 bytes) son de OrangeFox 3.18.115, no del kernel 4.9; no aparecio `dmesg-ramoops-0`.
- **Causa probable del corte en `l`:** el DTB declara `/reserved-memory/ramoops_mem_region` con `compatible="ramoops"` y `no-map` para el rango `0xae000000`..`0xae060000` (ademas del nodo `/soc/ramoops`). `arm64_memblock_init()` llama `early_init_fdt_scan_reserved_mem()`, que marca ese rango como `MEMBLOCK_NOMAP`; `map_mem()` omite las regiones `nomap`, por lo que `__va(0xae020000)` queda **sin mapear** tras `paging_init()`. La marca `m` de exp-6 fue la primera que uso `pettyl_mark_va('m')` (`__va`); escribirla pudo provocar una translation fault y colgar el kernel aunque `paging_init()` hubiera terminado correctamente. Por tanto, el corte en `l` no demuestra un fallo dentro de `paging_init()`.
- Por eso **exp-7** elimina el uso de `__va` y usa una ventana fixmap persistente, ademas de marcas detalladas en `arm64_memblock_init()` y `paging_init()`.

## Que cambia en exp-7 (01/01/2027)

- Se actualiza `patches/0004-arm64-early-c-checkpoints.patch` (mismo nombre):
  - `arch/arm64/include/asm/pettyl_marks.h`:
    - `pettyl_marks_fixmap_init()` llama una sola vez a `early_memremap(0xae020000, PAGE_SIZE)` (mapa normal cacheable en un slot de fixmap) y guarda el VA en el global `pettyl_mark_map_addr`.
    - `pettyl_mark_map(ch)` escribe en esa direccion con `__pettyl_mark_write`, sin volver a llamar a `early_memremap` (que es `.init.text` y desaparece al liberar la memoria de init).
    - `pettyl_mark_phys(ch)` se mantiene solo para las marcas previas a la ventana; el buffer y el formato `DBGC`/`PT49` no cambian.
    - La ventana no se libera con `early_memunmap`: ocupa un slot de fixmap y sobrevive a `paging_init()` porque `map_kernel()` copia la entrada PGD de `FIXADDR_START` desde `init_mm`, y `bm_pte`/`bm_pmd`/`bm_pud` estan en `.bss`. Tambien sobrevive a `free_initmem()`. Unico efecto secundario: el aviso `check_early_ioremap_leak` en `late_initcall` si se llega tan lejos.
  - `arch/arm64/kernel/setup.c`: define `unsigned long pettyl_mark_map_addr;` (no `__initdata`) y crea la ventana justo despues de `early_fixmap_init()` + `early_ioremap_init()`. La marca `h` sigue por alias fisico; `i`..`l` pasan a usar la ventana fixmap. Se anaden `(` tras `cpu_uninstall_idmap()`, `)` tras `xen_early_init()`, `*` tras `efi_init()` y `=` tras `arm64_memblock_init()`; `m`..`t` usan la ventana fixmap.
  - `arch/arm64/mm/init.c` (`arm64_memblock_init()`): nuevas marcas `+` (entrada), `-` (tras fijar `memstart_addr`), `,` (tras reservar kernel/initrd), `.` (tras `early_init_fdt_scan_reserved_mem()`), `/` (tras calcular `high_memory`), `:` (tras `dma_contiguous_reserve()`) y `;` (tras `memblock_allow_resize()`).
  - `arch/arm64/mm/mmu.c` (`paging_init()`): nuevas marcas `<` (entrada), `>` (tras `early_pgtable_alloc()`), `#` (tras `pgd_set_fixmap()`), `?` (tras `map_kernel()`), `@` (tras `map_mem()`), `[` (tras el primer `cpu_replace_ttbr1(__va(pgd_phys))`), `^` (tras `memcpy(swapper_pg_dir, pgd, PGD_SIZE)`), `]` (tras el segundo `cpu_replace_ttbr1(lm_alias(swapper_pg_dir))`), `_` (tras `pgd_clear_fixmap()`) y `{` (al final, tras los `memblock_free`).
  - `init/main.c`: las marcas `a`..`g` siguen por alias fisico; todas las demas (`u`..`z`, `0`..`7`, `8`, `9`, `W`, `A`, `D`, `F`, `X`, `Y`, `Z`, `U` y los niveles `G I J L M N O Q` de `do_initcalls`) pasan a `pettyl_mark_map`.
- Total: 82 marcas en tiempo de ejecucion (9 de `head.S` + 73 C: 65 llamadas explicitas + 8 niveles de `do_initcalls`); datos = 4 + 2*82 = 168 bytes, por debajo de `PETTYL_MARK_MAX=0x100`.
- `.github/workflows/build-49.yml`: aplica el `0004` actualizado y usa `exp-7` como etiqueta por defecto; `BUILD-INFO.txt` registra `patch_0004=0004-arm64-early-c-checkpoints.patch`.
- `dump-pstore.zip` no cambia (mismo generador y hash que exp-6).

## Artefacto y hashes (exp-7)

Artefacto `pettyl-4.9-exp-7` del run [53207841313](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53207841313) (seccion **Artifacts**, artifact id `18427369758`; no es una release). Commit `fef7b1d8586a9428af5b655b7c5dd46f3fbd2ffc`.

| Archivo | Tamano | SHA-256 |
|---|---|---|
| `boot-pettyl-4.9-exp-7-raw.img` (probar primero) | 16777216 | `b3dc425862b99f77c5517a1de4b72409d665ea4921dc3baff3a147cf45b7e5de` |
| `boot-pettyl-4.9-exp-7-gz.img` (alternativa) | 16777216 | `84d5a945b99d563d4856d6f32ac6515f6e00e5f86368b13acfaf6761820d5e76` |
| `dump-pstore.zip` (mismo contenido que exp-6) | 1353 | `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` |
| `Image` (crudo, dentro de la raw) | 1886232 | `d9afe8f92aea04f5283ca56239723ca03742b366e342e2c0147f2142e958cef0` |
| `Image.gz` | 832920 | `256f485b705b2b10c471121a57c5263e4d42fafd63447cc7c40e3be34c1fa51f` |
| `dt.img` (QCDT v3) | 210944 | `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a` |

- `Image` de exp-7: 1886232 bytes, `ARMd` en `0x38`, `text_offset=0x80000`, `image_size=0x207000` (`2125824`), `flags=0xa`; `gzip -dc Image.gz` coincide byte a byte con `Image`.
- Limites: 15493120 bytes de empaquetado en la `boot.img` de 16 MiB y 54001664 bytes de solape real de aboot; muy por debajo.
- La cabecera, el ramdisk (SHA-256 `03dfaf435d82a2a40349f41bd2fc020e19edd2bb11a971e3d46baf4f6cfd9b1e`) y la cmdline siguen siendo los del stock; `kernel_addr` en cabecera sigue siendo `0x80008000` porque aboot lo ignora y carga en `0x80080000`.
- `dt.img` y el DTB (`d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae`) son identicos a exp-5/exp-6/full-min; `dump-pstore.zip` es identico al de exp-6.
- `BUILD-INFO.txt` registra `profile=gate`, `label=exp-7`, `run_id=53207841313`, `commit=fef7b1d8586a9428af5b655b7c5dd46f3fbd2ffc`; `SHA256SUMS` del artefacto verificado completo sin discrepancias.

## Procedimiento (sin comandos en OrangeFox)

1. Asegurate de tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`. Tener OrangeFox recovery instalado en la particion `recovery`. Si la particion `boot` tiene exp-6 u otro build experimental, no importa: exp-7 la sobrescribe; si vienes de Android normal, flashea exp-7 encima.
2. Descargar el artefacto `pettyl-4.9-exp-7` del run [53207841313](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53207841313) y verificar los SHA-256 de la tabla contra `SHA256SUMS`. Descargar tambien `dump-pstore.zip` de **este** artefacto (es identico al de exp-6 y muestra la secuencia completa de marcas).
3. Flashear la variante cruda:
   - Desde OrangeFox: **Install** -> **Install Image** -> elegir `boot-pettyl-4.9-exp-7-raw.img` -> particion destino **Boot** -> deslizar para confirmar.
   - O por fastboot si hay PC:

     ```bash
     adb reboot bootloader
     fastboot flash boot boot-pettyl-4.9-exp-7-raw.img
     fastboot reboot
     ```

   Si el telefono no arranca con la cruda, repetir con `boot-pettyl-4.9-exp-7-gz.img` siguiendo los mismos pasos.
4. Esperar 1-2 minutos en el logo de Motorola. No dejar arrancar Android ni flashear RC5/stock todavia (eso pisaria la evidencia de ramoops).
5. Forzar bootloader manteniendo **Volumen Abajo + Power** hasta que aparezca el menu; elegir **Recovery mode** (Volumen Abajo para moverse, Power para seleccionar) para entrar a OrangeFox. OrangeFox arranca su propio kernel 3.18.115 desde `recovery` y lee la RAM reservada que dejo exp-7.
6. En OrangeFox: **Install** -> elegir `dump-pstore.zip` (el de exp-7, en la tarjeta interna o por OTG) -> deslizar para flashear. Si OrangeFox pide comprobar firma del zip, desactivar esa opcion. No hace falta terminal ni comandos. Esperar el mensaje `dump-pstore 4.9: fin`; la pantalla mostrara la secuencia completa de marcadores `PT49...` encontrada.
7. El zip deja los archivos en `/sdcard/pstore-4.9/` (tarjeta interna, visible luego desde Android) y copia de respaldo en `/cache/pstore-4.9/`. Salir de OrangeFox a **Bootloader** y flashear la RC5 o el stock (desde OrangeFox **Install Image** o por fastboot):

   ```bash
   fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
   # o
   fastboot flash boot boot-stock-original.img           # stock
   fastboot reboot
   ```

8. Ya en Android, enviar el contenido de `/sdcard/pstore-4.9/`: como minimo `console-ramoops`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt` y `ls-output.txt`. Se puede copiar la carpeta desde el administrador de archivos o con `adb pull /sdcard/pstore-4.9`. Si `/sdcard/pstore-4.9/` no existe o esta vacia, revisar `/cache/pstore-4.9/` desde OrangeFox (su administrador de archivos o `adb pull /cache/pstore-4.9`).

## Interpretacion de los marcadores `PT49` (exp-7)

`console-ramoops` (o `dmesg-ramoops-0`) debe contener texto que empieza por `PT49`, por ejemplo `PT49S\nP\nE\n...`. En exp-7 el orden completo de marcas es:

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

**C con alias fisico (idmap activo; ventana fixmap aun no creada):**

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

**C con ventana fixmap persistente (creada tras `early_ioremap_init()`):**

| Marca | Momento |
|---|---|
| `i` | Tras `early_fixmap_init()` + `early_ioremap_init()` + `pettyl_marks_fixmap_init()` (ventana fixmap creada) |
| `j` | Tras `setup_machine_fdt(__fdt_pointer)` |
| `k` | Tras `parse_early_param()` |
| `l` | Tras `local_async_enable()`, antes de `cpu_uninstall_idmap()` |
| `(` | Tras `cpu_uninstall_idmap()` |
| `)` | Tras `xen_early_init()` |
| `*` | Tras `efi_init()` |
| `+` | Entrada en `arm64_memblock_init()` |
| `-` | Tras calcular/recortar `memstart_addr` |
| `,` | Tras reservar kernel/initrd (`memblock_reserve`) |
| `.` | Tras `early_init_fdt_scan_reserved_mem()` (marca el rango ramoops como `nomap`) |
| `/` | Tras calcular `arm64_dma_phys_limit` y `high_memory` |
| `:` | Tras `dma_contiguous_reserve()` |
| `;` | Tras `memblock_allow_resize()`, fin de `arm64_memblock_init()` |
| `=` | De vuelta en `setup_arch()`, tras `arm64_memblock_init()`, antes de `paging_init()` |
| `<` | Entrada en `paging_init()` |
| `>` | Tras `early_pgtable_alloc()` |
| `#` | Tras `pgd_set_fixmap(pgd_phys)` |
| `?` | Tras `map_kernel(pgd)` |
| `@` | Tras `map_mem(pgd)` |
| `[` | Tras el primer `cpu_replace_ttbr1(__va(pgd_phys))` |
| `^` | Tras `memcpy(swapper_pg_dir, pgd, PGD_SIZE)` |
| `]` | Tras el segundo `cpu_replace_ttbr1(lm_alias(swapper_pg_dir))` |
| `_` | Tras `pgd_clear_fixmap()` |
| `{` | Al final de `paging_init()`, tras los `memblock_free` |
| `m` | De vuelta en `setup_arch()`, tras `paging_init()` (prueba que la ventana fixmap sobrevivio) |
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
| `Y` | Tras `page_alloc_init_late()`, antes de `do_basic_setup()` |
| `G` | Inicio del nivel `early` de `do_initcalls()` |
| `I` | Inicio del nivel `core` de `do_initcalls()` |
| `J` | Inicio del nivel `postcore` de `do_initcalls()` |
| `L` | Inicio del nivel `arch` de `do_initcalls()` |
| `M` | Inicio del nivel `subsys` de `do_initcalls()` |
| `N` | Inicio del nivel `fs` de `do_initcalls()` |
| `O` | Inicio del nivel `device` de `do_initcalls()` (aqui suele sondear `ramoops`) |
| `Q` | Inicio del nivel `late` de `do_initcalls()` |
| `Z` | Tras `do_basic_setup()` (incluye `do_initcalls()`) |
| `U` | Final de `kernel_init_freeable()` |
| `A` | En `kernel_init()`, tras `kernel_init_freeable()` |
| `D` | En `kernel_init()`, tras `free_initmem()`, `mark_readonly()`, `system_state = SYSTEM_RUNNING` y `rcu_end_inkernel_boot()` |
| `F` | En `kernel_init()`, justo despues de `D` (antes de `run_init_process()`) |

Orden esperado completo (82 marcas):

```text
S P E B T C V H K a b c d e f g h i j k l ( ) * + - , . / : ; = < > # ? @ [ ^ ] _ { m n o p q r s t u v w x y z 0 1 2 3 4 5 6 7 8 9 W X Y G I J L M N O Q Z U A D F
```

- La ultima marca indica hasta donde llego el kernel; el fallo esta entre esa marca y la siguiente (o en el propio siguiente paso si la marca siguiente no llego a escribirse).
- Si la secuencia llega hasta `l` pero no aparece `(`, el fallo esta en `cpu_uninstall_idmap()` (o justo despues). Si aparece `(` pero no `)`, en `xen_early_init()`; si no aparece `*`, en `efi_init()`; si aparece `*` pero no `+`, en la llamada a `arm64_memblock_init()`.
- Dentro de `arm64_memblock_init()`: si aparece `+` pero no `-`, el fallo esta al calcular/recortar `memstart_addr`; si no aparece `,`, en el tramo de `memblock_reserve`/`memblock_remove`/reserva de initrd; si no aparece `.`, en `early_init_fdt_scan_reserved_mem()`; si no aparece `/`, en `arm64_dma_phys_limit`/`high_memory`; si no aparece `:`, en `dma_contiguous_reserve()`; si no aparece `;`, en `memblock_allow_resize()`. Si aparece `*` y no `=`, revisar la marca concreta faltante.
- Dentro de `paging_init()`: si aparece `=` pero no `<`, en la llamada; si no `>`, en `early_pgtable_alloc()`; si no `#`, en `pgd_set_fixmap()`; si no `?`, en `map_kernel()`; si no `@`, en `map_mem()`; si no `[`, en el primer `cpu_replace_ttbr1()`; si no `^`, en `memcpy(swapper_pg_dir, pgd, PGD_SIZE)`; si no `]`, en el segundo `cpu_replace_ttbr1()`; si no `_`, en `pgd_clear_fixmap()`; si no `{`, en los `memblock_free`. Si aparece `{` pero no `m`, el fallo estaria en el retorno de `paging_init()` o en la propia ventana fixmap tras el cambio de TTBR1.
- Si llega a `m` o mas alla, la ventana fixmap sobrevivio a `paging_init()` y las marcas de `main.c` (`u`..`F`) siguen acotando el arranque.
- Si la secuencia se queda en `O` o despues, o deja de crecer al llegar a `O`, es posible que `ramoops_probe` ya haya tomado el buffer: en cuanto `start != 0`, el helper C deja de anadir marcas para no corromper el anillo de la consola pstore. En ese caso el buffer contiene el log de consola del kernel 4.9 y hay que leer su texto (puede incluir lineas de `dmesg`, drivers o un panic).
- Si aparece `PT49` y la primera marca es `K` (sin `a`), el fallo esta en la entrada misma de `start_kernel` (salto/stack/VA) o en la primera escritura; si aparece `a` pero no `b`, esta en `set_task_stack_end_magic`; etc.
- Si `console-ramoops` existe pero **no contiene `PT49`**, el kernel 4.9 no llego a ejecutar `stext` (TZ/SCM, carga o DTB); en exp-5/exp-6/exp-7 eso ya esta descartado salvo regresion.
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
