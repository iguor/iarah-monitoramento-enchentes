# Dados de treinamento

As imagens usadas no treinamento não são distribuídas neste repositório, porque pertencem a terceiros. Para reproduzir o treinamento, obtenha-as nas fontes abaixo e coloque as do LuFI-RiverSnap em `ia/Imagens/`, com o mesmo nome de arquivo das máscaras em `ia/Masks_Convert/`.

| Base | Imagens usadas | Licença | Fonte |
|---|---|---|---|
| LuFI-RiverSnap.v1 (MOGHIMI et al., 2024) | 113 | CC BY-NC-SA 4.0 | https://www.kaggle.com/datasets/arminmoghimi/lufi-riversnap |
| Segmentation river monitoring (AUGUSTO, 2025) | parte das 207 | MIT | https://www.kaggle.com/datasets/xoaoaugusto/segmentation-river-monitoring |
| Water Segmentation (IRFAN, 2023) | parte das 207 | CC BY 4.0 | https://universe.roboflow.com/muhammad-irfan-ypmly/water-segmantation |
| River Water Segmentation Dataset, RIWA (BLANCH; WAGNER; ELTNER, 2023) | parte das 207 | CC BY-NC 4.0 | https://www.kaggle.com/datasets/franzwagner/river-water-segmentation-dataset |

## Máscaras

`ia/Masks_Convert/` contém as máscaras reanotadas pelos autores no CVAT, em quatro classes (0 fundo, 1 vegetação, 2 margem, 3 água), para imagens do LuFI-RiverSnap. Por derivarem de uma base CC BY-NC-SA 4.0, são distribuídas sob a mesma licença, com crédito aos autores da base. Não estão incluídas as máscaras de quatro imagens daquela base que têm origem em bancos de imagens comerciais.

## Teste com imagens de um lago

`ia/teste_lago/` usa imagens de FANG, C.; DUAN, K. *An adaptive segment anything model for water level measurement with staff gauge images: staff gauge images and in-situ water levels*. Zenodo, 2024. DOI 10.5281/zenodo.10812125. Licença CC BY 4.0.
