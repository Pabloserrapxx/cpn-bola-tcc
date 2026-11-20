# Desempenho e overhead — aplicações reais

Médias entre repetições. Percentis são calculados por ensaio e depois agregados.

| API | Carga req/s | Modo | Média ms | p50 ms | p95 ms | p99 ms | Sucessos/s | HTTP 200 / total |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| juice | 10 | direct | 22.885 | 23.322 | 25.803 | 27.869 | 10.00 | 1800 / 1800 |
| juice | 10 | proxy | 24.626 | 25.340 | 29.221 | 36.563 | 10.00 | 1800 / 1800 |
| juice | 10 | monitor | 25.551 | 26.010 | 29.495 | 36.939 | 10.00 | 1800 / 1800 |
| juice | 50 | direct | 13.519 | 11.108 | 24.815 | 65.238 | 49.94 | 8990 / 9000 |
| juice | 50 | proxy | 17.895 | 13.065 | 40.453 | 104.187 | 50.00 | 9000 / 9000 |
| juice | 50 | monitor | 14.841 | 13.453 | 21.148 | 46.824 | 49.99 | 8999 / 9000 |
| juice | 100 | direct | 92.790 | 9.093 | 454.104 | 510.667 | 100.00 | 18000 / 18000 |
| juice | 100 | proxy | 180.222 | 51.554 | 564.141 | 607.398 | 99.96 | 18000 / 18000 |
| juice | 100 | monitor | 134.389 | 14.204 | 520.765 | 618.778 | 99.99 | 18000 / 18000 |
| juice | 200 | direct | 12046.292 | 11979.022 | 22425.851 | 23272.871 | 112.44 | 36000 / 36000 |
| juice | 200 | proxy | 13271.118 | 13466.691 | 24370.705 | 25414.207 | 108.18 | 36000 / 36000 |
| juice | 200 | monitor | 13071.827 | 13306.626 | 23865.865 | 24707.172 | 109.48 | 36000 / 36000 |
| memos | 10 | direct | 3.077 | 3.109 | 3.487 | 4.111 | 10.00 | 1800 / 1800 |
| memos | 10 | proxy | 7.010 | 7.094 | 7.998 | 8.835 | 10.00 | 1800 / 1800 |
| memos | 10 | monitor | 8.831 | 8.810 | 9.717 | 11.675 | 10.00 | 1800 / 1800 |
| memos | 50 | direct | 2.356 | 2.861 | 3.318 | 3.896 | 31.97 | 5754 / 9000 |
| memos | 50 | proxy | 6.237 | 6.691 | 7.678 | 8.456 | 31.97 | 5754 / 9000 |
| memos | 50 | monitor | 7.574 | 8.344 | 9.457 | 10.241 | 31.97 | 5754 / 9000 |
| memos | 100 | direct | 1.628 | 1.187 | 3.131 | 3.711 | 31.97 | 5754 / 18000 |
| memos | 100 | proxy | 4.871 | 4.601 | 7.002 | 7.706 | 31.97 | 5754 / 18000 |
| memos | 100 | monitor | 5.347 | 4.918 | 8.386 | 9.659 | 31.97 | 5754 / 18000 |
| memos | 200 | direct | 1.101 | 0.911 | 2.730 | 3.168 | 31.99 | 5759 / 36000 |
| memos | 200 | proxy | 2.902 | 2.661 | 4.612 | 5.951 | 31.97 | 5755 / 36000 |
| memos | 200 | monitor | 3.160 | 2.809 | 5.330 | 8.018 | 31.97 | 5755 / 36000 |

Latências acima incluem todos os status. HTTP 429 é recusa por limite, não sucesso.

| API | Carga req/s | Proxy − direta (ms) | Monitor − proxy (ms) | Total − direta (ms) | Total (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| juice | 10 | +1.740 | +0.925 | +2.665 | +11.7 |
| juice | 50 | +4.376 | -3.054 | +1.322 | +12.5 |
| juice | 100 | +87.432 | -45.832 | +41.600 | +48.7 |
| juice | 200 | +1224.826 | -199.290 | +1025.535 | +8.9 |
| memos | 10 | +3.933 | +1.821 | +5.754 | +187.4 |
| memos | 50 | +3.881 | +1.337 | +5.218 | +221.5 |
| memos | 100 | +3.243 | +0.476 | +3.719 | +226.9 |
| memos | 200 | +1.801 | +0.258 | +2.059 | +187.3 |

Consulte resultado.json para dispersão, overhead pareado, erros, CPU/RSS e estado.

Carga aberta em localhost, gerador/API/proxy na mesma máquina; leitura de carrinho e arquivamento idempotente de nota própria. Três configurações síncronas, sem captura bruta e com log normal do monitor habilitado. Não estima capacidade máxima nem define limiar de overhead aceitável. HTTP 429 permanece visível.
