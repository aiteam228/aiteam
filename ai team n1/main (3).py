#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Запуск «ИИ-команды» как локального веб-приложения.

Само приложение целиком живёт в index.html (это статичная страница:
все агенты, кнопки и хранение ключей работают прямо в браузере).
Python здесь нужен только как мини-сервер, который отдаёт страницу
браузеру по адресу http://localhost:8000 — как «main» для запуска.

Использование:
    python main.py            # сервер на http://localhost:8000 + открыть браузер
    python main.py 8080       # запустить на своём порту

Тот же адрес открывается и с телефона в одной Wi-Fi сети:
адрес для телефона сервер напечатает при запуске.
"""
import http.server
import os
import socket
import socketserver
import sys
import webbrowser

# все файлы отдаём из той папки, где лежит main.py и index.html
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# иконка для запроса /favicon.ico (браузеры спрашивают её даже при
# наличии <link rel="icon"> в HTML) — чтобы в логе не было «404 File not found»
FAVICON_SVG = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
               b'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
               b'<stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#8b5cf6"/>'
               b'</linearGradient></defs>'
               b'<rect width="64" height="64" rx="14" fill="#0b1020"/>'
               b'<rect x="8" y="18" width="48" height="34" rx="10" fill="url(#g)"/>'
               b'<circle cx="24" cy="35" r="6" fill="#0b1020"/>'
               b'<circle cx="40" cy="35" r="6" fill="#0b1020"/>'
               b'<rect x="30" y="6" width="4" height="10" rx="2" fill="url(#g)"/>'
               b'<circle cx="32" cy="6" r="4" fill="#22d3ee"/>'
               b'</svg>')

PORT = 8000
if len(sys.argv) > 1:
    try:
        PORT = int(sys.argv[1])
    except ValueError:
        print('Не понял порт «%s», запускаю на 8000' % sys.argv[1])


def find_free_port(start):
    """Если порт занят — ищем ближайший свободный (максимум +50)."""
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('', port))
                return port
            except OSError:
                continue
    return start


def lan_ip():
    """IP этого компьютера в локальной сети (для открытия с телефона)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))  # данные не отправляются — просто выбор маршрута
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


PORT = find_free_port(PORT)

# .html отдаём с явным charset=utf-8, чтобы русские буквы гарантированно работали
class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        '.html': 'text/html; charset=utf-8',
        '.js': 'text/javascript; charset=utf-8',
        '.md': 'text/markdown; charset=utf-8',
    }

    def _serve_favicon(self, with_body):
        self.send_response(200)
        self.send_header('Content-Type', 'image/svg+xml')
        self.send_header('Content-Length', str(len(FAVICON_SVG)))
        self.send_header('Cache-Control', 'public, max-age=86400')
        self.end_headers()
        if with_body:
            self.wfile.write(FAVICON_SVG)

    def do_GET(self):
        if self.path.split('?')[0] in ('/favicon.ico', '/favicon.svg'):
            self._serve_favicon(True)
            return
        super().do_GET()

    def do_HEAD(self):
        if self.path.split('?')[0] in ('/favicon.ico', '/favicon.svg'):
            self._serve_favicon(False)
            return
        super().do_HEAD()

    def log_message(self, fmt, *args):  # тише в консоли: только не-200
        if args and args[1] not in ('200', '304'):
            sys.stderr.write('⚠ %s\n' % (fmt % args))


socketserver.ThreadingTCPServer.allow_reuse_address = True

ip = lan_ip()
print('🛰️  ИИ-команда запущена как веб-приложение:', flush=True)
print('    На этом компьютере:  http://localhost:%d/' % PORT, flush=True)
if ip:
    print('    С телефона (тот же Wi-Fi):  http://%s:%d/' % (ip, PORT), flush=True)
else:
    print('    С телефона:  http://<IP-этого-компьютера>:%d/  (IP покажет «ipconfig»/«ifconfig»)' % PORT, flush=True)
print('    (браузер на компьютере откроется сам; если нет — скопируйте адрес выше)', flush=True)
print('    Останов: Ctrl+C', flush=True)

# слушаем все интерфейсы (0.0.0.0), чтобы страница открывалась и с телефона
with socketserver.ThreadingTCPServer(('0.0.0.0', PORT), Handler) as httpd:
    webbrowser.open('http://localhost:%d/' % PORT)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\nСервер остановлен.')
