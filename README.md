# pettyl-kernel-experimental

> **EXPERIMENTAL - no usar en produccion.** Proyecto separado de `KenKernel` y `Moto-boot` para portar un kernel Linux mas nuevo al **Motorola Moto E5 Play Go** (`pettyl`, MSM8917, ARM32, Android 10 / LineageOS 17.1) y habilitar Droidspaces completo.

## Estado actual

- **Fase 0 completada:** la RC3 de `Moto-boot` (`v1.0.0-ttl-rc3`) funciona en hardware real: kernel 3.18.71 + TTL fix de VirtualAP + soporte Droidspaces + Magisk v30.7. Droidspaces funciona en modo **Privilegiado**; `Unprivileged` no esta disponible porque Linux 3.18 no tiene cgroup v2.
- **Fase 1 en curso:** investigacion de bases Linux 4.19/4.9 para `pettyl` y de los requisitos de Droidspaces en kernels 4.x.
- **Este repositorio todavia no publica imagenes ni kernels utilizables.** Aqui solo se documenta y prepara el port experimental.

## Objetivo

Portar una base Linux **4.19** (a evaluar tambien 4.9 como paso intermedio) al `pettyl` para conseguir, como minimo:

- cgroup v2 y controlador de PIDs (`CONFIG_CGROUP_PIDS`), con lo que Droidspaces podria habilitar contenedores no privilegiados y `--pids-limit`.
- Backports de Droidspaces para red de contenedores no privilegiados en 4.x (`userns_raw_socket`) y para systemd 258+ si se desea.
- Mantener el TTL fix de VirtualAP, el soporte Magisk y la funcionalidad de telefono (Wi-Fi, RTL, audio, camara, sensores, carga).

No se busca sustituir a `KenKernel` 3.18 ni a la RC3 actual: este es un proyecto **experimental y paralelo**.

## Relacion con los proyectos actuales

- `KenKernel` (3.18.71): estable, no se toca desde aqui.
- `Moto-boot` (archivado): conserva las releases RC1/RC2/RC3; no se reutilizan sus tags ni assets.
- `VirtualAP`: se mantiene el TTL fix (`CONFIG_NETFILTER_XT_TARGET_HL=y`).
- `pettyl-rom`: fuente del arbol de dispositivo y blobs de referencia; no se modifica.

Las pruebas de este port se publicarian como prereleases separadas y claramente marcadas como experimentales.

## Estructura prevista

- `docs/ESTADO.md`: estado y siguiente paso.
- `docs/PLAN.md`: fases, hitos y criterios de aceptacion.
- `docs/INVESTIGACION-BASES.md`: comparativa de bases candidatas (se completa en Fase 1).
- `docs/INVENTARIO-PETTYL.md`: piezas especificas del dispositivo a portar.
- `docs/REQUISITOS-DROIDSPACES.md`: requisitos de kernel para Droidspaces en 4.x.
- `docs/DECISIONES.md`: registro de decisiones tecnicas.
- Cuando se elija la base: `patches/`, `config/`, `scripts/` y `.github/workflows/` para construir y probar en CI.

## Advertencia

Un kernel en port puede causar bootloop, perder llamadas, Wi-Fi, camara o datos. Antes de probar cualquier build experimental:

1. Conservar `boot-stock-original.img` y un backup de la particion `boot`.
2. Tener claro como volver a la RC3 o al stock por fastboot/recovery.
3. No usar el telefono como unico dispositivo si se depende de el.

## Hoja de ruta

Ver [`docs/PLAN.md`](docs/PLAN.md) y [`docs/ESTADO.md`](docs/ESTADO.md).
