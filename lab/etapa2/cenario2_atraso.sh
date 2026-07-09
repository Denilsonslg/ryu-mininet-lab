#!/bin/bash
# =============================================================
# Cenario 2: Atraso Alto + Jitter
# Adiciona 100ms de atraso e 20ms de variacao (jitter)
# usando tc/netem no enlace do servidor
# =============================================================

LOG_DIR="/tmp/logs/cenario2"
mkdir -p $LOG_DIR

echo "============================================"
echo " Cenario 2 — Atraso Alto + Jitter"
echo " Atraso: 100ms + 20ms de jitter"
echo " Trafego concorrente: iperf em background"
echo "============================================"

# ---------------------------------------------
# APLICA DEGRADACAO COM tc/netem
# ---------------------------------------------
# netem = Network Emulator, simula condicoes ruins de rede
# delay 100ms  : adiciona 100ms de atraso em cada pacote
# 20ms         : variacao aleatoria de +/- 20ms (jitter)
# distribution normal : a variacao segue uma curva normal
echo "[*] Aplicando atraso e jitter..."
tc qdisc add dev servidor-eth0 root netem \
   delay 100ms 20ms distribution normal

echo "[+] tc aplicado. Iniciando testes..."
echo ""

# ---------------------------------------------
# TRAFEGO CONCORRENTE COM IPERF
# ---------------------------------------------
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

python3 /lab/etapa1/cliente_video.py cliente1_c2 \
    > $LOG_DIR/cliente1.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente2_c2 \
    > $LOG_DIR/cliente2.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente3_c2 \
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
echo "[+] Cenario 2 concluido!"
echo "[+] Logs salvos em $LOG_DIR"
