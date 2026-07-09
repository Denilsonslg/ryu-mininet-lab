#!/bin/bash
# =============================================================
# Remove todas as regras tc aplicadas
# Execute entre cenarios para garantir um estado limpo
# =============================================================

echo "[*] Removendo regras tc..."

# del dev servidor-eth0 root : remove a fila raiz da interface
# 2>/dev/null : suprime erro caso nao haja regra aplicada
tc qdisc del dev servidor-eth0 root 2>/dev/null

echo "[+] tc limpo!"
