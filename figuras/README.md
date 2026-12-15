# Figuras das CPNs para a Metodologia

O **CPN Tools 2.3.5 para Linux** imprimiu as três páginas editáveis em EPS com *Net → Print*. Os formatos de publicação vêm dessas impressões. A fonte das marcações e decisões é o replay da reimplementação em Python/SNAKES no perfil rigoroso. [Versões, hashes e verificações](verificacao.json)

| Figura | PDF vetorial | SVG e PNG a 300 dpi¹ | Modelo editável e impressão nativa |
|---|---|---|---|
| Modelo instanciado antes da sessão | [PDF](cpn_gerada.pdf) | [SVG](cpn_gerada.svg) · [PNG](cpn_gerada.png) | [CPN](cpn_tools/cpn_gerada.cpn) · [EPS](cpn_tools/cpn_gerada.eps) |
| Antes e depois do login | [PDF](cpn_antes_depois.pdf) | [SVG](cpn_antes_depois.svg) · [PNG](cpn_antes_depois.png) | [CPN](cpn_tools/cpn_antes_depois.cpn) · [EPS](cpn_tools/cpn_antes_depois.eps) |
| Consulta legítima e divergência | [PDF](cpn_divergencia.pdf) | [SVG](cpn_divergencia.svg) · [PNG](cpn_divergencia.png) | [CPN](cpn_tools/cpn_divergencia.cpn) · [EPS](cpn_tools/cpn_divergencia.eps) |

¹ A resolução de 300 dpi se aplica ao PNG. SVG e PDF são vetoriais.

## Relatório curto de revisão

1. **Apresentação.** As três páginas usam o mesmo arranjo e tipografia, com cor reservada ao conteúdo dos tokens. Os numerais nos lugares representam a quantidade de tokens. A segunda figura distingue M₀ de M₁. A terceira resume as decisões e os alertas em duas linhas e registra a categoria da divergência e o token ausente.
2. **Conferência técnica.** São dois lugares, duas transições e sete arcos dirigidos por painel. O modelo recém-construído tem ambos os lugares vazios. Em M₀ existe um token de usuário para Alice. Em M₁ ele permanece e há uma ocorrência do recurso de ID inteiro 6. Conferimos as marcações com os lugares nativos do SNAKES, M₁ com o primeiro passo offline e as duas decisões com sessões incrementais independentes. [Construtor](../cpn_openapi.py) · [Executor](../cpn_snakes.py) · [Sessão](../cpn_incremental.py) · [Dados conferidos](marcacoes.json)
3. **Arco produtor.** A primeira figura identifica a representação como modelo instanciado. Ela mantém a topologia e a marcação vazia da rede recém-construída. Assim como nos painéis de replay, `(u,6)` é o valor concreto da fixture. O gerador confere esse valor tanto na resposta registrada quanto no token produzido.
4. **Overleaf.** Copiar os três PDFs para a pasta `figuras/` do projeto LaTeX. O [arquivo de inclusão](figuras_overleaf.tex) traz três ambientes com legenda, rótulo e fonte. Requer `\usepackage{graphicx}`. Inserir cada ambiente no ponto desejado do capítulo.
5. **Onde inserir.** Na Metodologia atual, as figuras entram em **3.2**, depois da geração da CPN e da explicação do arco produtor, em **3.3**, no processamento incremental, e em **3.5**, entre o critério de alerta e as matrizes de resultados. [Metodologia](../docs/metodologia.md)

## Correspondência entre a notação e a execução

A entrada é a [OpenAPI de contas](../examples/contas.openapi.json), versão 3.1.0, com versão da API 1.0.0. Os eventos vieram dos traces sintéticos `legitimo` e `bola-id-alheio`. O núcleo utilizado corresponde ao commit `77458ebba3a14a8b2f116af2320659f04aee8f61`. [Log](../examples/contas.logs.json)

As páginas seguem a notação gráfica das Figuras 4.6 e 5.3 da tese de Ailton da Silva dos Santos Filho (UFAM, 2025), com a topologia e os estados medidos no código deste TCC.

| Inscrição | Significado |
|---|---|
| USER e variável `u` | Contexto da usuária. As duas transições exigem e devolvem esse token. |
| RESOURCE e par `(u,i)` | Identidade e ID inteiro. O lugar abreviado como `id` tem nome interno `p:["getAccount", "path", "id"]`. A cor RESOURCE é o produto dos tipos USER (string) e ACCOUNT (inteiro). |
| `(u,6)` na saída do login | Valor da expressão `$response.body#/authentication/id` para a resposta da fixture. O monitor extrai o ID do evento. |
| `(u,i)` nos arcos da consulta | O arco de entrada exige o valor de `path:id`. O de retorno, rotulado `preserva recurso` nos metadados, repõe a ocorrência. |

Na inscrição nativa de marcação, o número antes do acento grave indica multiplicidade. O par `("alice",6)` representa no CPN Tools o token SNAKES de cor RESOURCE com valor `["alice",["int",6]]`. Na segunda página, os dois painéis são instantâneos separados da mesma rede. A marcação inicial inscrita em cada painel materializa o estado capturado naquele instante.

Na consulta ao ID 6, o recurso existe e a decisão é `fired`. Na consulta ao ID 9, falta o valor exigido e a sessão registra `divergent` com `DIVERGENCIA_FLUXO_DADOS`. As duas respostas HTTP 200 constam do log sintético. Ambas as marcações finais são M₁. O alerta indica uma possível tentativa de BOLA. Confirmar violação de autorização exige evidência independente sobre a permissão. [Política de alerta](../cpn_detection.py)

O construtor Python lê a expressão do link OpenAPI. Durante o replay, o Python avalia a expressão sobre o corpo da resposta e materializa os arcos da variante executada pelo SNAKES. Nas páginas do CPN Tools, a transição de login recebe apenas o token de usuário. Uma variável só no arco produtor ficaria sem vínculo com a resposta registrada. As três páginas conservam os sete arcos e usam o valor já medido para esse exemplo. A extração dinâmica de valores, as validações de schema e as pós-condições são executadas no monitor Python. [Inscrições no CPN Tools](https://cpntools.org/category/documentation/doc-concepts-colors-inscriptions/)

## Regeneração

O [gerador](../scripts/gerar_figuras_cpn.py) usa Python e as [dependências fixadas](../requirements.lock.txt), o [modelo de contas em formato CPN](cpn_tools/contas.cpn) como base gráfica, CPN Tools para impressão, Ghostscript para EPS → PDF e Poppler para verificação e conversão PDF → SVG/PNG.

1. Na raiz do repositório, executar `.venv/bin/python scripts/gerar_figuras_cpn.py --prepare`. O comando reexecuta os eventos, confere os estados com o SNAKES e escreve `figuras/marcacoes.json` e as três páginas `.cpn` em `figuras/cpn_tools/`.
2. No CPN Tools, abrir cada página listada na tabela e aplicar **Net → Print** ao interior da página. Salvar o EPS na mesma pasta, com o mesmo nome-base. Usar impressão em cores, sem sobrepor o feedback do simulador aos instantâneos. [Impressão nativa](https://cpntools.org/category/doc-gui/doc-gui-palettes-net/)
3. Executar `.venv/bin/python scripts/gerar_figuras_cpn.py`. O comando confronta nova execução com o JSON em disco, relê os modelos CPN e converte os EPS. Confere as extremidades e os sentidos das setas na geometria do EPS, as inscrições dos arcos, as marcações e o texto extraído do PDF, inclusive as contagens sob os nomes dos lugares e a associação de cada consulta com sua decisão. Verifica a ausência de imagens raster nos formatos vetoriais e grava o manifesto. A partir dos EPS arquivados, esta etapa pode ser repetida sem abrir o editor.

Os dois comandos aceitam `--output DIRETORIO`. Para reproduzir fora do repositório, preparar o destino e imprimir as páginas ou copiar para ele os EPS correspondentes antes da conversão.

## Prova em A4

Os três ambientes LaTeX foram compilados com Tectonic 0.17.0 em uma prova A4 com 150 mm de largura de texto. As figuras ocuparam, respectivamente, 77,3 mm, 164,5 mm e 99,1 mm de altura. A inspeção da renderização a 130 dpi confirmou a leitura das inscrições, quantidades, tokens e decisões, sem sobreposições ou cortes. As legendas e a fonte apareceram abaixo de cada figura. A prova usou a classe `article`, com `geometry` configurado para 30 mm de margem e `graphicx`. A paginação definitiva depende do template do TCC.

A regeneração em diretório separado com os mesmos EPS produziu os mesmos hashes dos arquivos finais. O manifesto registra os hashes da OpenAPI, dos logs, do código e dos arquivos gerados. [Manifesto de verificação](verificacao.json)
