# Rede de contas no CPN Tools

![Página Contas exportada pelo CPN Tools](contas.png)

O editor CPN Tools 2.3.5 para Linux abriu o [modelo editável](contas.cpn). A ferramenta **Net → Print**, aplicada à página *Contas*, produziu o [EPS original](contas.eps). O [PDF vetorial](contas.pdf), o [SVG](contas.svg) e o PNG acima são conversões desse EPS. [Distribuição oficial utilizada](https://cpntools.org/2018/01/15/linux-mac-os-x/) · [Documentação de Print](https://cpntools.org/category/doc-gui/doc-gui-palettes-net/)

A figura representa o instante inicial da sessão sintética de Alice. A estrutura, os nomes das transições e os sentidos dos sete arcos vêm do [modelo de contas do projeto](../marcacoes.json). As inscrições foram traduzidas para CPN ML. A variável `u` tem tipo `USER` (string), `i` tem tipo `ACCOUNT` (inteiro) e o tipo `RESOURCE` é o produto dos dois. A marcação inicial do usuário contém uma ocorrência de `"alice"`. O lugar `id` começa vazio.

Para representar o login da fixture, o arco produtor tem a inscrição `(u,6)`. O inteiro 6 é o valor efetivamente extraído da resposta no replay do TCC. Os dois arcos da consulta com inscrição `(u,i)` exigem e devolvem o mesmo recurso. Nesta tradução, o simulador pode vincular `i` a uma conta presente. No monitor original, o evento observado fixa o ID solicitado. A leitura de JSON, a validação de schemas, as pós-condições e a classificação de divergências permanecem no monitor Python. A abertura e a impressão desta página verificam a representação gráfica. As decisões por requisição foram verificadas na [figura de replay em SNAKES](../cpn_divergencia.pdf).

**Legenda sugerida.** Representação em CPN Tools do modelo de contas para o login da fixture, com a marcação inicial da sessão de Alice e inscrições em CPN ML. Fonte: Elaborado pelos autores (2026).
