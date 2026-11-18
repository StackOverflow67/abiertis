#!/usr/bin/env python3

# PUENTIS: conector Enigma2 > Abiertis.

# Enigma2 pide:  GET http://127.0.0.1:6767/0x7E9/CLAVE

# 1. Se busca el PID en la lista de canales.
# 2. Se abre la ref del StreamServer de Enigma2 (OpenWebIf).
# 3. Esa conexión se le pasa a Abiertis por STDIN.
# 4. La salida de Abiertis (STDOUT) se copia al cliente.

# LO IMPORTANTE ES EL RELLENO:
# un hilo aparte envía paquetes nulos de TS (PID 0x1FFF) siempre que no haya
# datos reales. Así el cliente nunca ve el socket parado, da igual que se esté
# abriendo el origen, que Abiertis tarde en arrancar o que la señal se caiga.
# Cuando vuelven los datos reales, el relleno se detiene solo.

# La lista de canales es un JSON así:
#
#	{
#		"PROGRAMAS": {
#			"0x7E9": {
#				"ref": "/1:0:C:BFF:EA74:1:CE40000:0:0:0:",
#				"pids": ["0x0000", "0x012C", "0x012D"]
#			}
#		}
#	}

# El PID exterior puede ser hexadecimal (0x7E9) o decimal (2025).

# EL STUFFING AUN NO ARREGLA EL PUTO PROBLEMA DE RECONEXION
# PERO CAMBIAR DE CANAL A UN CANAL DE DIFERENTE RESOLUCION LO ARREGLA (ALGUNAS VECES)
# NO SE POR QUE COÑO HUAWEI IMPLEMENTO EL VIDEO TAN MAL

# ACTUALIZACION: AHORA PUENTIS NO INTENTA LANZAR UN NUEVO THREAD CADA VEZ QUE HAY UNA RECONEXION
# EN TEORIA HAY COMO 11 TP DE ABERTIS
# CADA UNO, DA IGUAL EL PID, CREAA UN VMALLOC DE UNOS CUATRO MEGABYTES.

# OJO: PUENTIS NO puede arreglar el fallo de vmalloc/DMX_RecBuf de
# HiSilicon. En todos los caminos ya se cierra el upstream y se mata al
# decodificador; el que no devuelve el buffer de 4 MiB es el driver
# (hi_demux) / el StreamServer de Enigma2. Ver docs/HiSilicon-guerra.md.

# TODO ESTO ESTA PROBADO EN UN DECO DINOBOT 4K TWIN, OpenATV, procesador HiSilicon "bigfish" v0000

import argparse
import json
import os
import re
import select
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

LISTA_CANALES = "/etc/enigma2/lista_abiertis.json"

TAMA_TS = 188
PAQUETE_NULO = b"\x47\x1f\xff\x10" + b"\xff" * (TAMA_TS - 4)
INTERVALO_RELLENO = 0.25
PAQUETES_RELLENO = 10
TIEMPO_ESCRITURA = 20.0


def log(msg):
	sys.stderr.write("[PUENTIS] " + msg + "\n")
	sys.stderr.flush()


def a_pid(valor, donde):
	texto = str(valor).strip()
	if not texto:
		raise ValueError("%s: PID vacío" % donde)
	try:
		if texto.lower().startswith("0x"):
			pid = int(texto, 16)
		else:
			pid = int(texto, 10)
	except ValueError:
		try:
			pid = int(texto, 16)
		except ValueError:
			raise ValueError("%s: PID no válido: %r" % (donde, valor))
	if not 0 <= pid <= 0x1FFF:
		raise ValueError("%s: PID fuera de rango: %r" % (donde, valor))
	return pid


def cargar_canales(ruta):
	with open(ruta, "r", encoding="utf-8") as archivo:
		datos = json.load(archivo)
	if not isinstance(datos, dict):
		raise ValueError("%s: se esperaba un objeto JSON" % ruta)

	# Cuando estaba haciendo debug y eso habia escrito "PROGRAMS" en vez de "PROGRAMAS" en el JSON, asi que se acepta tanto "PROGRAMAS" como "PROGRAMS".
	datos = datos.get("PROGRAMS") or datos.get("PROGRAMAS") or datos
	if not isinstance(datos, dict):
		raise ValueError("%s: lista de canales no válida" % ruta)

	canales = {}
	for pid_exterior, entrada in datos.items():
		# Claves de metadatos como "COMENTARIO" no son canales.
		if not isinstance(entrada, dict):
			continue
		ref = str(entrada.get("ref", "")).strip()
		if not ref:
			raise ValueError("%s: el canal %r no tiene 'ref'"
			                 % (ruta, pid_exterior))
		canales[a_pid(pid_exterior, ruta)] = {
			"ref": ref,
			"pids": [a_pid(p, ruta) for p in entrada.get("pids", [])],
		}
	if not canales:
		raise ValueError("%s: no hay ningún canal" % ruta)
	return canales


def separar_host_puerto(valor):
	host, sep, puerto = valor.rpartition(":")
	if not sep or not puerto:
		raise SystemExit("se esperaba HOST:PUERTO, recibido %r" % valor)
	try:
		return host or "0.0.0.0", int(puerto)
	except ValueError:
		raise SystemExit("puerto no válido en %r" % valor)


def abrir_origen(ref, origen):
	# Abre la ref y devuelve el socket justo en el cuerpo de la respuesta.
	partes = urlsplit(ref)
	if partes.scheme:
		if partes.scheme != "http":
			raise OSError("solo se admite http://")
		host = partes.hostname or "127.0.0.1"
		puerto = partes.port or 80
		ruta = partes.path or "/"
		if partes.query:
			ruta += "?" + partes.query
	else:
		host, puerto = origen
		ruta = ref if ref.startswith("/") else "/" + ref

	sock = socket.create_connection((host, puerto), timeout=10)
	try:
		peticion = ("GET %s HTTP/1.0\r\nHost: %s:%d\r\n"
		            "Connection: close\r\n\r\n" % (ruta, host, puerto))
		sock.sendall(peticion.encode("latin1"))

		# Pasar byte a byte identico a Abiertis, que lo va a heredar como STDIN.
		cabeceras = b""
		while b"\r\n\r\n" not in cabeceras:
			trozo = sock.recv(1)
			if not trozo:
				raise OSError("ORIGEN CORTE SEÑAL O CORTE ALEATORIO")
			cabeceras += trozo

		estado = cabeceras.split(b"\r\n", 1)[0]
		if b" 200 " not in estado: raise OSError("el origen respondió: %s" % estado.decode("latin1", "replace"))
		if b"transfer-encoding:" in cabeceras.lower(): raise OSError("el origen usa 'chunked, el cual aun no esta soportado' (Y probablemente nunca estará)")
		sock.settimeout(None)
		return sock
	except BaseException:
		sock.close()
		raise


def detener(proceso):
	if proceso is None:
		return
	if proceso.poll() is None:
		proceso.terminate()
		try:
			proceso.wait(timeout=2)
		except subprocess.TimeoutExpired:
			proceso.kill()
			# Le damos un segundo toque, esto arregla lo de aguantar abierto y reabrir una nueva ses del StreamServer
			try:
				proceso.wait(timeout=2)
			except subprocess.TimeoutExpired:
				pass
	if proceso.stdout is not None:
		# ESTA MUERTO BIEN
		proceso.stdout.close()


def leer(flujo, espera=1.0):
	# Devuelve datos, b"" al terminar, o None si aun no hay nada.
	if not select.select([flujo], [], [], espera)[0]: return None
	return os.read(flujo.fileno(), TAMA_TS * 1024)
	# Enigma2 DEBERIA ser lo suficientemente listo como para entender que b"" (0 bytes/nulo) es que aun no hemos empezado a streamear y que deberia esperar un poco
	# Al menos en mi deco funciona, no me puedo asegurar que funcione en otros.


class Enviador:
	# Escribe al cliente y, si no hay datos reales, manda relleno.
	def __init__(self, wfile):
		# Enigma2 algunas veces puede dejar de reproducir si se cambia de datos reales a stuffing
		# Esto es un bug pendiente de arreglar, pero no se como.
		# ¿Igual podemos mandar un video falso arbitrario mientras esperamos señal?
		# Eso implicaria tener que leer los PMT con Python y reescribir .TS en directo. Eso seria horriblemente malo en el tema de NO PUTO EXPLOTAR el procesador de 1.3GHz Quad Core que apenas soporta estar encendido
		# Puede que escriba un helper estilo "abiertis-relleno" que sea algo como "abiertis-relleno --pid 0x1234" y devuelve un video estatico (Una foto o algo 30 frames por segundo) con el PMT editado para que el PID de video coincida con el anterior?
		self.wfile = wfile
		self.bloqueo = threading.Lock()
		self.ultimo = 0.0
		self.error = None
		self.parar = threading.Event()
		self.hilo = threading.Thread(target=self._rellenar, daemon=True)
		self.hilo.start()

	def enviar(self, datos):
		with self.bloqueo:
			if self.error is not None: raise self.error
			try:
				self.wfile.write(datos)
				self.wfile.flush()
				self.ultimo = time.monotonic()
			except (OSError, ValueError) as exc:
				self.error = exc
				raise

	def _rellenar(self):
		try:
			while not self.parar.wait(INTERVALO_RELLENO):
				if time.monotonic() - self.ultimo < INTERVALO_RELLENO:
					continue
				self.enviar(PAQUETE_NULO * PAQUETES_RELLENO)
		except (OSError, ValueError):
			pass


class Manejador(BaseHTTPRequestHandler):
	protocol_version = "HTTP/1.0"
	server_version = "puentis/0.2-DEVERDADDELABUENA-ALPHA-DEBUG"

	# Codigo copiad- quiero decir, inspirado por los miles de servidores web en Python que existen.

	def log_message(self, fmt, *args): log((fmt % args).strip())

	def do_GET(self):
		ruta = urlsplit(self.path).path
		coincidencia = re.fullmatch(
			r"/(?:0[xX])?([0-9a-fA-F]{1,4})/"
			r"([0-9a-fA-F]{12}(?:[0-9a-fA-F]{4})?)/?", ruta)
			# SE que puedo hacer el regex mas simple, pero no caigo en el como ahora mismo
		if not coincidencia:
			self.send_error(400, "se esperaba /0xPID/CLAVE")
			return

		pid = int(coincidencia.group(1), 16)
		clave = coincidencia.group(2)
		canal = self.server.canales.get(pid)
		if canal is None:
			self.send_error(404, "el PID 0x%04X no está configurado" % pid)
			return

		log("%s -> 0x%04X %s" % (self.client_address[0], pid, canal["ref"]))

		try:
			self.send_response(200)
			self.send_header("Content-Type", "video/mpeg") # Enigma2 literalmente ignora el header, pero por hacerlo bien, por si quieres streamear desde el deco a VLC o algo por el estilo (Que por cierto, funciona incluso en modo reposo)
			self.send_header("Connection", "close")
			self.end_headers()
			# Un cliente que deja de leer no puede bloquearnos para siempre.
			self.connection.settimeout(TIEMPO_ESCRITURA)
			# ESTO ES SOLO cuando ENIGMA2 deja de leer datos, no cuando se pierde la señal
		except OSError: return

		enviador = Enviador(self.wfile)
		# Si el decodificador muere al iniciarlo (señal caida, pasa con la lluvia), no
		# reabrimos el StreamServer cada segundo: cada apertura/cierre deja
		# un DMX_RecBuf de 4 MiB sin liberar en el kernel de HiSilicon.
		espera = 1.0 # Espera inicial; en el bucle crece 1, 2, 4, 8, 10 s para no repetir la captura sin parar.
		# AL DECIMO REINICIAR LA CARGA
		try:
			while enviador.error is None:
				proceso = None
				origen = None
				try:
					origen = abrir_origen(canal["ref"], self.server.origen)
					cmd = [self.server.conf.decodificador, "--pid", "0x%x" % pid, "--key", clave]
					if self.server.registro_decoder is None: cmd.append("--quiet")
					for pid_interior in canal["pids"]: cmd += ["--seleccionar-pid", str(pid_interior)]
					proceso = subprocess.Popen(
						cmd,
						stdin=origen,
						stdout=subprocess.PIPE,
						stderr=(self.server.registro_decoder
						        if self.server.registro_decoder is not None
						        else subprocess.DEVNULL),
					)
					origen.close()
					origen = None

					while True:
						trozo = leer(proceso.stdout)
						if trozo is None:
							if enviador.error is not None: break
							continue
						if not trozo:
							raise OSError("el decodificador termino")
						enviador.enviar(trozo)
						espera = 1.0
				except Exception as exc:
					if enviador.error is not None:
						break
					log("0x%04X: %s; reintentando" % (pid, exc))
				finally:
					detener(proceso)
					if origen is not None:
						origen.close()
				if enviador.error is None:
					time.sleep(espera)
					espera = min(espera * 2.0, 10.0)
		finally:
			enviador.parar.set()
			enviador.hilo.join(timeout=1)
		log("0x%04X: cliente desconectado" % pid)


class Servidor(ThreadingHTTPServer):
	daemon_threads = True
	allow_reuse_address = True

	def __init__(self, direccion, canales, conf, registro_decoder):
		self.canales = canales
		self.conf = conf
		self.origen = separar_host_puerto(conf.origen)
		self.registro_decoder = registro_decoder
		super().__init__(direccion, Manejador)


def principal():
	parser = argparse.ArgumentParser(description="PUENTIS: conector Enigma2 > Abiertis.")
	parser.add_argument("--escuchar", default="127.0.0.1:6767", metavar="HOST:PUERTO", help="dirección en la que escuchar (por defecto 127.0.0.1:6767)")
	parser.add_argument("--origen", default="127.0.0.1:8001", metavar="HOST:PUERTO", help="StreamServer por defecto (por defecto 127.0.0.1:8001)")
	parser.add_argument("--decodificador", default="/usr/bin/abiertis", help="binario de Abiertis")
	parser.add_argument("--canales", default=LISTA_CANALES, help="lista de canales JSON (por defecto %s)" % LISTA_CANALES)
	parser.add_argument("--registro-decoder", default=None, metavar="ARCHIVO", help="guarda la salida de error del decodificador en ARCHIVO")
	conf = parser.parse_args()

	try:
		canales = cargar_canales(conf.canales)
	except (OSError, ValueError) as exc:
		log("NO SE PUEde cargar %s: %s" % (conf.canales, exc))
		raise SystemExit(2)

	log("Cargados %d canales de %s" % (len(canales), conf.canales))

	registro = None
	if conf.registro_decoder:
		registro = open(conf.registro_decoder, "ab")

	servidor = Servidor(separar_host_puerto(conf.escuchar),
	                    canales, conf, registro)
	log("escuchando en %s:%d, origen %s:%d"
	    % (servidor.server_address[0], servidor.server_address[1],
	       servidor.origen[0], servidor.origen[1]))



	# BUCLE
	try: servidor.serve_forever()
	except KeyboardInterrupt: pass


if __name__ == "__main__":
	principal()
