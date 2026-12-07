# Dados de treinamento

As imagens usadas no treinamento não são distribuídas neste repositório, porque pertencem a terceiros. Para reproduzir o treinamento, obtenha-as nas fontes abaixo e coloque-as em `ia/Imagens/`, com o mesmo nome de arquivo das máscaras em `ia/Masks_Convert/`.

| Base | Imagens usadas | Licença | Fonte |
|---|---|---|---|
| LuFI-RiverSnap.v1 (MOGHIMI et al., 2024) | 113 | CC BY-NC-SA 4.0 | https://www.kaggle.com/datasets/arminmoghimi/lufi-riversnap |
| Segmentation river monitoring (AUGUSTO, 2025) | parte das 207 | MIT | https://www.kaggle.com/datasets/xoaoaugusto/segmentation-river-monitoring |
| Water Segmentation (IRFAN, 2023) | parte das 207 | CC BY 4.0 | https://universe.roboflow.com/muhammad-irfan-ypmly/water-segmantation |
| River Water Segmentation Dataset, RIWA (BLANCH; WAGNER; ELTNER, 2023) | parte das 207 | CC BY-NC 4.0 | https://www.kaggle.com/datasets/franzwagner/river-water-segmentation-dataset |

## Máscaras e divisão

`ia/Masks_Convert/` contém as máscaras anotadas pelos autores no CVAT e convertidas em índices de classe (0 fundo, 1 vegetação, 2 margem, 3 água), com o mesmo nome de arquivo da imagem correspondente. São 312 das 320 máscaras do modelo final: ficaram de fora as de 8 imagens cuja origem é um banco de imagens comercial, uma captura de tela de rede social ou um papel de parede, que também não devem ser redistribuídas. As máscaras derivadas do LuFI-RiverSnap seguem a licença CC BY-NC-SA 4.0 da base original; as demais seguem a licença da base de origem de cada imagem.

A divisão usada no modelo final está em `ia/RESULTADOS_TESTES/lista_treino_final.csv` (272 imagens) e `ia/RESULTADOS_TESTES/lista_validacao_final.csv` (48 imagens), e o histórico do treinamento, em `ia/RESULTADOS_TESTES/history_treino_resnet.csv`.

## Teste com imagens de um lago

`ia/teste_lago/` usa imagens de FANG, C.; DUAN, K. *An adaptive segment anything model for water level measurement with staff gauge images: staff gauge images and in-situ water levels*. Zenodo, 2024. DOI 10.5281/zenodo.10812125. Licença CC BY 4.0.
