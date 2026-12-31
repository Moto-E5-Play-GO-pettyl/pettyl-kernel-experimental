# Arranque ARM64 en pettyl: aboot, SBL1 y SCM

Fecha: 31/12/2026. Fuentes: desensamblado local de `aboot.img` (base `0x8f600000`) y `sbl1.img` de pettyl, y comparacion con LK/CAF y `lk2nd`.

## Resumen

- `get_ddr_start()` devuelve `0x80000000` (tabla SMEM de particiones de RAM, entrada tipo `1` con campo `+0x30` igual a `0x0e` o `5`, inicio alineado a 1 MiB).
- Para un kernel ARM64, `update_ker_tags_rdisk_addr()` **ignora** `kernel_addr`, `ramdisk_addr` y `tags_addr` de la cabecera `boot.img` y fija:
  - `kernel_addr = 0x80080000` (`ddr_start + 0x80000`; para ARM32 usaria `+0x8000`);
  - `ramdisk_addr = 0x83600000` (`ddr_start + 0x3600000`);
  - `tags_addr = 0x83400000` (`ddr_start + 0x3400000`).
- `deploy_kernel()` descomprime el gzip si hace falta, detecta `ARMd` en `Image+0x38` y copia el `Image` a `0x80080000`, el ramdisk a `0x83600000` y el DTB a `0x83400000`. Comprueba que el `Image` alineado no pise el ramdisk ni el DTB; si no, falla con `zImage too big!`.
- `boot_linux()` actualiza el DTB y, si `[kernel+0x38] == "ARMd"`, llama a `scm_elexec_call(kernel_addr, tags_phys)`. En exp-4 la cabecera tenia `kernel_addr=0x80008000`, pero aboot lo sobrescribe: **no era la causa del fallo**.
- La cabecera arm64 de exp-4 es correcta: `ARMd`, `text_offset=0x80000`, `flags=0xa` (4 KiB, *physical placement* = 1). Coincide con `booting.txt`: el `Image` debe quedar en `base de RAM + text_offset = 0x80080000`; `__PHYS_OFFSET` calculado en `head.S` (`KERNEL_START - TEXT_OFFSET`) da la misma direccion.
- El fallo de exp-4 esta entre dos puntos: **TZ rechaza el SMC `0x0200010f`** o **el kernel 4.9 muere muy temprano** tras el salto. Sin log de aboot/UART o marcador temprano no se pueden separar.

## Flujo de arranque ARM64

1. `deploy_kernel()` copia `Image`, ramdisk y DTB a las direcciones anteriores.
2. `boot_linux()` imprime `booting linux @ ...`, actualiza el DTB, desactiva MMU/caches y llama a `scm_elexec_call`.
3. `scm_elexec_call()` escribe el `el1_system_param` estatico de 0x50 bytes en `0x8f701000`:
   - `+0x00` `el1_x0 = DTB fisico (0x83400000)`;
   - `+0x48` `el1_elr = entrada del kernel (0x80080000)`;
   - `x1..x8` quedan a 0 (BSS).
   Imprime `Jumping to kernel via monitor` y ejecuta el SMC:
   - si `is_scm_armv8_support() == 0`: `scm_call(svc=1, cmd=0xf, buf=0x8f701000, len=0x50, ...)`;
   - si es distinto de 0: `scm_call2` con `x0 = 0x0200010f` (SIP `0x01`, comando `0x0f`), `x1 = 0x12` (arginfo: 2 argumentos, buffer de solo lectura), `x2 = 0x8f701000`, `x3 = 0x50`.
4. Si el SMC retorna (TZ rechazo el salto), aboot imprime `Failed to jump to kernel` y entra en `ASSERT(0)` en `platform/msm_shared/scm.c:1092` (no retorna; suele terminar en watchdog/reinicio).
5. `is_scm_armv8_support()` se inicializa en `scm_init()` con `is_scm_call_available(6, 1)` (`FID 0x02000601`); si el retorno es `> 0`, activa la ruta `scm_call2`. En logs de 3.18 se ven fallos de otros SCM (`0x2000101`, `0x2000c16`) pero no del `0x2000601` de aboot.

## SBL1 y el salto de QSEE

- SBL1 no interviene en el salto del kernel; su `qsee_jump_func` arranca QSEE/TrustZone.
- En SBL1, la entrada de QSEE tiene un campo de modo: si es `2` (AArch64), SBL1 llama a `boot_switch_to_aarch64` (`0x220570`): escribe `[0x0b010004] = entry | 1` (boot remapper), activa los bits 0 y 1 de CP15 `c12,c0,2` con DSB/ISB y entra en `wfi` (warm reset). Ese patron es el descrito para MSM8937 (SBL1 AArch32, QSEE/TZ AArch64) y confirma que **el EL3 de pettyl es AArch64**; quien implementa `0x0200010f` es TZ, no SBL1.

## Confirmacion pendiente en el TZ de pettyl

- No hay `tz.img` local para desensamblar; no se ha ejecutado el SMC en el dispositivo.
- Evidencia fuerte de que TZ soporta el FID: es el contrato estandar de LK/CAF (`lk2nd`, `qhypstub`, `lkshim`) y coincide con el handoff documentado en IPQ5018 (mismo descriptor de 0x50 bytes).
- Pruebas no destructivas posibles:
  1. Sonda LKM en el kernel 3.18 (KenKernel o stock): `CONFIG_MSM_SCM=y`, `CONFIG_MODULES=y`, `CONFIG_MODVERSIONS=y` y sin firma obligatoria. El driver exporta `is_scm_armv8()`, `scm_is_call_available()`, `scm_get_version()`; no crea nodos en `/dev`, proc ni debugfs, asi que hace falta un modulo externo. Ojo: en ARM32 el driver no puede clasificar `SCM_ARMV8_64` (stub), pero puede consultar `IS_CALL_AVAIL`. Un resultado 0 para `(1, 0xf)` no es concluyente porque el servicio milestone puede no anunciarse.
  2. Extraer la particion `tz` con root y revisar su cabecera (ELF64/metadatos de SBL1 con modo 2).
  3. Prueba funcional con exp-5: checkpoints `PT49` en ramoops y captura de `console-ramoops` desde OrangeFox con `dump-pstore.zip` (ver `docs/PRUEBA-GATE-ARM64.md`).
- No invocar `0x0200010f` desde un LKM de Android: si TZ lo acepta, salta irreversiblemente a la direccion indicada.

## Simbolos clave de aboot

| Direccion | Simbolo | Funcion |
|---|---|---|
| `0x8f605914` | `get_ddr_start` | Inicio de RAM desde SMEM (`0x80000000`) |
| `0x8f626210` | `update_ker_tags_rdisk_addr` | Fija kernel/ramdisk/tags reales (`0x80080000`/`0x83600000`/`0x83400000`) |
| `0x8f627ec4` | `deploy_kernel` | Descomprime y copia kernel/ramdisk/DTB |
| `0x8f627c3c` | `boot_linux` | Actualiza DTB y salta a `scm_elexec_call` si `ARMd` |
| `0x8f611d04` | `scm_elexec_call` | SMC `0x0200010f` o legacy; fallo en `scm.c:1092` |
| `0x8f6118a4` | `is_scm_armv8_support` | Flag `0x8f74e848` |
| `0x8f611804` | `scm_init` | Consulta `0x02000601` |
| `0x8f701000` | `el1_system_param` | `+0x00` DTB, `+0x48` entrada del kernel |

## Simbolos clave de SBL1

| Direccion | Uso |
|---|---|
| `0x803c0d8` | `qsee_jump_func` |
| `0x220570` | `boot_switch_to_aarch64` (boot remapper + CP15 `c12,c0,2` + WFI) |
| `0x8007c48` | Trampolin a `0x220571` |
