"""Teste com conjunto de dados previamente disponível (lago com régua, Zenodo 10812125) no Raspberry Pi.

Rodar no Raspberry Pi, com o ambiente do projeto:
  cd ~/monitoramento_enchentes
  .venv/bin/python ~/lago_teste/teste_lago.py config            # cria raspberry/config-lago.json
  .venv/bin/python ~/lago_teste/teste_lago.py previa            # só mostra os níveis; não registra nada
  .venv/bin/python ~/lago_teste/teste_lago.py executar          # registra as 23 medições, com envio pela API (e-mail)

O config-lago.json é uma cópia do config.json com limite de 170 cm, fonte "images" e a calibração
da régua do lago. O config.json do coletor não é alterado.
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

APP = Path.home() / 'monitoramento_enchentes'
LAGO = Path(__file__).resolve().parent
CONFIG = APP / 'raspberry' / 'config.json'
CONFIG_LAGO = APP / 'raspberry' / 'config-lago.json'
IMAGEM_CALIBRACAO = LAGO / 'calibracao' / 'P23070113112310.jpg'   # 01/07/2023 13:11, régua 160,0 cm
NIVEL_CALIBRACAO = 160.0
LIMITE = 170.0

sys.path[:0] = [str(APP), str(APP / 'raspberry')]


def calibracao(ref):
    return dict(enabled=True, pixels_per_cm=1.081, reference_y=183.6, reference_level_cm=ref,
                roi=[122, 120, 132, 230], min_confidence=0.55)


def referencias():
    with open(LAGO / 'teste' / 'niveis_referencia.csv', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def cmd_config(args):
    dados = json.loads(CONFIG.read_text(encoding='utf-8'))
    dados.update(critical_level_cm=LIMITE, source_mode='images', calibration=calibracao(args.ref))
    CONFIG_LAGO.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'{CONFIG_LAGO} criado | limite {LIMITE} cm | histerese local {dados.get("hysteresis_cm")} cm | '
          f'nível na linha de referência {args.ref} cm | API configurada: {bool(dados.get("api_url"))} | '
          f'modelo: {dados.get("model") or "padrão"}')


def carregar():
    from configuration import load_config
    from ia.inference import Segmenter
    cfg = load_config(CONFIG_LAGO)
    return cfg, (Segmenter(cfg['model']) if cfg['model'] else Segmenter())


def cmd_previa(args):
    from regras_alerta import avaliar
    cfg, seg = carregar()
    print('Modelo:', seg.model.name)
    a = seg.analyze(IMAGEM_CALIBRACAO.read_bytes(), cfg['calibration'])['analysis']
    print(f'CALIBRAÇÃO: régua {NIVEL_CALIBRACAO:.1f} | estimado {a["nivel_cm"]} | linha d\'água {a["waterline_px"]} | '
          f'água {100*a["water_fraction"]:.1f}% | cobertura {a["surface_coverage"]:.2f} | {a["reason"] or "ok"}')
    if a['valid']:
        d = a['nivel_cm'] - NIVEL_CALIBRACAO
        if abs(d) > 1:
            print(f'  Diferença de {d:+.1f} cm: rode "config --ref {NIVEL_CALIBRACAO - d:.1f}" e repita a prévia.')
    ativo, erros, linhas = 0, [], []
    for r in referencias():
        a = seg.analyze((LAGO / 'teste' / r['arquivo']).read_bytes(), cfg['calibration'])['analysis']
        evento = ''
        if a['valid']:
            disparou, novo = avaliar(a['nivel_cm'], LIMITE, cfg['hysteresis_cm'], ativo)
            evento = 'ALERTA' if disparou else ('NORMALIZA' if ativo and not novo else '')
            ativo = novo
            erros.append(abs(a['nivel_cm'] - float(r['nivel_regua_cm'])))
        linhas.append([r['ordem'], r['data_hora'], r['nivel_regua_cm'], a['nivel_cm'], a['waterline_px'],
                       round(100*a['water_fraction'], 1), round(a['surface_coverage'], 2), a['reason'], evento])
        print(' | '.join(str(x) for x in linhas[-1]))
    if erros:
        print(f'Válidas: {len(erros)}/{len(linhas)} | erro médio absoluto {sum(erros)/len(erros):.2f} cm | máximo {max(erros):.2f} cm')
    saida = LAGO / f'previa_{datetime.now():%Y%m%d_%H%M%S}.csv'
    with open(saida, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ordem', 'data_hora', 'nivel_regua_cm', 'nivel_estimado_cm', 'linha_agua_px', 'agua_pct',
                    'cobertura', 'motivo', 'evento_previsto'])
        w.writerows(linhas)
    print('Salvo em', saida)


def cmd_executar(args):
    ativo = subprocess.run(['systemctl', 'is-active', '--quiet', 'enchentes-coletor']).returncode == 0
    if ativo:
        sys.exit('Pare o coletor antes: sudo systemctl stop enchentes-coletor')
    entrada = LAGO / '_entrada'
    entrada.mkdir(exist_ok=True)
    saida = LAGO / f'resultado_{datetime.now():%Y%m%d_%H%M%S}.csv'
    with open(saida, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ordem', 'arquivo', 'data_hora_imagem', 'nivel_regua_cm', 'processado_em', 'log'])
        for i, r in enumerate(referencias()):
            for p in entrada.iterdir():
                p.unlink()
            (entrada / r['arquivo']).write_bytes((LAGO / 'teste' / r['arquivo']).read_bytes())
            inicio = datetime.now().isoformat(timespec='seconds')
            p = subprocess.run([sys.executable, str(APP / 'raspberry' / 'main.py'), '--config', str(CONFIG_LAGO),
                                '--source', 'images', '--input-dir', str(entrada), '--once'],
                               cwd=APP, capture_output=True, text=True)
            log = ' / '.join(l.split(' ', 3)[-1] for l in (p.stdout + p.stderr).splitlines()
                             if any(k in l for k in ('Nível', 'Segmentação salva', 'Falha', 'Registros enviados')))
            w.writerow([r['ordem'], r['arquivo'], r['data_hora'], r['nivel_regua_cm'], inicio, log])
            f.flush()
            print(r['ordem'], r['data_hora'], 'régua', r['nivel_regua_cm'], '|', log)
            if i < 22:
                time.sleep(args.intervalo)
    print('Salvo em', saida, '| Religue o coletor: sudo systemctl start enchentes-coletor')


p = argparse.ArgumentParser()
s = p.add_subparsers(dest='cmd', required=True)
c = s.add_parser('config'); c.add_argument('--ref', type=float, default=NIVEL_CALIBRACAO); c.set_defaults(f=cmd_config)
s.add_parser('previa').set_defaults(f=cmd_previa)
e = s.add_parser('executar'); e.add_argument('--intervalo', type=float, default=60); e.set_defaults(f=cmd_executar)
a = p.parse_args()
a.f(a)
