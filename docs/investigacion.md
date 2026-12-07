# INVESTIGACIONES HISPASAT/ABERTIS

Redactado originalmente en Google Docs y exportado a Markdown.

Desde entonces editado en GNU/nano

Por Juan Pedro ([@StackOverflow67@masto.es](https://masto.es/@StackOverflow67))
Códigos disponibles en GitHub (mismo @)

**Actualizado el 7 de diciembre de 2026 (capturas de 27 de noviembre de 2026 + recaptura de 11382 H del 7-Dic-26).**
La versión anterior (3-4 de noviembre de 2026) quedó desfasada con la transición a DVB-T2 y con los cambios de composición de varios muxes.

## Índice

- [Prefacio](#prefacio)
- ["Formato" Abertis](#formato-abertis)
- [Comprobaciones rápidas](#comprobaciones-rápidas)
- [Pipeline de pruebas locales](#pipeline-de-pruebas-locales)
- [Listas de canales y transpondedores (verificados)](#listas-de-canales-y-transpondedores-verificados)
- [12583 V: el mux 4K en T2-MI estándar](#12583-v-el-mux-4k-en-t2-mi-estándar)
- [12600 V: TDT Canarias](#12600-v-tdt-canarias)
- [11382 H: feeds RGE](#11382-h-feeds-rge)
- [Otros servicios en estas portadoras](#otros-servicios-en-estas-portadoras)
- [Anotaciones](#anotaciones)
- [Sin comprobar / Fallidos](#sin-comprobar--fallidos)
- [Hardware probado](#hardware-probado)

# Prefacio

Por motivos legales, se han redactado las claves BISS relacionadas. En este documento no aparece ninguna CW completa.

La mayoría de muxes de Abertis, contrario a lo que dice en internet, son transpondedores normales y corrientes DVB-S2 sin nada elegante. Había asumido que mi antigua tarjeta (Hauppauge WinTV HVR-4000) no me serviría para ver TDTSAT, y que necesitaría una tarjeta con DVB-S2X, PLS, MultiStream, etc. Había comprado un Dinobot 4K TWIN (HiSilicon, save allts, /proc/msp, etc. Ver más abajo). **ESA ASUNCIÓN ERA INCORRECTA.** En Hispasat 30°W los carriers de la señal son DVB-S2, 8PSK, 10-30 MSym/s, FEC 3/4. La Hauppauge WinTV-HVR-4000 que tengo instalada en mi ordenador (Conexant CX24116 DVB-S2, `/dev/dvb/adapter0/frontend0`) es perfectamente capaz de bloquear en casi todos los transpondedores. Sin SSH, sin Enigma2, sin save allts, sin `/proc/msp`: haciendo el tuning con `sat-zap` y leyendo el transport stream completo de `/dev/dvb/adapter0/dvr0`.

En el Dinobot había un offset del LNB de unos 3 MHz hacia arriba; para enganchar 11222 H necesitaba apuntar a 11225 H. Con esta tarjeta, en la práctica el offset se corrige solo: puedo enganchar directamente al IF 1472 H (11222 H).

Toda esta documentación asume que tienes permiso explícito para ver contenidos proporcionados por Abertis (por ejemplo, porque has comprado un deco oficial tras declarar zona sin cobertura y has hecho reverse-engineering de las claves por tu propia cuenta). La TDT es gratis. No la piratees.

Abertis, Cellnex y los nombres de los canales de TDT son propiedad intelectual de sus respectivos dueños.

Este documento está redactado con fines investigativos.

# "Formato" Abertis

Un PID de distribución de Abertis lleva una trama DVB completa dentro de los paquetes de 184 bytes externos, con enmascaramiento DVB a nivel de transporte. Estos paquetes se rellenan con mucho stuffing por parte del operador (Abertis), pero la herramienta descarta estos paquetes.

Hay dos capas en un paquete Abertis estandar:

- **Capa externa (transpondedor satelital):** es una portadora estándar DVB-S2 (con su frecuencia, tasa de símbolos y polarización). Dentro de este flujo general de satélite, Abertis reserva identificadores específicos (PIDs externos, por ejemplo el `0x07E9`). Cada PID lleva un mux completo en formato `.TS`.
- **Capa interna (TS terrestre):** dentro de los paquetes de ese PID interno viaja vídeo y audio, un flujo DVB-TS entero e independiente (exactamente el mismo múltiplex que se emite por la antena terrestre de una región concreta, con sus propias tablas PAT/PMT, sus canales de TV, radios, teletexto, subtítulos, EPG, Hbb-TV...).

Los datos que viajan dentro del PID externo están revueltos mediante el algoritmo estándar de la industria DVB-CSA (Digital Video Broadcasting - Common Scrambling Algorithm). Los PIDs internos (vídeo/audio/...) **NO** están cifrados. Abertis protege estos PIDs externos con claves BISS (CW de 8 bytes).

MUY en TL;DR: Es un "T2-MI" que en realidad solo son 4 bytes de control + TS interno (En cifrado de sustitucion)

## EN RESUMEN; PASO A PASO

1. Tune
2. Filtro (EXTERNO DEMUX)
3. DVB-CSA
4. Deencapsulado (188->184)
5. Alineacion
6. ??? (Paquete final listo)

Tras este proceso, el resultado es un flujo de TDT convencional, igual byte a byte que el que recibirías con un sintonizador DVB-T. Cualquier programa que acepte este tipo de archivos entenderá el paquete abierto. Los paquetes que nos entran en T2-MI son (generalmente, al menos los de Hispasat/Abertis) de 188 bytes, con 184 de esos siendo el stream "real" encapsulado dentro.

## El caso especial de 12583 V

La explicación anterior vale para los feeds Abertis "clásicos". **12583 V es distinto:** después de abrir el PID externo con la CW de Abertis, lo que queda dentro es un flujo **T2-MI estandar de DVB-T2**, no un TS terrestre directo. Por eso hacen falta dos etapas:

1. `abiertis` (o el decodificador equivalente) para quitar el BISS/DVB-CSA2 de Abertis.
2. `tsp -P t2mi` (o similar) para desencapsular el T2-MI y obtener el TS final.

El resultado es el Mux 4K (Nuevo T2 (Desde 5-Nov-26)): La 1 UHD, La 2 UHD, A3 UHD, Telecinco UHD y RNE Accesible. Más detalles en [12583 V](#12583-v-el-mux-4k-en-t2-mi-estándar).

# Comprobaciones rápidas

## Resumen de capturas (27 de noviembre y 7 de diciembre de 2026)

Todas las capturas se hicieron con `sat-zap` sobre la HVR-4000 y se abrieron PID a PID. La columna "PIDs cifrados" es lo que detecta el analizador en la portadora exterior. La columna "Muxes distintos" descuenta los PIDs que repiten el mismo mux dentro del mismo transpondedor.

| Portadora | Paquetes | Tamaño | TSID externo | PIDs cifrados | Muxes distintos |
|---|---:|---:|---|---:|---:|
| 11222 H | 189.636 | 35,7 MB | `0xEA74` | 10 | 6 |
| 11302 H | 213.340 | 40,1 MB | `0xEA76` | 9 | 5 |
| 11347 H | 184.058 | 34,6 MB | `0xEA77` | 5 | 5 |
| 11382 H | 785.037 | 147,6 MB | `0xEA79` | 9 | 5 |
| 11502 V | 89.240 | 16,8 MB | `0xEA7C` | 1 | 1 |
| 11653 H | 142.227 | 26,7 MB | `0xEA63` | 2 | 2 |
| 11675 H | 320.708 | 60,3 MB | `0xEA64` | 5 | 3 |
| 12548 V | 324.891 | 61,1 MB | `0xEA67` | 3 | 3 |
| 12583 V | 188.241 | 35,4 MB | `0xEA68` | 1 | 1 |
| 12600 V | 85.057 | 16,0 MB | `0xEA69` | 1 | 1 |
| 12631 V | 706.952 | 132,9 MB | `0xEA62` | 3 | 3 |
| 12671 V | 430.864 | 81,0 MB | `0xEA61` | 4 | 4 |
| **Total** | **3.660.251** | **≈688,2 MB** | - | **53** | **39** |

Los 14 PIDs de más son duplicados del mismo mux dentro del mismo TP: aparecen en 11222 H, 11302 H, 11382 H y 11675 H. Están listados en [PIDs duplicados](#pids-duplicados). No se cuentan como feeds nuevos.

## Verificaciones puntuales

| Comprobación | Resultado |
|---|---|
| 11222 H (IF 1472 MHz, 18 V, 22 kHz off) | LOCK, TSID externo `0xEA74`, 10 PIDs cifrados (6 muxes) |
| 12671 V (IF 2071 MHz, 13 V, 22 kHz on) | LOCK, TSID externo `0xEA61`, 4 PIDs |
| 12600 V (IF 2000 MHz, 13 V, 22 kHz on) | LOCK, TSID externo `0xEA69`, 1 PID, TDT Tenerife |
| Captura 14 s 11222 H | 608.000 paquetes / 114.304.000 B, 65,317 Mbps, 0 bad sync, 0 TEI, 0 CC gaps, 0,3 % null (relleno hasta 70 Mbps) |
| Captura 12 s 12671 V | 521.216 paquetes / 97.988.608 B, 65,326 Mbps, 0 bad sync, 0 TEI, 0 CC gaps (relleno hasta 70 Mbps) |
| `sat-zap 11222H` → `abiertis --pid 0x7E9` | TSID interno `0x0455`, La 1 HD 1920×1080 H.264 + E-AC-3, subtítulos DVB, teletexto |
| HEVC `0x80C` | TSID interno `0x0001`, HEVC 1920×540, AAC + AAC-LATM. Servicios: 24hHD HEVC Sat, La1HD HEVC Sat, La2HD HEVC Sat |
| 12583 V `0x1F48` | TSID interno `0x9C40`; tras T2-MI: A3 UHD, La 2 UHD, La 1 UHD, RNE Accesible, Telecinco UHD (HEVC 3840×2160) |
| 12600 V `0x1F49` | TSID interno `0x16AA`, red TDT TENERIFE, 6 servicios |
| 11382 H (recaptura 7-dic-2026) | LOCK, TSID externo `0xEA79`, 9 PIDs cifrados (5 muxes) |
| Todos los transpondedores del lote | **12 portadoras enganchan; 53 PIDs cifrados abiertos; 39 muxes distintos** |

# Pipeline de pruebas locales

Se han usado varios programas (mezcla de propios con públicos) para el pipeline de lock → captura → deconv → reproducción.

- `sat-zap` es un pequeñísimo programa escrito en C que simplemente engancha la señal del satélite y espera a morir, dejando abierto `/dev/dvb/adapter0/dvr0`.
> (Pronto subire tambien este micro-programa a otro repo)
- `abiertis` es un extractor de paquetes Abertis (+ decodificador DVB-CSA, ahorrando la necesidad de OSCAM u otros emuladores de CAM).

`sat-zap` no escribe el TS a ningún archivo: envía los comandos de sintonización al frontend y prepara el demux para el TS completo (PID `0x2000`). Los datos se leen de `/dev/dvb/adapter0/dvr0` mientras `sat-zap` sigue vivo.

## Ejemplos de uso

### Visión en vivo de los canales

(term 1)

```sh
sat-zap -f 11222000 -l 9750000 -s 11700000 -P H -r 30000000 -e 3/4 -S
```

(mantener vivo)

(term 2)

```sh
abiertis --pid 0x80C --key (CLAVE REDACTADA) < /dev/dvb/adapter0/dvr0 | vlc -
```

### Grabación

(term 1)

```sh
sat-zap -f 11222000 -l 9750000 -s 11700000 -P H -r 30000000 -e 3/4 -S
```

(mantener vivo)

(term 2)

```sh
abiertis --pid 0x80C --key (CLAVE REDACTADA) < /dev/dvb/adapter0/dvr0 > grabacion_hevc.ts
```

Después puedes usar el stream normalmente:

```sh
ffprobe grabacion_hevc.ts
vlc grabacion_hevc.ts
ffmpeg -i grabacion_hevc.ts -map 0:p:1 -f mpegts -copy_unknown | ffplay -
```

### 12583 V (+ Segunda fase)

```sh
# 1) Abertis: quitar BISS/DVB-CSA2 del PID externo
abiertis --pid 0x1F48 --key (CLAVE REDACTADA) < /dev/dvb/adapter0/dvr0 > uhd_abertis.ts

# 2) T2-MI estándar: desencapsular DVB-T2
tsp -I file uhd_abertis.ts -P t2mi -O uhd.ts

# 3) reproducir
vlc uhd.ts
```

## Notas de unidades
> Esto lo quitare de aqui una vez lance sat-zap en su propio rpo.

- `sat-zap -f`, `-l` y `-s` usan **kHz**. 11222 MHz son `11222000`; 12600 MHz son `12600000`. (Esto permite afinar mucho=
- `sat-zap -r` usa **baudios**, no kilobaudios. 30 MSym/s son `30000000`; 10200 kSym/s son `10200000`. (De nuevo, esto permite afinar mucho)
- Pasar `-r 30000` (30 kSym/s) hace que `FE_SET_PROPERTY` falle con `EINVAL` antes de sintonizar.

Ejemplo de 12600 V:

```sh
sat-zap -f 12600000 -l 9750000 -s 11700000 -P V -r 10200000 -e 3/4 -S
```

# Listas de canales y transpondedores (verificados)

Todos estos carriers engancharon en la **HVR-4000** y se capturaron usando `sat-zap`. Cada PID se abrió y los resultados se analizaron con `tsanalyze` y, en casos especiales, `ffprobe`.

Banda baja (LO 9750, 22 kHz off) es cualquier cosa menor a 11700 MHz; banda alta (LO 10600, 22 kHz on) es mayor.

## Portadoras

| FREQ | Polaridad | SR | FEC | TSID externo | PIDs cifrados | Muxes distintos |
|---|---|---:|---|---:|---:|---:|
| 11222 MHz | H | 30000 | 3/4 | `0xEA74` | 10 | 6 |
| 11302 MHz | H | 30000 | 3/4 | `0xEA76` | 9 | 5 |
| 11347 MHz | H | **20858** | 3/4 | `0xEA77` | 5 | 5 |
| 11382 MHz | H | 30000 | 3/4 | `0xEA79` | 9 | 5 |
| 11502 MHz | V | **10200** | 3/4 | `0xEA7C` | 1 | 1 |
| 11653 MHz | H | **19680** | 3/4 | `0xEA63` | 2 | 2 |
| 11675 MHz | H | **15750** | 3/4 | `0xEA64` | 5 | 3 |
| 12548 MHz | V | **29600** | 3/4 | `0xEA67` | 3 | 3 |
| 12583 MHz | V | **16900** | 3/4 | `0xEA68` | 1 | 1 |
| 12600 MHz | V | **10200** | 3/4 | `0xEA69` | 1 | 1 |
| 12631 MHz | V | 30000 | 3/4 | `0xEA62` | 3 | 3 |
| 12671 MHz | V | 30000 | 3/4 | `0xEA61` | 4 | 4 |

Al principio había intentado hacer lock con todos los SR en 30000. Por eso, los que no son 30000 están marcados en negrita.

## Feeds únicos

Las claves son BISS de 8 bytes y se omiten por motivos legales. En los archivos de claves normales los labels son decimales, así que PID 8000 es en realidad `0x1F40`, 8008 es `0x1F48`, etc.

Los TSID internos repetidos son de esperar. RTVE emite desconexiones por región con los mismos TSID. Por ejemplo, `0x041B` es el TSID de los feeds nacionales RGE, que llevan cuatro carriers. No todas las desconexiones regionales comparten TSID: A3Media también emite canales alternativos para Canarias, con feeds de vídeo/audio completamente diferentes (anuncios adaptados a negocios locales de las islas).

La columna **Red / NIT** combina el nombre de red de la NIT cuando el feed la incluye y, si no, una etiqueta inferida a partir de los servicios (por ejemplo, las desconexiones RGE).

Para abreviar, en la tabla se usan tres conjuntos:

- **RTVE-11**: tdp HD, 24h HD, La 1 HD, La 2 HD, Clan HD, Radio 3 HQ RNE, Radio Clásica HQ RNE, Radio 5 RNE, Ràdio 4 RNE, RNE *[región]*, Radio Exterior RNE.
- **RTVE-8**: tdp HD, 24h HD, La 2 HD, Clan HD, Radio 3 HQ RNE, Radio Clásica HQ RNE, Ràdio 4 RNE, Radio Exterior RNE.
- **RTVE-7**: tdp HD, 24h HD, Clan HD, Radio 3 HQ RNE, Radio Clásica HQ RNE, Ràdio 4 RNE, Radio Exterior RNE.

| TP | PID externo | TSID interno | Red / NIT | Servicios |
|---|---|---|---|---|
| 11222 H | `0x07E9` | `0x0455` | RGE EXTREMADURA | RTVE-11 (RNE Extremadura) |
| 11222 H | `0x07EA` | `0x03F3` | RGE-LA RIOJA | RTVE-11 (RNE La Rioja) |
| 11222 H | `0x07EB` | `0x03F5` | RGE (RNE Murcia) | RTVE-11 (RNE Murcia) |
| 11222 H | `0x07EC` | `0x03F8` | RGE (RNE Valencia) | RTVE-11 (RNE Valencia) |
| 11222 H | `0x0802` | `0x041B` | RGE (nacional) | RTVE-8 |
| 11222 H | `0x080C` | `0x0001` | RTVE HEVC | 24hHD HEVC Sat, La1HD HEVC Sat, La2HD HEVC Sat (HEVC 1920×540, AAC/AAC-LATM) |
| 11302 H | `0x08DE` | `0x041B` | RGE (nacional) | RTVE-8 |
| 11302 H | `0x08DF` | `0x03F6` | RGE NAVARRA | RTVE-11 (RNE Navarra) |
| 11302 H | `0x08E0` | `0x03EA` | RGE ASTURIAS | RTVE-11 (RNE Asturias) |
| 11302 H | `0x08E1` | `0x044D` | RGE ARAGÓN | RTVE-11 (RNE Aragón) |
| 11302 H | `0x08E2` | `0x03EE` | RGE CANTABRIA | RTVE-11 (RNE Cantabria) |
| 11347 H | `0x08FE` | `0x03F1` | Canal Extremadura | Canal Extremadura TV, Canal Extremadura Radio |
| 11347 H | `0x08FF` | `0x1450` | ASTURIAS TDT | A7, A8, R. Langreo, RPA (MPEG-2 720×576; audio MPEG-1 Layer II) |
| 11347 H | `0x0901` | `0x0001` | TVG | TVG TDT-Sat (H.264 1280×720; audio MPEG-1 Layer II) |
| 11347 H | `0x0902` | `0x0001` | CyL | CyL7 (H.264 1920×1080; audio MPEG-1 Layer II) |
| 11347 H | `0x0904` | `0x0065` | TELEVISIÓ DE CATALUNYA | TV3, SX3/33, 3CatInfo, Esport3, IB3 Global, CatRadio, CatMusic, iCat.cat (TV AVC 1080; radio AAC) |
| 11382 H | `0x09D8` | `0x041B` | RGE (nacional) | RTVE-7 |
| 11382 H | `0x09D9` | `0x03EB` | RGE BALEARES | RTVE-11 (RNE Baleares) |
| 11382 H | `0x09DA` | `0x03ED` | GE-CASTILLA LA MANCHA | RTVE-11 (RNE Castilla La Mancha) |
| 11382 H | `0x09DB` | `0x03E8` | RGE ANDALUCÍA | RTVE-11 (RNE Andalucía) |
| 11382 H | `0x09DC` | `0x03EC` | RGE-CAST LEON | RTVE-11 (RNE Castilla y León) |
| 11502 V | `0x0321` | `0x1450` | ASTURIAS TDT | A7, A8, R. Langreo, RPA (H.264 1920×1080; AC-3) |
| 11653 H | `0x012D` | `0x03EF` | RGE CANARIAS | tdp HD, 24h HD, La 1 HD, La 2 HD, Clan HD, Radio 3 HQ RNE, Radio Clásica HQ RNE, Radio 5 RNE Tenerife, Radio 5 RNE Las Palmas, RNE Canarias, Ràdio 4 RNE, Radio Exterior RNE |
| 11653 H | `0x012F` | `0x000F` | A3Media (Canarias) | Antena 3, A3Series, laSexta, neox, nova |
| 11675 H | `0x01A4` | `0x041B` | RGE (nacional) | RTVE-8 |
| 11675 H | `0x01A5` | `0x03F7` | RGE PAÍS VASCO | RTVE-11 (RNE País Vasco) |
| 11675 H | `0x01A7` | `0x03F2` | RGE GALICIA | RTVE-11 (RNE Galicia) |
| 12548 V | `0x02BD` | `0x000E` | Squirrel / VEO | SQUIRREL, SQUIRREL2, DMAX, VEO 7, BOM RADIO, RADIO MARCA, CADENA 100, RADIO MARIA, Inolvidable FM, SQUIRREL_SERV_5 |
| 12548 V | `0x02BE` | `0x000F` | MPE2 | Antena 3, A3Series, laSexta, neox, nova |
| 12548 V | `0x02BF` | `0x0010` | MPE3 | BeMad tv, FDF, Divinity, Telecinco, Cuatro |
| 12583 V | `0x1F48` | `0x9C40` | Abertis (T2-MI) | Ver [12583 V](#12583-v-el-mux-4k-en-t2-mi-estándar) (Los 4K nuevos de T2)|
| 12600 V | `0x1F49` | `0x16AA` | TDT TENERIFE | TV Canaria, Canarias Radio La Autonómica, Radio Marca Regional, Atlántico Televisión HD, Atlántico Radio, Mírame Canarias HD |
| 12631 V | `0x1F41` | `0x03F4` | RGE MADRID | RTVE-11 (Radio Nacional de España) |
| 12631 V | `0x1F42` | `0x1838` | TDT-CAM | Telemadrid HDR, Telemadrid HD, LA OTRA HD, BOM, ONDA MADRID |
| 12631 V | `0x1F43` | `0x0011` | MPE4 | MEGA, TRECE, Energy, Boing, ONDA CERO, EUROPA FM, Melodía FM, COPE, Rock FM |
| 12671 V | `0x1F40` | `0x0001` | Cellnex | ALERTA (MPEG-2 720×576, vídeo en bucle) |
| 12671 V | `0x1F44` | `0x0012` | MPE5 | LA SÉPTIMA, DKISS, Realmadrid TV HD, TEN, LOS40 Classic, LOS40 Urban, Radiolé, Kiss FM, HIT FM, esRadio, SER, LOS40, DIAL |
| 12671 V | `0x1F45` | `0x0010` | MPE3 CAN | BeMad tv, FDF, Divinity, Telecinco, Cuatro |
| 12671 V | `0x1F46` | `0x03F0` | RGE-CAT | RTVE-11 (RNE Cataluña) |

Notas de la tabla:

- **11347 H `0x08FF` y 11502 V `0x0321` llevan el mismo TSID `0x1450` (Asturias TDT), pero no son el mismo encoding:** en 11347 H, A7/A8 van en MPEG-2 720×576 con audio MPEG-1 Layer II; en 11502 V van en H.264 1920×1080 con AC-3. Son dos versiones del mismo mux regional (SD y HD).
- **0x0901 y 0x0902 comparten TSID `0x0001`** pero son feeds distintos (TVG y CyL7). No es un error: el TSID interno se repite entre operadores.
- **11382 H `0x09D8`** no lleva La 1 HD ni La 2 HD; por eso se abrevia como RTVE-7.
- **11347 H `0x0904`** tiene dos servicios llamados `3CatInfo` (uno de TV y otro de radio) con SIDs distintos. Es normal en el mux de 3Cat.
- **12548 V `0x02BD`** ya no es el mux antiguo de 8 servicios: ahora lleva también Inolvidable FM y `SQUIRREL_SERV_5` (10 servicios).
- **12671 V `0x1F44`** ya no lleva A3Series/BeMad: ahora es el mux de La Séptima/DKISS/Real Madrid TV/TEN + radios. El vídeo de A3Series/BeMad está en `0x1F45` (Mediaset) y en otros TPs.
- **12671 V `0x1F40` (ALERTA)** es el vídeo en bucle de Cellnex que avisa del cierre de los canales SD; RTVE también lo publicó en su web.
- **11222 H `0x080C`** emite en 1920×540 progresivo (no entrelazado), como una versión "squished" de 1920×1080; no lo he encontrado en la TDT terrestre ni en otros muxes.

## PIDs duplicados

En cuatro portadoras hay PIDs que llevan exactamente el mismo mux que otro PID del mismo TP. No son feeds nuevos. Curiosamente, los duplicados usan una CW distinta a la del PID principal, así que parecen una segunda emisión/redundancia del mismo mux, no un simple espejo de paquetes.

| TP | PID duplicado | Equivale a | TSID interno |
|---|---|---|---|
| 11222 H | `0x07F3` | `0x07E9` | `0x0455` (RGE EXTREMADURA) |
| 11222 H | `0x07F4` | `0x07EA` | `0x03F3` (RGE-LA RIOJA) |
| 11222 H | `0x07F5` | `0x07EB` | `0x03F5` (RGE MURCIA) |
| 11222 H | `0x07F6` | `0x07EC` | `0x03F8` (RGE VALENCIA) |
| 11302 H | `0x08E9` | `0x08DF` | `0x03F6` (RGE NAVARRA) |
| 11302 H | `0x08EA` | `0x08E0` | `0x03EA` (RGE ASTURIAS) |
| 11302 H | `0x08EB` | `0x08E1` | `0x044D` (RGE ARAGÓN) |
| 11302 H | `0x08EC` | `0x08E2` | `0x03EE` (RGE CANTABRIA) |
| 11675 H | `0x01AF` | `0x01A5` | `0x03F7` (RGE PAÍS VASCO) |
| 11675 H | `0x01B1` | `0x01A7` | `0x03F2` (RGE GALICIA) |
| 11382 H | `0x09E3` | `0x09D9` | `0x03EB` (RGE BALEARES) |
| 11382 H | `0x09E4` | `0x09DA` | `0x03ED` (GE-CASTILLA LA MANCHA) |
| 11382 H | `0x09E5` | `0x09DB` | `0x03E8` (RGE ANDALUCÍA) |
| 11382 H | `0x09E6` | `0x09DC` | `0x03EC` (RGE-CAST LEON) |

Los duplicados están incluidos en la columna "PIDs cifrados" de la tabla de portadoras, pero no en "Muxes distintos" ni en la tabla de feeds únicos.

## 12583 V: el mux 4K en T2-MI estándar

Desde la introducción de DVB-T2 en España, con el Mux 4K, este transpondedor ya no lleva el mux antiguo (La 1 UHD + Clan HD + DKISS + radios). Ahora lleva **solo los canales 4K + RNE Accesible**, y van re-encapsulados dentro de **T2-MI estándar**.

La forma de abrirlos es:

1. Abertis + clave (quitar BISS/DVB-CSA2).
2. T2-MI estándar (`tsp -I file entrada.ts -P t2mi -O salida.ts`, por ejemplo).
3. Abierto.

Servicios obtenidos después del T2-MI (TSID `0x9C40`, ~33,2 Mbps, 43 PIDs, 5 servicios):

| Servicio | SID | Proveedor | Vídeo | Audio / extras |
|---|---|---|---|---|
| A3 UHD | `0x0098` | A3Media | HEVC 3840×2160 main10 | E-AC-3 (spa/qaa) + comentario para discapacitados visuales, subtítulos DVB, teletexto |
| La 2 UHD | `0x9C41` | RTVE | HEVC 3840×2160 main10 | E-AC-3 (spa/qaa) + comentario, subtítulos DVB (spa/qaa) |
| La 1 UHD | `0x9C43` | RTVE | HEVC 3840×2160 main10 | E-AC-3 (spa/qaa) + comentario, **AC-4** (spa), subtítulos DVB (spa/qaa) |
| RNE Accesible | `0x9C45` | RTVE | AVC 1920×1080 | E-AC-3; aunque el tipo de servicio es "FM radio", lleva vídeo y audio de accesibilidad |
| Telecinco UHD | `0xA031` | Mediaset | HEVC 3840×2160 main10 | E-AC-3 (spa/qaa) + comentario, subtítulos DVB |

Se espera que, al añadir nuevos muxes en DVB-T2, Abertis haga lo mismo: Abertis + T2-MI + TS limpio.

## 12600 V: TDT Canarias

Aparentemente, 12600 V había sido desactivado hace años; según algunas fuentes, Canarias ya usaba otra red para transmitir su TDT. Lo he probado el 27 de noviembre de 2026 y **aún abre y funciona**.

- Portadora: 12600 MHz, V, SR 10200, FEC 3/4.
- TSID externo: `0xEA69`.
- PID externo: `0x1F49` (el antiguo feed 8009).
- TSID interno: `0x16AA`.
- Red: TDT TENERIFE.
- Servicios: TV Canaria, Canarias Radio La Autonómica, Radio Marca Regional, Atlántico Televisión HD, Atlántico Radio, Mírame Canarias HD.

En las listas de "softcams" aparece mucho "12599,76 V (COMO PID 8009)": el feed no estaba en 12599,760; sino que estaba en 12600 MHz. (Otros programas no mencionan 12600)

## 11382 H: feeds RGE

Recapturado el 7 de diciembre de 2026. Confirmado: **9 PIDs cifrados** (5 feeds principales + 4 duplicados), TSID externo `0xEA79`, 785.037 paquetes / 147,6 MB.

| PID externo | TSID interno | Red / NIT | Servicios |
|---|---|---|---|
| `0x09D8` | `0x041B` | RGE (nacional) | RTVE-7 |
| `0x09D9` | `0x03EB` | RGE BALEARES | RTVE-11 (RNE Baleares) |
| `0x09DA` | `0x03ED` | GE-CASTILLA LA MANCHA | RTVE-11 (RNE Castilla La Mancha) |
| `0x09DB` | `0x03E8` | RGE ANDALUCÍA | RTVE-11 (RNE Andalucía) |
| `0x09DC` | `0x03EC` | RGE-CAST LEON | RTVE-11 (RNE Castilla y León) |

Los cuatro duplicados (`0x09E3`-`0x09E6`) repiten Baleares, Castilla-La Mancha, Andalucía y Castilla y León; están en la tabla de [PIDs duplicados](#pids-duplicados). Los cinco feeds principales comparten una CW y los cuatro duplicados otra distinta.

# Otros servicios en estas portadoras

La portadora exterior etiqueta cada feed Abertis como un servicio `HS...`/`HSA...`:

| TP | Etiquetas de servicio del outer (cifradas) | PIDs que envuelven |
|---|---|---|
| 11222 H | HS125.25-28, HS125.35-38, HS125.50, HS125.60 | `0x07E9`-`0x07EC`, `0x07F3`-`0x07F6`, `0x0802`, `0x080C` |
| 11302 H | HS127.70-74, HS127.81-84 | `0x08DE`-`0x08E2`, `0x08E9`-`0x08EC` |
| 11347 H | HS128.2, HS128.3, HS128.5, HS128.6, HS128.8 | `0x08FE`, `0x08FF`, `0x0901`, `0x0902`, `0x0904` |
| 11382 H | HS129.20-24, HS129.31-34 | `0x09D8`-`0x09DC`, `0x09E3`-`0x09E6` |
| 11502 V | HS199.1 | `0x0321` |
| 11653 H | HSA-88L.1, HSA-88L.3 | `0x012D`, `0x012F` |
| 11675 H | HS88U.20, HS88U.21, HS88U.23, HS88U.31, HS88U.33 | `0x01A4`, `0x01A5`, `0x01A7`, `0x01AF`, `0x01B1` |
| 12548 V | HSA-65U1, HSA-65U2, HSA-65U3 | `0x02BD`, `0x02BE`, `0x02BF` |
| 12583 V | HSA190.1 | `0x1F48` |
| 12600 V | HS190c.1 | `0x1F49` |
| 12631 V | HSA-67.1, HSA-67.2, HSA-67.3 | `0x1F41`, `0x1F42`, `0x1F43` |
| 12671 V | HSA-68.0, HSA-68.1, HSA-68.2, HSA-68.3 | `0x1F40`, `0x1F44`, `0x1F45`, `0x1F46` |

Todos esos servicios ya estan abiertos en este documento.

Lo que si hay son **servicios adicionales en abierto**:

- **11222 H:** 8 radios RTVE en claro, etiquetadas `PRADO`: `R1`/`R5` de Valencia, Alicante y Castellón, más `R2` y `R3` nacionales.
- **11302 H:** 57 radios RTVE en claro, etiquetadas `PRADO` (`R1/R2/R3/R4/R5` de varias regiones).
- **11347 H:** `HS128.1` y `HS128.4` en claro, además del servicio de datos `0xFFFE`.
- **11382 H:** 57 radios RTVE en claro, etiquetadas `PRADO`, además del servicio de datos `0xFFFE`.
- **11675 H:** `HS88U.40` en claro, además de `0xFFFE`.
- **Todas:** PIDs `0x005B` y `0x005C` de *Scientific Atlanta EMM* en claro, y el servicio de datos `0xFFFE`.

Todos estos son son datos/radios de distribución.

Los EMM `0x005B`/`0x005C` no estan ligados a ningún servicio de estas capturas: son señalización de gestión de derechos (Scientific Atlanta) que viaja en la portadora. Estan fuera de los PAT.

# Anotaciones

El mecanismo interno es igual para absolutamente todo el lote: DVB-S2 normal, PIDs externos en abierto, paquetes interiores cerrados con BISS/DVB-CSA2.

- **No hace falta S2X, MIS ni PLS para las 12 portadoras de este lote.** La HVR-4000 (CX24116) las bloquea directamente.
> (Si hiciera falta, no esta en este lote, ver seccion justo abajo)
- **La misma CW se reutiliza en varios PIDs y varios TPs.** No asumas que una CW es exclusiva de un transpondedor; el analizador la empareja por contenido, no por etiqueta.
- **Los PIDs duplicados usan otra CW** distinta a la del feed principal. Es una pista de que son una segunda emisión/redundancia, no un simple espejo. Además, los 14 duplicados de 11222 H, 11302 H, 11382 H y 11675 H comparten la misma CW entre sí.
- **Agrupación de CW (sin valores):** en 11222 H, `0x07E9`-`0x07EB` y `0x0802` comparten CW, mientras que `0x07EC` y `0x080C` usan otra. En 11347 H los cinco feeds comparten una sola CW. En 11382 H, los cinco feeds principales (`0x09D8`-`0x09DC`) comparten una CW y los cuatro duplicados (`0x09E3`-`0x09E6`) comparten otra.
- **El TSID interno `0x041B`** (feeds nacionales RGE) aparece en 11222 H, 11302 H, 11382 H y 11675 H. Es el mismo mux nacional repetido en cuatro portadoras.
- **El TSID interno `0x1450`** (Asturias TDT) aparece en 11347 H y 11502 V, pero con encoding distinto (MPEG-2 SD vs H.264 HD).
- **`0x0001`** aparece en 11222 H (`0x080C`, HEVC), 11347 H (`0x0901` TVG y `0x0902` CyL7) y 12671 V (`0x1F40` ALERTA). No es un identificador único global; cada mux lo usa a su manera.
- **12583 V es el único T2-MI estándar del lote.** Los demás feeds son TS terrestres directos.
- **El outer TS etiqueta los feeds como `HSxxx`.** Esas etiquetas no son los nombres finales de los canales; son nombres de servicio de la portadora. No se que puede significar HS/HSA. (Algo que viene a mente es "High Speed", pero no creo, no se que podria significar la A (Adaptive?))

# Sin comprobar / Fallidos

Transpondedores que NO he podido bloquear o que no han funcionado en esta combinación de hardware actual (WinTV HVR-4000 PCI normal en Linux). Estos transpondedores están marcados como *NO PROBADOS*; en algún momento volveré a esto e intentaré sintonizarlos con otro hardware.

| Transpondedor | Parámetros (supuestos) | Diagnóstico / notas |
|---|---|---|
| 11342 H | 30000, 3/4 | **No lock**. Según internet es Abertis; probablemente MIS/PLS o inactivo. |
| 12084 V (antiguo 8008) | 16900, 3/4 | No activo ~**Carrier vacio. Hace lock**, pero no se detecta nada en la señal.~ `tsanalyze` devolvia los 40 Mbps de stuffing. El feed 8008 (`0x1F48`) está en 12583 V. El TP ya NO esta activo |
| 11496 H | 7884, 8/9 | No esta online? Movido? MIS/PLS? (RTPA). |
| 11422 H | 30000, 3/4, 16APSK | ¿Puede que ya no exista? 16APSK/DVB-S2X, fuera de la CX24116 (QPSK/8PSK). |
| 11510 V | 10000, 3/4 | ¿Sin señal? Feed de Abertis Telecom no recuperado en este barrido. |

La antigua entrada de **12599,76 V (8009)** queda resuelta: el feed esta en **12600 V**, no en 12599,760. Ver [12600 V](#12600-v-tdt-canarias).

# Hardware probado

| Dispositivo | Chip / plataforma | Resultado |
|---|---|---|
| Hauppauge WinTV-HVR-4000 (PCI) | Conexant CX24116 DVB-S2 | 12 portadoras del lote, lock directo con `sat-zap`; 53 PIDs cifrados abiertos. Es el receptor principal de este documento. |
| Dinobot 4K Twin (Enigma2, HiSilicon) | DVB-S2X, openATV | Usado históricamente para captura full-TS (`save allts`, `/proc/msp`). No es necesario para las 12 portadoras de este lote; sigue siendo útil para MIS/PLS/S2X y para comparar capturas. (Que usare en algun momento para probar las fallidas de nuevo) |
| Varios GTMedias (Blindscanning) | Ali(????) | Busqueda de transpondedores y servicios, principal razon para actualizar 12600V, tenia señal y hacia lock, quise ver que era. |

# Transpondedores confirmados especiales / No Abertis

Estos transpondedores llevan canales que NO son de Abertis.

| Transpondedor | Pars | Notas |
|---|---|---|
| 11330 H | 9141, 3/4 | Aragon TV, Radio Huesca, Teruel, Zaragoza |
| 11491 V | 7522, 8/9 | HDCASTILLA-LAMANCHA, Radio Castilla La Mancha (4) |

EN RESUMEN: Una tarjeta vieja de cojones de hace 20 años+ puede usarse para ver LA MAYORIA de TDTSAT.
