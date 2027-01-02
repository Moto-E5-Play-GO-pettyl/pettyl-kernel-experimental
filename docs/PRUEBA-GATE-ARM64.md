# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Resultado de exp-5 (31/12/2026)

- El usuario flasheo `boot-pettyl-4.9-exp-5-raw.img` y despues flasheo `dump-pstore.zip` desde OrangeFox sin dejar arrancar Android. OrangeFox mostro `Marcadores PT49 encontrados: console-ramoops: PT49S`.
- El `console-ramoops` real tenia **22 bytes** con el contenido completo `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\n` (la salida antigua de OrangeFox solo ensenaba la primera marca).
- **Interpretacion:** el TZ acepta el salto (`scm_elexec_call`, FID `0x0200010f`), aboot carga el `Image` en `0x80080000` y el kernel arm64 ejecuta **todo `head.S`** (`S P E B T C V H K`) hasta el salto a `start_kernel`. El cuelgue esta entre `K` y el registro de la consola pstore, es decir en `start_kernel`/`setup_arch` temprano o antes de que ramoops registre la consola; no es un fallo de TZ/SCM, carga, tamano ni DTB inicial.

## Resultado de exp-6 (01/01/2027)

- El usuario flasheo `boot-pettyl-4.9-exp-6-raw.img`, entro a OrangeFox sin arrancar Android y flasheo el `dump-pstore.zip` de exp-6.
- El `console-ramoops` recibido tenia **46 bytes** con la secuencia `PT49S..K` seguida de `a..l`. La ultima marca era **`l`** (tras `local_async_enable()`, antes de `cpu_uninstall_idmap()`); `m` no aparecio.
- **Causa probable del corte en `l`:** el DTB declara `/reserved-memory/ramoops_mem_region` con `no-map` para `0xae000000`..`0xae060000`. `arm64_memblock_init()` llama `early_init_fdt_scan_reserved_mem()`, que marca ese rango como `MEMBLOCK_NOMAP`; `map_mem()` no lo mapea en el linear map y la marca `m` de exp-6 usaba `__va(0xae020000)`, lo que pudo provocar una translation fault aunque `paging_init()` terminase bien.
- Por eso exp-7 elimino `__va` y uso una ventana fixmap persistente, con marcas detalladas en `arm64_memblock_init()` y `paging_init()`.

## Resultado de exp-7 (02/01/2027)

- El usuario flasheo `boot-pettyl-4.9-exp-7-raw.img`, capturo pstore desde OrangeFox con `dump-pstore.zip` de exp-7 y envio los archivos de `/sdcard/pstore-4.9/`.
- `console-ramoops`: **140 bytes**, SHA-256 `762c30ca53a083fd31294e9fe68793e6de9ff8cce7236a4cc814733c157747c6`, con **68 marcas** validas en el orden esperado:

  ```text
  PT49S P E B T C V H K a b c d e f g h i j k l
  ( ) * + - , . / : ; = < > # ? @ [ ^ ] _ { m n o p q r s t u v w x y z
  0 1 2 3 4 5 6 7 8 9 W X
  ```

- **Ultima marca: `X`** (marca 68 de 82). La siguiente marca esperada era `Y`. Faltan: `Y G I J L M N O Q Z U A D F`.
- **Interpretacion:**
  - La ventana fixmap persistente sobrevivio a `paging_init()`, a `map_kernel()`, a `map_mem()` y a los dos cambios de TTBR1: la hipotesis de exp-6 era correcta y el corte en `l` fue la escritura por `__va` sin mapear.
  - Se completaron `setup_arch`, `mm_init`, `sched_init`, `timekeeping`, `console_init`, `rest_init` (con `kthreadd`) y `kernel_init_freeable()` hasta `cad_pid = get_pid(task_pid(current))`.
  - El cuelgue esta ahora entre `X` e `Y`, es decir en `smp_prepare_cpus(setup_max_cpus)`, `workqueue_init()`, `do_pre_smp_initcalls()`, `lockup_detector_init()`, `smp_init()`, `sched_init_smp()` o `page_alloc_init_late()`.
- Otros archivos: `annotate-ramoops-0` salio de **0 bytes** (OrangeFox 3.18 descarto la anotacion de 4.9: `persistent_ram: persistent_ram_annotation_merge: discarded 71` en `dmesg.txt`; no es un fallo del kernel 4.9); `dmesg.txt` (65403 bytes) e `info.txt` (3068 bytes) son de OrangeFox 3.18.115 y muestran el flasheo de `/sdcard/Download/Kernel/pettyl-4.9-exp-7/dump-pstore.zip`; no hay `dmesg-ramoops-0` porque `ramoops_probe` (initcall de nivel `device`, marca `O`) aun no se ha ejecutado.
- El DTB de exp-7 declara las CPUs (`cpu@100`..`cpu@103`) con `reg` `0x100`..`0x103`, `enable-method = "psci"`, y el nodo `/psci` con `compatible = "arm,psci-1.0"` y `method = "smc"`. `psci_dt_init()` corre en `setup_arch()` antes de la marca `r`, que si aparece; `smp_init()` arrancara las secundarias con PSCI `CPU_ON` por SMC.

## Resultado de exp-8 (02/01/2027)

- El usuario flasheo `boot-pettyl-4.9-exp-8-gz.img`, capturo pstore con `dump-pstore.zip` de exp-8 desde OrangeFox y envio los archivos de `/sdcard/pstore-4.9/`.
- `console-ramoops`: **144 bytes**, SHA-256 `c29942046e2b1f96a3813853b4c9a4b6929069733b538009391679fadddfb2ce`, con **70 marcas** validas:

  ```text
  PT49S P E B T C V H K a b c d e f g h i j k l
  ( ) * + - , . / : ; = < > # ? @ [ ^ ] _ { m n o p q r s t u v w x y z
  0 1 2 3 4 5 6 7 8 9 W X R !
  ```

- **Ultima marca: `!`** (marca 70 de 94). `R` (tras `smp_prepare_cpus()`) y `!` (tras `workqueue_init()`) aparecen; `$` (tras `do_pre_smp_initcalls()`) no aparece, ni ninguna marca posterior (`%`, `|`, `~`, `"`, `` ` ``, `\`, `'`, `&`, `}`, `Y`, ...).
- **Interpretacion:**
  - Se completaron `smp_prepare_cpus(setup_max_cpus)` y `workqueue_init()`.
  - El cuelgue esta dentro de **`do_pre_smp_initcalls()`**, que en Linux 4.9 recorre solo `.initcallearly.init` (`early_initcall`) entre `__initcall_start` y `__initcall0_start` (`for (fn = __initcall_start; fn < __initcall0_start; fn++) do_one_initcall(*fn);`).
  - Todavia no es el turno de `lockup_detector_init()` ni de `smp_init()` ni de PSCI `CPU_ON`; queda descartado que el fallo de exp-8 sea el SMC de arranque de secundarias.
- Otros archivos: `annotate-ramoops-0` **0 bytes** (SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`), comportamiento esperado en OrangeFox 3.18; `dmesg.txt` **63024 bytes** (SHA-256 `7f8c8a2302cbb7cb58e2c7325b148a2ea6c5f366ae5fc650cd54b800f3ec7ac9`), `info.txt` **3066 bytes** (SHA-256 `56ba966f21b95f82a705011f849404fa4b5bb32268d79659024035ed7a792560`), `ls-output.txt` **353 bytes** (SHA-256 `38f746e0c30d2c1d46f8fe2bd9abf667a3848fae23716fdcfb1786755a288a49`), todos del recovery OrangeFox 3.18.115. El usuario volvio a RC5.
- El `dmesg.txt` confirma `persistent_ram: persistent_ram_annotation_merge: discarded 71` (por eso `annotate-ramoops-0` queda vacio) y el flasheo de `/sdcard/Download/Kernel/pettyl-4.9-exp-8/dump-pstore.zip`.

## Que cambia en exp-8 (02/01/2027)

- Se actualiza `patches/0004-arm64-early-c-checkpoints.patch` (mismo nombre) con 12 marcas nuevas entre `X` e `Y`:
  - `init/main.c` (`kernel_init_freeable()`): `R` tras `smp_prepare_cpus()`, `!` tras `workqueue_init()`, `$` tras `do_pre_smp_initcalls()`, `%` tras `lockup_detector_init()`, `&` tras `smp_init()` y `}` tras `sched_init_smp()`; `Y` sigue tras `page_alloc_init_late()`.
  - `kernel/smp.c` (`smp_init()`): include condicional de `<asm/pettyl_marks.h>` solo con `CONFIG_ARM64` y macro `PETTYL_SMP_MARK()`; `|` al entrar, `~` tras `cpuhp_threads_init()` (antes del bucle de CPUs), `\` tras el bucle (antes de `free_boot_cpu_mask()`) y `'` tras `smp_cpus_done()`.
  - `arch/arm64/kernel/smp.c` (`__cpu_up()`): `"` antes de `boot_secondary(cpu, idle)` y `` ` `` despues de que `boot_secondary()` retorna. Si el SMC de PSCI `CPU_ON` no retorna, se ve `"` sin `` ` ``.
- Total: **94 marcas** en tiempo de ejecucion (9 de `head.S` + 85 C: 77 llamadas explicitas + 8 niveles de `do_initcalls`); datos = 4 + 2*94 = 192 bytes, por debajo de `PETTYL_MARK_MAX=0x100` (256). Las 12 marcas nuevas no colisionan con ninguna anterior.
- `.github/workflows/build-49.yml`: etiqueta por defecto `exp-8`; `BUILD-INFO.txt` registra `patch_0004=0004-arm64-early-c-checkpoints.patch`.
- `dump-pstore.zip` no cambia (mismo generador y hash que exp-6/exp-7).
- Build run `53266123666` (`4bd6744`, exitoso) y artefacto `pettyl-4.9-exp-8` verificados. Resultado fisico en la seccion `Resultado de exp-8` (02/01/2027): 144 bytes, ultima marca `!`, cuelgue en `do_pre_smp_initcalls()`.

## Artefacto y hashes (exp-8)

- Workflow `build-49.yml` con `profile=gate label=exp-8` sobre `main` (`4bd67444a47b9d7cd1446685c987d5bf80c74a95`), run [53266123666](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53266123666), exitoso.
- Artifact `pettyl-4.9-exp-8` (artifact id `18453026067`, 16000626 bytes; zip SHA-256 `1e3026b63ac7417db17f31465a6758be404f4e6615ab5fd6c227a65eca960df2`); `SHA256SUMS` verificado completo.

| Archivo | Tamano (bytes) | SHA-256 |
|---|---:|---|
| `boot-pettyl-4.9-exp-8-raw.img` | 16777216 | `d8d0a00c4953de6d7191407d1b6ae91277437b7c93e00ff045c19ddbb1febae9` |
| `boot-pettyl-4.9-exp-8-gz.img` | 16777216 | `8b3aa1ba7974a4a0e0752b78603e81c432ec2a7643e1dd3b6380275f0bc757a9` |
| `dump-pstore.zip` | 1353 | `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` |
| `Image` | 1886232 | `9d125c47322110c1b336fb8fc4794bba57bdb280e239cdcd1e2046289ed5c546` |
| `Image.gz` | 833132 | `ff8df387d659ac073b865067e4a7fc40175249815d4e60c33bf91b7c9f5cf795` |
| `msm8917-pettyl-p0.dtb` | 206984 | `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae` |
| `dt.img` | 210944 | `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a` |
| `boot-stock.img` | 16777216 | `a776a545069435fe1564395d643e5a252e4d11c0f40ee2428869b12b39ea182a` |
| `pettyl_gate.config` | 31467 | `0a59a99cabebdb204723a224460c1a34bbcb5196f762f01b1c2b69e3587e1157` |

- `boot-pettyl-4.9-exp-8-raw.json`: `kernel_size=1886232`, `kernel_addr=0x80008000`, `ramdisk_addr=0x81000000`, `tags_addr=0x80000100`, `image_magic=ARMd`, `kernel_format=arm64-raw`, `dt_sha256=e3e7196a...`; `-gz.json`: `kernel_size=833132`, `kernel_format=arm64-gzip`, mismo `cmdline`. El `cmdline` del boot.img no cambia respecto a exp-7 (`console=ttyHSL0,115200,n8 ... earlycon=msm_hsl_uart,0x78B0000 vmalloc=400M buildvariant=user`).
- `BUILD-INFO.txt`: `commit=4bd67444a47b9d7cd1446685c987d5bf80c74a95`, `run_id=53266123666`, `run_number=23`, `label=exp-8`, `profile=gate`, `patch_0004=0004-arm64-early-c-checkpoints.patch`.
- **Pendiente de prueba fisica en hardware.**

## Que cambia en exp-9 (02/01/2027)

- Se actualiza `patches/0004-arm64-early-c-checkpoints.patch` (mismo nombre; 17684 bytes, SHA-256 `e89e97e80a4504feb2f8bd63954d3727e13326b738a7424944c859e03467dedd`):
  - `arch/arm64/include/asm/pettyl_marks.h`: `PETTYL_MARK_MAX` sube de `0x100` a `0x400`; `__pettyl_mark_append(addr, buf, len)` escribe una linea de `len` caracteres + `\n` y se anaden `__pettyl_mark_string()`/`pettyl_mark_map_string()` para tokens de varios caracteres en la ventana fixmap persistente. La cabecera `DBGC`/`PT49` y el corte si `start != 0` no cambian.
  - `init/main.c` (`do_pre_smp_initcalls()`): antes de cada `do_one_initcall(*fn)` escribe un token `!NN` (prefijo `!` + dos digitos base 36 `0-9a-z`, indice `alto*36+bajo`, hasta 1296 entradas) con `pettyl_mark_map_string()`. La marca suelta `!` de exp-8 sigue siendo el fin de `workqueue_init()` y `$` sigue siendo el fin de `do_pre_smp_initcalls()`.
- `tools/list_early_initcalls.py` (nuevo): extrae `.initcallearly.init` del `vmlinux` ELF64 y genera `early-initcalls.txt` con la correspondencia `marca !NN -> indice -> funcion -> simbolo_entrada -> direccion`. `.github/workflows/build-49.yml` lo ejecuta en el perfil `gate` y publica `early-initcalls.txt` y `System.map` en el artefacto; `BUILD-INFO.txt` registra `early_initcalls=early-initcalls.txt` y `system_map=System.map`.
- Etiqueta por defecto `exp-9` en `build-49.yml`; `dump-pstore.zip` no cambia (mismo generador y hash que exp-6/exp-7/exp-8).

## Early initcalls del gate (35) y tokens `!NN`

En el `vmlinux` de exp-9 el rango `.initcallearly.init` tiene 280 bytes (`__initcall_start=0xffffff800821c718`, `__initcall0_start=0xffffff800821c830`) y **35 entradas** (indices 0..34, tokens `!00`..`!0y`). El archivo `early-initcalls.txt` del artefacto es la fuente de verdad; resumen:

| Token | Indice | Funcion |
|---|---:|---|
| `!00` | 0 | `cpu_suspend_init` |
| `!01` | 1 | `asids_init` |
| `!02` | 2 | `spawn_ksoftirqd` |
| `!03` | 3 | `migration_init` |
| `!04` | 4 | `check_cpu_stall_init` |
| `!05` | 5 | `rcu_spawn_gp_kthread` |
| `!06` | 6 | `cpu_stop_init` |
| `!07` | 7 | `lru_init` |
| `!08` | 8 | `init_zero_pfn` |
| `!09` | 9 | `initialize_ptr_random` |
| `!0a` | 10 | `_msmclk_init_dummy_clk_dt_parser0` |
| `!0b` | 11 | `_msmclk_init_ext_clk_dt_parser0` |
| `!0c` | 12 | `_msmclk_init_cbc_dt_parser0` |
| `!0d` | 13 | `_msmclk_init_local_vote_clk_dt_parser0` |
| `!0e` | 14 | `_msmclk_init_gate_clk_dt_parser0` |
| `!0f` | 15 | `_msmclk_init_rcg_clk_dt_parser0` |
| `!0g` | 16 | `_msmclk_init_rcg_clk_dt_parser1` |
| `!0h` | 17 | `_msmclk_init_mux_reg_clk_dt_parser0` |
| `!0i` | 18 | `_msmclk_init_measure_clk_dt_parser0` |
| `!0j` | 19 | `_msmclk_init_div_clk_dt_parser0` |
| `!0k` | 20 | `_msmclk_init_fixed_div_clk_dt_parser0` |
| `!0l` | 21 | `_msmclk_init_reset_clk_dt_parser0` |
| `!0m` | 22 | `_msmclk_init_votable_pll_clk_dt_parser0` |
| `!0n` | 23 | `_msmclk_init_votable_pll_clk_dt_parser1` |
| `!0o` | 24 | `_msmclk_init_votable_pll_clk_dt_parser2` |
| `!0p` | 25 | `_msmclk_init_fixed_rate_alpha_pll_dt_parser0` |
| `!0q` | 26 | `_msmclk_init_fixed_rate_alpha_pll_dt_parser1` |
| `!0r` | 27 | `_msmclk_init_variable_rate_alpha_pll_dt_parser0` |
| `!0s` | 28 | `_msmclk_init_variable_rate_alpha_pll_dt_parser1` |
| `!0t` | 29 | `_msmclk_init_rpm_clk_dt_parser0` |
| `!0u` | 30 | `_msmclk_init_rpm_clk_dt_parser1` |
| `!0v` | 31 | `_msmclk_init_rpm_branch_clk_dt_parser0` |
| `!0w` | 32 | `_msmclk_init_rpm_branch_clk_dt_parser1` |
| `!0x` | 33 | `_msmclk_init_sw_vote_clk_dt_parser0` |
| `!0y` | 34 | `dummy_timer_register` |

No aparecen en este build las entradas de `TRACING` (`init_events`, `init_trace_printk`, `event_trace_enable_again`, `trace_init_flags_sys_*`), ni `rcu_register_oom_notifier` (`RCU_FAST_NO_HZ` ausente), ni `cpu_clock_a53_init_little`/`cpufreq_times_init` (`CPU_FREQ`/`CPU_FREQ_TIMES` ausentes). `dummy_timer_register` si esta presente. El script lista exactamente lo que hay en el `vmlinux`.

## Artefacto y hashes (exp-9)

- Workflow `build-49.yml` con `profile=gate label=exp-9` sobre `main` (`a5b865d9f6aade16df89ca8306c0d4aff3614a71`), run [53343040807](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53343040807), run number 24, exitoso.
- Artifact `pettyl-4.9-exp-9` (artifact id `18483453296`, 16100199 bytes; zip SHA-256 `f13beb095bb0f34953dcc818f6cddaf98a51a3b20247e086dd7441a2c1c95891`); `SHA256SUMS` verificado completo sin discrepancias.

| Archivo | Tamano (bytes) | SHA-256 |
|---|---:|---|
| `boot-pettyl-4.9-exp-9-raw.img` | 16777216 | `ef49381caebdfabe8eab873ed639a0822181b002c5ae9ef0c1721b3c67834a71` |
| `boot-pettyl-4.9-exp-9-gz.img` | 16777216 | `f3baf082d7ba112058e3a93ce70a6a2965505c05290725a739b55733bad29e64` |
| `dump-pstore.zip` | 1353 | `caa6fbd278982d1bd072f06d4f32499e0801cf6d40003efccd725a8e8ab9ee65` |
| `Image` | 1886232 | `41f0aa7d7ea363fd9cf49b63da48b598b761ac6c516a3ba71e9966d754f6a283` |
| `Image.gz` | 833485 | `fab6e7e9871dcefd59f4062083eecccdc56c386105514f7819ee9e3c30045d74` |
| `early-initcalls.txt` | 4125 | `6ff2e594d7f0c2d6776bcf6f25b65032852be88dd3136c966859e0b0867e3bf8` |
| `System.map` | 413576 | `71328bdfc6c3737ac760752390a545269bf3c8b755c3e0031fb48cd2d3d3374e` |
| `msm8917-pettyl-p0.dtb` | 206984 | `d68e6d385c6829658ab3889014019ec05572e883006675a804997317c101a9ae` |
| `dt.img` | 210944 | `e3e7196a632b23b70883f3a230272d685caa9bdc6f2543be241a0e499534924a` |
| `boot-stock.img` | 16777216 | `a776a545069435fe1564395d643e5a252e4d11c0f40ee2428869b12b39ea182a` |
| `pettyl_gate.config` | 31467 | `0a59a99cabebdb204723a224460c1a34bbcb5196f762f01b1c2b69e3587e1157` |
| `pettyl-gate.fragment` | 2016 | `27fca7a9c3b4835208db70c7ed393b66d33268503b2e221934a49b81084fdcfa` |
| `BUILD-INFO.txt` | 442 | `5d34177e7280496247748c1f001f7b74b78f45b424163a2c809db55fda90e17d` |

- `boot-pettyl-4.9-exp-9-raw.json`: `kernel_size=1886232`, `kernel_addr=0x80008000`, `ramdisk_addr=0x81000000`, `tags_addr=0x80000100`, `image_magic=ARMd`, `kernel_format=arm64-raw`, `dt_sha256=e3e7196a...`; `-gz.json`: `kernel_size=833485`, `kernel_format=arm64-gzip`, mismo `cmdline`. El `cmdline` del boot.img no cambia respecto a exp-8.
- `BUILD-INFO.txt`: `commit=a5b865d9f6aade16df89ca8306c0d4aff3614a71`, `run_id=53343040807`, `run_number=24`, `label=exp-9`, `profile=gate`, `base_commit=efbb9137035c7a368dc69f4b545fd1edf79faca8`, `patch_0004=0004-arm64-early-c-checkpoints.patch`, `early_initcalls=early-initcalls.txt`, `system_map=System.map`.
- **Pendiente de prueba fisica en hardware.**

## Procedimiento (sin comandos en OrangeFox)

1. Asegurate de tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`. Tener OrangeFox recovery instalado en la particion `recovery`. Si la particion `boot` tiene otro build experimental, no importa: exp-9 la sobrescribe; si vienes de Android normal, flashea exp-9 encima.
2. Descargar el artefacto `pettyl-4.9-exp-9` del run [53343040807](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53343040807) y verificar los SHA-256 de la tabla contra `SHA256SUMS`. Descargar tambien `dump-pstore.zip` de **este** artefacto (es identico al de exp-6/exp-7/exp-8 y muestra la secuencia completa de marcas). Opcionalmente descargar `early-initcalls.txt` para la interpretacion.
3. Flashear la variante cruda:
   - Desde OrangeFox: **Install** -> **Install Image** -> elegir `boot-pettyl-4.9-exp-9-raw.img` -> particion destino **Boot** -> deslizar para confirmar.
   - O por fastboot si hay PC:

     ```bash
     adb reboot bootloader
     fastboot flash boot boot-pettyl-4.9-exp-9-raw.img
     fastboot reboot
     ```

   Si el telefono no arranca con la cruda, repetir con `boot-pettyl-4.9-exp-9-gz.img` siguiendo los mismos pasos.
4. Esperar 1-2 minutos en el bootloader (el kernel 4.9 no muestra el logo de Motorola; si no arranca, el telefono permanece en el bootloader). No dejar arrancar Android ni flashear RC5/stock todavia (eso pisaria la evidencia de ramoops).
5. Forzar bootloader manteniendo **Volumen Abajo + Power** hasta que aparezca el menu; elegir **Recovery mode** (Volumen Abajo para moverse, Power para seleccionar) para entrar a OrangeFox. OrangeFox arranca su propio kernel 3.18.115 desde `recovery` y lee la RAM reservada que dejo exp-9.
6. En OrangeFox: **Install** -> elegir `dump-pstore.zip` (el de exp-9, en la tarjeta interna o por OTG) -> deslizar para flashear. Si OrangeFox pide comprobar firma del zip, desactivar esa opcion. No hace falta terminal ni comandos. Esperar el mensaje `dump-pstore 4.9: fin`; la pantalla mostrara la secuencia completa de marcadores `PT49...` encontrada (los tokens de 3 caracteres se ven como `!00 !01 ...`).
7. El zip deja los archivos en `/sdcard/pstore-4.9/` (tarjeta interna, visible luego desde Android) y copia de respaldo en `/cache/pstore-4.9/`. Salir de OrangeFox a **Bootloader** y flashear la RC5 o el stock (desde OrangeFox **Install Image** o por fastboot):

   ```bash
   fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
   # o
   fastboot flash boot boot-stock-original.img           # stock
   fastboot reboot
   ```

8. Ya en Android, enviar el contenido de `/sdcard/pstore-4.9/`: como minimo `console-ramoops`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt` y `ls-output.txt`. Si `/sdcard/pstore-4.9/` no existe o esta vacia, revisar `/cache/pstore-4.9/` desde OrangeFox.

## Interpretacion de los marcadores `PT49` (exp-9)

`console-ramoops` (o `dmesg-ramoops-0`) debe contener texto que empieza por `PT49`, por ejemplo `PT49S\nP\nE\n...`. Hasta la marca `!` (fin de `workqueue_init()`, escrito tras `R` de `smp_prepare_cpus()`) todo sigue igual que en exp-7/exp-8: la secuencia valida de exp-8 llega hasta `... W X R !`. A partir de ahi, `do_pre_smp_initcalls()` escribe un token `!NN` de 3 caracteres (mas `\n`) **antes** de cada `early_initcall`:

```text
... W X R ! !00 !01 !02 !03 !04 !05 !06 !07 !08 !09 !0a !0b ... !0y $ % | ~ ...
```

La primera linea `!` (sola) sigue siendo la marca de `workqueue_init()` terminado; los tokens `!NN` llevan dos digitos adicionales. La tabla de arriba / `early-initcalls.txt` traduce `!NN` a funcion.

- **Ultima marca `!` y no aparece `!00`:** el cuelgue esta justo al entrar en `do_pre_smp_initcalls()` (o al escribir el primer token), antes de ejecutar la primera early initcall.
- **Ultima marca `!NN` y no aparece el token siguiente (`!NN+1`, o `$` si era `!0y`):** el cuelgue esta dentro de la early initcall de indice `NN` (o en el retorno de `do_one_initcall()` de esa entrada). Candidatas habituales:
  - `!00` `cpu_suspend_init`, `!03` `migration_init`, `!04` `check_cpu_stall_init`, `!07` `lru_init`, `!08` `init_zero_pfn`, `!09` `initialize_ptr_random`, `!0y` `dummy_timer_register`: registro o initcall simple.
  - `!01` `asids_init`: ASID allocation/CPU caps.
  - `!02` `spawn_ksoftirqd`: `smpboot_register_percpu_thread()` (`kthread_create`/`kthread_unpark` de `ksoftirqd`).
  - `!05` `rcu_spawn_gp_kthread`: creacion del kthread de RCU.
  - `!06` `cpu_stop_init`: `kthread_create` del stop machine / CPU stopper.
  - `!0a`..`!0x` (`_msmclk_init_*`): con `CONFIG_MSM_CLK_CONTROLLER_V2` desactivado (gate), `msmclk_parser_register()` es un inline vacio y estas 24 entradas son no-ops funcionales, asi que no son candidatas probables; si el corte cae aqui, sospechar corrupcion de memoria o de la escritura de marcas mas que el parser de clocks.
- **Prioridad de sospechosos si el corte cae en una initcall generica:** `!02` `spawn_ksoftirqd` y `!06` `cpu_stop_init` (ambas usan `smpboot_register_percpu_thread()`/kthreads park antes de `smp_init()`; `cpu_stop_init` ademas hace `wait_task_inactive(TASK_PARKED)` y `stop_machine_unpark(0)`), `!05` `rcu_spawn_gp_kthread` (`kthread_create()` + `BUG_ON` + `wake_up_process()` antes de completar SMP), y en menor medida `!0y` `dummy_timer_register` (`cpuhp_setup_state`/`clockevents_register_device` si `arch_timer_register()` fallo antes).
- **Aparecen todos `!00`..`!0y` pero no `$`:** se ejecutaron las 35 early initcalls; el cuelgue esta al salir del bucle de `do_pre_smp_initcalls()` (retorno de la ultima `do_one_initcall()` o al escribir `$`).
- **Aparece `$`:** el bloque de early initcalls se supero; seguir con la interpretacion de exp-8: `$` sin `%`, `lockup_detector_init()`; `%` sin `&`, `smp_init()` (con `|`, `~`, `"`/`` ` `` por CPU, `\`, `'` dentro de `smp_init()`/`__cpu_up()`); si queda en `"` sin `` ` ``, el SMC de PSCI `CPU_ON` no retorna; `&` sin `}`, `sched_init_smp()`; `}` sin `Y`, `page_alloc_init_late()`; a partir de `Y`, las marcas `G`..`F` acotan el resto.
- Si `console-ramoops` existe pero **no contiene `PT49`**, el kernel 4.9 no llego a ejecutar `stext` (TZ/SCM, carga o DTB); en exp-5/exp-6/exp-7/exp-8 eso ya esta descartado salvo regresion.

## Volver a la RC5 o al stock

- Desde OrangeFox: **Install** -> **Install Image** -> elegir `boot-kenkernel-ttl-magisk30.7.img` (RC5) o `boot-stock-original.img` -> particion **Boot**.
- O por fastboot:

  ```bash
  fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
  # o
  fastboot flash boot boot-stock-original.img           # stock
  ```

## Que reportar

- Que variante se flasheo (`-raw.img` o `-gz.img`) y cuanto tiempo se quedo en el bootloader.
- Si OrangeFox mostro `dump-pstore 4.9: fin` y la secuencia de marcadores `PT49...` que enseno en pantalla (especialmente los tokens `!NN` tras la marca `!`).
- Archivos de `/sdcard/pstore-4.9/` (o `/cache/pstore-4.9/`): `console-ramoops`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt`, `ls-output.txt`.
- Cualquier mensaje visible en OrangeFox o en `dmesg.txt` sobre `ramoops`, `persistent_ram` o `pstore`.
