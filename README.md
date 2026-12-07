# IARAH – Monitoramento de enchentes com visão computacional e IoT

Protótipo de baixo custo para monitorar rios e córregos e emitir alertas de enchente. Um Raspberry Pi 4 com uma câmera USB fotografa o local em intervalos fixos, um modelo U-Net classifica cada imagem na própria placa em quatro classes (fundo, vegetação, margem e água) e os resultados seguem para a nuvem, onde ficam disponíveis num painel web e podem gerar alertas por e-mail.

Projeto desenvolvido como Trabalho de Conclusão de Curso em Ciência da Computação na Universidade Paulista (UNIP), por Igor Oliveira de Souza e Nathan Martins Oliveira, com orientação do Prof. Marco Gomes (2026).

> O IARAH é um protótipo acadêmico. A medição do nível em centímetros depende de calibração com uma referência física no local e não foi validada em campo. As limitações estão descritas na monografia e nos manuais.

## Componentes

| Parte | Tecnologia | Pasta |
|---|---|---|
| Coletor e inferência no Raspberry Pi | Python, OpenCV, TensorFlow Lite, SQLite (fila offline) | `raspberry/`, `ia/`, `backend/` |
| Modelo de segmentação | U-Net com codificador ResNet50 (TFLite) | `ia/` |
| API na nuvem | FastAPI no Google Cloud Run, Firebase Realtime Database, Cloud Storage, alertas por e-mail | `api/` |
| Painel web | Streamlit, com autenticação Firebase e perfis administrador e visitante | `painel/`, `app.py`, `cloud_app.py` |
| Instalação, serviços e manutenção | scripts Python e PowerShell, unidades systemd | `deploy/` |
| Análises dos testes | scripts e resultados dos testes de campo e do teste com imagens públicas de um lago | `analise_campo/`, `ia/teste_lago/`, `ia/RESULTADOS_TESTES/` |
| Notas técnicas | registros de configuração, operação e testes | `docs/` |

## Documentação

Os manuais estão em PDF na pasta `docs/manuais/`:

- [Manual técnico](docs/manuais/IARAH_Manual_Tecnico.pdf): instalação, hardware, guia de campo, arquitetura, API, banco de dados, alertas, segurança e manutenção.
- [Manual do usuário](docs/manuais/IARAH_Manual_do_Usuario.pdf): telas do painel, interpretação dos resultados e problemas comuns.

## Executar no computador

Com Python 3.12, crie um ambiente virtual em `ia/.venv`, instale `ia/requirements.txt` e rode:

```powershell
.\ia\.venv\Scripts\python.exe deploy/local.py
```

O painel abre em http://localhost:8510, com uma API local na porta 8010 e dados de demonstração. Não é preciso Raspberry Pi, câmera nem Firebase. As contas de demonstração estão em `painel/services/mock_backend.py`.

Para usar o Firebase, a API na nuvem e o Raspberry Pi, siga o manual técnico. Os testes automatizados ficam nas pastas `tests/` de cada parte.

## Dados e licenças de terceiros

- **Modelo:** os pesos em TFLite estão em `ia/`. O modelo foi treinado com 320 imagens anotadas de quatro bases públicas; as imagens não estão neste repositório. Veja `ia/DADOS.md`.
- **Máscaras e divisão:** `ia/Masks_Convert/` traz as máscaras anotadas pelos autores para 312 das 320 imagens, e `ia/RESULTADOS_TESTES/` traz as listas de treino e validação e o histórico do treinamento do modelo final. Licenças em `ia/DADOS.md`.
- **Teste com imagens de um lago:** `ia/teste_lago/` usa o conjunto de FANG e DUAN (2024), Zenodo, DOI 10.5281/zenodo.10812125, licença CC BY 4.0.

## Segurança

Credenciais, chaves, tokens e arquivos de configuração local nunca entram no repositório (veja `.gitignore`). Identificadores de infraestrutura foram substituídos por valores de exemplo: o projeto Firebase aparece como `iarah-exemplo`, a API como `iarah-api-exemplo.us-central1.run.app`, o usuário e o nome do Raspberry Pi como `usuario` e `raspberrypi`, e os e-mails como `@exemplo.com`. Ao instalar, troque esses valores pelos da sua instalação.
