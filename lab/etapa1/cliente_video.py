#!/usr/bin/env python3
"""
Cliente DASH simplificado que simula um player de video adaptativo.
- Baixa o manifest
- Escolhe qualidade baseado no throughput medido
- Registra metricas de QoE
"""
import urllib.request
import urllib.error
import time
import sys
import os
import xml.etree.ElementTree as ET

SERVIDOR = 'http://10.0.0.10:8080'
import os
LOG_DIR = os.environ.get('LOG_DIR', '/tmp/logs')
LOG_DIR = '/tmp/logs'

def baixar_segmento(url):
    """Baixa um segmento e mede throughput."""
    inicio = time.time()
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            dados = resp.read()
        fim = time.time()
        duracao = fim - inicio
        tamanho = len(dados)
        throughput = (tamanho * 8) / duracao / 1000  # kbps
        return throughput, tamanho, duracao, None
    except urllib.error.URLError as e:
        return 0, 0, 0, str(e)

def escolher_qualidade(throughput_kbps):
    """
    Algoritmo ABR simples.
    stream0 = baixa qualidade  (~500kbps)
    stream2 = alta qualidade   (~2000kbps)
    """
    if throughput_kbps > 1500:
        return 'high', 2000
    else:
        return 'low', 500

def registrar_log(nome_cliente, segmento, qualidade,
                  throughput, duracao, erro):
    """Salva metricas em arquivo CSV."""
    os.makedirs(LOG_DIR, exist_ok=True)
    log_file = f'{LOG_DIR}/{nome_cliente}.csv'

    if not os.path.exists(log_file):
        with open(log_file, 'w') as f:
            f.write('timestamp,segmento,qualidade,'
                    'throughput_kbps,duracao_s,erro\n')

    with open(log_file, 'a') as f:
        timestamp = time.strftime('%H:%M:%S')
        f.write(f'{timestamp},{segmento},{qualidade},'
                f'{throughput:.1f},{duracao:.3f},{erro or ""}\n')

def main():
    if len(sys.argv) < 2:
        print('Uso: python3 cliente_video.py <nome_cliente>')
        print('Exemplo: python3 cliente_video.py cliente1')
        sys.exit(1)

    nome_cliente = sys.argv[1]
    throughput_atual = 1000  # assume 1Mbps inicial

    print(f'\n[{nome_cliente}] Iniciando download do manifest...')

    # Baixa manifest
    try:
        with urllib.request.urlopen(
                f'{SERVIDOR}/manifest.mpd', timeout=10) as resp:
            manifest = resp.read().decode()
        print(f'[{nome_cliente}] Manifest recebido!')
    except Exception as e:
        print(f'[{nome_cliente}] Erro ao baixar manifest: {e}')
        sys.exit(1)

    # Define segmentos baseado nos arquivos gerados pelo ffmpeg
    # stream0 = baixa qualidade, stream2 = alta qualidade
    total = 18
    segmentos_low  = [f'chunk-stream0-{i:05d}.m4s'
                      for i in range(1, total + 1)]
    segmentos_high = [f'chunk-stream2-{i:05d}.m4s'
                      for i in range(1, total + 1)]

    print(f'[{nome_cliente}] {total} segmentos disponiveis')
    print(f'[{nome_cliente}] Qualidade baixa : stream0 (~500kbps)')
    print(f'[{nome_cliente}] Qualidade alta  : stream2 (~2000kbps)\n')

    # Loop principal de download
    for i in range(total):
        qualidade, bitrate = escolher_qualidade(throughput_atual)

        if qualidade == 'high':
            segmento = segmentos_high[i]
        else:
            segmento = segmentos_low[i]

        url = f'{SERVIDOR}/{segmento}'
        throughput, tamanho, duracao, erro = baixar_segmento(url)

        if erro:
            print(f'[{nome_cliente}] Segmento {i+1:02d}/{total}: '
                  f'ERRO - {erro}')
            registrar_log(nome_cliente, i+1, qualidade,
                          0, 0, erro)
        else:
            throughput_atual = throughput
            print(f'[{nome_cliente}] Segmento {i+1:02d}/{total}: '
                  f'qualidade={qualidade:4s} '
                  f'throughput={throughput:8.0f} kbps '
                  f'tempo={duracao:.2f}s '
                  f'tamanho={tamanho/1000:.0f}KB')
            registrar_log(nome_cliente, i+1, qualidade,
                          throughput, duracao, None)

        # Simula tempo de reproducao do segmento (2 segundos)
        time.sleep(2)

    print(f'\n[{nome_cliente}] Download concluido!')
    print(f'[{nome_cliente}] Log salvo em {LOG_DIR}/{nome_cliente}.csv')

if __name__ == '__main__':
    main()
