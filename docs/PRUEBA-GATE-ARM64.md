# Prueba del gate arm64 (Linux 4.9 experimental)

> **Solo para el gate de arranque.** Este build experimental no es una release ni sustituye a la RC5/stock. No usarlo como telefono diario.

El gate consiste en comprobar si el bootloader de `pettyl` acepta y arranca un kernel **arm64**. La base Linux 4.9.337 es arm64; el kernel stock y la RC5 son arm32. Si el bootloader rechaza la imagen, no tiene sentido seguir con el bring-up de 4.9 y habra que replantear la ruta.

## Antes de empezar

1. Descargar el artefacto `pettyl-4.9-exp-3` del run [52915044088](https://github.com/Moto-E5-Play-GO-pettyl/pettyl-kernel-experimental/actions/runs/52915044088) (seccion **Artifacts**). No es una release.
2. Verificar el SHA-256 de `boot-pettyl-4.9-exp.img` contra `SHA256SUMS` del artefacto.
3. Tener a mano una imagen para volver: `boot-stock-original.img` o la RC5 (`boot-kenkernel-ttl-magisk30.7.img`), ambas en `KenMendez-boot`.

## Flashear y observar

```bash
adb reboot bootloader
fastboot flash boot boot-pettyl-4.9-exp.img
fastboot reboot
```

Anotar que ocurre:

- Si el bootloader muestra error de imagen/formato y no arranca, el gate arm64 falla.
- Si intenta arrancar (pantalla, LED, vibracion, reinicio o cuelgue), el bootloader acepto el kernel; hay que recuperar los logs para saber hasta donde llego.
- La pantalla tactil o Android completo pueden no funcionar todavia: este build solo valida el arranque arm64 y el bring-up inicial.

## Recuperar logs de 4.9 con pstore/ramoops

El kernel 4.9 lleva ramoops en `0xae000000` (misma zona que usa 3.18) con consola, records y pmsg. Para leer lo que dejo 4.9:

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

- Si el bootloader acepto o rechazo `boot-pettyl-4.9-exp.img`.
- Si hubo pantalla, logo, reinicio o cuelgue y cuanto duro.
- Contenido de `/sys/fs/pstore/console-ramoops*` recuperado con 3.18.
- Cualquier error visible en pantalla o en fastboot.
