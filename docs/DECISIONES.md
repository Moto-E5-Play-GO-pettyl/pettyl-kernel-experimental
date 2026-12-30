# Registro de decisiones (ADR)

## ADR-001: proyecto separado y experimental

- **Fecha:** 2026-12-30
- **Estado:** aceptada
- **Decision:** el port a Linux 4.19 (o base alternativa) vive en el repositorio separado `Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental`, marcado como experimental. No se modifica `KenKernel` 3.18, `Moto-boot` (archivado), `VirtualAP` ni `pettyl-rom`, ni se reutilizan tags/releases existentes.
- **Motivo:** evitar riesgo sobre la RC3 ya probada en hardware y mantener el trabajo experimental aislado y claramente identificado.

## ADR-002: objetivo principal Linux 4.19

- **Fecha:** 2026-12-30
- **Estado:** provisional (pendiente de Fase 1)
- **Decision:** se evalua Linux 4.19 como base principal por tener cgroup v2, `CONFIG_CGROUP_PIDS` y cgroup namespace, y por ser una base considerada solida por Droidspaces. Se evalua Linux 4.9 como alternativa o paso intermedio.
- **Motivo:** 3.18 no puede habilitar cgroup v2 (llego en 4.5); 5.4 no tiene base Android/MSM8917 realista; mainline msm89x7 no sirve para Android con RIL/camara/vendor blobs.
- **Pendiente:** informe de investigacion de bases y decision final con commit concreto.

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
