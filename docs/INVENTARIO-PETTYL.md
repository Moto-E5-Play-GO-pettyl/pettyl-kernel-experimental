# Inventario de `pettyl` para el port experimental

Fuente: investigaci?n Fase 1 (30/12/2026) sobre `Moto-E5-Play-GO-pettyl` en GitHub, `KenKernel`, `Moto-boot`, `pettyl-rom` (rama `lineage-17.1`) y el kernel stock de `pettyl`.

## 1. Plataforma y empaquetado

- SoC/ABI: familia MSM8917/8937, ARM32 (`TARGET_ARCH=arm`, `armv8-a`, `cortex-a53`), GPU Adreno 505. `BoardConfig.mk` declara `TARGET_BOARD_PLATFORM := msm8937`; defconfig y DTS usan `msm8917`.
- Android 10 / LineageOS 17.1, Android Go (1 GB), No-SAR, Treble/VNDK `current`, `TARGET_FORCE_PREBUILT_KERNEL=true`.
- Boot: cabecera v0, p?gina 2048, `kernel_addr=0x80000000`, `ramdisk_addr=0x01000000`, `tags_addr=0x000000100`, `kernel_offset=0x00008000`, partici?n `boot` de 16 MiB.
- Cmdline stock: `console=ttyHSL0,115200,n8 androidboot.console=ttyHSL0 androidboot.hardware=qcom user_debug=30 msm_rtb.filter=0x237 ehci-hcd.park=3 androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 earlycon=msm_hsl_uart,0x78B0000 vmalloc=400M`.
- Prebuilts en `pettyl-rom/pettyl/prebuilts/`: `kernel` (9.197.280 B) y `dt.img` (219.136 B, id?ntico a `KenKernel/kenkernel/prebuilt/dt.img`, SHA-256 `c4b731fe?`). `dt.img` es QCDT stock con el DTB de `msm8917-pettyl-p0` en offset `0x800`; `dtbTool` no est? en el ?rbol.
- Compilaci?n 3.18: `ARCH=arm`, AOSP GCC 4.8 `arm-eabi-` (obligatorio para arrancar), `KBUILD_BUILD_TIMESTAMP="Sat Dec 26 12:00:00 UTC 2026"`, `KBUILD_BUILD_USER=kenkernel`, `KBUILD_BUILD_HOST=github-actions`, `KBUILD_BUILD_VERSION=1`. Salida `out/arch/arm/boot/zImage`; AnyKernel3 empaqueta `Image` crudo + `dt.img`.
- Repack: `moto-boot/tools/repack_boot.py` conserva cabecera (solo `kernel_size`), cmdline, ramdisk y DTB; rellena con `0xFF` hasta 16 MiB. Magisk v30.7 con `patch_magisk.py` + `magiskboot` + `qemu-arm-static`.
- Fstab: `/system` y `/vendor` ext4 en `first_stage_mount` v?a `/dev/block/platform/soc/7824900.sdhci/by-name/?`; `/data` f2fs con `inline_xattr,inline_data,quota,encryptable=/dev/block/bootdevice/by-name/metadata`; `/firmware`, `/dsp`, `/cache` ext4.

## 2. Piezas espec?ficas a portar

| ?rea | Archivo / fuente | Detalle | Riesgo |
|---|---|---|---|
| DTS de placa | `arch/arm/boot/dts/qcom/msm8917-pettyl*.dts*`, `msm8917-moto-common.dtsi`, `msm8917-moto-pinctrl.dtsi`, `msm8917-pettyl-common.dtsi`, `msm8917-camera-sensor-mot-pettyl.dtsi`, `msm8917-moto-common-fps.dtsi` | `board-id <0x4a 0x8100>/<0x4a 0x8000>`; `qcom,msm8917-pettyl`, `qcom,msm8917-moto`; utags, `mmi,fps`, leds-atc, gpio-keys, sys-temp | Alto: bindings Motorola/QCOM fuera de est?ndar |
| Pantalla/MDSS | `dsi-panel-mot-{txd,hlt}-534-qhd-video*.dtsi`, `msm8917-mdss.dtsi`, `drivers/video/msm/mdss/` | Paneles DSI 480x960 video (`mipi_mot_video_txd_qhd_534`, `mipi_mot_video_hlt_qhd_534`), TE, DBA/ADV7533, WLED | Alto |
| T?ctil | `drivers/input/touchscreen/mstar/`, `ft5x06_ts.c` | MStar `mstar,msg2856a` (reset GPIO64, IRQ65) y FocalTech `focaltech,5x06` (`CONFIG_TOUCHSCREEN_ILITEK` en defconfig) | Medio-alto |
| Huella | `msm8917-moto-common-fps.dtsi`, `msm8917-pettyl-common.dtsi` | Egistec `egistec,et320` + `fp_id`; GPIO IRQ/RST/LDO; `CONFIG_INPUT_EGISTEC_5XX` en `ext_config/mot8937-pettyl.config` | Medio-alto |
| Sensores/SAR | `drivers/sensors/sensors_ssc.c`, `drivers/misc/moto-sensorhub/`, `stml0xx/` | `CONFIG_SENSORS_SSC=y`; Abov `abov,abov_sar` (`abova96t316@20`), `sx9310` | Medio |
| C?mara | `msm8917-camera-sensor-mot-pettyl.dtsi`, `drivers/media/platform/msm/` | 4 c?maras/eeproms, CCI master 0, ?ngulos 90/270, `pm8917_l6/l22`; `MSMB_CAMERA`, ISPIF_V2, CPP/CCI/FD, `MOT_CAMERA_ALT_CLOCKS` | Muy alto |
| Audio | `msm8917-audio.dtsi`, `drivers/soc/qcom/qdsp6v2/` | QDSP6V2, WCD9335, TAS2560 (`ti,tas2560`, MI2S5), WSA881X | Alto |
| M?dem/RIL | `drivers/soc/qcom/`, `drivers/net/` | PIL MSS QDSP6V5, GLINK, SMD, SMEM, SMP2P, RPM, IPA/BAM/RmNet, DIAG; firmware en `/vendor/firmware` | Muy alto |
| Wi-Fi/BT | `CONFIG_WLAN`, `WCNSS_CORE`, `WCNSS_CORE_PRONTO`, `CNSS_CRYPTO`; `drivers/net/wireless/` | Pronto + `pronto_wlan.ko` propietario (no est? en el repo); compat CRC en `kernel/module.c`; cfg80211 `wifi_profile` | Alto |
| GPU/ION | `CONFIG_MSM_KGSL`, `MSM_IOMMU`, `ION_MSM`; firmware `a530*` en vendor | Adreno 505 + IOMMUv1 | Alto |
| Carga/PMIC | `CONFIG_QPNP_SMBCHARGER_MMI_LITE`, `QPNP_FG`, `QPNP_LINEAR_CHARGER`, `REGULATOR_QPNP*` | Bater?a, reguladores SPM/RPM/FAN53555/CPR, h?ptica, WLED/flash, BCL | Medio-alto |
| Almacenamiento/Seguridad | `drivers/mmc/host/`, `fs/f2fs/`, `CONFIG_DM_CRYPT`, `QSEECOM`, `SECURITY_SELINUX`, `ANDROID_BINDER_IPC_32BIT` | SDHCI MSM + ICE, F2FS con `F2FS_RESERVED_SPACE` y fix `add_free_nid`, FBE/metadata, binder 32-bit, MODVERSIONS estricto | Medio-alto |
| Droidspaces/TTL | `moto-boot/tools/droidspaces.fragment`, `0001-xt_qtaguid-avoid-dev_get_stats.patch` | Namespaces, cgroups, red, `ANDROID_PARANOID_NETWORK=n`; en 4.19 cgroup v2 es nativo | Medio |

## 3. Delta 3.18 stock vs KenKernel

- Stock: `LOCALVERSION="-perf"`, `LOCALVERSION_AUTO=y`, sin `NETFILTER_XT_TARGET_HL`, sin `KENKERNEL_LIVE`; `pronto_wlan` usa compat CRC en `kernel/module.c`.
- KenKernel: `LOCALVERSION="-KenKernel"`, `LOCALVERSION_AUTO` off, `NETFILTER_XT_TARGET_HL=y`, `KENKERNEL_LIVE=y`, F2FS sincronizado con LineageOS legacy + fix `add_free_nid`, m?dulo `drivers/misc/kenkernel_live.c` (`/sys/kernel/kenkernel/{version,release,selinux_mode,wifi_profile}`), perfil Wi-Fi cfg80211, CI GCC 4.8, AnyKernel con `Image` crudo + MagiskBoot v30.7.
- La variante `stock-ttl` del workflow parte de la config extra?da del boot stock y a?ade `HL=y`, `LOCALVERSION="-stock-ttl"`, `LOCALVERSION_AUTO` off, `KENKERNEL_LIVE` off y el fragmento Droidspaces (que desactiva `ANDROID_PARANOID_NETWORK`; en la defconfig base est? en `y`).
- `NETFILTER_XT_MATCH_OWNER` debe quedar desactivado (conflicto con `QTAGUID`).

## 4. Riesgos cr?ticos

1. Stack propietario QCOM/Motorola (c?mara, MDSS, KGSL, IPA, PIL, WCNSS, audio) muy ligado a 3.18; una base mainline no sirve para Android 10. Se necesita base CAF/MSM8917 4.19 o 4.9 con parches y blobs compatibles.
2. Blobs y ABI: `/vendor/firmware` y HALs esperan interfaces 3.18 (ION, KGSL, MDSS, qseecom, UAPI de PIL/RmNet); cualquier cambio rompe userspace sin recompilar HALs.
3. Wi-Fi: `pronto_wlan.ko` no est? en el repo y se compila contra 3.18; habr? que portar el driver o adaptar el m?dulo. Sin `.ko` propios en `proprietary-files.txt`: todo debe ir `=y`.
4. Empaquetado: cabecera v0, `dt.img` QCDT, `dtbTool` ausente y partici?n de 16 MiB; `repack_boot.py` y el workflow de `moto-boot` est?n inactivos (ruta `.github/workflows/` incorrecta) y usan `gh release upload --clobber`; no reutilizar tags `v1.0.0-ttl-rc1/rc2/rc3` ni releases publicadas.
5. Droidspaces en 4.19: `Unprivileged` exige cgroup v2 + userns + backport de raw sockets (`droidspaces-backports`); systemd 258+ requiere backports; `ANDROID_PARANOID_NETWORK=n` tiene implicaci?n de seguridad; el parche `xt_qtaguid` habr? que revisarlo.
6. Build: no asumir GCC 4.8 obligatorio en 4.19; mantener el timestamp y el banner sin `+`; no publicar como estable desde el repo experimental.

## 5. Checklist priorizada

1. **P0** Elegir base 4.19 (o 4.9) con commit concreto y registrar decisi?n en `docs/DECISIONES.md`; comprobar dtc/QCDT y soporte de `board-id`.
2. **P0** Bring-up m?nimo: UART, pinctrl, relojes RPM/SPMI, reguladores, SDHCI y arranque hasta `init` con DTB propio o stock.
3. **P0** Validar empaquetado y rollback: cabecera v0, cmdline, DTB p0, imagen de 16 MiB, `fastboot boot` y vuelta a RC3/stock.
4. **P0** Extraer config stock del `boot.img` y crear defconfig 4.19 base; conservar `ANDROID_BINDER_IPC_32BIT`, `MODVERSIONS`, `IKCONFIG`, `F2FS_RESERVED_SPACE`, `XT_TARGET_HL` y gobierno `performance`.
5. **P1** Pantalla MDSS/DSI TXD/HLT, t?ctil MStar/FocalTech y almacenamiento (`first_stage_mount`, F2FS, `dm-crypt`/metadata).
6. **P1** PMIC/carga (`SMBCHARGER_MMI_LITE`, FG, reguladores), h?ptica, t?rmica y USB/OTG/ADB.
7. **P2** Sensores (SSC/moto-sensorhub, SAR Abov), huella Egistec `et320`, audio QDSP6V2/WCD9335/TAS2560/WSA881X.
8. **P2** M?dem/RIL (PIL/GLINK/SMD/SMP2P/IPA/RmNet/DIAG) y Wi-Fi/BT WCNSS/Pronto; despu?s c?mara, GPU/Adreno 505 e IOMMU.
9. **P3** Droidspaces 4.19: cgroup v2, `CGROUP_PIDS`, cgroupns, userns y backport raw-socket; desactivar `ANDROID_PARANOID_NETWORK`; adaptar parche `xt_qtaguid`; `droidspaces check`.
10. **P3** CI reproducible con SHAs fijados, pruebas en tel?fono f?sico, documentar instalaci?n/rollback y publicar solo como experimental.
