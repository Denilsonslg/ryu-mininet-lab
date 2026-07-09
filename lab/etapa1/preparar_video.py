#!/usr/bin/env python3
"""
Prepara os segmentos DASH antes de iniciar o Mininet.
Execute este script no terminal do container ANTES de subir o Mininet.
"""
import os
import sys
import subprocess

DIRETORIO = '/tmp/video'
VIDEO_ORIGINAL = '/lab/etapa1/video.mp4'

def segmentar_video():
    os.makedirs(DIRETORIO, exist_ok=True)

    print('[*] Segmentando video com ffmpeg...')
    print('[*] Isso pode demorar alguns segundos...\n')

    comando = [
        'ffmpeg', '-i', VIDEO_ORIGINAL,
        '-y',
        '-c:v', 'libx264',
        '-c:a', 'aac',
        '-map', '0:v', '-map', '0:a',
        '-b:v:0', '500k',
        '-s:v:0', '640x360',
        '-map', '0:v', '-map', '0:a',
        '-b:v:1', '2000k',
        '-s:v:1', '1280x720',
        '-seg_duration', '2',
        '-use_template', '1',
        '-use_timeline', '1',
        '-f', 'dash',
        f'{DIRETORIO}/manifest.mpd'
    ]

    resultado = subprocess.run(comando,
                               capture_output=True,
                               text=True)

    if resultado.returncode != 0:
        print('[!] Erro ao segmentar video:')
        print(resultado.stderr[-500:])
        sys.exit(1)

    print('[+] Video segmentado com sucesso!')
    print(f'[+] Arquivos gerados em {DIRETORIO}:')
    for arquivo in sorted(os.listdir(DIRETORIO)):
        tamanho = os.path.getsize(f'{DIRETORIO}/{arquivo}')
        print(f'    {arquivo} ({tamanho/1000:.0f} KB)')

if __name__ == '__main__':
    if not os.path.exists(VIDEO_ORIGINAL):
        print(f'[!] Video nao encontrado em {VIDEO_ORIGINAL}')
        sys.exit(1)
    segmentar_video()
    print('\n[+] Pronto! Agora inicie o Mininet e rode o servidor.')
