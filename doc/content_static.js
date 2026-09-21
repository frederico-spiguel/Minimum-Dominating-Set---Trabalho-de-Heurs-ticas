// Seções 1, 2 e 3 do relatório (conteúdo estático)
const { AlignmentType } = require('docx');
const L = require('./lib');
const { P, H1, H2, Bullet, Equation, Model, Figure, Caption, Algorithm, DataTable, Spacer } = L;

const FIG = (f) => `${__dirname}/../figs/${f}`;

function section1() {
  return [
    H1('1 Introdução'),
    P('Suponha que uma prefeitura queira instalar bases de ambulância em alguns bairros de modo que todo bairro tenha uma base ou seja vizinho de um bairro que tenha uma, usando o menor número possível de bases. Se cada bairro for um vértice de um grafo e cada par de bairros vizinhos for ligado por uma aresta, a pergunta passa a ser: qual é o menor conjunto de vértices tal que todo vértice do grafo pertence ao conjunto ou é adjacente a algum vértice dele? Dizemos que os vértices escolhidos *dominam* a si mesmos e aos seus vizinhos, e esse é o **Problema do Conjunto Dominante Mínimo** (*Minimum Dominating Set*, MDS).'),
    P('A mesma estrutura aparece em muitas aplicações: escolha de nós coordenadores e de *backbones* virtuais em redes sem fio e de sensores, localização de facilidades (estações de rádio, servidores, postos de atendimento), monitoramento e vigilância de redes de computadores, escolha de conjuntos de representantes e identificação de indivíduos influentes em redes sociais, por exemplo em estratégias de *marketing* viral (Casado et al., 2023; Chalupa, 2018).'),
    P('A origem do problema remonta a problemas de xadrez do século XIX, como determinar o menor número de rainhas capazes de ocupar ou atacar todas as casas de um tabuleiro 8 × 8 (cinco rainhas bastam). O conceito foi formalizado por Berge (1958) e Ore (1962), e a teoria de dominação em grafos se tornou uma área extensa da Teoria dos Grafos (Haynes, Hedetniemi e Slater, 1998).'),
    P('Do ponto de vista computacional, o MDS é NP-difícil: sua versão de decisão é NP-completa mesmo quando restrita a grafos planares com grau máximo 3 (Garey e Johnson, 1979). O problema também é difícil de aproximar. A heurística gulosa clássica garante uma solução no máximo ln(Δ + 1) + 1 vezes maior que a ótima (Johnson, 1974; Chvátal, 1979), onde Δ é o grau máximo, e, a menos que P = NP, não existe algoritmo polinomial com fator (1 − ε) ln *n* (Dinur e Steurer, 2014). Como os algoritmos exatos têm tempo exponencial no pior caso, métodos heurísticos são a alternativa natural para instâncias grandes.'),
    P('Este relatório estuda métodos heurísticos para o MDS. Nesta primeira etapa, implementamos e comparamos três heurísticas construtivas e um procedimento de remoção de redundância, avaliados nas 100 instâncias públicas da trilha exata do desafio PACE 2025, cujos valores de referência foram obtidos com um resolvedor exato. O texto está organizado assim: a Seção 1 define o problema e a representação da solução; a Seção 2 revisa a literatura; a Seção 3 descreve os métodos construtivos; as Seções 4 e 5 (busca local e metaheurística) serão desenvolvidas nas próximas entregas; e a Seção 6 apresenta o experimento computacional.'),

    H2('1.1 Definição do problema'),
    P('Seja *G* = (*V*, *E*) um grafo simples e não direcionado com *n* = |*V*| vértices e *m* = |*E*| arestas. A *vizinhança aberta* de um vértice *v* é *N*(*v*) = {*u* ∈ *V* : {*u*, *v*} ∈ *E*} e a *vizinhança fechada* é *N*[*v*] = *N*(*v*) ∪ {*v*}. O grau de *v* é deg(*v*) = |*N*(*v*)| e Δ denota o grau máximo de *G*.'),
    P('**Definição 1 (conjunto dominante).** Um subconjunto *D* ⊆ *V* é um *conjunto dominante* de *G* se, para todo *v* ∈ *V*, *N*[*v*] ∩ *D* ≠ ∅, isto é, todo vértice pertence a *D* ou tem pelo menos um vizinho em *D*. O *número de dominação* γ(*G*) é a menor cardinalidade de um conjunto dominante de *G*.'),
    P('**Definição 2 (MDS).** Dado *G*, o Problema do Conjunto Dominante Mínimo consiste em encontrar um conjunto dominante *D* de *G* com |*D*| = γ(*G*). Na versão de decisão, dados *G* e um inteiro *k*, pergunta-se se existe conjunto dominante com |*D*| ≤ *k*.'),
    P('Associando a cada vértice *v* uma variável binária *x*_{v}, igual a 1 se e somente se *v* ∈ *D*, o MDS pode ser escrito como o seguinte problema de programação linear inteira (PLI):', { keepNext: true }),
    Model([
      ['min', FIG('eq_obj.png'), 1],
      ['sujeito a', FIG('eq_rest.png'), 2],
      ['', FIG('eq_bin.png'), 3],
    ]),
    Spacer(60),
    P('A função objetivo (1) minimiza o número de vértices escolhidos; as restrições (2) exigem que a vizinhança fechada de cada vértice contenha pelo menos um vértice de *D*; e (3) define as variáveis como binárias.'),
    P('**Relação com o Set Covering Problem (SCP).** O MDS é um caso particular do SCP com custos unitários: o universo a ser coberto é *V* e há um subconjunto candidato *S*_{v} = *N*[*v*] para cada vértice. Na forma matricial, a matriz de restrições é *A* = *A*_{G} + *I*, em que *A*_{G} é a matriz de adjacência de *G*; portanto é uma matriz quadrada (*n* linhas e *n* colunas) e simétrica. Reciprocamente, o SCP pode ser reduzido ao MDS preservando a qualidade de aproximação, e por isso os dois problemas têm essencialmente a mesma aproximabilidade. Essa relação permite adaptar ao MDS várias ideias clássicas do SCP, como é feito na Seção 3.'),
    P('**Limitantes simples.** Como cada vértice domina no máximo Δ + 1 vértices e todo grafo sem vértices isolados admite um conjunto dominante com no máximo metade dos vértices (Ore, 1962), vale, para grafos sem vértices isolados:', { keepNext: true }),
    Equation(FIG('eq_bounds.png'), 4),
    Spacer(40),

    H2('1.2 Representação da solução'),
    P('Uma solução é representada por um **vetor binário** *x* ∈ {0, 1}^{n}, em que *x*_{v} = 1 indica que o vértice *v* pertence a *D*. O custo da solução é *f*(*x*) = Σ *x*_{v} = |*D*|. Na implementação, os vértices são numerados de 0 a *n* − 1 e o grafo é armazenado em **listas de adjacência**, com memória O(*n* + *m*), adequada para as instâncias usadas, que são esparsas (97 das 100 têm grau médio abaixo de 6; ver Seção 6.2).'),
    P('Para verificar a viabilidade e avaliar movimentos rapidamente, a representação é acompanhada de duas estruturas auxiliares:', { keepNext: true }),
    Bullet('**cover**(*u*): número de vértices de *D* que dominam *u*, dado por'),
    Equation(FIG('eq_cover.png'), 5),
    Bullet('**gain**(*v*) = |*N*[*v*] ∩ *U*|, o número de vértices ainda não dominados que passariam a ser dominados se *v* fosse inserido em *D*, onde *U* = {*u* ∈ *V* : cover(*u*) = 0} é o conjunto dos vértices não dominados.'),
    Spacer(40),
    P('Com essas estruturas, uma solução é viável se e somente se *U* = ∅ (basta manter um contador |*U*|), e um vértice *v* ∈ *D* é **redundante** — pode ser retirado sem perder a viabilidade — se e somente se cover(*u*) ≥ 2 para todo *u* ∈ *N*[*v*]. A Tabela 1 resume o custo das operações básicas.'),
    DataTable({
      header: ['Operação', 'Custo'],
      rows: [
        ['Inserir *v* em *D* (atualiza *x*, cover, |*U*| e gain)', 'O(Σ_{u ∈ N[v]} deg(*u*))'],
        ['Remover *v* de *D* (atualiza *x*, cover e |*U*|)', 'O(deg(*v*))'],
        ['Verificar se a solução é viável', 'O(1)'],
        ['Verificar se *v* ∈ *D* é redundante', 'O(deg(*v*))'],
        ['Construir cover a partir de *x*', 'O(*n* + *m*)'],
      ],
      widths: [5600, 3000], align: ['l', 'l'], size: 19, repeatHeader: false,
    }),
    Caption('Tabela 1', 'Custo das operações sobre a representação da solução.'),
    P('Como exemplo, no grafo da Figura 1(a), com 9 vértices numerados de 1 a 9, o conjunto dominante ótimo *D* = {3, 4, 6} da Figura 1(c) corresponde ao vetor *x* = (0, 0, 1, 1, 0, 1, 0, 0, 0), com *f*(*x*) = 3. Como as vizinhanças fechadas *N*[3] = {2, 3, 5}, *N*[4] = {4, 7, 8} e *N*[6] = {1, 6, 9} são disjuntas e cobrem *V*, temos cover(*u*) = 1 para todo *u*: cada vértice é dominado exatamente uma vez, e nenhum vértice de *D* é redundante.'),
  ];
}

function section2() {
  return [
    H1('2 Revisão da Literatura'),
    P('A literatura sobre o MDS inclui algoritmos exatos, algoritmos de aproximação e, principalmente para instâncias grandes, heurísticas e metaheurísticas. A seguir resumimos três trabalhos representativos e recentes sobre heurísticas para o problema; a Tabela 2 compara esses trabalhos, e a Seção 2.4 cita outros trabalhos relevantes.'),

    H2('2.1 Chalupa (2018) — busca local baseada em ordem (RLS_{o})'),
    P('**Método.** Chalupa (2018) propõe o RLS_{o} (*order-based randomized local search*), em que a solução não é representada diretamente como um conjunto de vértices, mas como uma **permutação** *P* dos vértices. Um procedimento guloso decodifica a permutação: os vértices são percorridos na ordem de *P*, e cada vértice é inserido em *D* se ele próprio ou algum vizinho ainda não estiver dominado. Assim, toda permutação corresponde a um conjunto dominante viável. O movimento de vizinhança (*jump*) retira o elemento de uma posição *j* e o coloca na primeira posição da permutação; a nova solução é aceita somente se o conjunto decodificado não for maior que o atual. O autor apresenta ainda uma variante *multi-start* aplicável à versão ponderada.'),
    P('**Instâncias.** Um conjunto de 28 instâncias de quatro tipos: grafos de disco unitário (UDG), que modelam redes sem fio; redes livres de escala geradas pelo modelo de Barabási–Albert; amostras de redes sociais (Google+ e Pokec) e grafos estudados em ciência de redes; e grafos da série DIMACS (Chalupa, 2018; Casado et al., 2023).'),
    P('**Contribuição.** A representação por ordem com o operador *jump* produziu conjuntos dominantes menores que os da heurística gulosa clássica e das metaheurísticas ACO-LS e ACO-PP-LS (Potluri e Singh, 2011; 2013), com boa escalabilidade para grafos com dezenas de milhares de vértices. O trabalho também mostra uma aplicação em mineração de grafos. O decodificador guloso desse trabalho é a base da nossa heurística HC1 (Seção 3.1).'),

    H2('2.2 Cai et al. (2020) — FastDS'),
    P('**Método.** Cai et al. (2020) desenvolvem o FastDS, uma busca local com duas ideias principais. A primeira é um arcabouço de **dois objetivos** (*two-goal*): ao encontrar uma solução viável de tamanho *k*, o algoritmo passa a procurar soluções de tamanho *k* − 1 **ou** *k* − 2, em vez de apenas *k* − 1, como é usual. A segunda é um construtivo com **regras de inferência** aplicadas antes da fase gulosa: (i) vértices isolados são fixados na solução; (ii) para cada folha (vértice de grau 1), seu vizinho é fixado na solução e a folha, fora dela; (iii) em um triângulo {*u*, *v*, *w*} em que *u* e *v* têm grau 2, *w* é fixado na solução e *u* e *v*, fora. Depois, uma estratégia gulosa baseada no número de vizinhos não dominados completa a solução.'),
    P('**Instâncias.** Quatro conjuntos clássicos — UDG (120 instâncias em 12 famílias), T1 (52 famílias com 10 instâncias cada), BHOSLIB (gerados pelo modelo RB perto da transição de fase) e DIMACS (*Second DIMACS Implementation Challenge*) — e três conjuntos de grafos massivos: 22 grafos do SNAP e 31 do DIMACS10, todos com pelo menos 30 mil vértices, e 65 grafos do *Network Repository* com pelo menos 10^{5} vértices. Cada algoritmo foi executado 10 vezes por instância, com limite de 1000 s por execução.'),
    P('**Contribuição.** Comparado a CC2FS, FastMWDS, RLS_{o} e ScBppw, o FastDS teve o melhor desempenho em quase todos os conjuntos, com soluções significativamente melhores nos grafos massivos. As regras de inferência mostram como a estrutura local do grafo (folhas, triângulos) pode ser explorada já na construção, ideia que também aparece na nossa HC3 (Seção 3.3).'),

    H2('2.3 Casado et al. (2023) — Iterated Greedy'),
    P('**Método.** Casado et al. (2023) propõem um algoritmo *Iterated Greedy* (IG) que explora a topologia do grafo: vértices-suporte (adjacentes a folhas) são sempre incluídos na solução e folhas nunca são escolhidas, o que reduz o espaço de busca. Dois construtivos gulosos são propostos: um de **inserção**, que parte da solução vazia e insere iterativamente o vértice mais promissor até obter uma solução viável, e um de **remoção**, que remove vértices iterativamente até que qualquer nova remoção torne a solução inviável. As soluções são melhoradas por uma busca local eficiente baseada em trocas (remove *u*, insere *v*), que descarta de antemão movimentos que levariam a soluções inviáveis, seguida de um procedimento de remoção de redundância. A fase de destruição remove aleatoriamente uma fração β = 0,2 dos vértices da solução, e a reconstrução usa o critério guloso do construtivo de inserção.'),
    P('**Instâncias.** As 28 instâncias usadas por Chalupa (2018), além de 96 novas instâncias aleatórias geradas com o Algoritmo S de Knuth, mais diversas e sem estrutura, totalizando 124 instâncias. O algoritmo foi comparado com RLS_{o}, ACO-LS, ACO-PP-LS e com o resolvedor de PLI Gurobi.'),
    P('**Contribuição.** Nas instâncias com ótimo conhecido, o IG apresentou desvio médio de 0,04% em relação ao ótimo; no conjunto novo e mais difícil, o desvio médio foi de 1,23% em relação à melhor solução conhecida, com superioridade confirmada por testes estatísticos (Friedman e Wilcoxon). O trabalho também ampliou o conjunto de instâncias de teste disponível para o problema.'),

    H2('2.4 Outros trabalhos'),
    P('Hedar e Ismail propuseram um algoritmo genético híbrido para o MDS (2010) e, depois, uma combinação de *simulated annealing* com busca local estocástica (2012), em que a busca local explora soluções próximas e o *simulated annealing* permite escapar de ótimos locais. Potluri e Singh (2011) apresentaram um algoritmo genético híbrido e um ACO com busca local (ACO-LS), cuja busca local remove vértices redundantes, e relataram que o ACO com essa heurística de minimização superou a heurística gulosa e o algoritmo genético de Hedar e Ismail em quase todas as instâncias; em 2013 estenderam a abordagem com pré-processamento (ACO-PP-LS) para a versão ponderada (MWDS). Para o MWDS, Jovanovic, Tuba e Simian (2010) introduziram as classes de instâncias T1 e T2, amplamente usadas desde então, e Albuquerque e Vidal (2018) propuseram uma mateurística.'),
    P('Por fim, o conjunto dominante foi o problema do desafio **PACE 2025** (*Parameterized Algorithms and Computational Experiments Challenge*), com uma trilha exata (30 min por instância) e uma heurística (5 min). O desafio disponibilizou 100 instâncias públicas por trilha e gerou resolvedores de código aberto, como o da equipe Shadoks (da Fonseca, Feschet e Gerard, 2025), que combina regras de redução, programação inteira ou MaxSAT por componente conexa e busca local. Usamos essas instâncias e esse resolvedor neste trabalho (Seção 6.2).'),

    DataTable({
      header: ['Trabalho', 'Método', 'Instâncias', 'Contribuição principal'],
      rows: [
        ['Chalupa (2018)', 'RLS_{o}: busca local randomizada sobre permutações + decodificador guloso', '28 (UDG, Barabási–Albert, redes sociais, DIMACS)', 'Representação por ordem com operador *jump*; supera a gulosa e ACO-LS/ACO-PP-LS'],
        ['Cai et al. (2020)', 'FastDS: busca local *two-goal* + construtivo com regras de inferência', 'UDG, T1, BHOSLIB, DIMACS + 118 grafos massivos (SNAP, DIMACS10, NetRep.)', 'Estado da arte à época, sobretudo em grafos massivos'],
        ['Casado et al. (2023)', 'Iterated Greedy com construtivos de inserção/remoção, busca local por trocas e remoção de redundância', '124 (28 da literatura + 96 aleatórias novas)', 'Desvio médio de 0,04% nas instâncias com ótimo conhecido; novo conjunto de teste'],
        ['Este trabalho (1ª entrega)', 'Três construtivas (HC1–HC3) + remoção de redundância', '100 (PACE 2025, trilha exata)', 'Comparação de construtivas com referência exata'],
      ],
      widths: [1700, 2650, 2320, 2400], align: ['l', 'l', 'l', 'l'], size: 17, repeatHeader: true,
      groupRuleAfter: [2],
    }),
    Caption('Tabela 2', 'Resumo dos trabalhos revisados.'),
  ];
}

// Tabelas de rastreio do exemplo
function traceHC1() {
  return DataTable({
    header: ['Passo', '*v*', '*N*[*v*] ∩ *U*', 'Ação', '*U* após o passo'],
    rows: [
      ['1', '8', '{1, 2, 4, 5, 8}', 'insere', '{3, 6, 7, 9}'],
      ['2', '1', '{6}', 'insere', '{3, 7, 9}'],
      ['3', '2', '{3}', 'insere', '{7, 9}'],
      ['4', '3', '∅', 'ignora', '{7, 9}'],
      ['5', '4', '{7}', 'insere', '{9}'],
      ['6', '5', '∅', 'ignora', '{9}'],
      ['7', '6', '{9}', 'insere', '∅ (fim)'],
    ],
    widths: [800, 600, 2200, 1200, 2400], align: ['c', 'c', 'l', 'l', 'l'], size: 18, repeatHeader: false,
  });
}
function traceHC2() {
  return DataTable({
    header: ['Passo', 'Maiores ganhos', 'Escolhido', '*U* após o passo'],
    rows: [
      ['1', 'gain(8) = 5; demais ≤ 3', '8', '{3, 6, 7, 9}'],
      ['2', 'gain(6) = gain(9) = 2; demais ≤ 1', '6 (grau maior que o de 9)', '{3, 7}'],
      ['3', 'gain = 1 para 2, 3, 4, 5 e 7', '2 (grau 2, menor índice)', '{7}'],
      ['4', 'gain(4) = gain(7) = 1', '4 (grau maior que o de 7)', '∅ (fim)'],
    ],
    widths: [800, 3000, 2700, 1900], align: ['c', 'l', 'l', 'l'], size: 18, repeatHeader: false,
  });
}
function traceHC3() {
  return DataTable({
    header: ['Passo', '*u* (mais restrito)', 'Candidatos em *N*[*u*]', 'Escolhido', '*U* após o passo'],
    rows: [
      ['1', '7 (grau 1)', 'gain(4) = 3, gain(7) = 2', '4', '{1, 2, 3, 5, 6, 9}'],
      ['2', '9 (grau 1)', 'gain(6) = 3, gain(9) = 2', '6', '{2, 3, 5}'],
      ['—', '1 (grau 2)', 'já dominado por 6', '—', '{2, 3, 5}'],
      ['3', '2 (grau 2)', 'gain(2) = 2, gain(3) = 3, gain(8) = 2', '3', '∅ (fim)'],
    ],
    widths: [700, 1500, 3300, 1100, 1800], align: ['c', 'l', 'l', 'c', 'l'], size: 18, repeatHeader: false,
  });
}

function section3() {
  return [
    H1('3 Métodos Construtivos'),
    P('As três heurísticas construtivas seguem o mesmo esquema guloso: começam com *D* = ∅ e *U* = *V* e, enquanto houver vértice não dominado, escolhem um vértice *v*, fazem *D* ← *D* ∪ {*v*} e *U* ← *U* ∖ *N*[*v*]. Elas diferem apenas no **critério de escolha**, que pode ser estático (HC1), adaptativo (HC2) ou guiado pelo vértice mais difícil de dominar (HC3). Todas produzem soluções viáveis por construção, mas não necessariamente minimais; por isso, a Seção 3.4 apresenta um procedimento de remoção de redundância (ER) aplicado à saída de cada uma. Todos os empates são desfeitos de forma determinística, de modo que cada heurística sempre produz a mesma solução para a mesma instância.'),
    P('Para ilustrar, usamos o grafo da Figura 1(a), com *n* = 9 e *m* = 9. O vértice 8 tem o maior grau (4), e os vértices 7 e 9 são folhas. Seu número de dominação é γ = 3: as folhas 7 e 9 exigem dois dominadores distintos, um em *N*[7] = {4, 7} e outro em *N*[9] = {6, 9}, e nenhuma dessas quatro combinações domina o vértice 3, cuja vizinhança fechada é {2, 3, 5}.'),
    Figure(FIG('exemplo_grafo.png'), 640, 'Grafo do exemplo'),
    Caption('Figura 1', 'Grafo usado nos exemplos (a) e soluções obtidas: (b) HC1 seguida de ER e HC2 produzem um conjunto dominante minimal, mas não mínimo, com 4 vértices; (c) HC3 encontra a solução ótima, com 3 vértices. Vértices em azul pertencem a *D*.'),

    H2('3.1 Heurística construtiva 1 (HC1) — gulosa estática por grau'),
    P('A HC1 ordena os vértices **uma única vez** por grau não crescente e os percorre nessa ordem, inserindo um vértice em *D* sempre que ele dominar ao menos um vértice ainda não dominado. A intuição é que vértices de grau alto dominam muitos vértices. Como a ordem não é atualizada, a HC1 não percebe que parte da vizinhança de um vértice já foi dominada. A HC1 é o decodificador de Chalupa (2018) aplicado à permutação ordenada por grau.'),
    Algorithm('**Algoritmo 1:** HC1 — gulosa estática por grau', [
      '**Entrada:** grafo *G* = (*V*, *E*)   **Saída:** conjunto dominante *D*',
      '1|0|*D* ← ∅;  *U* ← *V*',
      '2|0|*L* ← vértices de *V* em ordem não crescente de grau (empate: menor índice)',
      '3|0|**para cada** *v* ∈ *L* **faça**',
      '4|1|**se** *U* = ∅ **então** pare',
      '5|1|**se** *N*[*v*] ∩ *U* ≠ ∅ **então**',
      '6|2|*D* ← *D* ∪ {*v*};  *U* ← *U* ∖ *N*[*v*]',
      '7|0|**retorne** *D*',
    ]),
    Spacer(60),
    P('**Complexidade.** A ordenação custa O(*n* log *n*) e cada vértice é examinado uma vez, percorrendo sua vizinhança: O(*n* log *n* + *m*) no total.'),
    P('**Exemplo.** A ordem é 8, 1, 2, 3, 4, 5, 6, 7, 9 (grau 4, depois os vértices de grau 2 e as folhas). A Tabela 3 mostra a execução. A HC1 retorna *D* = {8, 1, 2, 4, 6}, com 5 vértices. O vértice 1 foi inserido para dominar apenas o vértice 6, que depois também é dominado pelo próprio 6; a Seção 3.4 mostra que ele se torna redundante.'),
    traceHC1(),
    Caption('Tabela 3', 'Execução da HC1 no grafo da Figura 1(a).'),

    H2('3.2 Heurística construtiva 2 (HC2) — gulosa adaptativa'),
    P('A HC2 é a heurística gulosa clássica de Johnson (1974) e Chvátal (1979), adaptada ao MDS: a cada iteração, insere o vértice com **maior ganho** gain(*v*) = |*N*[*v*] ∩ *U*|, ou seja, o que domina mais vértices ainda não dominados. Os empates são desfeitos pelo maior grau e depois pelo menor índice. Diferentemente da HC1, os ganhos são atualizados a cada inserção: quando um vértice *u* passa a ser dominado, o ganho de todos os vértices de *N*[*u*] diminui em uma unidade.'),
    Algorithm('**Algoritmo 2:** HC2 — gulosa adaptativa (maior ganho)', [
      '**Entrada:** grafo *G* = (*V*, *E*)   **Saída:** conjunto dominante *D*',
      '1|0|*D* ← ∅;  *U* ← *V*;  gain(*v*) ← |*N*[*v*]| para todo *v* ∈ *V*',
      '2|0|**enquanto** *U* ≠ ∅ **faça**',
      '3|1|*v*^{*} ← argmax { gain(*v*) : *v* ∉ *D* }   (empate: maior grau, menor índice)',
      '4|1|*D* ← *D* ∪ {*v*^{*}}',
      '5|1|**para cada** *u* ∈ *N*[*v*^{*}] ∩ *U* **faça**',
      '6|2|*U* ← *U* ∖ {*u*}',
      '7|2|**para cada** *w* ∈ *N*[*u*] **faça** gain(*w*) ← gain(*w*) − 1',
      '8|0|**retorne** *D*',
    ]),
    Spacer(60),
    P('**Implementação e complexidade.** A escolha do argmax usa um *heap* de máximo com remoção preguiçosa (*lazy deletion*): quando um ganho muda, uma nova entrada é inserida, e entradas desatualizadas são descartadas ao serem retiradas do *heap*. Cada vértice torna-se dominado uma única vez, então o total de atualizações de ganho é O(*n* + *m*), e o custo total é O((*n* + *m*) log *n*).'),
    P('**Garantia teórica.** Por ser a gulosa do SCP aplicada a conjuntos de tamanho no máximo Δ + 1, a HC2 satisfaz (Johnson, 1974; Chvátal, 1979; ver também Parekh, 1991):', { keepNext: true }),
    Equation(FIG('eq_greedy.png'), 6),
    P('em que *H*(*k*) = 1 + 1/2 + … + 1/*k* é o *k*-ésimo número harmônico.'),
    P('**Exemplo.** A Tabela 4 mostra a execução. A HC2 retorna *D* = {8, 6, 2, 4}, com 4 vértices (Figura 1(b)), uma solução minimal, mas não ótima. O exemplo mostra a principal fraqueza da gulosa: o vértice 8, de maior grau, parece a melhor escolha, mas não pertence a nenhuma solução ótima, e as folhas 7 e 9 obrigam a inserção posterior de mais dois vértices.'),
    traceHC2(),
    Caption('Tabela 4', 'Execução da HC2 no grafo da Figura 1(a).'),

    H2('3.3 Heurística construtiva 3 (HC3) — gulosa dirigida pelo vértice mais restrito'),
    P('A HC3 adapta ao MDS uma regra clássica de heurísticas para o SCP: **cobrir primeiro o elemento mais difícil de cobrir**. Todo conjunto dominante precisa conter algum vértice de *N*[*u*] para cada *u* ∈ *V*, e os vértices com vizinhança fechada pequena têm poucas opções de dominação. Assim, a HC3 percorre os vértices em ordem não decrescente de grau e, ao encontrar um vértice *u* ainda não dominado, insere em *D* o vértice de **maior ganho** dentro de *N*[*u*]. Em vez de olhar para o grafo inteiro, como a HC2, a decisão fica restrita aos candidatos que resolvem a pendência mais urgente.'),
    P('Uma consequência importante é que folhas são tratadas corretamente: para uma folha *u* com vizinho *s*, temos *N*[*u*] = {*u*, *s*} e gain(*s*) ≥ gain(*u*), com desempate a favor de *s* (maior grau). Assim, a HC3 escolhe o vértice-suporte, reproduzindo a regra de inferência para folhas usada por Cai et al. (2020) e Casado et al. (2023).'),
    Algorithm('**Algoritmo 3:** HC3 — gulosa dirigida pelo vértice mais restrito', [
      '**Entrada:** grafo *G* = (*V*, *E*)   **Saída:** conjunto dominante *D*',
      '1|0|*D* ← ∅;  *U* ← *V*;  gain(*v*) ← |*N*[*v*]| para todo *v* ∈ *V*',
      '2|0|*L* ← vértices de *V* em ordem não decrescente de grau (empate: menor índice)',
      '3|0|**para cada** *u* ∈ *L* **faça**',
      '4|1|**se** *u* ∉ *U* **então** continue',
      '5|1|*v*^{*} ← argmax { gain(*w*) : *w* ∈ *N*[*u*] }   (empate: maior grau, menor índice)',
      '6|1|*D* ← *D* ∪ {*v*^{*}}',
      '7|1|**para cada** *x* ∈ *N*[*v*^{*}] ∩ *U* **faça**',
      '8|2|*U* ← *U* ∖ {*x*}',
      '9|2|**para cada** *w* ∈ *N*[*x*] **faça** gain(*w*) ← gain(*w*) − 1',
      '10|0|**retorne** *D*',
    ]),
    Spacer(60),
    P('**Complexidade.** A ordenação custa O(*n* log *n*); cada vértice *u* é visitado uma vez e a escolha do candidato custa O(deg(*u*)); as atualizações de ganho somam O(*n* + *m*), como na HC2. O total é O(*n* log *n* + *m*), sem necessidade de *heap*.'),
    P('**Exemplo.** A Tabela 5 mostra a execução. A HC3 começa pelas folhas 7 e 9, insere seus vértices-suporte 4 e 6 e, por fim, resolve o vértice 2 escolhendo o vértice 3, que domina todos os vértices restantes. O resultado, *D* = {4, 6, 3}, é ótimo (Figura 1(c)).'),
    traceHC3(),
    Caption('Tabela 5', 'Execução da HC3 no grafo da Figura 1(a).'),

    H2('3.4 Procedimento de remoção de redundância'),
    P('As heurísticas acima podem inserir vértices que depois se tornam desnecessários, pois as inserções seguintes podem dominar novamente toda a vizinhança deles. O procedimento de **eliminação de redundância (ER)** percorre os vértices de *D* e remove cada vértice redundante, isto é, cada *v* ∈ *D* com cover(*u*) ≥ 2 para todo *u* ∈ *N*[*v*] (Seção 1.2). Procedimentos semelhantes aparecem na busca local do ACO-LS (Potluri e Singh, 2011) e no IG de Casado et al. (2023).'),
    P('A ordem de teste importa, pois remover um vértice pode tornar outro não redundante. Testamos primeiro os vértices de **menor grau**, que dominam poucos vértices e são candidatos naturais à remoção; em caso de empate, o vértice inserido por último é testado primeiro.'),
    Algorithm('**Algoritmo 4:** ER — eliminação de redundância', [
      '**Entrada:** grafo *G* = (*V*, *E*), conjunto dominante *D*   **Saída:** conjunto dominante minimal *D*′ ⊆ *D*',
      '1|0|cover(*u*) ← |*N*[*u*] ∩ *D*| para todo *u* ∈ *V*',
      '2|0|*L* ← vértices de *D* em ordem não decrescente de grau (empate: inserido por último primeiro)',
      '3|0|**para cada** *v* ∈ *L* **faça**',
      '4|1|**se** cover(*u*) ≥ 2 para todo *u* ∈ *N*[*v*] **então**',
      '5|2|*D* ← *D* ∖ {*v*}',
      '6|2|**para cada** *u* ∈ *N*[*v*] **faça** cover(*u*) ← cover(*u*) − 1',
      '7|0|**retorne** *D*',
    ]),
    Spacer(60),
    P('**Corretude e complexidade.** Um vértice só é removido se todos os vértices de sua vizinhança fechada continuarem dominados, então a viabilidade é mantida. Como os valores de cover apenas diminuem, um vértice considerado não redundante continua não redundante até o fim, e a solução retornada é **minimal**: nenhum vértice pode ser retirado sem torná-la inviável. Minimal, porém, não significa mínima, como mostra a Figura 1(b). O custo é O(*n* + *m*) para inicializar cover, mais O(|*D*| log |*D*|) para ordenar e O(Σ_{v ∈ D} deg(*v*)) para os testes.'),
    P('**Exemplo.** Para a solução da HC1, *D* = {8, 1, 2, 4, 6}, os vértices de grau 2 são testados na ordem 6, 4, 2, 1 e, por último, o 8. Os vértices 6, 4 e 2 não são redundantes, pois são os únicos dominadores de 9, 7 e 3, respectivamente. Já o vértice 1 é redundante, pois cover(1) = 3, cover(6) = 2 e cover(8) = 4, e é removido. O vértice 8 não é redundante, pois é o único dominador de 5. O resultado é {2, 4, 6, 8}, com 4 vértices (Figura 1(b)). As soluções da HC2 e da HC3 já são minimais neste exemplo, e a ER não as altera.'),
  ];
}

function sections4and5() {
  return [
    H1('4 Busca Local'),
    L.Pending('Seção a ser desenvolvida na próxima entrega (4.1 Vizinhança; 4.2 Algoritmo).'),
    H1('5 Metaheurística'),
    L.Pending('Seção a ser desenvolvida em entrega futura.'),
  ];
}

module.exports = { section1, section2, section3, sections4and5 };
