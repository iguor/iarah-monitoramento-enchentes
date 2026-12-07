# Teste com conjunto de dados previamente disponível: lago com régua

Teste da calibração, da medição em centímetros e do alerta por nível com imagens públicas de uma câmera fixa voltada para uma régua limnimétrica. Não é teste de campo: a câmera do protótipo e o local de instalação não participam.

## Conjunto de dados

FANG, C.; DUAN, K. *An adaptive segment anything model for water level measurement with staff gauge images: staff gauge images and in-situ water levels*. Zenodo, 2024. DOI: [10.5281/zenodo.10812125](https://doi.org/10.5281/zenodo.10812125). Licença CC BY 4.0.

- Arquivo `SAM_water_level_Dataset.zip` (2,6 GB, MD5 `964acdafc958b2b95f1e5092ad8d2d6a`), com 3.315 imagens de 3840 × 2160 pixels de um lago urbano no sul da China (27/05 a 06/07/2023) e a planilha com o nível lido manualmente na régua.
- As imagens não estão no repositório. Os nomes e níveis usados estão em `niveis_referencia.csv`.

## Seleção

- **Teste:** 23 imagens de 02/07/2023, das 08:11 às 19:11, a cada 30 minutos. O nível sobe de 161,4 cm para 175,2 cm e desce a 158,1 cm. A superfície da água fica agitada por chuva ou vento até 16:11 e parada junto à parede a partir de 16:41.
- **Calibração:** `P23070113112310.jpg` (01/07/2023 13:11, régua em 160,0 cm), fora do cálculo do erro.

## Calibração (plano 256 × 256)

| Campo | Valor | Origem |
|---|---|---|
| Pixels por cm | 1,081 | Marcas da régua no topo dos blocos 9 e 5 (40 cm), 9,1 px/cm na foto |
| Linha de referência Y | 183,6 | Linha d'água na face do bloco da régua, na imagem de calibração |
| Nível na linha de referência | 162,2 cm | 160,0 cm mais a correção de 2,2 cm medida só na imagem de calibração |
| Região analisada | 122, 120, 132, 230 | Face do bloco ao lado da régua, sem a régua |

Resolução: 91 px a cada 10 cm na foto e 10,8 px a cada 10 cm no plano 256 × 256 (o teste de resolução exige 6,1 px no plano). `calibracao_conferencia.jpg` mostra as marcas, a linha de referência e a região sobre a foto.

## Execução (07/12/2026)

No Raspberry Pi 4, com o modelo final, a partir de `~/monitoramento_enchentes`, com as imagens em `~/lago_teste/teste` e `~/lago_teste/calibracao`:

```
.venv/bin/python ~/lago_teste/teste_lago.py config --ref 162.2
.venv/bin/python ~/lago_teste/teste_lago.py previa
sudo systemctl stop enchentes-coletor
.venv/bin/python ~/lago_teste/teste_lago.py executar
sudo systemctl start enchentes-coletor
```

- `config` cria `raspberry/config-lago.json`, cópia do `config.json` com limite de 170 cm, fonte de arquivos e a calibração acima. O `config.json` do coletor não muda.
- `previa` roda o modelo nas imagens sem registrar nada.
- `executar` processa uma imagem por vez pelo coletor (`main.py --once`), com envio pela API local à API na nuvem, que aplica o limite e a histerese e envia o e-mail.

## Resultado

Detalhe em `ia/RESULTADOS_TESTES/teste_lago_20261207.csv` e resumo em `ia/RESULTADOS_TESTES/teste_lago_20261207.json`.

| Trecho | Imagens válidas | Erro médio absoluto | Erro máximo |
|---|---|---|---|
| Superfície agitada por chuva ou vento (08:11 a 16:11) | 17 | 1,8 cm | 4,2 cm |
| Água parada, com reflexo da parede (16:41 a 18:41) | 5 | 12,2 cm | 17,6 cm |
| Total | 22 de 23 | 4,1 cm | 17,6 cm |

| Evento | Imagem | Nível estimado (régua) | Processamento | E-mail (campo Date) |
|---|---|---|---|---|
| Alerta | 4 | 171,1 cm (172,8 cm) | 09:42:57 | 09:43:19 (22 s) |
| Normalização | 17 | 160,0 cm (162,8 cm) | 09:57:56 | 09:58:12 (16 s) |

- O alerta disparou na mesma imagem em que a régua passou de 170 cm, e uma única vez.
- A normalização veio três imagens antes do que a régua indicaria (imagem 20), porque a estimativa fica em média 1,6 cm abaixo da régua.
- Nas imagens 18 a 22, a água parada espelha a parede e o modelo trata o reflexo como parede, o que põe a linha d'água abaixo da real. A imagem 23 foi recusada (superfície de água não encontrada).
- As medições ficaram no histórico de `pi-campo-01`, com aquisição por arquivo e horário de processamento.
