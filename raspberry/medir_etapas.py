"""Tempo de cada etapa da análise de uma imagem na Raspberry Pi, sobre originais já gravados.

Repete, com um cronômetro em cada etapa, o que Segmenter.analyze (ia/inference.py) faz em cada ciclo:
  pré-processamento: decodificação do JPEG e redimensionamento para a entrada do modelo;
  inferência: set_tensor + invoke + get_tensor (o mesmo trecho que o coletor registra em inference_ms);
  pós-processamento: redução 384 -> 256, nível (argmax e linha d'água), qualidade da imagem e
  imagens de saída (máscara, sobreposição, miniatura, PNG e base64).

Usa o modelo, a calibração e a pasta de originais do raspberry/config.json, com o mesmo número de
threads do coletor. Não usa a câmera e não altera configuração, banco, originais nem serviços:
grava só o resultado em runtime/medicoes/.

Uso, na raiz do projeto na Pi:
  .venv/bin/python raspberry/medir_etapas.py --n 30 --conferir 10 --obs "câmera desconectada"
"""
import argparse
import base64
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'raspberry'))
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from configuration import load_config  # noqa: E402
from ia import inference as inf  # noqa: E402

PRE = ('decodificacao_ms', 'redimensionamento_ms')
INFERENCIA = ('inferencia_ms',)
POS = ('reducao_384_256_ms', 'nivel_ms', 'qualidade_ms', 'imagens_saida_ms')
ETAPAS = PRE + INFERENCIA + POS


def ms(inicio):
    return (time.perf_counter() - inicio) * 1000


def medir(seg, content, calibration):
    """Mesmas operações e mesma ordem de Segmenter.analyze, com o tempo de cada etapa."""
    t = {}
    a = time.perf_counter()
    image = inf.load_image(content)
    t['decodificacao_ms'] = ms(a)
    a = time.perf_counter()
    tensor = inf.prepare_input(image, seg.contract)
    t['redimensionamento_ms'] = ms(a)
    a = time.perf_counter()
    seg.interpreter.set_tensor(seg.input['index'], tensor)
    seg.interpreter.invoke()
    native = seg.interpreter.get_tensor(seg.output['index'])[0]
    t['inferencia_ms'] = ms(a)
    a = time.perf_counter()
    probs = inf.reduce_probabilities(native, 256)
    t['reducao_384_256_ms'] = ms(a)
    a = time.perf_counter()
    labels, result = inf.estimate(probs, calibration)
    t['nivel_ms'] = ms(a)
    resolucao = list(image.size)
    a = time.perf_counter()
    inf.quality(image)
    t['qualidade_ms'] = ms(a)
    a = time.perf_counter()
    preview = Image.fromarray(np.uint8(np.clip(inf.resize_input(image)[0]*255, 0, 255)))
    mask = Image.fromarray(inf.PALETTE[labels])
    overlay = Image.blend(preview, mask, .4)
    draw = ImageDraw.Draw(overlay)
    x1, y1, x2, y2 = calibration['roi']
    draw.rectangle((x1, y1, x2-1, y2-1), outline='yellow', width=2)
    draw.line((0, calibration['reference_y'], 255, calibration['reference_y']), fill='white', width=1)
    if result['waterline_px'] is not None:
        draw.line((x1, result['waterline_px'], x2-1, result['waterline_px']), fill='red', width=2)
    image.thumbnail((512, 512))
    for figura in (image, mask, overlay):
        base64.b64encode(inf.png(figura))
    t['imagens_saida_ms'] = ms(a)
    t['pre_processamento_ms'] = sum(t[k] for k in PRE)
    t['pos_processamento_ms'] = sum(t[k] for k in POS)
    t['total_ms'] = sum(t[k] for k in ETAPAS)
    return {k: round(v, 2) for k, v in t.items()}, resolucao


def resumo(valores):
    v = np.asarray(valores, dtype=float)
    return dict(n=int(v.size), mediana=round(float(np.median(v)), 2), p95=round(float(np.percentile(v, 95)), 2),
                minimo=round(float(v.min()), 2), maximo=round(float(v.max()), 2), media=round(float(v.mean()), 2))


def escolher(pasta, n, de, ate):
    """n originais espaçados igualmente pela lista ordenada (pastas por dia, AAAA-MM-DD/<id>.jpg)."""
    todos = sorted(p for p in Path(pasta).glob('*/*.jpg')
                   if p.stat().st_size > 0 and (not de or p.parent.name >= de) and (not ate or p.parent.name <= ate))
    if not todos:
        raise SystemExit(f'Nenhum original .jpg em {pasta} no período pedido.')
    if len(todos) <= n:
        return todos, len(todos)
    indices = np.linspace(0, len(todos)-1, n).round().astype(int)
    return [todos[i] for i in indices], len(todos)


def ler(caminho):
    try:
        return Path(caminho).read_text(encoding='utf-8', errors='replace').strip('\x00 \n')
    except OSError:
        return None


def temperatura():
    valor = ler('/sys/class/thermal/thermal_zone0/temp')
    return round(int(valor)/1000, 1) if valor and valor.isdigit() else None


def principal():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--config', default=str(RAIZ / 'raspberry' / 'config.json'))
    p.add_argument('--n', type=int, default=30, help='originais medidos (padrão 30)')
    p.add_argument('--conferir', type=int, default=10,
                   help='quantos dos mesmos originais passam também por Segmenter.analyze inteiro, para conferência')
    p.add_argument('--de', help='primeiro dia (AAAA-MM-DD)')
    p.add_argument('--ate', help='último dia (AAAA-MM-DD)')
    p.add_argument('--obs', default='', help='condição da medição, gravada no resultado')
    args = p.parse_args()

    config = load_config(args.config)
    modelo = config.get('model') or inf.MODEL
    arquivos, disponiveis = escolher(config['originals_dir'], args.n, args.de, args.ate)
    print(f'Modelo: {Path(modelo).name} | fonte do coletor: {config["source_mode"]} | threads: {inf.default_threads()}')
    print(f'Originais: {len(arquivos)} de {disponiveis} ({arquivos[0].parent.name} a {arquivos[-1].parent.name})')
    if config['source_mode'] in ('images', 'auto'):
        print('Atenção: o coletor está configurado para processar imagens de teste sem câmera; '
              'ele pode usar a CPU durante a medição.')

    inicio_carga = time.perf_counter()
    seg = inf.Segmenter(modelo)
    carga_ms = ms(inicio_carga)
    calibration = config['calibration']
    temp_inicio = temperatura()
    print(f'Modelo carregado em {carga_ms/1000:.1f} s. Aquecimento...')
    for _ in range(2):
        medir(seg, arquivos[0].read_bytes(), calibration)

    linhas = []
    for i, caminho in enumerate(arquivos, 1):
        tempos, resolucao = medir(seg, caminho.read_bytes(), calibration)
        linhas.append(dict(arquivo=f'{caminho.parent.name}/{caminho.name}', resolucao=resolucao, **tempos))
        print(f'{i:3d}/{len(arquivos)} {caminho.parent.name} | pré {tempos["pre_processamento_ms"]:7.1f} | '
              f'inferência {tempos["inferencia_ms"]:7.1f} | pós {tempos["pos_processamento_ms"]:7.1f} | '
              f'total {tempos["total_ms"]:7.1f} ms')

    conferencia = []
    for caminho, linha in list(zip(arquivos, linhas))[:max(0, args.conferir)]:
        content = caminho.read_bytes()
        a = time.perf_counter()
        saida = seg.analyze(content, calibration)
        conferencia.append(dict(arquivo=linha['arquivo'], analyze_ms=round(ms(a), 2),
                                inference_ms_do_analyze=saida['analysis']['inference_ms'],
                                soma_das_etapas_ms=linha['total_ms']))
    temp_fim = temperatura()

    campos = ETAPAS + ('pre_processamento_ms', 'pos_processamento_ms', 'total_ms')
    estatisticas = {k: resumo([l[k] for l in linhas]) for k in campos}
    if conferencia:
        estatisticas['conferencia_analyze_ms'] = resumo([c['analyze_ms'] for c in conferencia])

    resultado = dict(
        medido_em_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'), observacao=args.obs,
        equipamento=ler('/proc/device-tree/model') or platform.machine(), python=platform.python_version(),
        runtime=type(seg.interpreter).__module__, threads=inf.default_threads(),
        iarah_threads_env=os.environ.get('IARAH_THREADS'), modelo=seg.model.name, modelo_sha256=seg.sha256,
        entrada_do_modelo=seg.contract['input_size'], fonte_do_coletor=config['source_mode'],
        carga_do_modelo_ms=round(carga_ms, 2), temperatura_cpu_c=dict(inicio=temp_inicio, fim=temp_fim),
        originais_disponiveis=disponiveis, periodo=[arquivos[0].parent.name, arquivos[-1].parent.name],
        aquecimento='2 execuções descartadas', estatisticas=estatisticas, medicoes=linhas, conferencia=conferencia)
    pasta = config['runtime_dir'] / 'medicoes'
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f'etapas_{datetime.now():%Y%m%d_%H%M%S}.json'
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding='utf-8')

    total = estatisticas['total_ms']['mediana']
    print(f'\nResumo ({len(linhas)} originais, ms) | mediana | p95 | mínimo | máximo | % da mediana total')
    for k in campos:
        e = estatisticas[k]
        print(f'  {k:24s} {e["mediana"]:9.1f} {e["p95"]:9.1f} {e["minimo"]:9.1f} {e["maximo"]:9.1f} '
              f'{100*e["mediana"]/total:6.1f}%')
    if conferencia:
        e = estatisticas['conferencia_analyze_ms']
        print(f'  Conferência: Segmenter.analyze inteiro, mediana {e["mediana"]:.1f} ms em {e["n"]} originais')
    print(f'Temperatura da CPU: {temp_inicio} °C no início, {temp_fim} °C no fim')
    print(f'Resultado gravado em {destino.relative_to(RAIZ)}')


if __name__ == '__main__':
    principal()
