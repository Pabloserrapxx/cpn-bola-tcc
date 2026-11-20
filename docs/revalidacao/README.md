# Revalidação experimental de 20 de novembro de 2026

O código do monitor, dos motores e do benchmark corresponde ao commit `77458ebba3a14a8b2f116af2320659f04aee8f61` do TCC, identificado pela tag local `tcc-base-experimental-2026-11-20`. O checkout do Links2CPN corresponde a `d6092c3d85adaf96a0e83a90a3bd2d287cd51325`. As saídas da rodada anterior estão nas pastas originais de `docs/`. A [metodologia](../metodologia.md) descreve o desenho experimental e o alcance dos resultados.

| Verificação | Unidade e critério | Evidência desta rodada |
| --- | --- | --- |
| Links2CPN original × offline do TCC | Mesmo arquivo de entrada, comparação dos desfechos por registro e projeção da marcação após disparos comuns | [Compatível](links2cpn/README.md) e [rigoroso](strict/README.md) |
| Offline × incremental do TCC | Decisão, divergências, contadores, marcação por prefixo e encerramento de cada sessão | [124 prefixos locais](incremental.json) e [246 prefixos dos logs originais](corpus/prefixos_originais.json) |
| Ordem no monitor | Mesmo par de eventos legítimos apresentado em duas ordens | [Decisões e identificadores de estado](corpus/ordem.json) |
| Detector atual sobre logs públicos | Eventos nas duas representações produziram a mesma decisão e o mesmo estado em cada prefixo | [Cinco sequências sanitizadas e decisões](corpus/decisoes.json) |
| Matriz histórica da detecção | Unicidade de cada caso, correspondência com a propriedade, aplicação da política de alerta e recálculo das métricas | [140 registros reconciliados](deteccao_historica.json) |
| Controle HTTP da versão fixada | Resposta do objeto próprio, decisão do proxy e marcações reproduzidas a partir da captura sanitizada | [Seis alvos e três eventos de preparação](controle_http/decisoes.json) |
| Desempenho | Recálculo a partir das amostras, verificação da grade experimental e confronto dos IDs de medição com o diário do monitor | [Rodada de 30 s](integridade_30s.json) e [auditoria do piloto de 3 s](integridade_3s.json) |

As 42 saídas JSON individuais da comparação A (21 casos em cada perfil) reproduziram os resultados históricos ao comparar os objetos JSON. Os novos manifestos também abrangem quatro módulos do TCC que foram acrescentados ao projeto depois daquela rodada. Os 51 requisitos da ferramenta original foram conferidos nas versões fixadas.

O [registro de proveniência](proveniencia.json) reúne a identificação das aplicações, os hashes dos verificadores e a conferência byte a byte de 23 arquivos do projeto em relação ao commit congelado. A [saída da suíte de testes](testes.txt) identifica cada verificação executada.

## Resultado da rodada de 30 segundos

| Aplicação | Ensaios | Chamadas medidas | HTTP 200 válido | HTTP 429 | HTTP 502 | Erro de transporte no cliente |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Juice Shop | 72 | 194.400 | 194.389 | 0 | 1 | 10 |
| Memos | 72 | 194.400 | 57.193 | 137.207 | 0 | 0 |
| **Total** | **144** | **388.800** | **251.582** | **137.207** | **1** | **10** |

Todos os resumos e agrupamentos foram reproduzidos a partir dos arquivos por requisição. Nos 48 ensaios com monitor, todos os 83.862 HTTP 200 válidos tiveram disparo no mesmo identificador de medição. As 45.737 respostas HTTP 429 foram excluídas pela política de atividades fora do modelo. O critério de integridade do executor ficou falso em um ensaio porque o cliente recebeu um HTTP 502 sem decisão correspondente. As dez chamadas com erro de transporte ocorreram no caminho direto. As duas novas verificações automatizadas exercitam tanto a ausência de decisão em um 502 quanto uma troca de identificadores que preservaria os totais. A suíte ampliada passou em 100 testes. [Amostras, tempos e recursos](desempenho_30s/resultado.json) · [Conferência por requisição](integridade_30s.json)

| Aplicação a 10 req/s | Direta, média (ms) | Proxy, média (ms) | Monitor, média (ms) | Monitor menos proxy (ms) |
| --- | ---: | ---: | ---: | ---: |
| Juice Shop | 22,885 | 24,626 | 25,551 | +0,925 |
| Memos | 3,077 | 7,010 | 8,831 | +1,821 |

Na carga de 200 req/s, o Juice Shop acumulou espera no cliente. Com monitor, a latência média desde a chegada programada foi de 13,07 s e a vazão válida foi de 109,48 req/s. Nessa carga, a diferença de latência entre monitor e proxy variou entre repetições, com média de −199 ms e desvio-padrão de 1.960 ms. Essa dispersão limita a atribuição de um ganho de desempenho ao monitor. No Memos, a 50 req/s oferecidas, cada caminho concluiu 5.754 das 9.000 chamadas com HTTP 200 válido. A vazão válida foi de 31,97 req/s, persistindo próxima desse valor nas cargas maiores. [Tabela completa](desempenho_30s/README.md) · [Dispersão e subconjunto de respostas válidas](desempenho_30s/resultado.json)

## Reprodução em outro diretório de saída

Os comandos partem da raiz do projeto. O ambiente principal utiliza o arquivo `requirements.lock.txt`. O ambiente de integração HTTP utiliza `requirements.runtime.lock.txt`. A instalação da referência usa uma terceira instalação de Python, na versão 3.9.25 nesta rodada. O destino temporário abaixo mantém as evidências publicadas disponíveis para comparação.

```bash
saida=$(mktemp -d)
bash scripts/setup_links2cpn.sh /caminho/para/python3.9
for perfil in links2cpn strict; do
  .venv/bin/python scripts/compare_links2cpn.py \
    --checkout .comparison/Links2CPN --reference-python .comparison/venv-reference/bin/python \
    --ours-profile "$perfil" --output "$saida/$perfil"
done
.venv/bin/python -m unittest discover -s tests -q
.venv/bin/python scripts/check_incremental.py --output "$saida/incremental.json"
.venv/bin/python scripts/revalidate_archived_logs.py --checkout .comparison/Links2CPN --output "$saida/corpus"
.venv/bin/python scripts/audit_detection_records.py --output "$saida/deteccao_historica.json"
```

O comando seguinte funciona diretamente sobre o corpus arquivado. Cada linha corresponde a um evento observado, com a identidade substituída por um nome local de sessão. Permanecem apenas os dados exigidos pelos modelos de consulta de carrinhos e de notas. O texto das notas é substituído por uma string vazia. Operações externas ao modelo recebem um caminho genérico. O verificador confere o hash do modelo e da entrada e confronta cada decisão e o SHA-256 de todas as marcações ativas em representação canônica. O número do registro começa em 1 em cada arquivo.

```bash
.venv/bin/python scripts/revalidate_archived_logs.py --replay docs/revalidacao/corpus
```

O controle HTTP e o benchmark usam contêineres locais e as imagens identificadas por digest no [registro das aplicações](../avaliacao_aplicacoes_reais.md). O backend do Memos usado nesta rodada tem SHA-256 `86886f6d5058eee5bb3c4d05b9663307cf09a40a12941cc67cd3157344b23513`, correspondente ao binário registrado na avaliação histórica. Em um ambiente novo, `scripts/setup_real_apps.py` prepara as imagens e o executável no ambiente de integração.

O controle de captura conserva as entradas sanitizadas de operações feitas pelo proprietário e compara a marcação observada no proxy com a obtida ao reler essas entradas.

```bash
.venv-runtime/bin/python scripts/check_live_owner_capture.py --output "$saida/controle_http"
.venv/bin/python scripts/revalidate_archived_logs.py --replay "$saida/controle_http"
```

Na avaliação de desempenho, as operações medidas consistem em consultar o próprio carrinho e arquivar a própria nota. O coordenador abaixo utiliza a função de ensaio e o gerador da versão fixada, com 144 ensaios. Ele conserva um índice compacto das decisões que pode ser confrontado com as amostras do cliente. A preparação e o aquecimento são contabilizados separadamente.

```bash
.venv-runtime/bin/python scripts/benchmark_30s.py --output "$saida/desempenho_30s"
.venv/bin/python scripts/audit_performance_records.py "$saida/desempenho_30s" \
  --monitor-index "$saida/desempenho_30s/decisoes_monitor.csv.gz" \
  --output "$saida/integridade_30s.json"
```

Nesta rodada, um contêiner encerrou durante a preparação do 27º ensaio. O coordenador conferiu e reutilizou os 26 ensaios completos na ordem original e retomou a partir da configuração que ainda não havia chegado à medição. O diário original das decisões das nove configurações monitoradas desse primeiro trecho foi preservado por projeção. A escrita do índice dos ensaios seguintes ocorre após a medição de cada configuração. O [registro da retomada](retomada.json) identifica o trecho preservado e os hashes de origem.
