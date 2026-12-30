# Estado del proyecto

## Resumen

| Fase | Estado | Notas |
|------|--------|-------|
| Fase 0: base 3.18 + RC3 | Completada | RC3 probada en hardware; Droidspaces en modo Privilegiado funciona |
| Fase 1: investigacion de bases | En curso | Evaluando Linux 4.19, 4.9 y bases alternativas |
| Fase 2: bring-up minimo | Pendiente | Depende de la base elegida |
| Fase 3: funcionalidad Android 10 + Droidspaces | Pendiente | |
| Fase 4: pruebas y prerelease experimental | Pendiente | |

## Fase 0 (referencia)

- Kernel actual estable: `KenKernel` 3.18.71 (`v1.0.3-KenKernel`).
- Release utilizable: `Moto-boot` `v1.0.0-ttl-rc3`, 22 assets.
- Imagen recomendada para probar Droidspaces: `boot-kenkernel-ttl-magisk30.7.img`.
- Confirmado en telefono: arranca, backend de Droidspaces se instala, kernel `3.18.71-KenKernel`.
- Limitacion confirmada en la app: `Unprivileged: Not available. This kernel has no cgroup v2.`
- Modo disponible: **Privilegiado** (con todas las opciones de Droidspaces para 3.18).

## Fase 1 (en curso)

Objetivos:

1. Evaluar bases Linux 4.19 (Mi-Thorium/Bases CAF) y 4.9 (Mi-Thorium, WIP Moto, otros).
2. Determinar requisitos exactos de Droidspaces en 4.x y backports necesarios.
3. Inventariar las piezas especificas de `pettyl` que hay que portar.
4. Elegir base y documentar la decision en `docs/DECISIONES.md`.

## Siguiente paso

Esperar los informes de investigacion, sintetizarlos y decidir la base del port.
