# Estado del proyecto

Actualizado: 30/12/2026

## Resumen

| Fase | Estado | Notas |
|------|--------|-------|
| Fase 0: base 3.18 + RC3 | Completada | RC3 probada en hardware; Droidspaces en modo Privilegiado funciona |
| Fase 1: investigacion de bases | Completada | Elegida base 4.9.337; 4.19 como segunda etapa; ver `DECISIONES.md` |
| Fase 2: bring-up minimo | Siguiente | Primero validar arranque arm64 en el bootloader de pettyl |
| Fase 3: funcionalidad Android 10 + Droidspaces | Pendiente | |
| Fase 4: pruebas y prerelease experimental | Pendiente | |

## Fase 0 (referencia)

- Kernel actual estable: `KenKernel` 3.18.71 (`v1.0.3-KenKernel`).
- Release utilizable: `Moto-boot` `v1.0.0-ttl-rc3`, 22 assets.
- Imagen recomendada para probar Droidspaces: `boot-kenkernel-ttl-magisk30.7.img`.
- Confirmado en telefono: arranca, backend de Droidspaces se instala, kernel `3.18.71-KenKernel`.
- Limitacion confirmada en la app: `Unprivileged: Not available. This kernel has no cgroup v2.`
- Modo disponible: **Privilegiado** (con todas las opciones de Droidspaces para 3.18).

## Fase 1 (completada)

- Inventario de piezas de `pettyl`: `docs/INVENTARIO-PETTYL.md`.
- Requisitos de Droidspaces en 3.18/4.x y backports: `docs/REQUISITOS-DROIDSPACES.md`.
- Comparativa de bases candidatas: `docs/INVESTIGACION-BASES.md`.
- Decision de base: `docs/DECISIONES.md` (ADR-002 y ADR-005).

## Fase 2 (siguiente)

1. Gate temprano: comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64** (las bases 4.9/4.19 son arm64; el stock es arm32). Si el bootloader lo rechaza, replantear (valorar backport de cgroup v2 a 3.18 o ruta arm32).
2. Preparar rama experimental con la base 4.9.337 (`Bomb-Projects/kernel_motorola_msm8937@15.0`, `efbb9137`) y fuentes de apoyo (`Mi-Thorium/kernel_msm-4.9`, `Moto-Thorium/kernel_devicetree_motorola-msm8937`).
3. Crear DTS y defconfig de `pettyl` tomando `nora`/`hannah` (MSM8917) como modelo; portar las piezas del inventario por prioridad.
4. Adaptar `repack_boot.py`/empaquetado 16 MiB (cabecera v0, cmdline, DTB) y publicar solo artefactos experimentales.
5. Anadir fragmento Droidspaces 4.9 (`USER_NS`, `PID_NS`, `CGROUP_PIDS`, etc.) y backports oficiales; validar con `droidspaces check` en hardware.
