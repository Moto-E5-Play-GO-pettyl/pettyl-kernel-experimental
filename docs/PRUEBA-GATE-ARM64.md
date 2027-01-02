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

## Que cambia en exp-8 (02/01/2027)

- Se actualiza `patches/0004-arm64-early-c-checkpoints.patch` (mismo nombre) con 12 marcas nuevas entre `X` e `Y`:
  - `init/main.c` (`kernel_init_freeable()`): `R` tras `smp_prepare_cpus()`, `!` tras `workqueue_init()`, `$` tras `do_pre_smp_initcalls()`, `%` tras `lockup_detector_init()`, `&` tras `smp_init()` y `}` tras `sched_init_smp()`; `Y` sigue tras `page_alloc_init_late()`.
  - `kernel/smp.c` (`smp_init()`): include condicional de `<asm/pettyl_marks.h>` solo con `CONFIG_ARM64` y macro `PETTYL_SMP_MARK()`; `|` al entrar, `~` tras `cpuhp_threads_init()` (antes del bucle de CPUs), `\` tras el bucle (antes de `free_boot_cpu_mask()`) y `'` tras `smp_cpus_done()`.
  - `arch/arm64/kernel/smp.c` (`__cpu_up()`): `"` antes de `boot_secondary(cpu, idle)` y `` ` `` despues de que `boot_secondary()` retorna. Si el SMC de PSCI `CPU_ON` no retorna, se ve `"` sin `` ` ``.
- Total: **94 marcas** en tiempo de ejecucion (9 de `head.S` + 85 C: 77 llamadas explicitas + 8 niveles de `do_initcalls`); datos = 4 + 2*94 = 192 bytes, por debajo de `PETTYL_MARK_MAX=0x100` (256). Las 12 marcas nuevas no colisionan con ninguna anterior.
- `.github/workflows/build-49.yml`: etiqueta por defecto `exp-8`; `BUILD-INFO.txt` registra `patch_0004=0004-arm64-early-c-checkpoints.patch`.
- `dump-pstore.zip` no cambia (mismo generador y hash que exp-6/exp-7).
- Build run `53266123666` (`4bd6744`, exitoso) y artefacto `pettyl-4.9-exp-8` verificados; pendiente la prueba fisica.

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

## Procedimiento (sin comandos en OrangeFox)

1. Asegurate de tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`. Tener OrangeFox recovery instalado en la particion `recovery`. Si la particion `boot` tiene exp-7 u otro build experimental, no importa: exp-8 la sobrescribe; si vienes de Android normal, flashea exp-8 encima.
2. Descargar el artefacto `pettyl-4.9-exp-8` del run de exp-8 y verificar los SHA-256 de la tabla contra `SHA256SUMS`. Descargar tambien `dump-pstore.zip` de **este** artefacto (es identico al de exp-6/exp-7 y muestra la secuencia completa de marcas).
3. Flashear la variante cruda:
   - Desde OrangeFox: **Install** -> **Install Image** -> elegir `boot-pettyl-4.9-exp-8-raw.img` -> particion destino **Boot** -> deslizar para confirmar.
   - O por fastboot si hay PC:

     ```bash
     adb reboot bootloader
     fastboot flash boot boot-pettyl-4.9-exp-8-raw.img
     fastboot reboot
     ```

   Si el telefono no arranca con la cruda, repetir con `boot-pettyl-4.9-exp-8-gz.img` siguiendo los mismos pasos.
4. Esperar 1-2 minutos en el logo de Motorola. No dejar arrancar Android ni flashear RC5/stock todavia (eso pisaria la evidencia de ramoops).
5. Forzar bootloader manteniendo **Volumen Abajo + Power** hasta que aparezca el menu; elegir **Recovery mode** (Volumen Abajo para moverse, Power para seleccionar) para entrar a OrangeFox. OrangeFox arranca su propio kernel 3.18.115 desde `recovery` y lee la RAM reservada que dejo exp-8.
6. En OrangeFox: **Install** -> elegir `dump-pstore.zip` (el de exp-8, en la tarjeta interna o por OTG) -> deslizar para flashear. Si OrangeFox pide comprobar firma del zip, desactivar esa opcion. No hace falta terminal ni comandos. Esperar el mensaje `dump-pstore 4.9: fin`; la pantalla mostrara la secuencia completa de marcadores `PT49...` encontrada.
7. El zip deja los archivos en `/sdcard/pstore-4.9/` (tarjeta interna, visible luego desde Android) y copia de respaldo en `/cache/pstore-4.9/`. Salir de OrangeFox a **Bootloader** y flashear la RC5 o el stock (desde OrangeFox **Install Image** o por fastboot):

   ```bash
   fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
   # o
   fastboot flash boot boot-stock-original.img           # stock
   fastboot reboot
   ```

8. Ya en Android, enviar el contenido de `/sdcard/pstore-4.9/`: como minimo `console-ramoops`, `dmesg-ramoops-0` si existe, `dmesg.txt`, `info.txt` y `ls-output.txt`. Si `/sdcard/pstore-4.9/` no existe o esta vacia, revisar `/cache/pstore-4.9/` desde OrangeFox.

## Interpretacion de los marcadores `PT49` (exp-8)

`console-ramoops` (o `dmesg-ramoops-0`) debe contener texto que empieza por `PT49`, por ejemplo `PT49S\nP\nE\n...`. Las marcas de exp-7 (hasta `X`) siguen igual; la tabla completa de `S`..`X` esta en el historial de git y en `docs/ESTADO.md`. Las nuevas marcas entre `X` e `Y` son:

| Marca | Momento |
|---|---|
| `X` | En `kernel_init_freeable()`, tras `cad_pid` (ultima marca de exp-7) |
| `R` | Tras `smp_prepare_cpus(setup_max_cpus)` |
| `!` | Tras `workqueue_init()` |
| `$` | Tras `do_pre_smp_initcalls()` |
| `%` | Tras `lockup_detector_init()` |
| `|` | Entrada de `smp_init()` (en `kernel/smp.c`) |
| `~` | Dentro de `smp_init()`, tras `cpuhp_threads_init()`, antes del bucle de CPUs |
| `"` | En `__cpu_up()` (una por CPU), antes de `boot_secondary(cpu, idle)` (PSCI `CPU_ON` por SMC) |
| `` ` `` | En `__cpu_up()`, despues de que `boot_secondary()` retorna |
| `\` | En `smp_init()`, tras el bucle de CPUs, antes de `free_boot_cpu_mask()` |
| `'` | En `smp_init()`, tras `smp_cpus_done()` |
| `&` | De vuelta en `kernel_init_freeable()`, tras `smp_init()` |
| `}` | Tras `sched_init_smp()` |
| `Y` | Tras `page_alloc_init_late()` (ya existia) |
| `G` `I` `J` `L` `M` `N` `O` `Q` | Inicio de cada nivel de `do_initcalls()` (ya existian) |
| `Z` `U` `A` `D` `F` | Resto de `kernel_init_freeable()` y `kernel_init()` (ya existian) |

Orden esperado despues de `X`:

```text
X R ! $ % | ~ [ " ` ]xN \ ' & } Y G I J L M N O Q Z U A D F
```

- `[ " ` ]xN` representa un par `"` + `` ` `` por cada CPU que `smp_init()` intenta arrancar (hasta N=3 CPUs secundarias presentes; por el DTB son 3: `cpu@101`, `cpu@102`, `cpu@103` si el boot es `cpu@100`). Si `boot_secondary()` devuelve error, el par aparece igual y el bucle sigue con la siguiente CPU.
- **`X` sin `R`:** el cuelgue esta en `smp_prepare_cpus()` (topologia o `cpu_prepare`).
- **`R` sin `!`:** en `workqueue_init()`.
- **`!` sin `$`:** en `do_pre_smp_initcalls()` (initcalls early).
- **`$` sin `%`:** en `lockup_detector_init()`.
- **`%` sin `|`:** en la llamada a `smp_init()` o su prologo.
- **`|` sin `~`:** en `idle_threads_init()` o `cpuhp_threads_init()`.
- **`~` sin `"` ni `\`:** en la maquinaria de `cpu_up()` antes de llegar a `__cpu_up()`/`boot_secondary()`.
- **`"` sin `` ` ``:** `boot_secondary()` no retorna, es decir el SMC de PSCI `CPU_ON` se quedo colgado (o fallo el firmware de secundarias). En ese caso habria que replantear el arranque SMP (por ejemplo probar `maxcpus=1`/`nosmp` en la cmdline para avanzar en UP o revisar el protocolo de secundarias de pettyl).
- **`~` y pares `"` + `` ` `` sin `\`:** `CPU_ON` retorna pero el bucle no termina (esperas de `wait_for_completion_timeout`, 1 s por CPU; si se queda minutos, revisar).
- **`\` sin `'`:** en `free_boot_cpu_mask()`, `cpu_smt_check_topology()`, `smp_announce()` o `smp_cpus_done()` (por ejemplo `apply_alternatives_all()`).
- **`'` sin `&`:** en el retorno de `smp_init()`.
- **`&` sin `}`:** en `sched_init_smp()`.
- **`}` sin `Y`:** en `page_alloc_init_late()`.
- **Llega a `Y` o mas alla:** la ventana fixmap sigue viva y la secuencia `G`..`F` acota el resto del arranque. Si deja de crecer en `O` y hay texto de consola pstore, leer ese log (panic/driver).
- Si `console-ramoops` existe pero **no contiene `PT49`**, el kernel 4.9 no llego a ejecutar `stext` (TZ/SCM, carga o DTB); en exp-5/exp-6/exp-7 eso ya esta descartado salvo regresion.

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
