#!/usr/bin/env python3
"""
Servidor HTTP que serve streaming de video DASH com video real.
Os segmentos ja devem estar em /tmp/video antes de iniciar.
"""
import http.server
import socketserver
import os
import sys
import time

DIRETORIO = '/tmp/video'
PORTA = 8080

class HandlerComLog(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f'[{time.strftime("%H:%M:%S")}] '
              f'{self.address_string()} - {format % args}')

def main():
    if not os.path.exists(f'{DIRETORIO}/manifest.mpd'):
        print(f'[!] Manifest nao encontrado em {DIRETORIO}')
        print('[!] Execute primeiro: python3 /lab/etapa1/preparar_video.py')
        sys.exit(1)

    os.chdir(DIRETORIO)
    print(f'\n[*] Servidor de video iniciado na porta {PORTA}')
    print(f'[*] Servindo arquivos de {DIRETORIO}')
    print(f'[*] Manifest disponivel em '
          f'http://10.0.0.10:{PORTA}/manifest.mpd\n')

    with socketserver.TCPServer(('', PORTA), HandlerComLog) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\n[*] Servidor encerrado.')

if __name__ == '__main__':
    main()
