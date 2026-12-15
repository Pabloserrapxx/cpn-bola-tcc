# Identificação da entrega do TCC 1

## Revisões confirmadas

A monografia consultada foi `TCC_1___Pablo_e_Mateus.pdf`, de Pablo Serra Carvalho e Mateus Villela Consorte, com SHA-256 `a06dc65276d70c02931bff79dd4ddb8151ee488f5a44f93232aef4701489fb28`. O PDF aponta para a raiz do repositório na seção 4.8.1 e no Apêndice A. Esses dois pontos não fixam um commit, uma tag ou um snapshot da entrega.

| Revisão | Vínculo comprovado |
| --- | --- |
| [`77458ebba3a14a8b2f116af2320659f04aee8f61`](https://github.com/Pabloserrapxx/cpn-bola-tcc/tree/77458ebba3a14a8b2f116af2320659f04aee8f61) | Núcleo usado na revalidação. É o alvo da tag `tcc-base-experimental-2026-11-20` e os 23 hashes em `base_files_verified` correspondem aos arquivos desse commit. Era a ponta de `main` no remoto antes da publicação desta revisão. [Proveniência](revalidacao/proveniencia.json) |
| [`66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc`](https://github.com/Pabloserrapxx/cpn-bola-tcc/tree/66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc) | Commit de 20 de novembro que arquiva a revalidação, os 370 prefixos e os 144 ensaios da rodada ampliada. Contém os 23 arquivos do núcleo com os mesmos hashes, além do material e dos verificadores da revalidação. [Registro da revalidação](revalidacao/README.md) |

**SHA da entrega à banca — pendente de confirmação.** Os resultados da monografia vinculam a rodada ampliada aos arquivos preservados localmente, enquanto o link do Apêndice A aponta para o repositório sem revisão fixa. Para fechar a identificação, é necessário um registro de submissão que cite o SHA, um arquivo do código entregue que possa ser comparado com o histórico ou uma confirmação dos autores sobre qual revisão acompanhou o PDF. As rodadas históricas de detecção têm hashes próprios e precedem o núcleo revalidado. [Índice de evidências](evidencias_tcc1.md)

## Verificação desta revisão

Em um clone limpo do commit local `66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc`, os dois ambientes foram instalados separadamente com Python 3.12.3 e passaram no `pip check`. Como o Python do host não fornecia `ensurepip`, os ambientes nasceram com `venv --without-pip` e receberam os pacotes pelo instalador externo `pip --python`. A seleção do README passou em **53 testes** das classes `TransformationTests`, `CoreTests`, `ReplayTests`, `IncrementalTests` e `SnakesBackendTests`. A verificação desta revisão usou dados sintéticos locais. As rodadas com proxy, comparação externa e carga foram conferidas pelos registros arquivados. [Comando e instalação](../README.md#executar-com-o-ambiente-preparado)

## Trecho para o Apêndice A

O texto abaixo pode substituir o item “Endereço” e o parágrafo de identificação da versão. O fonte correspondente ao Apêndice A do PDF não está no workspace do repositório.

> **Endereço do projeto.** <https://github.com/Pabloserrapxx/cpn-bola-tcc>. O núcleo empregado na revalidação experimental corresponde à revisão [77458ebba3a14a8b2f116af2320659f04aee8f61](https://github.com/Pabloserrapxx/cpn-bola-tcc/tree/77458ebba3a14a8b2f116af2320659f04aee8f61). Os registros da revalidação, incluindo as amostras dos 144 ensaios ampliados, foram arquivados na revisão [66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc](https://github.com/Pabloserrapxx/cpn-bola-tcc/tree/66733333ecd51f7ccb8a3cb5fbbe6ece5c6537fc). As rodadas históricas de detecção têm proveniência própria, indicada no índice de evidências. A associação do pacote entregue à banca a uma revisão única permanece pendente de confirmação.

## Rascunho da release TCC 1

**Tag proposta `tcc1`.** O alvo depende da confirmação da revisão da entrega. A criação e a publicação da tag e da release aguardam autorização.

> Prova de conceito do TCC 1 de Pablo Serra Carvalho e Mateus Villela Consorte, Engenharia de Software, Universidade de Brasília. Inclui transformação OpenAPI–CPN, replay offline e incremental, manutenção da marcação por sessão e observação HTTP pós-resposta por proxy reverso.
>
> O índice de evidências indica os arquivos que sustentam as tabelas da monografia e identifica a origem de cada resultado. A revalidação inclui 370 comparações entre os modos incremental e offline locais. O arquivo experimental preserva os resultados históricos de detecção e as amostras das duas rodadas de desempenho. A avaliação histórica de detecção ainda deve ser executada integralmente no núcleo revalidado.
