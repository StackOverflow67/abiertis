## Compilar

PC (básico):

```bash
gcc -O2 -o abiertis abiertis.c
```

Decodificadores ARM (flags recomendadas, ver [rendimiento.md](rendimiento.md)):

```bash
arm-linux-gnueabihf-gcc -O3 -funroll-loops -march=armv7-a -mfpu=neon -marm -pthread -o abiertis abiertis.c
```

### Rendimiento por flags (deco ARM de 32 bits)

Un binario por variante, tres pasadas con `time`, tiempo `user`. Entrada: captura de TP completo de 488 787 968 bytes, descifrando un PID. Todas las variantes producen la misma salida (mismo sha256).

| Variante | Flags | user medio (s) | vs A | MB/s de entrada |
|:--------:|-------|---------------:|-----:|----------------:|
| A | `-O2 -march=armv7-a -mfpu=neon -marm` (base) | 15,10 | — | 32,4 |
| B | `-O3 -march=armv7-a -mfpu=neon -marm` | 13,43 | −11,0% | 36,4 |
| C | `-O2 -march=armv7-a -mfpu=neon -mthumb` | 15,46 | +2,4% | 31,6 |
| D | `-O2 -march=armv7-a -mfpu=vfpv3 -marm` (sin NEON) | 16,39 | +8,6% | 29,8 |
| **E** | **`-O3 -funroll-loops -march=armv7-a -mfpu=neon -marm`** | **12,74** | **−15,6%** | **38,4** |
| F | `-O2 -fvect-cost-model=dynamic -march=armv7-a -mfpu=neon -marm` | 14,93 | −1,1% | 32,7 |
| G | `-O3 -mcpu=cortex-a53 -mfpu=neon-fp-armv8 -marm` | 13,45 | −10,9% | 36,3 |

Los MB/s son de entrada: solo se descifra el PID objetivo y el resto se lee y se descarta.
