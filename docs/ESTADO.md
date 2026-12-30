# Estado del proyecto

Actualizado: 30/12/2026

## Resumen

| Fase | Estado | Notas |
|------|--------|-------|
| Fase 0: base 3.18 + RC3 | Completada | RC3 probada en hardware; Droidspaces en modo Privilegiado funciona |
| Fase 1: investigacion de bases | Completada | Elegida base 4.9.337; 4.19 como segunda etapa; ver `DECISIONES.md` |
| Fase 2: bring-up minimo | En curso (build OK) | DTB y kernel 4.9 arm64 compilados; pendiente gate de arranque arm64 en hardware |
| Fase 3: funcionalidad Android 10 + Droidspaces | Pendiente | |
| Fase 4: pruebas y prerelease experimental | Pendiente | |

## Fase 0 (referencia)

- Kernel actual estable: `KenKernel` 3.18.71 (`v1.0.3-KenKernel`).
- Release utilizable: `KenMendez-boot` (antes `Moto-boot`) `v1.0.0-ttl-rc3`, 22 assets.
- Imagen recomendada para probar Droidspaces: `boot-kenkernel-ttl-magisk30.7.img`.
- Confirmado en telefono: arranca, backend de Droidspaces se instala, kernel `3.18.71-KenKernel`.
- Limitacion confirmada en la app: `Unprivileged: Not available. This kernel has no cgroup v2.`
- Modo disponible: **Privilegiado** (con todas las opciones de Droidspaces para 3.18).

## Fase 1 (completada)

- Inventario de piezas de `pettyl`: `docs/INVENTARIO-PETTYL.md`.
- Requisitos de Droidspaces en 3.18/4.x y backports: `docs/REQUISITOS-DROIDSPACES.md`.
- Comparativa de bases candidatas: `docs/INVESTIGACION-BASES.md`.
- Decision de base: `docs/DECISIONES.md` (ADR-002 y ADR-005).

## Fase 2 (en curso)

Build inicial (run `52852399474`, commit `4921ee8`):

- Base fijada: `Bomb-Projects/kernel_motorola_msm8937` rama `15.0`, commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`.
- Overlay en `overlay/`: `msm8917-pettyl-p0.dts`, `msm8917-pettyl.dtsi`, `msm8917-pettyl-common.dtsi`, paneles TXD/HLT adaptados a `vddio_disp`/`vsp_disp`/`vsn_disp`, `batterydata-je30-atl.dtsi` y `pettyl_defconfig`.
- Config clave: `CONFIG_LOCALVERSION="-pettyl-exp"`, `CONFIG_MMI_DTB=y`, `CONFIG_ARCH_MSM8937=y` + `CONFIG_ARCH_MSM8917=y`, `CONFIG_PINCTRL_MSM8937=y` + `CONFIG_PINCTRL_MSM8917=y`, `CONFIG_NETFILTER_XT_TARGET_HL=y` y `# CONFIG_NETFILTER_XT_MATCH_OWNER is not set`. Sin backports de Droidspaces todavia.
- `msm8917-pettyl-p0.dtb`: 205795 bytes.
- `dt.img` QCDT v3: 210944 bytes (cabecera `0x800`, 6 entradas `0x33000`, msm-id 303/308/309 x subtype 0x8000/0x8100, variant `0x4a`, nombre `pettyl`), SHA-256 `342dc40d6862bd3c8c0b6dd12a7451c11cc31636aac6d871bed43aae5a81848f`.
- `Image.gz`: 13415779 bytes, SHA-256 `02d26df90c9687af690eabeae0e3de803d2e16d899a20b5203a04c8383769a71`.
- `boot-pettyl-4.9-exp.img`: 16 MiB, cabecera/ramdisk/cmdline stock, kernel y QCDT nuevos; SHA-256 `f05b605edf7fb97c0f5d69087f73cb6766afbe005be98c324b9d93d99c4fbdd9`.
- Artefacto CI: `pettyl-4.9-exp-1` en el run `52852399474` (no es release).
- Reproducible con `.github/workflows/build-49.yml` (`workflow_dispatch`).

Pendiente:

1. Gate temprano: flashear `boot-pettyl-4.9-exp.img` y comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64** (las bases 4.9/4.19 son arm64; el stock es arm32). Si el bootloader lo rechaza, replantear (valorar backport de cgroup v2 a 3.18 o ruta arm32).
2. Completar bring-up: logs (pantalla/earlycon/ramoops), almacenamiento, tactil `focaltech,fts` (`CONFIG_TOUCHSCREEN_FTS`), audio, Wi-Fi/RIL, carga, sensores.
3. Anadir fragmento Droidspaces 4.9 (`USER_NS`, `PID_NS`, `CGROUP_PIDS`, etc.) y backports oficiales; validar con `droidspaces check` en hardware.
