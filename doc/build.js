// Gera o relatório (Seções 1, 2, 3 e 6.1–6.3) em .docx
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, AlignmentType, LevelFormat, Footer, PageNumber,
  HeadingLevel, PageBreak, BorderStyle, ShadingType,
} = require('docx');
const L = require('./lib');
const S = require('./content_static');
const A = require('./analysis');
const { P, H1, H2, Bullet, Figure, Caption, DataTable, Spacer, FONT } = L;

const data = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'results', 'doc_data.json'), 'utf8'));
const FIG = (f) => path.join(__dirname, '..', 'figs', f);

// formatação pt-BR
const nf = (x, d = 2) => x.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
const nint = (x) => x.toLocaleString('pt-BR');
const tfmt = (s) => (s < 0.001 ? '< 0,001' : nf(s, 3));

// ---------------------------------------------------------------------------
function titleBlock() {
  const line = (text, size, opts = {}) => new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: opts.after ?? 60 },
    children: L.runs(text, { size, bold: opts.bold }),
  });
  return [
    line('Relatório Técnico', 36, { bold: true, after: 80 }),
    line('Um estudo de diferentes métodos heurísticos aplicados ao', 28, { bold: true, after: 0 }),
    line('Problema do Conjunto Dominante Mínimo (*Minimum Dominating Set*)', 28, { bold: true, after: 240 }),
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { after: 60 },
      children: [new TextRun({ text: '[Nome do(a) aluno(a) 1] e [Nome do(a) aluno(a) 2]', font: FONT, size: 22, bold: true, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'FFF2A8' } })],
    }),
    line('Disciplina Heurísticas Inteligentes — UNIRIO', 22, { bold: true }),
    line('Setembro de 2026 — 1ª entrega (Seções 1, 2, 3 e 6.1 a 6.3)', 22, { bold: true, after: 360 }),
  ];
}

// ---------------------------------------------------------------------------
function section6() {
  const d = data;
  const o = d.overall;
  const out = [];
  out.push(H1('6 Experimento Computacional', { pageBreakBefore: true }));
  out.push(P('Esta seção descreve o ambiente e as instâncias dos experimentos e compara as heurísticas construtivas da Seção 3.'));

  // 6.1 -----------------------------------------------------------------
  out.push(H2('6.1 Ambiente computacional'));
  out.push(P(`Todos os métodos foram implementados em **Python ${d.env.python}**, sem bibliotecas compiladas nas heurísticas (apenas a biblioteca padrão: listas, \`bytearray\` e \`heapq\`). Os experimentos foram executados em uma máquina virtual Linux com processador **${d.env.cpu.replace(/\(R\)|\(TM\)/g, '').replace(/\s*Processor\s*@\s*/, ' de ').replace(/(\d)\.(\d+)GHz/, '$1,$2 GHz')}**, ${d.env.cores} núcleos virtuais e 8 GB de RAM. Cada heurística roda em uma única *thread*.`));
  out.push(P('O tempo de cada método foi medido com `time.perf_counter()` e **não inclui a leitura da instância**. Para reduzir o ruído de medição, cada heurística e a ER foram executadas três vezes por instância e foi registrada a mediana dos tempos; nas instâncias com mais de 200 mil vértices foi feita uma única execução. Como as heurísticas são determinísticas, as três execuções produzem sempre a mesma solução. Toda solução produzida (antes e depois da ER) foi validada por uma rotina independente, que verifica se todo vértice está dominado.'));
  out.push(P('O código está organizado nos seguintes arquivos:', { keepNext: true }));
  out.push(Bullet('`mds/graph.py`: leitura do formato `.gr` do PACE 2025 e listas de adjacência;'));
  out.push(Bullet('`mds/heuristics.py`: HC1, HC2, HC3, ER e verificador de viabilidade;'));
  out.push(Bullet('`run_experiments.py`: executa o experimento e gera `results/resultados.csv`;'));
  out.push(Bullet('`collect_best.py` e `ref/`: obtenção e validação dos valores de referência (Seção 6.2);'));
  out.push(Bullet('`summarize.py`: estatísticas, figuras e dados das tabelas deste relatório.'));
  out.push(Spacer(60));

  // 6.2 -----------------------------------------------------------------
  out.push(H2('6.2 Instâncias teste'));
  out.push(P(`Usamos as **${d.n_inst} instâncias públicas da trilha exata do PACE 2025** (arquivos \`exact_001.gr\` a \`exact_100.gr\`), disponíveis no repositório oficial do desafio (Grobler, 2025). Elas foram escolhidas por serem recentes e públicas, por cobrirem uma faixa ampla de tamanhos e por terem sido construídas para serem resolvidas na otimalidade por resolvedores especializados, o que permite calcular o gap em relação ao ótimo. No formato \`.gr\`, a primeira linha útil é \`p ds n m\` e cada linha seguinte contém uma aresta *u v*, com vértices numerados de 1 a *n*.`));
  out.push(P(`As instâncias têm entre ${nint(d.n_range[0])} e ${nint(d.n_range[1])} vértices e entre ${nint(d.m_range[0])} e ${nint(d.m_range[1])} arestas. São grafos esparsos: o grau médio 2*m*/*n* tem mediana ${nf(d.avg_deg_median)} e média ${nf(d.avg_deg_mean)}, chegando a ${nf(d.avg_deg_max, 1)} na instância mais densa. Os parâmetros *n* e *m* de cada instância aparecem na Tabela 8. A Tabela 6 agrupa as instâncias por tamanho; essas classes são usadas na análise da Seção 6.3.`));
  out.push(DataTable({
    header: ['Classe', 'Nº de instâncias', 'Faixa de *n*', 'Grau médio', 'Best ótimo'],
    rows: [
      ...d.groups.map((g) => [g.label.replace(/\bn\b/g, '*n*'), g.count, `${nint(g.n_min)} – ${nint(g.n_max)}`, nf(g.avg_deg), `${g.n_opt_ref} de ${g.count}`]),
      ['Total', d.n_inst, `${nint(d.n_range[0])} – ${nint(d.n_range[1])}`, nf(d.avg_deg_mean), `${d.n_opt_ref} de ${d.n_inst}`],
    ],
    widths: [2500, 1500, 2200, 1300, 1400], align: ['l', 'r', 'r', 'r', 'r'], size: 18, repeatHeader: false,
    groupRuleAfter: [d.groups.length - 1], boldRows: [d.groups.length],
  }));
  out.push(Caption('Tabela 6', 'Classes de tamanho das instâncias do PACE 2025 usadas nos testes.'));
  out.push(P('**Melhor solução conhecida (Best).** O PACE 2025 não publica os valores ótimos das instâncias. Por isso, calculamos os valores de referência com o **resolvedor exato da equipe Shadoks** (da Fonseca, Feschet e Gerard, 2025), um dos participantes do desafio, cujo código é aberto (licença Apache 2.0). Ele aplica regras de redução, resolve cada componente conexa com programação inteira ou MaxSAT e só termina quando prova a otimalidade. Cada instância recebeu um limite nominal de 300 s, com duas execuções em paralelo (o tempo de cada instância está no Apêndice A).'));
  out.push(P(A.bestText(d)));
  out.push(P('Todas as soluções de referência foram verificadas com o mesmo validador usado para as heurísticas. O desvio (**gap**) de cada heurística *i* é calculado sobre a solução obtida **após a remoção de redundância**, |*D*_{i}|, como o percentual acima do Best:', { keepNext: true }));
  out.push(L.Equation(FIG('eq_gap.png'), 7));
  out.push(P('Assim, gap = 0 significa que a heurística encontrou o valor de referência, e gap = 10 significa uma solução 10% maior que ele. O gap nunca é negativo quando o Best é ótimo. (O modelo de relatório da disciplina usa a convenção (Best − |*D*|)/|*D*|, com valores negativos; optamos pela convenção acima, mais comum na literatura.)'));

  // 6.3 -----------------------------------------------------------------
  out.push(H2('6.3 Estudo comparativo entre os métodos implementados'));
  out.push(P(`A Tabela 8 mostra os resultados das heurísticas da Seção 3. Para cada uma das ${d.n_inst} instâncias, a tabela apresenta: a identificação da instância (Inst., em que "001" corresponde a \`exact_001\`), o número de vértices (*n*), o número de arestas (*m*), a melhor solução conhecida (Best; o asterisco indica valor sem prova de otimalidade), o tamanho da solução obtida pela heurística construtiva 1 (HC1), o tamanho após a eliminação de redundância aplicada à solução da HC1 (+ER1), o gap correspondente (gap1, Equação 7) e as mesmas informações para a HC2 e a HC3. A Tabela 7 resume a qualidade e o tempo por heurística, e o Apêndice A traz os tempos de cada instância.`));

  // Tabela resumo
  const rowsSum = [
    ['Gap médio antes da ER (%)', ...['1', '2', '3'].map((k) => nf(o[k].raw_gap_mean))],
    ['Gap médio após a ER (%)', ...['1', '2', '3'].map((k) => nf(o[k].gap_mean))],
    ['Gap mediano após a ER (%)', ...['1', '2', '3'].map((k) => nf(o[k].gap_median))],
    ['Gap máximo após a ER (%)', ...['1', '2', '3'].map((k) => nf(o[k].gap_max))],
    ['Instâncias com gap = 0', ...['1', '2', '3'].map((k) => o[k].n_opt)],
    ['Instâncias em que é a melhor das três (com empates)', ...['1', '2', '3'].map((k) => o[k].n_win)],
    ['Instâncias em que é a única melhor', ...['1', '2', '3'].map((k) => o[k].n_strict_win)],
    ['Redução média da solução pela ER (%)', ...['1', '2', '3'].map((k) => nf(o[k].red_mean))],
    ['Instâncias em que a ER removeu vértices', ...['1', '2', '3'].map((k) => o[k].n_red)],
    ['Tempo médio da construtiva (s)', ...['1', '2', '3'].map((k) => tfmt(o[k].t_mean))],
    ['Tempo médio da ER (s)', ...['1', '2', '3'].map((k) => tfmt(o[k].tER_mean))],
    ['Tempo total nas 100 instâncias, HC + ER (s)', ...['1', '2', '3'].map((k) => nf(o[k].tt_total, 1))],
    ['Maior tempo em uma instância, HC + ER (s)', ...['1', '2', '3'].map((k) => nf(o[k].tt_max, 2))],
  ];
  out.push(DataTable({
    header: ['Indicador', 'HC1 + ER1', 'HC2 + ER2', 'HC3 + ER3'],
    rows: rowsSum,
    widths: [4870, 1400, 1400, 1400], align: ['l', 'r', 'r', 'r'], size: 18, repeatHeader: false,
    groupRuleAfter: [3, 6, 8],
  }));
  out.push(Caption('Tabela 7', `Resumo dos resultados nas ${d.n_inst} instâncias.`));

  // Tabela completa
  const R = d.rows;
  const full = R.map((r) => [
    r.inst.replace('exact_', ''), nint(r.n), nint(r.m), `${nint(r.best)}${r.best_status === 'opt' ? '' : '*'}`,
    nint(r.HC1), nint(r.ER1), nf(r.gap1),
    nint(r.HC2), nint(r.ER2), nf(r.gap2),
    nint(r.HC3), nint(r.ER3), nf(r.gap3),
  ]);
  out.push(DataTable({
    header: ['Inst.', '*n*', '*m*', 'Best', 'HC1', '+ER1', 'gap1', 'HC2', '+ER2', 'gap2', 'HC3', '+ER3', 'gap3'],
    rows: full,
    widths: [520, 800, 860, 700, 690, 690, 610, 690, 690, 610, 690, 690, 610],
    align: ['l', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r'],
    size: 14, repeatHeader: true,
  }));
  out.push(Caption('Tabela 8', 'Comparação das heurísticas construtivas HC1, HC2 e HC3, antes e depois da eliminação de redundância (ER), nas instâncias da trilha exata do PACE 2025. Gaps em %, calculados sobre a solução após a ER. * Best sem prova de otimalidade (limite superior).'));

  // Análise
  out.push(...A.analysis(d, { P, Figure, Caption, FIG, DataTable, nf, nint, tfmt, Bullet, Spacer }));

  out.push(H2('6.4 Estudo dos parâmetros das metaheurísticas'));
  out.push(L.Pending('Seção a ser desenvolvida em entrega futura.'));
  out.push(H2('6.5 Comparação com a literatura'));
  out.push(L.Pending('Seção a ser desenvolvida em entrega futura.'));
  out.push(H1('7 Conclusão'));
  out.push(L.Pending('Seção a ser desenvolvida na entrega final.'));
  return out;
}

// ---------------------------------------------------------------------------
function references() {
  const refs = [
    'ALBUQUERQUE, M.; VIDAL, T. An efficient matheuristic for the minimum-weight dominating set problem. *Applied Soft Computing*, v. 72, p. 527–538, 2018. DOI: 10.1016/j.asoc.2018.06.052.',
    'BERGE, C. *Théorie des graphes et ses applications*. Paris: Dunod, 1958.',
    'CAI, S.; HOU, W.; WANG, Y.; LUO, C.; LIN, Q. Two-goal local search and inference rules for minimum dominating set. In: *Proceedings of the 29th International Joint Conference on Artificial Intelligence (IJCAI)*, 2020. p. 1467–1473.',
    'CASADO, A.; BERMUDO, S.; LÓPEZ-SÁNCHEZ, A. D.; SÁNCHEZ-ORO, J. An iterated greedy algorithm for finding the minimum dominating set in graphs. *Mathematics and Computers in Simulation*, v. 207, p. 41–58, 2023. DOI: 10.1016/j.matcom.2022.12.018.',
    'CHALUPA, D. An order-based algorithm for minimum dominating set with application in graph mining. *Information Sciences*, v. 426, p. 101–116, 2018.',
    'CHVÁTAL, V. A greedy heuristic for the set-covering problem. *Mathematics of Operations Research*, v. 4, n. 3, p. 233–235, 1979.',
    'DA FONSECA, G. D.; FESCHET, F.; GERARD, Y. *Shadoks: Hitting Set and Dominating Set solver for PACE 2025* (código-fonte e executáveis). GitHub, 2025. Disponível em: https://github.com/gfonsecabr/shadoks-PACE2025. Acesso em: 15 set. 2026.',
    'DINUR, I.; STEURER, D. Analytical approach to parallel repetition. In: *Proceedings of the 46th Annual ACM Symposium on Theory of Computing (STOC)*, 2014. p. 624–633. DOI: 10.1145/2591796.2591884.',
    'GAREY, M. R.; JOHNSON, D. S. *Computers and Intractability: A Guide to the Theory of NP-Completeness*. San Francisco: W. H. Freeman, 1979.',
    'GROBLER, M. *PACE2025-instances*: instances for the PACE Challenge 2025. GitHub, 2025. Disponível em: https://github.com/MarioGrobler/PACE2025-instances. Acesso em: 15 set. 2026.',
    'HAYNES, T. W.; HEDETNIEMI, S. T.; SLATER, P. J. *Fundamentals of Domination in Graphs*. New York: Marcel Dekker, 1998.',
    'HEDAR, A.-R.; ISMAIL, R. Hybrid genetic algorithm for minimum dominating set problem. In: *Computational Science and Its Applications – ICCSA 2010*. Lecture Notes in Computer Science, v. 6019. Berlin: Springer, 2010. p. 457–467.',
    'HEDAR, A.-R.; ISMAIL, R. Simulated annealing with stochastic local search for minimum dominating set problem. *International Journal of Machine Learning and Cybernetics*, v. 3, n. 2, p. 97–109, 2012.',
    'JOHNSON, D. S. Approximation algorithms for combinatorial problems. *Journal of Computer and System Sciences*, v. 9, n. 3, p. 256–278, 1974.',
    'JOVANOVIC, R.; TUBA, M.; SIMIAN, D. Ant colony optimization applied to minimum weight dominating set problem. In: *Proceedings of the 12th WSEAS International Conference on Automatic Control, Modelling & Simulation*, 2010.',
    'ORE, O. *Theory of Graphs*. Providence: American Mathematical Society, 1962. (Colloquium Publications, v. 38).',
    'PACE 2025. *Parameterized Algorithms and Computational Experiments Challenge 2025 – Dominating Set*. Disponível em: https://pacechallenge.org/2025/ds/. Acesso em: 15 set. 2026.',
    'PAREKH, A. K. Analysis of a greedy heuristic for finding small dominating sets in graphs. *Information Processing Letters*, v. 39, n. 5, p. 237–240, 1991.',
    'POTLURI, A.; SINGH, A. Two hybrid meta-heuristic approaches for minimum dominating set problem. In: *Swarm, Evolutionary, and Memetic Computing (SEMCCO 2011)*. Lecture Notes in Computer Science, v. 7077. Berlin: Springer, 2011. p. 97–104.',
    'POTLURI, A.; SINGH, A. Hybrid metaheuristic algorithms for minimum weight dominating set. *Applied Soft Computing*, v. 13, n. 1, p. 76–88, 2013. DOI: 10.1016/j.asoc.2012.07.009.',
  ];
  return [
    H1('Referências'),
    ...refs.map((r) => new Paragraph({
      alignment: AlignmentType.LEFT, spacing: { after: 100, line: 252 },
      indent: { left: 360, hanging: 360 },
      children: L.runs(r, { size: 20 }),
    })),
  ];
}

// ---------------------------------------------------------------------------
function appendix() {
  const R = data.rows;
  const rows = R.map((r) => [
    r.inst.replace('exact_', ''), nint(r.n), nint(r.m),
    tfmt(r.t1), tfmt(r.tER1), tfmt(r.t2), tfmt(r.tER2), tfmt(r.t3), tfmt(r.tER3),
    r.t_exact == null ? '—' : `${nf(r.t_exact, 1)}${r.best_status === 'opt' ? '' : '†'}`,
  ]);
  return [
    new Paragraph({ children: [new PageBreak()] }),
    H1('Apêndice A — Tempos de execução por instância'),
    P('A Tabela 10 mostra os tempos, em segundos, de cada heurística construtiva (HC*i*) e da eliminação de redundância aplicada à sua solução (ER*i*), além do tempo gasto pelo resolvedor exato para obter o Best. A leitura da instância não está incluída.'),
    DataTable({
      header: ['Inst.', '*n*', '*m*', 'HC1', 'ER1', 'HC2', 'ER2', 'HC3', 'ER3', 'Exato'],
      rows,
      widths: [600, 1000, 1050, 900, 900, 900, 900, 900, 900, 1020],
      align: ['l', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r'],
      size: 15, repeatHeader: true,
    }),
    Caption('Tabela 10', 'Tempos de execução (s). † O resolvedor exato não terminou dentro do limite de tempo; o Best foi obtido como descrito na Seção 6.2.'),
  ];
}

// ---------------------------------------------------------------------------
const doc = new Document({
  creator: 'Relatório MDS',
  title: 'Relatório Técnico — Minimum Dominating Set',
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 30, bold: true, font: FONT, color: '0B0B0B' },
        paragraph: { spacing: { before: 360, after: 160 }, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 24, bold: true, font: FONT, color: '0B0B0B' },
        paragraph: { spacing: { before: 240, after: 120 }, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [{
      reference: 'bullets',
      levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 540, hanging: 270 } } } }],
    }],
  },
  sections: [{
    properties: {
      page: { size: { width: 11906, height: 16838 }, margin: { top: 1418, bottom: 1418, left: 1418, right: 1418 } },
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })],
        })],
      }),
    },
    children: [
      ...titleBlock(),
      ...S.section1(),
      ...S.section2(),
      ...S.section3(),
      ...S.sections4and5(),
      ...section6(),
      ...references(),
      ...appendix(),
    ],
  }],
});

const out = process.argv[2] || path.join(__dirname, 'relatorio_MDS.docx');
Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(out, buf);
  console.log('ok', out);
});
