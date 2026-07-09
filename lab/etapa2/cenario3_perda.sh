#!/bin/bash
# =============================================================
# Cenario 3: Perda de Pacotes
# Simula 10% de perda de pacotes no enlace do servidor
# usando tc/netem
# =============================================================

LOG_DIR="/tmp/logs/cenario3"
mkdir -p $LOG_DIR

echo "============================================"
echo " Cenario 3 — Perda de Pacotes"
echo " Perda: 10% dos pacotes descartados"
echo " Trafego concorrente: iperf em background"
echo "============================================"

# ---------------------------------------------
# APLICA DEGRADACAO COM tc/netem
# ---------------------------------------------
# loss 10%     : descarta aleatoriamente 10% dos pacotes
# 25%          : correlacao entre perdas consecutivas
#                (pacotes ruins tendem a vir em rajadas,
#                 como acontece em redes reais)
echo "[*] Aplicando perda de pacotes (10%)..."
tc qdisc add dev servidor-eth0 root netem \
   loss 10% 25%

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

python3 /lab/etapa1/cliente_video.py cliente1_c3 \
    > $LOG_DIR/cliente1.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente2_c3 \
    > $LOG_DIR/cliente2.txt 2>&1 &
python3 /lab/etapa1/cliente_video.py cliente3_c3 \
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
echo "[+] Cenario 3 concluido!"
echo "[+] Logs salvos em $LOG_DIR"
