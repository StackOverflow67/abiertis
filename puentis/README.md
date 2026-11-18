
# INSTALACION Y CONFIG DEL PUENTE (puentis)
Esta guia esta dividida en dos, la instalacion y la configuracion y explicacion (SUPER BASICAS)

## INSTALACION

### Instalar el script
Para esto, descarga "puentis.py" y muevelo al deco, a /usr/bin/puentis.py, o a cualquier sitio en tu PATH... O cualquier sitio, en general.

### Haciendo el script ejecutable
Probablemente ya sabes como; `chmod +x (ruta de puentis.py)`

### Auto-ejecutando Puentis al arrancar
Mueve "puentis-SERVICIO" a /etc/init.d/puentis (O dejalo como "puentis-servicio". Cambia lo que sea necesario (O, dejalo como esta)

### Fin?
Con esto Puentis deberia arrancar con 0 definiciones de canales y listo para responder.

## CONFIGURACION

Guia basica paso a paso, para la guia de como añadir canales y servicios al puente, mira [/docs/puentis.md](/docs/puentis.md)

> <!> COPIA SIEMPRE TODO TU /ETC/ENIGMA2 ANTES DE TOCAR NADA NI SOBREESCRIBIR NADA!

> NOTA: Mi LNB aparentemente tiene un offset de 2-3mhz, ESTO SE REFLEJA EN TODOS LOS ARCHIVOS, la mayoria de LNBs funcionan bien con 2-3mhz de offset, pero si no consigues lock o no tienes señal, tienes que hacer tus propios archivos.

### Haciendo el LameDB de Enigma
Enigma2 necesita que los servicios esten pre-declarados con sus transpondedores en el LameDB, he copiado la que tengo en el deco aqui. Estan los servicios "generalistas", mas algunos canales regionales.

Puedes hacer tus propias entradas LameDB, o copiar mi archivo, que es mas facil.

Si vas a copiar mi archivo, puedes seguir con el tutorial. Si decides hacer tus propias entradas o buscar tu mismo, probablemente tienes que hacer todo desde cero.

### Creando una lista de referencias de PIDs externos
Para que Enigma2 nos devuelva los datos en crudo, tenemos que tener referencias en un userbouquet, dichas referencias son tal que asi;

```ini
#NAME ABIERTIS (PIDS EXTERNOS)
#SERVICE 1:0:C:BFF:EA74:1:CE40000:0:0:0::RAW 11222H externo 0x7E9
#DESCRIPTION PID 0x7E9 EN EL TP 11222H
```
### Creando un paquete de PIDs para Puentis
> NOTA: Puentis devuelve TODO el TS interno por defecto, Enigma2 es capaz de distinguir por el SID de cada canal.

Puentis tiene un paquete propio en .json, este contiene definiciones de canales, para esto se usa este formato:

```json
{
	"PROGRAMAS": {
		"0x7E9": {
			"nombre": "11222H / GE EXTREMADURA",
			"ref": "/1:0:C:BFF:EA74:1:CE40000:0:0:0:",
			"pids": [
				"0x0000", "0x0010", "0x0011", "0x0012", "0x0014",
				"0x012C", "0x012D", "0x012E", "0x012F", "0x0130",
				"0x0138", "0x0139", "0x0140", "0x0145", "0x1FB8",
				"0x07D0", "0x07D1", "0x07D5",
				"0x07EE", "0x07EF", "0x07F3"
			]
		}
	}
}
```

Puentis solo lee el "ref" y los "pids" (Si se encuentran presentes", en este ejemplo, "nombre" es puramente estético, esto no ayuda a entender que es cada cosa.

### Creando el userbouquet de Puentis

> NOTA: Tienes que proporcionar tus propias claves. Los espacios tras los PIDs (001122334455) es donde deberian ir las claves.

El userbouquet de IPTV es mucho mas simple, se compone de tres trozos. Como se ve en el ejemplo.

```ini
##NAME ABIERTIS TDT FUERA
##SERVICE 1:64:1:0:0:0:0:0:0:0::RTVE Extremadura
##DESCRIPTION RTVE Extremadura
##SERVICE 1:0:1:1F8:455:1:0:0:0:0:http%3a//127.0.0.1%3a6767/0x07E9/001122334455/:La 1 HD (Extremadura)
##DESCRIPTION La 1 HD (Extremadura)
##SERVICE 1:0:1:1F9:455:1:0:0:0:0:http%3a//127.0.0.1%3a6767/0x07E9/001122334455/:RNE Extremadura
##DESCRIPTION RNE Extremadura
##SERVICE 1:0:1:1FA:455:1:0:0:0:0:http%3a//127.0.0.1%3a6767/0x07E9/001122334455/:Radio 5 (Extremadura)
##DESCRIPTION Radio 5 (Extremadura)
```
Aquí declaramos 3 servicios (Canales) + 1 Descriptor (RTVE Extremadura), el descriptor nos permite ver en Enigma2 el "grupo" de canales.

Donde "1F8", "1F9" y "1FA" son los SIDs de los canales. Esto le dice a Enigma2 "que parte" del stream quieres ver.

Una declaracion de Puentis se rompe en tres;

1. http://127.0.0.1:6767/
2. /0x07E9/
3. /001122334455/

Respectivamente. Cada cosa lo siguiente:

1. La URL base donde esta puentis
2. El PID (EXTERNO) que queremos ver (DEBE coincidir con con el paquete JSON).
3. La clave BISS del servicio. (Pronto se soportaran PIDs sin claves (T2-MI Italiano, por ejemplo)

### Final?

Con esto, deberíamos poder añadirlo todo a bouquets.tv (en /etc/enigma2) y al hacer zapping en alguno de los canales del bouquet de Puentis, deberia funcionar y reproducir audio.
