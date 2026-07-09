#!/bin/bash
# =============================================================
# Script de automação da Etapa 1
# Sobe o ambiente completo de streaming com SDN
# =============================================================

echo "============================================"
echo " Etapa 1 — Ambiente de Streaming com SDN"
echo "============================================"
echo ""

# ---------------------------------------------
# 1. VERIFICA DEPENDÊNCIAS
# ---------------------------------------------
echo "[*] Verificando dependências..."

for cmd in ryu-manager mn ovs-vsctl ffmpeg iperf python3; do
    if command -v $cmd &> /dev/null; then
        echo "  [+] $cmd encontrado"
    else
        echo "  [!] $cmd NÃO encontrado — verifique a instalação"
        exit 1
    fi
done

# Verifica vídeo
if [ ! -f /lab/etapa1/video.mp4 ]; then
    echo "  [!] video.mp4 não encontrado em /lab/etapa1/"
    exit 1
else
    echo "  [+] video.mp4 encontrado"
fi

echo ""
echo "[+] Todas as dependências OK!"
echo ""

# ---------------------------------------------
# 2. LIMPA ESTADO ANTERIOR
# ---------------------------------------------
echo "[*] Limpando estado anterior..."
mn -c > /dev/null 2>&1
rm -rf /tmp/video /tmp/logs
mkdir -p /tmp/logs
echo "[+] Ambiente limpo!"
echo ""

# ---------------------------------------------
# 3. INSTRUÇÕES DE USO
# ---------------------------------------------
echo "============================================"
echo " INSTRUÇÕES DE EXECUÇÃO"
echo "============================================"
echo ""
echo " Abra 3 terminais dentro do contêiner:"
echo " (docker exec -it ryu-lab bash)"
echo ""
echo " TERMINAL 1 — Controlador Ryu:"
echo "   ryu-manager --observe-links /lab/etapa1/controlador.py"
echo ""
echo " TERMINAL 2 — Mininet:"
echo "   mn --custom /lab/etapa1/topologia.py --topo qoe \\"
echo "      --controller=remote,ip=127.0.0.1,port=6633 \\"
echo "      --switch ovsk --mac --link tc"
echo ""
echo "   Depois no prompt mininet>:"
echo "   servidor python3 /lab/etapa1/servidor_video.py &"
echo "   cliente1 python3 /lab/etapa1/cliente_video.py cliente1 &"
echo "   cliente2 python3 /lab/etapa1/cliente_video.py cliente2 &"
echo "   cliente3 python3 /lab/etapa1/cliente_video.py cliente3 &"
echo ""
echo " TERMINAL 3 — Métricas:"
echo "   No prompt mininet>:"
echo "   cliente1 bash /lab/etapa1/coletar_metricas.sh"
echo ""
echo "============================================"
echo " Logs serão salvos em /tmp/logs/"
echo "============================================"
echo ""
