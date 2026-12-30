# Investigacion de bases (Fase 1)

Fecha: 30/12/2026. Fuentes consultadas por API/raw de GitHub. Objetivo: elegir base Linux para portar a `pettyl` (Moto E5 Play Go, MSM8917/8937, ARM32 stock, Android 10 LineageOS 17.1) y habilitar Droidspaces completo.

## Resumen ejecutivo

Para MSM8917/8937 hay dos bases serias:

- **Linux 4.9.337** con arboles Moto activos y DTS que ya arrancan en hermanos Motorola MSM89x7 (jeter/aljeter, hannah, montana, nora MSM8917). No existe `pettyl` ni `james`.
- **Linux 4.19.325** con base Xiaomi activa (Mi-Thorium) y bring-up Moto reciente pero WIP (`Bomb-Projects/kernel_motorola_msm8937@4.19-WIP`, dic-2026, solo jeter/aljeter, sin arranque publicado).

**Decision:** base primaria **4.9.337** (menor riesgo de bring-up Moto, Droidspaces cubierto con backports oficiales); **4.19.325** como segunda etapa. Riesgo comun a validar primero: pettyl stock es arm32 y las bases son arm64 (validar que el bootloader arranca kernel arm64).

## Bases evaluadas

### 4.9.337 (base elegida)

- `Bomb-Projects/kernel_motorola_msm8937` rama `15.0`, commit `efbb9137035c7a368dc69f4b545fd1edf79faca8` (2025-03-30): 4.9.337 arm64, DTS `msm8917-hannah`, `msm8937-{hannah,jeter,montana}`, configs Moto, Android recientes; sin pettyl/james.
- `Team-NoobMaster69/kernel_motorola_msm8937@rebase`, commit `39892fd6aaf0bc76b1c894102c501fadf398be92` (2024-12-12): 4.9.337, apoyo.
- `Mi-Thorium/kernel_msm-4.9`: rama `mithorium/a13/wip/moto`, commit `aadc8487daf4b9ff9c99ad71170712ee19ad3234` (2023-08-05), configs Motorola; rama `mithorium/a14/master` `42a16894478f511f9f3b420e3dba6bdb0b1dd214` (4.9.337). Solo arm64 (`arch/arm` sin DTS msm8937).
- `Moto-Thorium/kernel_devicetree_motorola-msm8937` rama `dts/moto8937/stock/master`: DTS de hannah, jeter, montana y **nora** (`msm8917-nora-p0.dts`); sin pettyl/james.
- `project-jeter-upstream/android_kernel_motorola_msm8937_4.9`: ramas Android 10/11 (4.9.186/4.9.227/4.9.337), apoyo de compatibilidad con Android 10.
- `SunnyRaj84348/android_kernel_xiaomi_msm8917@lineage-17.1_4.9`: 4.9.241, rolex/riva, prueba de Android 10 sobre MSM8917 con 4.9.

### 4.19.325 (segunda etapa)

- `Mi-Thorium/kernel_msm-4.19` rama `mithorium/a13/master`, commit `b22b61aa0b3cce1df017905750e5399890234c10` (2026-10-09): 4.19.325 con merges CIP, activo para Xiaomi mi8937/mi439 (Android 13-15). Sin nada Motorola.
- Rama `motothorium/a13/master`, commit `5c65957e293047b7fb60a8fe23fa786283078a69` (2023-08-23, 4.19.288): serie Motorola (hannah, jeter, montana, nora; drivers MMI, WCNSS nv, tactil NT36XXX, carga). Sin pettyl/james; arm64.
- `Bomb-Projects/kernel_motorola_msm8937@4.19-WIP`, commit `cf5bd4f19dc8326daba8878605964fbbd04473ea` (2026-12-24): 4.19.325 sobre Mi-Thorium con DTS/drivers Moto para jeter/aljeter; sin nora/hannah/pettyl ni evidencia de arranque. Seguir de cerca.
- `SHAND-stuffs/kernel_techpack_motorola-msm8937@techpack/moto8937/4.19/master`: audio/camara Moto 4.19.
- `arter97-mirror/caf_msm-4.19` y `moto-common/android_kernel_motorola_msm-4.19`: solo consulta (sin soporte 89xx/Moto 8937 util).

### Descartadas como base Android

- `geckyn/kernel_msm8917-4.9` (WIP, "DO NOT USE"), `DireWolf-Project/Direwolf_msm8917-4.9` (obsoleto), `yaelahsem/neko_xiaomi_msm8937-4.9`.
- `msm89x7-mainline/linux` (mainline 7.1.3, postmarketOS/lk2nd): sin HAL/RIL/camara/blobs vendor para Android; `msm89x7-mainline/msm-4.9` es solo CAF de referencia.

## Droidspaces en 4.x y backports

Fuente: `ravindu644/Droidspaces-OSS` y `Droidspaces/droidspaces-backports`.

- **4.9 y 4.19** tienen cgroup v2 (desde 4.5), cgroup namespace (4.6) y `CONFIG_CGROUP_PIDS` (4.3); Droidspaces los considera gama "Solid" (4.4-4.19).
- En ambos hay que anadir al defconfig: `PID_NS`, `UTS_NS`, `IPC_NS`, `USER_NS`, `CGROUP_PIDS`, `MACVLAN`, `NF_TABLES`, NAT IPv6 (`IP6_NF_NAT`/`IP6_NF_TARGET_MASQUERADE`) y `SECCOMP_FILTER`; desactivar `ANDROID_PARANOID_NETWORK`; revisar `NETFILTER_XT_MATCH_OWNER` frente a QTAGUID.
- **No privilegiados:** requieren `CONFIG_USER_NS` + backport `userns_raw_socket` (parche 0016 en la serie 4.9; 0011 en 4.19). Sin el, networkd/iptables fallan dentro del contenedor no privilegiado.
- **systemd 258-262:** 4.9 necesita 16 parches (incluye `statx()` reducido propio y, si el probe dice `pidfd_open no`, antes `pidfd-backport-4.9`); 4.19 necesita 11 (statx y pidfd nativos). Probado por Droidspaces en Galaxy A01 4.9.227 con systemd 259/262.
- **New mount API (5.2):** no existe en 4.9 ni 4.19 y no se backporta; Droidspaces 7.2+ la emula por seccomp (`EPERM` a syscalls 428-433 + `LIBMOUNT_FORCE_MOUNT2=always`). Queda en amarillo en `droidspaces check`.
- **Bind mounts `:owner` (idmapped, 5.12):** no en 4.x; Droidspaces lo omite con aviso.
- **cgroup v2 en 4.9:** incompleto (cpu v2 desde 4.15, `cgroup.threads` 4.14, `nsdelegate` 4.13); Droidspaces recomienda `--force-cgroupv1` con systemd en 4.9 y anteriores. En 4.19 es bastante mas completo.
- Parches propios de Droidspaces non-GKI: `01.fix_kernel_panic_in_xt_qtaguid.patch` y `02.fix_restore cgroup file prefix handling` (cgroup v2; aplica en 4.x).

## Comparativa

| Criterio | 4.9.337 | 4.19.325 |
|---|---|---|
| Soporte Moto/MSM8917 | DTS y arboles Moto activos y arrancando hermanos (jeter/aljeter/hannah/montana/nora); sin pettyl | Bring-up Moto WIP dic-2026 (solo jeter/aljeter, sin arranque publicado); sin pettyl |
| Base SoC MSM8917 | Si (Xiaomi rolex/riva, Moto hannah/nora) | Si (Xiaomi mi8937) |
| Vida de la base | 4.9.337, EOL upstream (2022) | 4.19.325 + CIP (2026), activo |
| Droidspaces systemd 258+ | 16 parches + statx propio (+ pidfd si falta) | 11 parches, statx nativo |
| cgroup v2 | Parcial (aviso `--force-cgroupv1`) | Bastante completo |
| No privilegiados + CGROUP_PIDS | Si (0016 + USER_NS + CGROUP_PIDS) | Si (0011 + USER_NS + CGROUP_PIDS) |
| Arquitectura | arm64 (sin ruta arm32) | arm64 |

## Riesgos comunes

1. **arm64 vs arm32:** pettyl stock es arm32; las bases 4.9/4.19 son arm64. Los hermanos Moto MSM89x7 arrancan 4.9 arm64, por lo que es plausible, pero hay que validarlo con un flash temprano (gate de Fase 2).
2. **DTS y drivers Moto:** crear `pettyl` a partir de `nora`/`hannah` y portar panel DSI, tactil, carga, audio, camara, Wi-Fi/BT, sensores, huella, RIL.
3. **Modulos vendor y Android 10:** `MODVERSIONS` y ABI de blobs; drivers propietarios como `pronto_wlan` (compilar in-tree o adaptar).
4. **Empaquetado:** cabecera v0, cmdline, DTB QCDT, boot de 16 MiB.

## Recomendacion

1. Base primaria **4.9.337**: `Bomb-Projects/kernel_motorola_msm8937@15.0` (`efbb9137`) + apoyo de `Mi-Thorium/kernel_msm-4.9` y `Moto-Thorium/kernel_devicetree_motorola-msm8937`.
2. Segunda etapa **4.19.325**: seguir `Bomb-Projects@4.19-WIP` y `Mi-Thorium/kernel_msm-4.19`; migrar cuando el Moto 4.19 arranque.
3. Gate temprano obligatorio: comprobar arranque arm64 en el bootloader de pettyl antes del bring-up profundo.
