# Cosas que dan (O daban) guerra en HiSilicon (Huawei) y ALGUNAS formas de solucionarlo
| PROBLEMA | DIAGNOSTICO | SOLUCION (Recomendada) | ¿Arreglado? |
| --- | --- | --- | --- |
| Video no funciona, el resto (EPG, teletexto, Audio(s)) si. | Has abierto demasiados canales/Streams y se han acumulado demasiados paquetes de basura (4mb estaticos que se quedan en VHeap por cada uno) | Reinicia. | [X] |
| Muy muy muy raramente, al zapear un canal, el indicador de tuner (En cajas multi-tuner) se queda en gris | ????? | Re-zapea el canal | [ ]|
| El stream muere por interferencias aunque reciba paquetes de relleno | No estas dando bastantes paquetes de relleno | - | [X] |

# Mas profundidad

### El video no funciona pero el resto de elementos si. La interfaz dice que el video esta atascado en una resolucion.

> ESTE PROBLEMA ESTA SOLUCIONADO, AHORA PUENTIS NO ABRE TODO EL TIEMPO UN NUEVO VHEAP

Esto es un bug que ocurre cuando el VHeap (Heap de memoria de video) se sobrecarga

Solucion 1: Reinicia el deco

Solucion 2: Limpia el VHEap (Manda un comando al /proc/msp...)

```bash
	??????????????????????????
```

> Mi deco no implementa un reset del VHEeap

### Al zapear, no hace lock en el tuner A/B (En decos multituner)

Ni puta idea, es un bug de Enigma2, no genera ningun log en ningun lado que haya podido ver

Solucion 1: Pon otro canal y vuelve

Solucion 2: ¿Tienes señal?

Solucion 3: No uses HiSilicon XD

### El stream muere aunque reciba paquetes de relleno

Ya esto no deberia ocurrir
