# Extensão Online de Redes de Petri Coloridas para Detecção de Vulnerabilidades Lógicas de Adulteração de Parâmetros e Controles de Acesso em APIs REST

**Pablo Serra Carvalho e Mateus Villela Consorte**

Engenharia de Software · Faculdade de Ciências e Tecnologias em Engenharia (FCTE) · Universidade de Brasília (UnB) · TCC 1, 2026

O trabalho reimplementa em Python a abordagem de Santos Filho, Rodríguez e Feitosa (2025), que deriva Redes de Petri Coloridas (CPNs) de especificações OpenAPI e usa os objetos Link para relacionar operações que produzem e consomem recursos. A extensão introduz replay incremental com SNAKES, mantém a marcação da rede por sessão entre eventos e integra o monitor a um proxy reverso para analisar interações HTTP durante a execução da API. [Artigo de referência](https://doi.org/10.1007/s10207-024-00970-5)

No **TCC 1**, o proxy encaminha a requisição à API e analisa a interação assim que recebe a resposta, antes de devolvê-la ao cliente. O monitor registra divergências de controle ou de dados como alertas de possível BOLA. O proxy entrega a resposta da API, inclusive quando há alerta. A verificação de operações consumidoras **antes do encaminhamento da requisição** está prevista para avaliação no TCC 2. [Integração HTTP](docs/integracao_runtime.md)

## Versões e evidências do TCC 1

- **Núcleo experimental revalidado.** O commit [`77458ebba3a14a8b2f116af2320659f04aee8f61`](https://github.com/Pabloserrapxx/cpn-bola-tcc/tree/77458ebba3a14a8b2f116af2320659f04aee8f61) coincide com os 23 arquivos identificados no registro de proveniência e é o alvo da tag `tcc-base-experimental-2026-11-20`. [Proveniência](docs/revalidacao/proveniencia.json)
- **Arquivo da revalidação.** O commit [`66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc`](https://github.com/Pabloserrapxx/cpn-bola-tcc/tree/66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc) acrescenta as evidências revalidadas, incluindo os 144 ensaios de 30 s. [Registro da revalidação](docs/revalidacao/README.md)
- **Versão entregue à banca: pendente de confirmação.** O Apêndice A do PDF aponta para o repositório sem fixar uma revisão. Falta um registro de entrega, um snapshot ou uma confirmação dos autores que vincule o PDF e os artefatos enviados a um SHA. A tag proposta `tcc1` e as notas da release aguardam essa confirmação e autorização para publicação. [Registro da entrega](docs/entrega_tcc1.md)

Consulte o [índice de evidências por tabela da monografia](docs/evidencias_tcc1.md), a [metodologia](docs/metodologia.md), a [auditoria técnica](docs/auditoria_tecnica.md), os [diagramas das redes](redes/index.html) e as [figuras para o Overleaf](figuras/README.md). As etapas estão documentadas em [comparação com a Links2CPN](docs/comparacao_links2cpn.md), [replay incremental](docs/processamento_incremental.md), [integração com o proxy](docs/integracao_runtime.md), [detecção](docs/avaliacao_deteccao.md) e [desempenho](docs/avaliacao_desempenho.md).

## Instalação a partir de um clone limpo

Use Git e **Python 3.12.3**, versão utilizada para conferir os dois ambientes nesta revisão. Em Debian/Ubuntu, instale o pacote `python3.12-venv` da mesma distribuição para criar ambientes com pip. O arquivo [requirements.lock.txt](requirements.lock.txt) fixa as dependências do núcleo, incluindo SNAKES 0.9.33. O [requirements.txt](requirements.txt) descreve as faixas do núcleo.

```bash
git clone https://github.com/Pabloserrapxx/cpn-bola-tcc.git
cd cpn-bola-tcc
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python -m pip check
```

Para a integração HTTP em Linux, crie um ambiente separado com [requirements.runtime.lock.txt](requirements.runtime.lock.txt), que fixa o mitmproxy 12.3.0 e as suas dependências.

```bash
python3.12 -m venv .venv-runtime
.venv-runtime/bin/python -m pip install -r requirements.runtime.lock.txt
.venv-runtime/bin/python -m pip check
```

## Executar com o ambiente preparado

Na raiz do repositório, execute a demonstração ou os testes unitários de transformação OpenAPI–CPN, marcações e replay com dados sintéticos locais.

```bash
.venv/bin/python cpn_bola.py demo
PYTHONPATH=tests .venv/bin/python -m unittest -v \
  test_cpn.TransformationTests test_cpn.CoreTests test_cpn.ReplayTests \
  test_incremental.IncrementalTests test_snakes_analysis.SnakesBackendTests
```

Sem argumentos, `cpn_bola.py` também executa a demonstração. Os exemplos incluem divergências intencionais. O [relatório de semântica do SNAKES](docs/semantica_snakes.md) explica os multiconjuntos e as propriedades analisadas com `demo --analyze`.

## Redes disponíveis

| Exemplo | Fluxo modelado | Diagrama |
| --- | --- | --- |
| Contas | Login → consultar a conta recebida | [SVG](redes/contas/rede.svg) |
| Juice Shop — View Basket | Login → consultar o carrinho recebido | [SVG](redes/juice_view/rede.svg) |
| Juice Shop — Manipulate Basket | Login → adicionar item ao carrinho recebido | [SVG](redes/juice_manipulate/rede.svg) |
| Memos | Listar/criar notas → arquivar uma nota conhecida | [SVG](redes/memos/rede.svg) |

Abra também o [índice visual](redes/index.html). Os arquivos `examples/*.openapi.json` são modelos reconstruídos, e `examples/*.logs.json` contêm dados **sintéticos**, identificados por `trace_id` e `user_id`.

Cada pasta de saída contém:

- `rede.svg`, `rede.dot` e `rede.json`: estrutura da rede com marcação inicial vazia, antes de popular `p_user` para cada trace.
- `trace-NNN.svg/.dot/.json`: marcação ao término de cada trace, inclusive quando ele para por divergência.
- `resultado.json`: fitness, divergências, índices dos eventos, cobertura e marcações após disparos bem-sucedidos (`steps`). `source_index`/`sources` permitem localizar o registro original; `event_index` começa em zero.
- `analise_estados.json`, quando se usa `--analyze`: grafo explorado, conclusões e evidências sobre o domínio do trace legítimo.

SVG pode ser inserido no texto do TCC; DOT pode ser reorganizado com Graphviz. **Não são arquivos `.cpn` nativos do CPN Tools.** Os modelos executáveis são os objetos Python e suas especificações OpenAPI.

## Usar outra especificação e outros logs

```bash
.venv/bin/python cpn_bola.py model examples/contas.openapi.json --output redes/minha-rede
.venv/bin/python cpn_bola.py replay examples/contas.openapi.json examples/contas.logs.json --output redes/minha-execucao
```

Para logs históricos no formato da seção 5.3 da tese:

```bash
.venv/bin/python cpn_bola.py replay minha-api.yaml meu-log.jsonl --identity-field ip --unknown skip --output redes/experimento
```

Para reproduzir as convenções de execução do Links2CPN observado nos experimentos:

```bash
.venv/bin/python cpn_bola.py replay minha-api.yaml meu-log.jsonl --identity-field ip --links2cpn-compatible --output redes/experimento-compat
```

Esse perfil habilita a notação pontuada histórica, transforma IDs ligados em texto, expande respostas array, ignora as validações adicionais de schema e `x-cpn-equals`, descarta atividades fora da rede antes de usar seus corpos e continua após divergências. O relatório grava `profile: "links2cpn"`. Use o modo padrão para as verificações adicionais desta reimplementação.

Prefira um `user_id` ou identificador de sessão estável. `--identity-field ip` é uma escolha explícita de compatibilidade: usuários atrás do mesmo IP podem ser confundidos. `--identity-field headerAuthorization` correlaciona o cabeçalho com o token devolvido em `authentication.token` no login, armazenando um hash como identificador. Renovação de token exige correlação externa.

Por padrão, uma atividade ausente da rede encerra o trace com `ATIVIDADE_DESCONHECIDA`. `--unknown skip` permite excluir atividades fora do escopo e registra quantas foram excluídas. Um trace totalmente excluído recebe `SEM_EVENTOS_MODELADOS`, nunca aceitação silenciosa. O replay para na primeira divergência de cada trace. A ordem é a do arquivo; não há ordenação automática por timestamp. Forneça `trace_id` distintos para separar sessões do mesmo usuário.

Logs aceitos: array JSON, objeto JSON único ou JSONL, com os campos `method`, `uri`/`path`, `statusCode`/`status_code`, `requestBody`/`request_body`, `responseBody`/`response_body` e a identidade escolhida. Corpos podem ser JSON já decodificado ou strings contendo JSON. Não são aceitos corpos JSON malformados. Os exemplos mostram também o formato de traces explícitos.

`--fail-on-divergence` retorna código 1 ao encontrar traces divergentes; erros de entrada retornam 2. Por padrão, a geração bem-sucedida do relatório retorna 0, mesmo com divergências.

`--backend snakes` é o padrão do replay. `--backend python` mantém o motor anterior como referência de comparação, agora com a mesma semântica sem deduplicação. Os testes comparam os dois motores nos quatro cenários.

## Analisar outras ordens e repetições

```bash
.venv/bin/python cpn_bola.py analyze examples/contas.openapi.json examples/contas.logs.json --trace-id legitimo --target-marking redes/contas/trace-000.json --output redes/analise-contas
```

O trace escolhido fornece um **catálogo de valores e respostas**, não uma sequência obrigatória. O analisador explora ordens e repetições dos bindings desse catálogo. Somente o token do usuário é inicializado. Valores fora do catálogo não são inventados. Eventos incompatíveis com guardas, schemas ou pós-condições são listados como rejeitados; operações sem bindings aparecem em `activities_without_bindings`.

Os limites padrão são 200 estados, profundidade 20, 1.000 tokens e 10.000 arestas, ajustáveis por `--max-states`, `--max-depth`, `--max-tokens` e `--max-edges`. `null` significa inconclusivo. `complete_graph: false` informa que o grafo não foi totalmente enumerado; ainda pode existir uma prova estrutural independente para alguma propriedade. O alvo é uma **marcação exata**, não apenas um conjunto de tokens a conter.

Os catálogos legítimos dos quatro exemplos resultaram em redes **não limitadas**: repetir um produtor pode acumular tokens. A vivacidade dos bindings desses catálogos foi estabelecida pela propriedade de persistência dos arcos de retorno. Não são conclusões sobre todas as entradas possíveis das APIs.

## Convenções OpenAPI

São suportados OpenAPI 3.0.x/3.1.x, JSON/YAML, `$ref` locais não recursivos, `operationId`, `operationRef` local, parâmetros de path/query/header, corpos JSON, códigos HTTP concretos, faixas como `2XX` e `default`. Há validação de schemas e interpretação restrita de expressões de links; documentos não executam código Python.

Use JSON Pointer padrão: `$response.body#/authentication/id`. `--legacy-expressions` habilita a notação pontuada dos exemplos históricos (`/authentication.id`); essa opção não deve ser usada em documentos com pontos literais nas chaves.

Extensões explícitas usadas nos exemplos:

- `requestBody: {BasketId: "$response.body#/authentication/bid"}` no Link é interpretado por propriedade, seguindo a convenção da tese. Sem um objeto de propriedades, o Link vincula o corpo completo.
- `x-cpn-many: true` no Link aplica a expressão a cada item de uma resposta array. É como a lista de notas gera vários tokens. Sem a extensão, `/0/id` seleciona apenas o primeiro item, conforme JSON Pointer.
- `x-cpn-equals` na resposta compara campos observados com expressões da requisição, por exemplo `{"/id": "$request.path.id"}`. Explicita as pós-condições necessárias para detectar recurso corrompido; elas não são inferidas automaticamente.

## Reexecutar logs públicos

```bash
.venv/bin/python scripts/check_reference_logs.py
```

Esse comando baixa dois logs públicos de Memos a partir de um commit fixo, usa o modelo reconstruído e grava [o registro da verificação](docs/verificacao_logs_publicos.json), incluindo URLs e hashes SHA-256. Os dados brutos ficam apenas em diretório temporário. O teste legítimo foi aceito; o malicioso apresentou divergência no registro 11.

## Comparar com o programa dos autores

Com Python 3.9 disponível, prepare um ambiente separado e execute ambos os programas sobre os mesmos arquivos:

```bash
bash scripts/setup_links2cpn.sh /caminho/para/python3.9
.venv/bin/python scripts/compare_links2cpn.py --checkout .comparison/Links2CPN --reference-python .comparison/venv-reference/bin/python
.venv/bin/python scripts/compare_links2cpn.py --checkout .comparison/Links2CPN --reference-python .comparison/venv-reference/bin/python --ours-profile links2cpn --output docs/comparacao_links2cpn_compat
```

A referência fica fixada no commit `d6092c3d85adaf96a0e83a90a3bd2d287cd51325`, com as 51 dependências originais verificadas. O relatório registra versões, hashes, desfechos por evento e comparação de marcações projetadas. Veja os [critérios e limites da comparação](docs/comparacao_links2cpn.md).

## Etapa 2: replay incremental

A classe `ReplaySession` mantém a CPN em memória entre chamadas a `process(event)`.
O alimentador recebe os logs já usados na etapa 1 e pode comparar cada marcação
com o replay offline preservado:

```bash
.venv/bin/python scripts/feed_events.py examples/contas.openapi.json examples/contas.logs.json --compare-offline --output redes/incremental-contas
.venv/bin/python scripts/check_incremental.py
```

Os 370 prefixos compararam o incremental com o offline da própria reimplementação. Foram 124 prefixos de 34 combinações locais e 246 prefixos de oito logs publicados, todos com concordância nas decisões e marcações. A integração HTTP foi avaliada separadamente. [Procedimento](docs/processamento_incremental.md) · [Índice da evidência](docs/evidencias_tcc1.md)

## Etapa 3: proxy e análise HTTP ao vivo

O proxy reverso em modo de observação captura requisições/respostas e alimenta
as sessões CPN sem bloquear chamadas divergentes. O experimento local executa
uma API deliberadamente vulnerável, um proxy real e a comparação com offline:

```bash
.venv-runtime/bin/python scripts/check_runtime.py
```

O ambiente separado usa `requirements.runtime.lock.txt`. Veja os comandos para
[iniciar a API, o proxy e os cenários](docs/integracao_runtime.md), incluindo
identidade, expiração de sessões, resultados e limites de concorrência.

## Etapa 4 — Avaliação de detecção

As duas rodadas históricas registraram 180 requisições de laboratório, com 80 VP, 80 VN, 20 FP e 0 FN, e 140 em Juice Shop e Memos, com 80 VP, 60 VN, 0 FP e 0 FN. A avaliação histórica de detecção ainda precisa ser repetida integralmente no núcleo revalidado. [Laboratório](docs/avaliacao_deteccao/README.md) · [Aplicações](docs/avaliacao_deteccao_real/README.md) · [Proveniência e limites](docs/evidencias_tcc1.md)

## Etapa 5 — Desempenho e overhead

A monografia distingue a rodada exploratória de 72 ensaios com janelas de 3 s da rodada ampliada de 144 ensaios com janelas de 30 s. Ambas comparam API direta, proxy puro e proxy com monitor, em quatro taxas de chegada. As tabelas de latência, vazão e tempo interno de replay do Capítulo 5 usam a rodada ampliada e suas amostras preservadas. [Protocolo](docs/avaliacao_desempenho.md) · [Piloto](docs/avaliacao_desempenho/README.md) · [Rodada ampliada](docs/revalidacao/desempenho_30s/README.md)

## Organização

| Arquivo | Responsabilidade |
| --- | --- |
| `cpn_bola.py` | Motor de multiconjuntos, disparo, divergências e replay; preserva o construtor manual inicial |
| `cpn_snakes.py` | Disparos SNAKES, expansão finita de bindings e incidência dos arcos |
| `cpn_analysis.py` | Exploração de estados, evidências e provas para subclasses verificadas |
| `cpn_openapi.py` | Algoritmo de transformação, schemas, links e normalização de rotas |
| `cpn_logs.py` | Entrada JSON/JSONL, identidade e formação de traces |
| `cpn_export.py` | Exportação SVG, DOT e JSON |
| `cpn_cli.py` | Comandos `demo`, `model`, `replay` e `analyze` |
| `tests/` | Testes de comportamento, comparação entre motores e análise de propriedades |
| `scripts/create_examples.py` | Regeneração determinística dos exemplos sintéticos |

Fitness mede a fração de traces aceitos pelo modelo. Uma divergência é um indício para análise; não comprova BOLA automaticamente. A autorização real depende das regras de negócio e da fidelidade do modelo.
