# Registro de decisiones (ADR)

## ADR-001: proyecto separado y experimental

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** el port a Linux 4.9/4.19 vive en el repositorio separado `Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental`, marcado como experimental. No se modifica `KenKernel` 3.18, `Moto-boot` (archivado), `VirtualAP` ni `pettyl-rom`, ni se reutilizan tags/releases existentes.
- **Motivo:** evitar riesgo sobre la RC3 ya probada en hardware y mantener el trabajo experimental aislado y claramente identificado.

## ADR-002: base primaria Linux 4.9.337; 4.19 como segunda etapa

- **Fecha:** 2026-12-30
- **Estado:** aceptada (sustituye a la version provisional que priorizaba 4.19)
- **Decision:** se arranca el port sobre **Linux 4.9.337** usando `Bomb-Projects/kernel_motorola_msm8937` rama `15.0` commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`, complementado con `Mi-Thorium/kernel_msm-4.9` (`mithorium/a13/wip/moto`, `aadc8487`) y `Moto-Thorium/kernel_devicetree_motorola-msm8937` (`dts/moto8937/stock/master`). Linux 4.19.325 se mantiene como segunda etapa (seguir `Bomb-Projects/kernel_motorola_msm8937@4.19-WIP`, `cf5bd4f1`, y `Mi-Thorium/kernel_msm-4.19@mithorium/a13/master`, `b22b61aa`).
- **Motivo:** el coste dominante es el bring-up Moto; 4.9 tiene arboles Moto que ya arrancan en hermanos MSM89x7 (incluido `nora` MSM8917) y Droidspaces funciona en 4.9 con los backports oficiales (cgroup v2, USER_NS, CGROUP_PIDS, no privilegiados, systemd 258-262 con 16 parches). El Moto 4.19 es un WIP de dic-2026 solo para jeter/aljeter y sin arranque publicado. 4.19 dara cgroup v2 mas completo y menos parches cuando madure.
- **Consecuencia:** la migracion a 4.19 sera mas sencilla porque los arboles 4.9 sirven de fuente de drivers/DTS/config.

## ADR-003: no publicar nada como estable desde este repo

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** cualquier imagen o kernel generado aqui sera experimental, con nombre y notas explicitas. Las builds de CI no sustituyen a `v1.0.0-ttl-rc3` ni a `KenKernel` 3.18.
- **Motivo:** port en desarrollo con riesgo de regresiones y bootloop.

## ADR-004: mantener el TTL fix y Magisk como requisitos

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** el kernel experimental debe conservar `CONFIG_NETFILTER_XT_TARGET_HL=y` (TTL fix de VirtualAP) y seguir siendo compatible con Magisk; Droidspaces se configura con `CONFIG_ANDROID_PARANOID_NETWORK=n`.
- **Motivo:** la RC3 actual ya ofrece esas funciones y el port no debe perderlas.

## ADR-005: gate temprano de arranque arm64

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** antes del bring-up profundo se validara con un build minimo si el bootloader de `pettyl` acepta y arranca un kernel arm64. Las bases 4.9/4.19 son arm64; el kernel stock de pettyl es arm32.
- **Motivo:** los hermanos Motorola MSM89x7 arrancan 4.9 arm64, por lo que es plausible, pero si el bootloader de pettyl lo rechazara habria que replantear la ruta (valorar backport de cgroup v2 a 3.18 o buscar base arm32). Los arboles 4.9/4.19 no tienen ruta arm32 mantenida.
