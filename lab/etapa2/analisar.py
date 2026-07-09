#!/usr/bin/env python3
import os, sys, csv, argparse
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

CENARIOS = {
    'baseline': {'label': 'Baseline (sem degradacao)', 'cor': 'green',  'pasta': 'baseline'},
    'cenario1': {'label': 'Cenario 1 - Banda 1 Mbps',  'cor': 'blue',   'pasta': 'cenario1'},
    'cenario2': {'label': 'Cenario 2 - Atraso 100ms',  'cor': 'orange', 'pasta': 'cenario2'},
    'cenario3': {'label': 'Cenario 3 - Perda 10%',     'cor': 'red',    'pasta': 'cenario3'},
}
CLIENTES = ['cliente1', 'cliente2', 'cliente3']

def ler_csv(caminho):
    dados = []
    if not os.path.exists(caminho):
        return dados
    with open(caminho, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                row['segmento']        = int(row['segmento'])
                row['throughput_kbps'] = float(row['throughput_kbps'])
                row['duracao_s']       = float(row['duracao_s'])
            except (ValueError, KeyError):
                continue
            dados.append(row)
    return dados

def carregar_cenario(log_dir, pasta_cenario):
    resultado = {}
    pasta = os.path.join(log_dir, pasta_cenario)
    for i, cliente in enumerate(CLIENTES):
        for caminho in [
            os.path.join(pasta, f'{cliente}.csv'),
            os.path.join(pasta, f'10.0.0.{i+1}.csv'),
        ]:
            dados = ler_csv(caminho)
            if dados:
                resultado[cliente] = dados
                break
    return resultado

def media_throughput(r):
    v = [x['throughput_kbps'] for x in r if x['throughput_kbps'] > 0]
    return np.mean(v) if v else 0

def contar_qualidade(r):
    h = sum(1 for x in r if x.get('qualidade') == 'high')
    l = sum(1 for x in r if x.get('qualidade') == 'low')
    return h, l

def media_duracao(r):
    v = [x['duracao_s'] for x in r if x['duracao_s'] > 0]
    return np.mean(v) if v else 0

def contar_erros(r):
    return sum(1 for x in r if x.get('erro') and x['erro'].strip())

# ── Grafico 1 ────────────────────────────────────────────────
def grafico_throughput_por_segmento(todos_dados, output_dir):
    fig, axes = plt.subplots(3, 1, figsize=(14, 14))
    for idx, cliente in enumerate(CLIENTES):
        ax = axes[idx]
        for cenario_key, cenario_info in CENARIOS.items():
            dados     = todos_dados.get(cenario_key, {})
            registros = dados.get(cliente, [])
            if not registros:
                continue
            segs = [r['segmento']        for r in registros]
            tps  = [r['throughput_kbps'] for r in registros]
            ax.plot(segs, tps, marker='o', markersize=4,
                    color=cenario_info['cor'], label=cenario_info['label'])
        ax.axhline(y=1500, color='gray', linestyle='--', linewidth=1,
                   label='Limiar ABR (1500 kbps)')
        ax.fill_between([1, 18], 0, 1500, alpha=0.05, color='red',
                        label='Zona baixa qualidade')
        ax.set_title(f'{cliente} — Throughput por Segmento',
                     fontsize=11, fontweight='bold')
        ax.set_xlabel('Segmento')
        ax.set_ylabel('Throughput (kbps)')
        ax.legend(fontsize=8, loc='upper right')
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        ax.set_xlim(1, 18)
    plt.suptitle('Throughput por Segmento — Por Cliente e Cenario',
                 fontsize=13, fontweight='bold')
    plt.tight_layout()
    p = os.path.join(output_dir, 'grafico1_throughput.png')
    plt.savefig(p, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[+] Salvo: {p}')

# ── Grafico 2 ────────────────────────────────────────────────
def grafico_qualidade_abr(todos_dados, output_dir):
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()
    for idx, (cenario_key, cenario_info) in enumerate(CENARIOS.items()):
        ax    = axes[idx]
        dados = todos_dados.get(cenario_key, {})
        for cliente in CLIENTES:
            registros = dados.get(cliente, [])
            if not registros:
                continue
            segs = [r['segmento'] for r in registros]
            qual = [1 if r.get('qualidade') == 'high' else 0 for r in registros]
            ax.step(segs, qual, where='post', label=cliente)
        ax.set_title(cenario_info['label'], fontsize=10, fontweight='bold')
        ax.set_xlabel('Segmento')
        ax.set_ylabel('Qualidade (1=high, 0=low)')
        ax.set_yticks([0, 1])
        ax.set_yticklabels(['low', 'high'])
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
    plt.suptitle('Qualidade ABR por Segmento — Comparativo de Cenarios',
                 fontsize=13, fontweight='bold')
    plt.tight_layout()
    p = os.path.join(output_dir, 'grafico2_qualidade_abr.png')
    plt.savefig(p, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[+] Salvo: {p}')

# ── Grafico 3 ────────────────────────────────────────────────
def grafico_comparativo_geral(todos_dados, output_dir):
    labels = [v['label'].split('-')[0].strip() for v in CENARIOS.values()]
    cores  = [v['cor'] for v in CENARIOS.values()]
    tps_m, dur_m, phigh, erros_t = [], [], [], []
    for cenario_key in CENARIOS:
        dados = todos_dados.get(cenario_key, {})
        tp, dur, hp, er = [], [], [], []
        for cliente in CLIENTES:
            regs = dados.get(cliente, [])
            if not regs:
                continue
            tp.append(media_throughput(regs))
            dur.append(media_duracao(regs))
            h, l = contar_qualidade(regs)
            total = h + l
            hp.append((h / total * 100) if total > 0 else 0)
            er.append(contar_erros(regs))
        tps_m.append(np.mean(tp)  if tp  else 0)
        dur_m.append(np.mean(dur) if dur else 0)
        phigh.append(np.mean(hp)  if hp  else 0)
        erros_t.append(sum(er))
    x   = np.arange(len(CENARIOS))
    fig, axes = plt.subplots(1, 3, figsize=(16, 6))
    axes[0].bar(x, tps_m, color=cores, alpha=0.8)
    axes[0].axhline(y=1500, color='gray', linestyle='--', linewidth=1, label='Limiar ABR')
    axes[0].set_title('Throughput Medio (kbps)', fontweight='bold')
    axes[0].set_xticks(x); axes[0].set_xticklabels(labels, rotation=15, ha='right', fontsize=8)
    axes[0].set_ylabel('kbps'); axes[0].legend(fontsize=8); axes[0].grid(True, alpha=0.3, axis='y')
    axes[1].bar(x, phigh, color=cores, alpha=0.8)
    axes[1].set_title('Segmentos em Alta Qualidade (%)', fontweight='bold')
    axes[1].set_xticks(x); axes[1].set_xticklabels(labels, rotation=15, ha='right', fontsize=8)
    axes[1].set_ylabel('%'); axes[1].set_ylim(0, 110); axes[1].grid(True, alpha=0.3, axis='y')
    axes[2].bar(x, dur_m, color=cores, alpha=0.8)
    axes[2].set_title('Duracao Media de Download (s)', fontweight='bold')
    axes[2].set_xticks(x); axes[2].set_xticklabels(labels, rotation=15, ha='right', fontsize=8)
    axes[2].set_ylabel('segundos'); axes[2].grid(True, alpha=0.3, axis='y')
    plt.suptitle('Comparativo Geral — Metricas de QoE por Cenario',
                 fontsize=13, fontweight='bold')
    plt.tight_layout()
    p = os.path.join(output_dir, 'grafico3_comparativo.png')
    plt.savefig(p, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[+] Salvo: {p}')

# ── Resumo CSV ───────────────────────────────────────────────
def gerar_relatorio_csv(todos_dados, output_dir):
    p = os.path.join(output_dir, 'resumo_qoe.csv')
    with open(p, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['cenario','cliente','throughput_medio_kbps','duracao_media_s',
                    'segmentos_high','segmentos_low','pct_high','erros'])
        for cenario_key, cenario_info in CENARIOS.items():
            dados = todos_dados.get(cenario_key, {})
            for cliente in CLIENTES:
                regs = dados.get(cliente, [])
                if not regs:
                    continue
                h, l  = contar_qualidade(regs)
                total = h + l
                w.writerow([cenario_info['label'], cliente,
                             f'{media_throughput(regs):.1f}',
                             f'{media_duracao(regs):.3f}',
                             h, l,
                             f'{(h/total*100):.1f}' if total > 0 else '0',
                             contar_erros(regs)])
    print(f'[+] Resumo salvo: {p}')

# ── Main ─────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--logs',   default='/tmp/logs')
    parser.add_argument('--output', default='./resultados')
    args = parser.parse_args()
    os.makedirs(args.output, exist_ok=True)
    print('============================================')
    print(f' Logs em  : {args.logs}')
    print(f' Saida em : {args.output}')
    print('============================================\n')
    todos_dados = {}
    for cenario_key, cenario_info in CENARIOS.items():
        dados = carregar_cenario(args.logs, cenario_info['pasta'])
        todos_dados[cenario_key] = dados
        total = sum(len(v) for v in dados.values())
        print(f'[*] {cenario_info["label"]}: {len(dados)} clientes, {total} registros')
    print()
    grafico_throughput_por_segmento(todos_dados, args.output)
    grafico_qualidade_abr(todos_dados, args.output)
    grafico_comparativo_geral(todos_dados, args.output)
    gerar_relatorio_csv(todos_dados, args.output)
    print('\n[+] Analise concluida!')

if __name__ == '__main__':
    main()
