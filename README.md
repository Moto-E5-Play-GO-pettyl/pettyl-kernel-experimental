# pettyl-kernel-experimental

> **EXPERIMENTAL - no usar en produccion.** Proyecto separado de `KenKernel` y `KenMendez-boot` para portar un kernel Linux mas nuevo al **Motorola Moto E5 Play Go** (`pettyl`, MSM8917, Android 10 / LineageOS 17.1) y habilitar Droidspaces completo.

## Estado actual (30/12/2026)

- **Fase 0 completada:** la RC3 de `KenMendez-boot` (antes `Moto-boot`, `v1.0.0-ttl-rc3`) funciona en hardware real: kernel 3.18.71 + TTL fix de VirtualAP + soporte Droidspaces + Magisk v30.7. Droidspaces funciona en modo **Privilegiado**; `Unprivileged` no esta disponible porque Linux 3.18 no tiene cgroup v2.
- **Fase 1 completada:** investigacion de bases y decision registrada en [`docs/DECISIONES.md`](docs/DECISIONES.md):
  - **Base primaria: Linux 4.9.337** desde el arbol Moto (`Bomb-Projects/kernel_motorola_msm8937` rama `15.0`, commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`), complementado con `Mi-Thorium/kernel_msm-4.9` y las DTS de `Moto-Thorium/kernel_devicetree_motorola-msm8937`.
  - **Segunda etapa: Linux 4.19.325** (seguir `Bomb-Projects/kernel_motorola_msm8937@4.19-WIP` y `Mi-Thorium/kernel_msm-4.19`), cuando el Moto 4.19 este mas maduro.
  - **Primer gate obligatorio:** validar que el bootloader de `pettyl` arranca un kernel **arm64** (las bases 4.9/4.19 son arm64; el stock es arm32) antes de invertir en bring-up.
- **Fase 2 (en curso, build OK):** overlay de DTS/defconfig de `pettyl` en `overlay/`, parche de Makefile en `patches/`, herramientas en `tools/` y workflow [`.github/workflows/build-49.yml`](.github/workflows/build-49.yml). El [run 52852399474](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/52852399474) compilo sin errores `msm8917-pettyl-p0.dtb` y `Image.gz` (Linux 4.9.337 arm64, `-pettyl-exp`), y genero el artefacto `pettyl-4.9-exp-1` con `boot-pettyl-4.9-exp.img` (16 MiB, SHA-256 `f05b605edf7fb97c0f5d69087f73cb6766afbe005be98c324b9d93d99c4fbdd9`). **Pendiente el gate en hardware:** flashear y comprobar si el bootloader de `pettyl` arranca arm64.
- **Este repositorio todavia no publica release ni imagenes estables.** El artefacto de CI es solo para el gate arm64 y puede no arrancar.

Documentacion:

- [`docs/ESTADO.md`](docs/ESTADO.md)
- [`docs/PLAN.md`](docs/PLAN.md)
- [`docs/INVESTIGACION-BASES.md`](docs/INVESTIGACION-BASES.md)
- [`docs/INVENTARIO-PETTYL.md`](docs/INVENTARIO-PETTYL.md)
- [`docs/REQUISITOS-DROIDSPACES.md`](docs/REQUISITOS-DROIDSPACES.md)
- [`docs/DECISIONES.md`](docs/DECISIONES.md)

## Objetivo

Portar Linux 4.9.337 (con 4.19 como segunda etapa) al `pettyl` para conseguir:

- cgroup v2, `CONFIG_CGROUP_PIDS`, cgroup namespace y `CONFIG_USER_NS` -> Droidspaces con contenedores no privilegiados y `--pids-limit`.
- Backports oficiales de Droidspaces (`droidspaces-backports`): `userns_raw_socket` (red de contenedores no privilegiados) y serie de systemd 258+ (16 parches en 4.9; 11 en 4.19). La New mount API no se backporta: Droidspaces 7.2+ la emula por seccomp.
- Mantener el TTL fix de VirtualAP (`CONFIG_NETFILTER_XT_TARGET_HL=y`), Magisk y la funcionalidad de telefono (Wi-Fi, RIL, audio, camara, sensores, carga).

No se busca sustituir a `KenKernel` 3.18 ni a la RC3 actual: es un proyecto **experimental y paralelo**.

## Relacion con los proyectos actuales

- `KenKernel` (3.18.71): estable, no se toca desde aqui.
- `KenMendez-boot` (renombrado desde `Moto-boot`): conserva las releases RC1/RC2/RC3; no se reutilizan sus tags ni assets.
- `VirtualAP`: se mantiene el TTL fix (`CONFIG_NETFILTER_XT_TARGET_HL=y`).
- `pettyl-rom`: fuente del arbol de dispositivo y blobs de referencia; no se modifica.

Las pruebas de este port se publicaran como prereleases separadas y claramente marcadas como experimentales.

## Advertencia

Un kernel en port puede causar bootloop, perder llamadas, Wi-Fi, camara o datos. Antes de probar cualquier build experimental:

1. Conservar `boot-stock-original.img` y un backup de la particion `boot`.
2. Tener claro como volver a la RC3 o al stock por fastboot/recovery.
3. No usar el telefono como unico dispositivo si se depende de el.
