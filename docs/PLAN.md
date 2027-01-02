# Plan de trabajo

## Principios

- Todo el trabajo experimental vive en este repositorio, separado de `KenKernel` y `Moto-boot`.
- No se modifican releases ya publicadas ni el kernel 3.18 estable.
- Cada build experimental se marca como experimental y conserva trazabilidad: commit, base, config, parches y hashes.
- Antes de cada prueba en telefono debe existir una forma de volver a la RC5 o al stock.

## Fase 0 - Base estable (completada)

- RC3 de Moto-boot publicada y verificada.
- RC3 probada en hardware: Droidspaces en modo Privilegiado funciona.
- RC4 corrige el panic al detener contenedores y RC5 corrige TUN/TAP (confirmada en hardware por el usuario).
- Estado documentado en `docs/ESTADO.md`.

## Fase 1 - Investigacion y seleccion de base

1. Comparar bases Linux 4.19 y 4.9 para MSM8917/Moto.
2. Revisar requisitos de Droidspaces en 4.x y backports disponibles.
3. Inventariar drivers/DTS/configuracion/blobs de `pettyl`.
4. Registrar la decision de base y el alcance del MVP en `docs/DECISIONES.md`.

Criterios de salida:

- Base elegida con commit concreto.
- Lista priorizada de piezas a portar.
- Riesgos conocidos y plan de bring-up.

## Fase 2 - Bring-up minimo

1. Preparar el codigo fuente/base en rama experimental.
2. Adaptar DTS, defconfig y empaquetado del `boot.img`.
3. Compilar en GitHub Actions y publicar artefacto de prueba (no release publica).
4. Objetivo minimo: que el kernel arranque y se obtengan logs (display/tactil/almacenamiento como siguiente hito).
5. Gate arm64: probar el artefacto experimental en hardware y recuperar logs con ramoops/pstore segun `docs/PRUEBA-GATE-ARM64.md`.
   - exp-3 (perfil `full`, 4.9 con Droidspaces) se compilo pero no arranco: el `Image` descomprimido (40112640 bytes) solapaba el ramdisk en `aboot`.
   - exp-4 (perfil `gate` minimo con pstore) compilo con `Image` crudo de 1886232 bytes y dos imagenes (`-raw.img` y `-gz.img`); probado en hardware (31/12/2026), ambas se quedan en el bootloader (sin logo de Motorola) sin arrancar. El desensamblado de `aboot` confirmo que carga en `0x80080000` y que la cabecera era correcta (`docs/ARRANQUE-ABOOT-ARM64.md`).
   - exp-5 (run `53024080020`, commit `5eb75d8`) anade checkpoints `PT49` en `head.S` (parche 0002) y `dump-pstore.zip` para capturar `/sys/fs/pstore` desde OrangeFox sin comandos. **Probado en hardware (31/12/2026):** `console-ramoops` contiene `PT49S\nP\nE\nB\nT\nC\nV\nH\nK\n`; el TZ acepta el salto y el kernel arm64 ejecuta todo `head.S` hasta `start_kernel`. El fallo esta entre `K` y el registro de la consola pstore.
   - exp-6 (run `53203789341`, commit `e63af7f`) anade el parche `0004` con checkpoints en C (`pettyl_marks.h`, `setup_arch`, `start_kernel`, `rest_init`, `do_initcalls`, `kernel_init`/`kernel_init_freeable`) escritos primero por alias fisico y luego por `__va`; mejora `dump-pstore.zip` para mostrar la secuencia completa de marcas. **Probado en hardware (01/01/2027):** `console-ramoops` (46 bytes) contiene `PT49S..K` y las marcas C `a`..`l`; la ultima es `l` (antes de `cpu_uninstall_idmap()`). Causa probable: `__va(0xae020000)` no esta mapeada por ser ramoops `no-map`, asi que la marca `m` por `__va` pudo colgar el kernel aun con `paging_init()` correcto.
   - exp-7 (run `53207841313`, commit `fef7b1d`) actualiza el parche `0004` para escribir con una ventana fixmap persistente (`early_memremap(0xae020000, PAGE_SIZE)` guardada en `pettyl_mark_map_addr`) en lugar de `__va`, y anade marcas detalladas en `arm64_memblock_init()` (`+ - , . / : ;`), `paging_init()` (`< > # ? @ [ ^ ] _ {`) y `setup_arch` entre `l` y `m` (`( ) * =`). Etiqueta por defecto `exp-7`. Compilado y verificado (`Image` 1886232 bytes, SHA-256 `d9afe8f9...`; `-raw.img` `b3dc4258...`, `-gz.img` `84d5a945...`, `dump-pstore.zip` `caa6fbd2...`). **Probado en hardware (02/01/2027):** `console-ramoops` de 140 bytes (SHA-256 `762c30ca...`) con 68 marcas hasta `X` de `kernel_init_freeable()`; `paging_init` y la ventana fixmap persistente quedan superados.
   - exp-8 (run `53266123666`, commit `4bd6744`) anade 12 marcas finas entre `X` e `Y` en el parche `0004`: en `init/main.c` `R` tras `smp_prepare_cpus`, `!` tras `workqueue_init`, `$` tras `do_pre_smp_initcalls`, `%` tras `lockup_detector_init`, `&` tras `smp_init` y `}` tras `sched_init_smp`; en `kernel/smp.c` `|`, `~`, `\` y `'` dentro de `smp_init()`; en `arch/arm64/kernel/smp.c` `"` y `` ` `` alrededor de `boot_secondary` (PSCI `CPU_ON`). Total 94 marcas (192 bytes de datos). Etiqueta por defecto `exp-8`. Compilado y verificado (artifact `18453026067`, `SHA256SUMS` correcto): `Image` 1886232 bytes SHA-256 `9d125c47...`, `Image.gz` 833132 bytes `ff8df387...`, `-raw.img` `d8d0a00c...`, `-gz.img` `8b3aa1ba...`, `dump-pstore.zip` `caa6fbd2...`, `msm8917-pettyl-p0.dtb` `d68e6d38...`. **Probado en hardware (02/01/2027):** `console-ramoops` de 144 bytes (SHA-256 `c2994204...`) con 70 marcas hasta `!`: `R` y `!` presentes, `$` ausente; el cuelgue esta dentro de `do_pre_smp_initcalls()` (early initcalls), no en `smp_init`/PSCI.
   - exp-9 (run `53343040807`, commit `a5b865d`) actualiza el parche `0004` para escribir un token `!NN` (base 36) antes de cada `early_initcall` en `do_pre_smp_initcalls()`, sube `PETTYL_MARK_MAX` a `0x400` y anade `tools/list_early_initcalls.py`; el perfil `gate` publica `early-initcalls.txt` (35 early initcalls, `!00`..`!0y`) y `System.map` en el artefacto `pettyl-4.9-exp-9` (artifact id `18483453296`, `SHA256SUMS` verificado). Compilado y verificado: `Image` 1886232 bytes SHA-256 `41f0aa7d...`, `Image.gz` 833485 bytes `fab6e7e9...`, `-raw.img` `ef49381c...`, `-gz.img` `f3baf082...`, `dump-pstore.zip` `caa6fbd2...`, `early-initcalls.txt` `6ff2e594...`, `System.map` `71328bdf...`. Pendiente prueba fisica con `boot-pettyl-4.9-exp-9-raw.img`.
   - full-min (run `53032868151`, commit `4d8ec5b`, exitoso) reduce el kernel 4.9 de bring-up Android 10 + Droidspaces para que el `Image` quepa en <=16744448 bytes: fragmento `fragments/pettyl-fullmin.fragment`, parche `0003` de stubs USB BAM, empaquetado `Image.gz` y raw, medicion en `size-report.txt` y validacion de 45 claves criticas. Resultado: `Image` de 12609560 bytes (margen 4134888), `Image.gz` de 5481645 bytes, `boot-pettyl-4.9-exp-fullmin.img` SHA-256 `5f1dc5a5...` y `-raw.img` `b5b4151a...`. Pendiente de prueba fisica, preferiblemente despues de validar el gate con exp-9.

Criterios de salida:

- Build reproducible en CI con fragmentos Kconfig validados contra el `.config` resuelto.
- Arranque basico en telefono con logs recuperables.

## Fase 3 - Funcionalidad Android 10 y Droidspaces

1. Wi-Fi/BT, RIL/datos, audio, camara, sensores, carga y almacenamiento.
2. SELinux, Magisk, TTL fix de VirtualAP y modulo Wi-Fi compatible.
3. Droidspaces: cgroup v2, CGROUP_PIDS, namespaces, red; backports para `Unprivileged` y systemd 258+.
4. Validacion con `droidspaces check` y contenedor de prueba.

Criterios de salida:

- Telefono usable como dispositivo diario en lo esencial.
- `droidspaces check` sin fallos en MUST y con Unprivileged disponible (si el backport lo permite).
- Prueba de contenedor no privilegiado funcionando.

## Fase 4 - Pruebas, documentacion y prerelease experimental

1. Ciclo de pruebas en hardware y correccion de regresiones.
2. Documentacion de instalacion, limpieza y vuelta atras.
3. Prerelease experimental con hashes y notas claras.
4. Mantener la RC3 3.18 como opcion estable recomendada.
