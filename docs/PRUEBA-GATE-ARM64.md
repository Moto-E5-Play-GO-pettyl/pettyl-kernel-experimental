# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Resultado de exp-4 (31/12/2026)

- El usuario flasheo `boot-pettyl-4.9-exp-4-raw.img` y `boot-pettyl-4.9-exp-4-gz.img`. En ambos casos el telefono se quedo en el logo de Motorola unos 5 minutos, sin arrancar.
- Despues volvio a fastboot, restauro la RC5 y arranco Android; `/sys/fs/pstore` solo mostro `annotate-ramoops-0`. Ese resultado **no descarta** que exp-4 haya dejado log: al arrancar RC5/Android se pudo sobrescribir o consumir el buffer de ramoops.
- Siguiente prueba: repetir exp-4 y leer pstore desde **OrangeFox recovery**, sin dejar arrancar Android ni RC5 (ver abajo).

## Antes de empezar

1. Descargar el artefacto `pettyl-4.9-exp-4` del run [53007927473](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53007927473) (seccion **Artifacts**). No es una release.
2. Verificar el SHA-256 contra `SHA256SUMS` del artefacto. La variante a probar primero es `boot-pettyl-4.9-exp-4-raw.img` (SHA-256 `b1bff682e58927591f9dbfec9f0cedf7f4ba31410fa7c505adaa8b245f350707`); si no arranca, probar `boot-pettyl-4.9-exp-4-gz.img` (SHA-256 `b84ba97427da5da13d3a2cbd93c782ebe18fede18cd34ceca782452e77f3a515`).
3. Tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`.
4. Tener **OrangeFox recovery para pettyl** instalado en la particion `recovery` (o flashearlo antes de la prueba). OrangeFox R11.1 para pettyl usa su propio kernel 3.18.115 con `PSTORE_RAM=y`, `PSTORE_CONSOLE=y` y un nodo ramoops en `0xae000000` (buffer `0x80000`, record `0x3f800` redondeado a `0x20000`, consola `0x40000`, annotate `0x800`). Su layout de dump (`0xae000000`, `0x20000`) y consola (`0xae020000`, `0x40000`) coincide con el de exp-4. Su `init.rc` monta pstore en `/sys/fs/pstore` y arranca `adbd` como root.
5. Este build es minimo: no incluye display, touch, almacenamiento, Wi-Fi ni Android. Solo busca que `aboot` cargue un kernel arm64 de 4.9 y que pstore/ramoops deje logs.

## Flashear y observar

```bash
adb reboot bootloader
fastboot flash boot boot-pettyl-4.9-exp-4-raw.img
fastboot reboot
```

Si el telefono se queda en el logo mas de 1-2 minutos sin senales de arranque:

- **No volver a RC5/stock ni dejar arrancar Android todavia.** Eso pisa la evidencia.
- Forzar reinicio a bootloader manteniendo **Volumen Abajo + Power** hasta que aparezca el menu del bootloader (no apagar del todo ni quitar la bateria: la RAM de ramoops se pierde en un apagado completo).
- Elegir **Recovery mode** en el menu del bootloader (Volumen Abajo para moverse, Power para seleccionar) para entrar a OrangeFox, que arranca su propio kernel 3.18.115 desde `recovery` y lee la RAM reservada que dejo exp-4. No hace falta que OrangeFox ejecute el kernel 4.9 de la particion `boot`.
- Si la variante cruda no deja log, repetir el mismo procedimiento con `boot-pettyl-4.9-exp-4-gz.img`.

Anotar que ocurre:

- Si el bootloader muestra error de imagen/formato y no arranca, el gate arm64 falla.
- Si intenta arrancar (pantalla, LED, vibracion, reinicio o cuelgue), el bootloader acepto el kernel; hay que recuperar los logs para saber hasta donde llego.
- La pantalla tactil o Android completo pueden no funcionar todavia: este build solo valida el arranque arm64 y el bring-up inicial.

## Recuperar logs de 4.9 con pstore/ramoops

Los kernels 3.18 y 4.9 usan la misma estructura `persistent_ram_buffer` y la misma firma `0x43474244` (`DBGC`). Al arrancar, `persistent_ram_post_init` de 3.18 detecta el buffer valido que dejo 4.9 y lo guarda en `old_log` antes de escribir sus propios logs; por eso OrangeFox puede exponer el log de 4.9 aunque su kernel sea 3.18. El layout de exp-4 es dump en `0xae000000` (`0x20000`) y consola en `0xae020000` (`0x40000`), sin pmsg ni annotate. La consola de 4.9 es `ttyMSM` (no `ttyHSL0`), por lo que el cmdline stock no muestra salida por UART; pstore es la via para recuperar el arranque temprano.

1. Tras el cuelgue de exp-4, entrar a OrangeFox recovery como se indica arriba, **sin arrancar Android ni flashear RC5/stock**.
2. En la terminal de OrangeFox, o por `adb shell` desde Bugjaeger por OTG (OrangeFox tiene `adbd` root), ejecutar y guardar la salida antes de reiniciar:

   ```bash
   for f in /sys/fs/pstore/*; do echo "===== $f"; cat "$f"; done
   dmesg | grep -i -E 'ramoops|persistent_ram|pstore'
   ```

   `console-ramoops` contiene el log de consola antiguo (el buffer que dejo 4.9). `dmesg-ramoops-0` solo aparece si 4.9 llego a hacer panic y dejo un dump. Si el archivo se llama distinto, usar el nombre que muestre `ls -l /sys/fs/pstore`.
3. Interpretacion:
   - Si aparece `console-ramoops` (o `dmesg-ramoops-0`) con texto de Linux, exp-4 si llego a ejecutarse y a inicializar ramoops; las ultimas lineas indican donde fallo.
   - Si solo esta `annotate-ramoops-0` (o no hay `console-ramoops` ni `dmesg-ramoops-0`), exp-4 no llego a registrar ramoops en ese intento o la RAM no se conservo. Revisar entonces la direccion de carga arm64 (`0x80008000` frente a `0x80080000` esperado por `text_offset=0x80000`) y el camino `scm_elexec_call`/`update_ker_tags_rdisk_addr` de `aboot`.
4. Despues de capturar la salida, volver a RC5/stock flasheando `boot`.

## Volver a la RC5 o al stock

```bash
fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
# o
fastboot flash boot boot-stock-original.img           # stock
```

## Que reportar

- Que variante se flasheo (`-raw.img` o `-gz.img`) y si el bootloader acepto o rechazo la imagen.
- Si hubo pantalla, logo, reinicio o cuelgue y cuanto duro.
- Contenido de `/sys/fs/pstore/*` leido desde OrangeFox recovery (no desde Android), y la salida de `dmesg | grep -i -E 'ramoops|persistent_ram|pstore'`.
- Cualquier error visible en pantalla o en fastboot.
