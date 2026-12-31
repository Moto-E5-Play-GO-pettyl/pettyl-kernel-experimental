# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Antes de empezar

1. Descargar el artefacto `pettyl-4.9-exp-4` del run [53007927473](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/53007927473) (seccion **Artifacts**). No es una release.
2. Verificar el SHA-256 contra `SHA256SUMS` del artefacto. La variante a probar primero es `boot-pettyl-4.9-exp-4-raw.img` (SHA-256 `b1bff682e58927591f9dbfec9f0cedf7f4ba31410fa7c505adaa8b245f350707`); si no arranca, probar `boot-pettyl-4.9-exp-4-gz.img` (SHA-256 `b84ba97427da5da13d3a2cbd93c782ebe18fede18cd34ceca782452e77f3a515`).
3. Tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`.
4. Este build es minimo: no incluye display, touch, almacenamiento, Wi-Fi ni Android. Solo busca que `aboot` cargue un kernel arm64 de 4.9 y que pstore/ramoops deje logs.

## Flashear y observar

```bash
adb reboot bootloader
fastboot flash boot boot-pettyl-4.9-exp-4-raw.img
fastboot reboot
```

Si el telefono se queda en el logo mas de 1-2 minutos sin senales de arranque, forzar reinicio a fastboot (mantener Volumen Abajo + Power) y volver a la RC5/stock. Si la variante cruda falla, repetir el mismo procedimiento con `boot-pettyl-4.9-exp-4-gz.img`.

Anotar que ocurre:

- Si el bootloader muestra error de imagen/formato y no arranca, el gate arm64 falla.
- Si intenta arrancar (pantalla, LED, vibracion, reinicio o cuelgue), el bootloader acepto el kernel; hay que recuperar los logs para saber hasta donde llego.
- La pantalla tactil o Android completo pueden no funcionar todavia: este build solo valida el arranque arm64 y el bring-up inicial.

## Recuperar logs de 4.9 con pstore/ramoops

El kernel 4.9 lleva ramoops en `0xae000000` (misma zona que usa 3.18): dump en `0xae000000` (`0x20000`) y consola en `0xae020000` (`0x40000`), sin pmsg ni annotate. La consola de 4.9 es `ttyMSM` (no `ttyHSL0`), por lo que el cmdline stock no muestra salida por UART; pstore es la via para recuperar el arranque temprano. Para leer lo que dejo 4.9:

1. Volver a flashear una imagen 3.18 (RC5 o stock) y dejar que arranque Android:

   ```bash
   fastboot flash boot boot-kenkernel-ttl-magisk30.7.img
   fastboot reboot
   ```

2. Con root (Magisk o `adb root` segun la build), leer `/sys/fs/pstore`:

   ```bash
   adb shell su -c 'ls -l /sys/fs/pstore'
   adb shell su -c 'cat /sys/fs/pstore/console-ramoops*' > console-4.9.txt
   ```

   Si el archivo se llama distinto (`console-ramoops`, `console-ramoops-0`, `dmesg-ramoops-*`), usar el nombre que muestre `ls`.

3. Guardar tambien la salida de `adb shell su -c 'dmesg | tail -n 200'` y `adb shell getprop ro.boot.bootloader` si el telefono vuelve a Android.

## Volver a la RC5 o al stock

```bash
fastboot flash boot boot-kenkernel-ttl-magisk30.7.img   # RC5 con Magisk
# o
fastboot flash boot boot-stock-original.img           # stock
```

## Que reportar

- Que variante se flasheo (`-raw.img` o `-gz.img`) y si el bootloader acepto o rechazo la imagen.
- Si hubo pantalla, logo, reinicio o cuelgue y cuanto duro.
- Contenido de `/sys/fs/pstore/console-ramoops*` recuperado con 3.18.
- Cualquier error visible en pantalla o en fastboot.
