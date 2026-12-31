# Requisitos de Droidspaces en el kernel

Fuente: `ravindu644/Droidspaces-OSS`, `Documentation/Kernel-Configuration.md` y `src/cli/check.c` (consultado 2026-12-30; version estable v7.6.0).

## Que necesita Droidspaces en non-GKI (3.18 a 4.19)

### Obligatorias (MUST)

- `CONFIG_SYSCTL=y`
- `CONFIG_SYSVIPC=y`
- `CONFIG_POSIX_MQUEUE=y`
- `CONFIG_NAMESPACES=y`
- `CONFIG_PID_NS=y`
- `CONFIG_UTS_NS=y`
- `CONFIG_IPC_NS=y`
- `CONFIG_SECCOMP=y`
- `CONFIG_SECCOMP_FILTER=y`
- `CONFIG_CGROUPS=y`
- `CONFIG_CGROUP_DEVICE=y`
- `CONFIG_CGROUP_SCHED=y`
- `CONFIG_FAIR_GROUP_SCHED=y`
- `CONFIG_CGROUP_FREEZER=y`
- `CONFIG_CGROUP_NET_PRIO=y`
- `CONFIG_DEVTMPFS=y`
- `CONFIG_NET_NS=y`
- `CONFIG_VETH=y`
- `CONFIG_BRIDGE=y`
- `CONFIG_NETFILTER=y`
- `CONFIG_BRIDGE_NETFILTER=y`
- `CONFIG_NETFILTER_ADVANCED=y`
- `CONFIG_NF_CONNTRACK=y`
- `CONFIG_IP_NF_IPTABLES=y`
- `CONFIG_IP_NF_FILTER=y`
- `CONFIG_NF_NAT=y`
- `CONFIG_NF_TABLES=y`
- `CONFIG_IP_NF_TARGET_MASQUERADE=y`
- `CONFIG_NETFILTER_XT_TARGET_MASQUERADE=y` (en 4.19 comprobar si existe; en 3.18 no y se usa `IP_NF_TARGET_MASQUERADE`)
- `CONFIG_NETFILTER_XT_TARGET_TCPMSS=y`
- `CONFIG_NETFILTER_XT_MATCH_ADDRTYPE=y`
- `CONFIG_NF_CONNTRACK_NETLINK=y` (en 3.18 es `NF_CT_NETLINK`)
- `CONFIG_NF_NAT_REDIRECT=y` (en 3.18 es `NETFILTER_XT_TARGET_REDIRECT`)
- `CONFIG_IP_ADVANCED_ROUTER=y`
- `CONFIG_IP_MULTIPLE_TABLES=y`
- Opciones separadas en kernels antiguos: `CONFIG_NF_CONNTRACK_IPV4=y`, `CONFIG_NF_NAT_IPV4=y`, `CONFIG_IP_NF_NAT=y`
- `CONFIG_ANDROID_PARANOID_NETWORK=n` (obligatorio para que los contenedores tengan red; implica nota de seguridad)
- `CONFIG_USER_NS=y` (contenedores no privilegiados, Allow Sandboxing y Docker)

### Recomendadas / opcionales

- Memoria, swap, CPU y limites: `CONFIG_MEMCG=y`, `CONFIG_MEMCG_SWAP=y`, `CONFIG_MEMCG_SWAP_ENABLED=y` (o `swapaccount=1` antes de 5.8), `CONFIG_CFS_BANDWIDTH=y`, `CONFIG_CGROUP_PIDS=y`, `CONFIG_CPUSETS=y`, `CONFIG_CGROUP_CPUACCT=y`
- `CONFIG_OVERLAY_FS=y` (modo volatile)
- `CONFIG_TMPFS_POSIX_ACL=y`, `CONFIG_TMPFS_XATTR=y`
- `CONFIG_FW_LOADER=y`, `CONFIG_FW_LOADER_USER_HELPER=y`, `CONFIG_FW_LOADER_COMPRESS=y`
- Red IPv6 NAT: `CONFIG_IPV6=y`, `CONFIG_IPV6_MULTIPLE_TABLES=y`, `CONFIG_IP6_NF_IPTABLES=y`, `CONFIG_IP6_NF_FILTER=y`, `CONFIG_IP6_NF_MANGLE=y`, `CONFIG_IP6_NF_NAT=y`, `CONFIG_IP6_NF_TARGET_MASQUERADE=y`, `CONFIG_NF_CONNTRACK_IPV6=y`, `CONFIG_NF_NAT_IPV6=y`
- `CONFIG_MACVLAN=y` (modo macvlan)
- `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_EXT4_FS=y`, `CONFIG_FUSE_FS=y`, `CONFIG_TUN=y`, `CONFIG_SWAP=y`

### Firewall opcional (UFW/Fail2Ban)

`CONFIG_NETFILTER_XT_MATCH_COMMENT`, `STATE`, `CONNTRACK`, `MULTIPORT`, `HL`, `RECENT`, `LIMIT`, `HASHLIMIT`, `OWNER`, `PKTTYPE`, `MARK`; `CONFIG_IP_NF_TARGET_REJECT`, `CONFIG_IP6_NF_TARGET_REJECT`, `CONFIG_NETFILTER_XT_TARGET_LOG`, `CONFIG_IP_NF_TARGET_ULOG`, `CONFIG_NETFILTER_XT_TARGET_MARK`, `CONFIG_IP_SET`, `CONFIG_IP_SET_HASH_IP`, `CONFIG_IP_SET_HASH_NET`, `CONFIG_NETFILTER_XT_SET`, `CONFIG_NETFILTER_NETLINK_QUEUE`, `CONFIG_NETFILTER_NETLINK_LOG`, `CONFIG_NETFILTER_XT_TARGET_NFLOG`.

Nota: `CONFIG_NETFILTER_XT_MATCH_OWNER=y` no puede convivir con `CONFIG_NETFILTER_XT_MATCH_QTAGUID=y` (Android). En el kernel actual se mantiene OWNER desactivado y QTAGUID activo.

## Parches non-GKI de Droidspaces

1. `01.fix_kernel_panic_in_xt_qtaguid.patch`: evita panic en `iface_stat_fmt_proc_show()` al usar `dev_get_stats()` sobre interfaces inactivas (por ejemplo `veth` de contenedores). En 3.18 se adapto el contexto; en 4.19 habra que comprobar si aplica tal cual o requiere adaptacion.
2. `02.fix_restore cgroup file prefix handling.patch`: solo aplica en arboles con cgroup v2 (`kernel/cgroup/cgroup.c`). En 3.18 no aplica; en 4.19 comprobar si aplica.

## Estado en el port Linux 4.9 (`fragments/droidspaces.fragment`)

El fragmento de 4.9 tiene 90 claves y el CI de `.github/workflows/build-49.yml` verifica con `tools/check_kconfig_fragment.py` que todas queden con el estado pedido en el `.config` resuelto. Particularidades de 4.9:

- `CONFIG_DEVPTS_MULTIPLE_INSTANCES` no existe: las instancias multiples de devpts (`newinstance`) son incondicionales desde 4.7.
- No existe `CONFIG_NETFILTER_XT_TARGET_MASQUERADE`: se usan `CONFIG_IP_NF_TARGET_MASQUERADE` y `CONFIG_IP6_NF_TARGET_MASQUERADE`.
- El netlink de conntrack es `CONFIG_NF_CT_NETLINK` (no `NF_CONNTRACK_NETLINK`).
- No existe `CONFIG_FW_LOADER_COMPRESS`.
- No hay `xt_qtaguid` en la base Bomb 4.9, por lo que `CONFIG_NETFILTER_XT_MATCH_OWNER` se mantiene desactivado igual que en 3.18 pero sin el conflicto con QTAGUID.

## Diferencia clave: 3.18 vs 4.19 para Droidspaces

- **3.18:** sin cgroup v2 (llego en 4.5), sin `CONFIG_CGROUP_PIDS` (4.3), sin cgroup namespace (4.6), sin New mount API (5.2). Droidspaces funciona en modo **Privilegiado**, pero `Unprivileged` no esta disponible porque la app exige cgroup v2 en el host. `--pids-limit` no existe.
- **4.19:** incluye cgroup v2, `CONFIG_CGROUP_PIDS`, cgroup namespace, CFS bandwidth, cpusets, etc. Droidspaces lo considera una base solida (4.4-4.19), con systemd 257 o anterior. Faltan New mount API (5.2) y hay que revisar:
  - Contenedores no privilegiados en 4.x: Droidspaces documenta que los kernels Android 4.14 y anteriores (y algunos 4.19) solo dejan abrir sockets de red crudos al root; hace falta el backport de `droidspaces-backports` (`userns_raw_socket`) para que la red funcione en contenedores no privilegiados.
  - systemd 258+: requiere backports de `droidspaces-backports` en 4.9/4.14/4.19; usar systemd <=257 o OpenRC es lo seguro.
  - Droidspaces 7.2+ aporta el fallback de New mount API por seccomp para systemd 259+.

## Resultado esperado en `droidspaces check` con 4.19

- MUST (root, kernel >=3.10, namespaces, seccomp, proc/sys): en verde.
- Cgroup v2, Cgroup namespace, Process limit, Memory limit, Swap limit, CPU/CPU usage, cpuset, OverlayFS, devtmpfs, veth, bridge, macvlan, NAT IPv6, FUSE, TUN, user namespaces: en verde si se activan las opciones.
- New mount API: en amarillo (kernel 4.19 < 5.2); Droidspaces lo maneja con su fallback.
- `Unprivileged`: disponible si cgroup v2 y usuario ns funcionan, y con red si se aplica el backport de raw sockets.

## Enlaces

- Droidspaces kernel config: https://github.com/ravindu644/Droidspaces-OSS/blob/main/Documentation/Kernel-Configuration.md
- Droidspaces troubleshooting: https://github.com/ravindu644/Droidspaces-OSS/blob/main/Documentation/Troubleshooting.md
- Backports: https://github.com/Droidspaces/droidspaces-backports
