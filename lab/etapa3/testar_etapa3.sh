#!/bin/bash
# =============================================================
# Teste da Etapa 3 — Controle SDN com QoS
# O controlador detecta degradacao e age automaticamente
# =============================================================

LOG_DIR="/tmp/logs/etapa3"
mkdir -p $LOG_DIR

echo "============================================"
echo " Etapa 3 — Controle SDN com QoS"
echo " O controlador age automaticamente"
echo "============================================"
echo ""

# Inicia trafego concorrente para forcar degradacao
echo "[*] Iniciando trafego concorrente (iperf)..."
iperf -c 10.0.0.10 -t 120 -b 5M > $LOG_DIR/iperf.txt 2>&1 &
echo "[+] iperf rodando em background"
sleep 2

# Inicia os clientes DASH
echo "[*] Iniciando clientes DASH..."
python3 /lab/etapa1/cliente_video.py cliente1_e3 > $LOG_DIR/cliente1.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente2_e3 > $LOG_DIR/cliente2.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente3_e3 > $LOG_DIR/cliente3.txt 2>&1 &

echo "[+] Clientes rodando. Aguardando conclusao..."
wait

echo ""
echo "[+] Teste concluido! Logs em $LOG_DIR"
