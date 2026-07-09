#!/usr/bin/env python3
"""
Analise Etapa 3: compara baseline vs etapa3 (com QoS ativo).
Uso: python3 analisar_etapa3.py
"""
import os, csv
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR  = os.path.expanduser('~/ryu-mininet-lab/lab')
CENARIOS  = {
    'Baseline':        os.path.join(BASE_DIR, 'etapa2', 'baseline'),
    'Com QoS (E3)':    os.path.join(BASE_DIR, 'etapa3'),
}
CLIENTES  = ['cliente1', 'cliente2', 'cliente3']
CORES     = {'Baseline': 'green', 'Com QoS (E3)': 'blue'}
OUT_DIR   = os.path.join(BASE_DIR, 'etapa3', 'resultados')
os.makedirs(OUT_DIR, exist_ok=True)

def ler(pasta, cliente):
    for nome in [f'{cliente}.csv', f'10.0.0.{CLIENTES.index(cliente)+1}.csv']:
        path = os.path.join(pasta, nome)
        if not os.path.exists(path):
            continue
        rows = []
        with open(path) as f:
            for r in csv.DictReader(f):
                try:
                    r['segmento']        = int(r['segmento'])
                    r['throughput_kbps'] = float(r['throughput_kbps'])
                    r['duracao_s']       = float(r['duracao_s'])
                    rows.append(r)
                except:
                    pass
        return rows
    return []

# ── Grafico 1: throughput por segmento ──────────────────────
fig, axes = plt.subplots(3, 1, figsize=(12, 12))
for idx, cliente in enumerate(CLIENTES):
    ax = axes[idx]
    for label, pasta in CENARIOS.items():
        rows = ler(pasta, cliente)
        if not rows:
            continue
        # agrupa por segmento (pega o maior throughput de cada segmento)
        segs = sorted(set(r['segmento'] for r in rows))
        tps  = [max(r['throughput_kbps'] for r in rows if r['segmento']==s) for s in segs]
        ax.plot(segs, tps, marker='o', markersize=4,
                color=CORES[label], label=label)
    ax.axhline(1500, color='gray', linestyle='--', linewidth=1, label='Limiar ABR')
    ax.fill_between([1,18], 0, 1500, alpha=0.05, color='red')
    ax.set_title(f'{cliente}', fontweight='bold')
    ax.set_xlabel('Segmento'); ax.set_ylabel('Throughput (kbps)')
    ax.legend(fontsize=8); ax.grid(True, alpha=0.3)
    ax.set_ylim(bottom=0); ax.set_xlim(1, 18)
plt.suptitle('Throughput por Segmento — Baseline vs Com QoS', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, 'g1_throughput.png'), dpi=150, bbox_inches='tight')
plt.close()
print('[+] g1_throughput.png')

# ── Grafico 2: qualidade ABR ─────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for idx, (label, pasta) in enumerate(CENARIOS.items()):
    ax = axes[idx]
    for cliente in CLIENTES:
        rows = ler(pasta, cliente)
        if not rows:
            continue
        segs = sorted(set(r['segmento'] for r in rows))
        qual = [1 if any(r['qualidade']=='high' for r in rows if r['segmento']==s) else 0 for s in segs]
        ax.step(segs, qual, where='post', label=cliente)
    ax.set_title(label, fontweight='bold')
    ax.set_xlabel('Segmento'); ax.set_ylabel('Qualidade (1=high, 0=low)')
    ax.set_yticks([0,1]); ax.set_yticklabels(['low','high'])
    ax.legend(fontsize=8); ax.grid(True, alpha=0.3)
plt.suptitle('Qualidade ABR — Baseline vs Com QoS', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, 'g2_qualidade.png'), dpi=150, bbox_inches='tight')
plt.close()
print('[+] g2_qualidade.png')

# ── Grafico 3: comparativo geral ─────────────────────────────
labels, cores_list, tps_m, dur_m, phigh = [], [], [], [], []
for label, pasta in CENARIOS.items():
    tp, dur, hp = [], [], []
    for cliente in CLIENTES:
        rows = ler(pasta, cliente)
        if not rows:
            continue
        vals = [r['throughput_kbps'] for r in rows if r['throughput_kbps']>0]
        if vals: tp.append(np.mean(vals))
        dvals = [r['duracao_s'] for r in rows if r['duracao_s']>0]
        if dvals: dur.append(np.mean(dvals))
        h = sum(1 for r in rows if r['qualidade']=='high')
        t = len(rows)
        if t: hp.append(h/t*100)
    labels.append(label)
    cores_list.append(CORES[label])
    tps_m.append(np.mean(tp)   if tp  else 0)
    dur_m.append(np.mean(dur)  if dur else 0)
    phigh.append(np.mean(hp)   if hp  else 0)

x   = np.arange(len(labels))
fig, axes = plt.subplots(1, 3, figsize=(14, 5))
axes[0].bar(x, tps_m, color=cores_list, alpha=0.8)
axes[0].axhline(1500, color='gray', linestyle='--', linewidth=1)
axes[0].set_title('Throughput Medio (kbps)', fontweight='bold')
axes[0].set_xticks(x); axes[0].set_xticklabels(labels); axes[0].grid(True, alpha=0.3, axis='y')

axes[1].bar(x, phigh, color=cores_list, alpha=0.8)
axes[1].set_title('Segmentos Alta Qualidade (%)', fontweight='bold')
axes[1].set_xticks(x); axes[1].set_xticklabels(labels)
axes[1].set_ylim(0,110); axes[1].grid(True, alpha=0.3, axis='y')

axes[2].bar(x, dur_m, color=cores_list, alpha=0.8)
axes[2].set_title('Duracao Media Download (s)', fontweight='bold')
axes[2].set_xticks(x); axes[2].set_xticklabels(labels); axes[2].grid(True, alpha=0.3, axis='y')

plt.suptitle('Comparativo Geral — Baseline vs Com QoS', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, 'g3_comparativo.png'), dpi=150, bbox_inches='tight')
plt.close()
print('[+] g3_comparativo.png')
print(f'\n[+] Graficos salvos em {OUT_DIR}')
