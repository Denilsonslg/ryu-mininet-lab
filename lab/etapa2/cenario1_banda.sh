#!/bin/bash
# =============================================================
# Cenario 1: Limitacao de Banda
# Reduz o enlace do servidor para 1Mbps usando tc/tbf
# Gera trafego concorrente com iperf para disputar banda
# =============================================================

LOG_DIR="/tmp/logs/cenario1"
mkdir -p $LOG_DIR

echo "============================================"
echo " Cenario 1 — Limitacao de Banda"
echo " Banda: 1 Mbps no enlace servidor -> s2"
echo " Trafego concorrente: iperf em background"
echo "============================================"

# ---------------------------------------------
# APLICA DEGRADACAO COM tc/tbf NO SERVIDOR
# ---------------------------------------------
# tc qdisc add  : adiciona uma disciplina de fila
# dev servidor-eth0 : interface de rede do host servidor
# root          : aplica na fila raiz (saida)
# tbf           : Token Bucket Filter — limita banda
# rate 1mbit    : limite de 1 Mbps
# burst 32kbit  : tamanho do burst permitido
# latency 400ms : tempo maximo que um pacote pode esperar na fila
echo "[*] Aplicando limitacao de banda (1 Mbps)..."
tc qdisc add dev servidor-eth0 root tbf \
   rate 1mbit burst 32kbit latency 400ms

echo "[+] tc aplicado. Iniciando testes..."
echo ""

# ---------------------------------------------
# TRAFEGO CONCORRENTE COM IPERF
# ---------------------------------------------
# Inicia iperf em background em cada cliente
# -c : modo cliente
# -t 120 : dura 120 segundos (tempo suficiente para o streaming)
# -b 2M  : tenta usar 2 Mbps (disputa banda com o streaming)
echo "[*] Iniciando trafego concorrente iperf..."
iperf -c 10.0.0.10 -t 120 -b 2M \
    > $LOG_DIR/iperf_concorrente.txt 2>&1 &

IPERF_PID=$!
echo "[+] iperf rodando em background (PID $IPERF_PID)"
sleep 2

# ---------------------------------------------
# STREAMING DASH — 3 CLIENTES
# ---------------------------------------------
echo "[*] Iniciando streaming DASH..."

python3 /lab/etapa1/cliente_video.py cliente1_c1 \
    > $LOG_DIR/cliente1.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente2_c1 \
    > $LOG_DIR/cliente2.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente3_c1 \
    > $LOG_DIR/cliente3.txt 2>&1 &

echo "[+] Clientes iniciados. Aguardando conclusao..."
wait

# ---------------------------------------------
# COLETA DE METRICAS DE REDE
# ---------------------------------------------
echo "[*] Coletando metricas de rede..."

ping -c 10 -i 0.5 10.0.0.10 > $LOG_DIR/ping.txt 2>&1

# ---------------------------------------------
# REMOVE DEGRADACAO
# ---------------------------------------------
echo "[*] Removendo regras tc..."
tc qdisc del dev servidor-eth0 root 2>/dev/null

echo ""
echo "[+] Cenario 1 concluido!"
echo "[+] Logs salvos em $LOG_DIR"
