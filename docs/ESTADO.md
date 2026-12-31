# Estado del proyecto

Actualizado: 31/12/2026

## Resumen

| Fase | Estado | Notas |
|------|--------|-------|
| Fase 0: base 3.18 + RC3/RC4/RC5 | Completada (RC5 pendiente de prueba fisica de TUN/TAP) | RC3 y RC4 probadas en hardware; Droidspaces en modo Privilegiado funciona; RC5 corrige TUN/TAP con symlink |
| Fase 1: investigacion de bases | Completada | Elegida base 4.9.337; 4.19 como segunda etapa; ver `DECISIONES.md` |
| Fase 2: bring-up minimo | En curso (build exp-3 OK) | Kernel 4.9 arm64 con Droidspaces, touch y ramoops compilado; pendiente gate de arranque arm64 en hardware |
| Fase 3: funcionalidad Android 10 + Droidspaces | Pendiente | |
| Fase 4: pruebas y prerelease experimental | Pendiente | |

## Fase 0 (referencia)

- Kernel actual estable: `KenKernel` 3.18.71 (`v1.0.3-KenKernel`).
- Release de 3.18 en `KenMendez-boot` (antes `Moto-boot`): `v1.0.0-ttl-rc3` (probada en hardware), `v1.0.0-ttl-rc4` (corrige el panic al detener contenedores) y `v1.0.0-ttl-rc5` (22 assets, prerelease, corrige TUN/TAP con el symlink `/dev/net/tun -> ../tun`; pendiente de confirmacion en telefono).
- Imagen recomendada para probar Droidspaces en 3.18: `boot-kenkernel-ttl-magisk30.7.img` de la RC5.
- Confirmado en telefono: arranca, backend de Droidspaces se instala, kernel `3.18.71-KenKernel`.
- Limitacion confirmada en la app: `Unprivileged: Not available. This kernel has no cgroup v2.`
- Modo disponible: **Privilegiado** (con todas las opciones de Droidspaces para 3.18).

## Fase 1 (completada)

- Inventario de piezas de `pettyl`: `docs/INVENTARIO-PETTYL.md`.
- Requisitos de Droidspaces en 3.18/4.x y backports: `docs/REQUISITOS-DROIDSPACES.md`.
- Comparativa de bases candidatas: `docs/INVESTIGACION-BASES.md`.
- Decision de base: `docs/DECISIONES.md` (ADR-002 y ADR-005).

## Fase 2 (en curso)

### Build inicial exp-1 (run `52852399474`, commit `4921ee8`)

- Base fijada: `Bomb-Projects/kernel_motorola_msm8937` rama `15.0`, commit `efbb9137035c7a368dc69f4b545fd1edf79faca8`.
- Overlay en `overlay/`: `msm8917-pettyl-p0.dts`, `msm8917-pettyl.dtsi`, `msm8917-pettyl-common.dtsi`, paneles TXD/HLT adaptados a `vddio_disp`/`vsp_disp`/`vsn_disp`, `batterydata-je30-atl.dtsi` y `pettyl_defconfig`.
- `msm8917-pettyl-p0.dtb`: 205795 bytes; `dt.img` QCDT v3: 210944 bytes; `Image.gz`: 13415779 bytes; `boot-pettyl-4.9-exp.img` (16 MiB) SHA-256 `f05b605edf7fb97c0f5d69087f73cb6766afbe005be98c324b9d93d99c4fbdd9`.
- Limitaciones de exp-1: `CONFIG_ANDROID_PARANOID_NETWORK=y`, sin opciones Droidspaces (PID_NS, SYSVIPC, POSIX_MQUEUE, CGROUP_PIDS, CGROUP_DEVICE, CGROUP_NET_PRIO, CFS_BANDWIDTH, DEVTMPFS, VETH, NF_TABLES, MACVLAN, IPv6 NAT, ADDRTYPE, IP_SET), sin touch ft5x06 y ramoops con propiedades `android,ramoops-*` que el driver de 4.9 no entiende.

### Build exp-3 (run `52915044088`, commit `0051eb8`)

- Fragmentos Kconfig aplicados y validados por CI contra el `.config` resuelto:
  - `fragments/droidspaces.fragment`: 90 claves (obligatorias MUST, recomendadas y firewall/TTL). Incluye `ANDROID_PARANOID_NETWORK=n`, `USER_NS=y`, `PID_NS=y`, `UTS_NS=y`, `IPC_NS=y`, `SYSVIPC=y`, `POSIX_MQUEUE=y`, `CGROUP_DEVICE=y`, `CGROUP_PIDS=y`, `CGROUP_NET_PRIO=y`, `CFS_BANDWIDTH=y`, `DEVTMPFS=y`, `VETH=y`, `NF_TABLES=y`, `MACVLAN=y`, NAT IPv6 y `NETFILTER_XT_TARGET_HL=y`.
  - `fragments/pettyl-bringup.fragment`: 3 claves (`TOUCHSCREEN_FT5X06`, `SERIAL_MSM`, `SERIAL_MSM_CONSOLE`).
- Notas de Kconfig 4.9: no existe `CONFIG_DEVPTS_MULTIPLE_INSTANCES` (newinstance de devpts es incondicional desde 4.7); no existe `CONFIG_NETFILTER_XT_TARGET_MASQUERADE` (se usan `IP_NF_TARGET_MASQUERADE` e `IP6_NF_TARGET_MASQUERADE`); el netlink de conntrack es `NF_CT_NETLINK`; no existe `FW_LOADER_COMPRESS`; `NETFILTER_XT_MATCH_OWNER` queda desactivado.
- Touch: nodo `focaltech@38` con `compatible = "focaltech,5x06"` en `msm8917-pettyl-common.dtsi` (reguladores `pm8937_l10` y `pm8937_l5`, pines 64/65), enlazado a `ft5x06_ts.c`.
- Logs: se quita `ramoops-annotate-size` del nodo reservado y se reescribe el nodo `ramoops` de `soc` con `reg` y propiedades estandar (`record-size`, `console-size`, `pmsg-size`) para que lo entienda `fs/pstore/ram.c` de 4.9. La zona `0xae000000` y el offset de consola coinciden con 3.18, por lo que la RC5/stock puede leer `/sys/fs/pstore/console-ramoops*` tras un intento de arranque de 4.9.
- `msm8917-pettyl-p0.dtb`: 207026 bytes; `dt.img` SHA-256 `f8f1d225a84cb9b3b77d3f72c5111688301a63fc31e293e507cf4fdff11e9b0d`.
- `Image.gz`: 13595627 bytes, SHA-256 `b2f3bfb686149db32342cbb52dc9ee5355382ad1b62d8879ffe1c6a33743b8ee` (crece ~180 KB respecto a exp-1; quedan ~1.8 MB libres en la boot.img de 16 MiB).
- `boot-pettyl-4.9-exp.img`: 16 MiB, cabecera/ramdisk/cmdline stock, kernel 4.9 y QCDT nuevos; SHA-256 `e13d35c4f27b30d75fc29e3ce6290bb64153e1bd7fa44c5a0b75a5df76c32083`.
- Artefacto CI: `pettyl-4.9-exp-3` en el run `52915044088` (no es release). El `SHA256SUMS` de exp-3 incluye una linea de `Image.gz` que no se subio al artefacto; el workflow ya se corrigio para copiar `Image.gz` a `dist/` en los proximos builds.
- Reproducible con `.github/workflows/build-49.yml` (`workflow_dispatch`).

Pendiente:

1. Gate temprano: flashear `boot-pettyl-4.9-exp.img` y comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64** (las bases 4.9/4.19 son arm64; el stock es arm32). Pasos detallados en `docs/PRUEBA-GATE-ARM64.md`. Si el bootloader lo rechaza, replantear (valorar backport de cgroup v2 a 3.18 o ruta arm32).
2. Completar bring-up: logs (pantalla/earlycon/pstore), almacenamiento, audio, Wi-Fi/RIL, carga, sensores y verificar touch/display en hardware.
3. Backports oficiales de Droidspaces (`userns_raw_socket`, systemd 258+) y validar con `droidspaces check` en hardware cuando el gate arm64 pase.
