import network
import socket
import time
import math
import random

# Função para ruído gaussiano
def gauss(mu=0, sigma=1):
    u1 = random.random()
    u2 = random.random()
    z0 = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
    return z0 * sigma + mu

# Conectar ao Wi-Fi
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
try:
    from wifi_config import WIFI_SSID, WIFI_PASSWORD
except ImportError:
    raise RuntimeError("Crie esp32/wifi_config.py a partir de wifi_config_example.py")

wifi.connect(WIFI_SSID, WIFI_PASSWORD)

while not wifi.isconnected():
    pass

print('Conectado ao Wi-Fi. IP:', wifi.ifconfig()[0])

# Criar socket servidor
addr = socket.getaddrinfo('0.0.0.0', 1234)[0][-1]
s = socket.socket()
s.bind(addr)
s.listen(1)
print("Aguardando conexão...")

conn, addr = s.accept()
print('Conectado a', addr)

# Geração do sinal
f = 1
A = 1
Fs = 50
t = 0

while True:
    value = A * math.cos(2 * math.pi * f * t) + gauss(0, 0.1)
    conn.send((str(value) + "\n").encode())  # Enviar como bytes
    t += 1 / Fs
    time.sleep(1 / Fs)
