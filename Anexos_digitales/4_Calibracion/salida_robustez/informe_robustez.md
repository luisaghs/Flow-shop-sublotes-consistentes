# Robustez de la calibración en carteras nuevas

Corridas analizadas: 210 (30 bloques cartera × semilla, 7 combinaciones). Esfuerzo: 30000 cromosomas por corrida.

## Carteras

| Cartera | Nivel | Docenas | Factor de ventana | ΣTj EDD (h) | ΣTj FIFO (h) |
|---|---|---|---|---|---|
| K01 | similar | 4.939 | 0,873 | 100,7 | 132,4 |
| K02 | similar | 5.522 | 1,105 | 96,3 | 225,6 |
| K03 | similar | 4.668 | 0,756 | 100,6 | 240,0 |
| K04 | similar | 5.285 | 0,835 | 99,0 | 220,5 |
| K05 | similar | 3.421 | 0,608 | 108,7 | 214,7 |
| K06 | exigente | 5.123 | 0,948 | 303,8 | 288,4 |
| K07 | exigente | 5.481 | 0,868 | 301,4 | 328,0 |
| K08 | exigente | 4.919 | 0,794 | 311,6 | 433,8 |
| K09 | exigente | 4.345 | 0,700 | 299,4 | 327,3 |
| K10 | exigente | 4.471 | 0,762 | 301,0 | 350,5 |

## Resultado por combinación

| Combinación (P / pc / pm) | Puesto en la calibración | Puesto medio en la prueba | Puesto en la prueba | Veces primera | ΣTj similares (h) | ΣTj exigentes (h) | Cmax (h) | Brecha ΣTj frente a la mejor del bloque (h) |
|---|---|---|---|---|---|---|---|---|
| 150 / 0,8 / 0,3 | 5 | 3,37 | 1 | 8 | 50,8 | 218,8 | 546,4 | 12,5 |
| 150 / 0,9 / 0,3 | 4 | 3,70 | 2 | 5 | 53,5 | 226,3 | 546,1 | 17,7 |
| 100 / 0,9 / 0,3 | 2 | 3,83 | 3 | 6 | 50,9 | 229,8 | 546,0 | 18,1 |
| 50 / 0,9 / 0,3 | 21 | 3,93 | 4 | 6 | 61,3 | 240,3 | 549,8 | 28,6 |
| 100 / 0,8 / 0,3 | 14 | 4,00 | 5 | 2 | 57,0 | 232,9 | 549,8 | 22,7 |
| 150 / 0,9 / 0,5 | 1 | 4,27 | 6 | 1 | 51,2 | 237,6 | 547,8 | 22,1 |
| 150 / 0,9 / 0,1 | 3 | 4,90 | 7 | 2 | 55,3 | 238,5 | 549,5 | 24,6 |

- Friedman sobre los puestos: χ² = 9,03, p = 0,172.
- Spearman entre el puesto de la calibración y el de la prueba: ρ = -0,29, p = 0,535.

## 150 / 0,9 / 0,5 frente a las demás (Wilcoxon pareado por bloque sobre Z, Holm)

| Combinación | Elegida mejor | Empates | Elegida peor | p | p (Holm) |
|---|---|---|---|---|---|
| 150 / 0,8 / 0,3 | 10 | 0 | 20 | 0,036 | 0,219 |
| 150 / 0,9 / 0,3 | 11 | 0 | 19 | 0,237 | 1,000 |
| 150 / 0,9 / 0,1 | 18 | 0 | 12 | 0,349 | 1,000 |
| 50 / 0,9 / 0,3 | 14 | 0 | 16 | 0,570 | 1,000 |
| 100 / 0,9 / 0,3 | 15 | 0 | 15 | 0,730 | 1,000 |
| 100 / 0,8 / 0,3 | 14 | 0 | 16 | 0,984 | 1,000 |
