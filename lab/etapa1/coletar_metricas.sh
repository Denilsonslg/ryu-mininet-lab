#!/bin/bash
# =============================================================
# Script de coleta de métricas de rede
# =============================================================

LOG_DIR="/tmp/logs"
SERVIDOR="10.0.0.10"
CLIENTES=("10.0.0.1" "10.0.0.2" "10.0.0.3")
NOMES=("cliente1" "cliente2" "cliente3")

mkdir -p $LOG_DIR

echo "============================================"
echo " Coleta de Métricas de Rede — $(date)"
echo "============================================"

# ---------------------------------------------
# 1. LATÊNCIA E PERDA DE PACOTES (ping)
# ---------------------------------------------
echo ""
echo "[*] Medindo latência e perda de pacotes..."
echo ""

for i in "${!CLIENTES[@]}"; do
    CLIENTE=${CLIENTES[$i]}
    NOME=${NOMES[$i]}
    LOG="$LOG_DIR/ping_${NOME}.txt"

    echo "--- $NOME ($CLIENTE) -> Servidor ($SERVIDOR) ---"
    
    ping -c 10 -i 0.5 $SERVIDOR > $LOG 2>&1
    
    # Extrai estatísticas
    PERDA=$(grep -oP '\d+(?=% packet loss)' $LOG)
    STATS=$(grep 'rtt' $LOG | awk -F'/' '{print $5}' | cut -d'/' -f1)
    RTT=$(grep 'rtt' $LOG | awk -F'/' '{print $5}')

    echo "  Perda de pacotes : ${PERDA}%"
    echo "  RTT mín/méd/máx  : $RTT ms"
    echo "  Log salvo em     : $LOG"
    echo ""
done

# ---------------------------------------------
# 2. THROUGHPUT (iperf)
# ---------------------------------------------
echo "[*] Medindo throughput com iperf..."
echo ""

for i in "${!CLIENTES[@]}"; do
    NOME=${NOMES[$i]}
    LOG="$LOG_DIR/iperf_${NOME}.txt"

    echo "--- $NOME -> Servidor ---"
    
    iperf -c $SERVIDOR -t 10 -i 2 > $LOG 2>&1
    
    # Extrai throughput final
    THROUGHPUT=$(grep -E 'Mbits/sec' $LOG | tail -1 | awk '{print $(NF-1), $NF}')
    
    echo "  Throughput : $THROUGHPUT"
    echo "  Log salvo em: $LOG"
    echo ""
done

# ---------------------------------------------
# 3. RESUMO FINAL
# ---------------------------------------------
RESUMO="$LOG_DIR/resumo_metricas.txt"

echo "============================================" | tee $RESUMO
echo " RESUMO DAS MÉTRICAS — $(date)" | tee -a $RESUMO
echo "============================================" | tee -a $RESUMO

for i in "${!CLIENTES[@]}"; do
    NOME=${NOMES[$i]}
    echo "" | tee -a $RESUMO
    echo "[$NOME]" | tee -a $RESUMO

    # Ping
    LOG_PING="$LOG_DIR/ping_${NOME}.txt"
    if [ -f $LOG_PING ]; then
        PERDA=$(grep -oP '\d+(?=% packet loss)' $LOG_PING)
        RTT=$(grep 'rtt' $LOG_PING | awk -F'/' '{print $5}')
        echo "  Latência (RTT)   : $RTT ms" | tee -a $RESUMO
        echo "  Perda de pacotes : ${PERDA}%" | tee -a $RESUMO
    fi

    # Iperf
    LOG_IPERF="$LOG_DIR/iperf_${NOME}.txt"
    if [ -f $LOG_IPERF ]; then
        THROUGHPUT=$(grep -E 'Mbits/sec' $LOG_IPERF | \
                     tail -1 | awk '{print $(NF-1), $NF}')
        echo "  Throughput       : $THROUGHPUT" | tee -a $RESUMO
    fi
done

echo ""
echo "============================================" | tee -a $RESUMO
echo " Todos os logs salvos em $LOG_DIR" | tee -a $RESUMO
echo "============================================" | tee -a $RESUMO
