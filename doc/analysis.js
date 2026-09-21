// Textos da Seção 6.2 (Best) e da análise da Seção 6.3 — gerados a partir dos resultados
function bestText(d) {
  const nub = d.n_inst - d.n_opt_ref;
  if (nub === 0) {
    return `O resolvedor provou a otimalidade das ${d.n_inst} instâncias, portanto todos os valores Best são ótimos.`;
  }
  const ub = d.rows.filter((r) => r.best_status !== 'opt').map((r) => r.inst.replace('exact_', '')).join(', ');
  return `O resolvedor provou a otimalidade de ${d.n_opt_ref} das ${d.n_inst} instâncias. Nas ${nub} restantes (${ub}), ele não terminou dentro do limite e não gravou solução. Para essas instâncias, o Best é a melhor solução encontrada pelo resolvedor CP-SAT (OR-Tools) em 150 s, aplicado ao modelo (1)–(3) e iniciado com a melhor solução das heurísticas. Esses valores são apenas limites superiores do ótimo e aparecem com asterisco na Tabela 8; nessas instâncias, o gap real das heurísticas pode ser um pouco maior que o reportado.`;
}

function analysis(d, h) {
  const { P, Figure, Caption, FIG, DataTable, nf, nint } = h;
  const o = d.overall;
  const K = ['1', '2', '3'];
  const row = (id) => d.rows.find((r) => r.inst === id);
  const fam = Object.fromEntries(d.families.map((f) => [f.key, f]));
  const pct = (x, dd = 1) => nf(100 * x, dd);
  const medians = K.map((k) => o[k].gap_median);
  const out = [];

  // ---- Qualidade -----------------------------------------------------------
  out.push(Figure(FIG('perfil_gap.png'), 520, 'Perfil de desempenho'));
  out.push(Caption('Figura 2', `Fração das ${d.n_inst} instâncias com gap menor ou igual a *x*, para cada heurística seguida da ER. Curvas mais altas e mais à esquerda indicam métodos melhores.`));

  const sole = (k, name) => (o[k].n_strict_win === 0 ? `a ${name} nunca foi a única melhor` : `a ${name} foi a única melhor em ${o[k].n_strict_win}`);
  const soleOthers = `${sole('2', 'HC2')}, e ${sole('1', 'HC1')}`;
  out.push(P(`**Qualidade das soluções.** A HC3 + ER obteve as melhores soluções, com gap médio de ${nf(o['3'].gap_mean)}%, contra ${nf(o['2'].gap_mean)}% da HC2 + ER e ${nf(o['1'].gap_mean)}% da HC1 + ER (Tabela 7). Ela foi a melhor das três em ${o['3'].n_win} das ${d.n_inst} instâncias (incluindo empates) e a única melhor em ${o['3'].n_strict_win}; ${soleOthers}. A Figura 2 mostra que a curva da HC3 fica acima das demais em quase toda a faixa de gaps, então a vantagem não depende de poucas instâncias. Ainda assim, nenhuma construtiva fica perto do ótimo de forma consistente: o gap mediano fica entre ${nf(Math.min(...medians))}% e ${nf(Math.max(...medians))}%, e o Best foi atingido em apenas ${o['1'].n_opt}, ${o['2'].n_opt} e ${o['3'].n_opt} instâncias pela HC1, HC2 e HC3, respectivamente. Essa margem de melhoria é o que a busca local da próxima entrega deve explorar.`));

  // ---- Efeito da ER --------------------------------------------------------
  const r57 = row('exact_057');
  const h1BeatsH2 = d.rows.filter((r) => r.ER1 < r.ER2);
  const h1BeatsFam = [...new Set(h1BeatsH2.map((r) => r.family))];
  const famNote = h1BeatsH2.length === 0 ? ''
    : ` Com a ER, a HC1 chega a superar a HC2 em ${h1BeatsH2.length} instâncias${h1BeatsFam.length === 1 ? `, todas do grupo ${h1BeatsFam[0]} (Tabela 9)` : ''}.`;
  out.push(P(`**Efeito da eliminação de redundância.** O ganho da ER depende da construtiva. Como usa uma ordem fixa, a HC1 insere muitos vértices que depois ficam redundantes: a ER reduziu suas soluções em ${nf(o['1'].red_mean)}% em média (até ${nf(o['1'].red_max)}%), e o gap médio caiu de ${nf(o['1'].raw_gap_mean)}% para ${nf(o['1'].gap_mean)}%. O caso mais marcante são as instâncias com mais de 500 mil vértices. Na exact_057, por exemplo, a HC1 gerou ${nint(r57.HC1)} vértices, quase o dobro do Best (${nint(r57.best)}), e a ER eliminou ${nint(r57.HC1 - r57.ER1)} deles, chegando a ${nint(r57.ER1)} (gap de ${nf(r57.gap1)}%). A HC2 e a HC3 escolhem vértices de forma adaptativa, e nelas a redução média foi bem menor (${nf(o['2'].red_mean)}% e ${nf(o['3'].red_mean)}%). Mesmo assim, a ER melhorou suas soluções em ${o['2'].n_red} e ${o['3'].n_red} instâncias, respectivamente, com custo de tempo desprezível.${famNote}`));

  // ---- Estrutura -----------------------------------------------------------
  const famRows = d.families.map((f) => [
    `**${f.key}**`, f.label, f.count,
    `${nf(f.deg_min)}${f.deg_max - f.deg_min > 0.005 ? `–${nf(f.deg_max)}` : ''}`,
    `${nint(f.maxdeg_min)}${f.maxdeg_max !== f.maxdeg_min ? `–${nint(f.maxdeg_max)}` : ''}`,
    pct(f.le2_mean, 0), pct(f.ratio_mean, 1),
    ...K.map((k) => nf(f.stats[k].gap_mean)),
    K.map((k) => f.stats[k].n_opt).join(' / '),
  ]);
  famRows.push(['', 'Todas', d.n_inst, '', '', '', '', ...K.map((k) => nf(o[k].gap_mean)), K.map((k) => o[k].n_opt).join(' / ')]);
  out.push(DataTable({
    header: ['', 'Grupo', 'Inst.', 'Grau médio', 'Grau máx.', '% grau ≤ 2', 'Best/*n* (%)', 'gap1', 'gap2', 'gap3', 'gap = 0'],
    rows: famRows,
    widths: [420, 2380, 540, 930, 900, 760, 800, 560, 560, 560, 660],
    align: ['l', 'l', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'r', 'c'],
    size: 15, repeatHeader: false, groupRuleAfter: [d.families.length - 1], boldRows: [d.families.length],
  }));
  out.push(Caption('Tabela 9', 'Resultados por grupo estrutural de instâncias. "% grau ≤ 2" é a fração média de vértices com grau até 2; "Best/*n*" é a fração média de vértices na melhor solução; gap*i* é o gap médio (%) da HC*i* + ER*i*; a última coluna conta as instâncias com gap = 0 (HC1 / HC2 / HC3).'));

  const g1 = fam.G1, g2 = fam.G2, g3 = fam.G3, g4 = fam.G4, g5 = fam.G5;
  const bestOf = (f) => K.reduce((a, k) => (f.stats[k].gap_mean < f.stats[a].gap_mean ? k : a), '1');
  const g3best = K.reduce((a, k) => (g3.stats[k].n_opt > g3.stats[a].n_opt ? k : a), '1');
  out.push(P('**Influência da estrutura das instâncias.** O desempenho relativo muda bastante com a estrutura do grafo. A Tabela 9 divide as instâncias em cinco grupos, definidos pelo grau médio, pelo grau máximo e pela fração de vértices de grau baixo.', { keepNext: true }));
  out.push(h.Bullet(`**G1** (${g1.count} instâncias): grafos esparsos, com grau médio entre ${nf(g1.deg_min)} e ${nf(g1.deg_max)}. O Best contém cerca de ${pct(g1.ratio_mean, 0)}% dos vértices, e os gaps são os maiores do experimento. Como os graus variam pouco (grau máximo entre ${g1.maxdeg_min} e ${g1.maxdeg_max}), a ordem por grau quase não distingue boas escolhas, e a HC1 fica bem atrás (${nf(g1.stats['1'].gap_mean)}%). A HC3, que resolve primeiro os vértices com menos opções de dominação, é a melhor com folga (${nf(g1.stats['3'].gap_mean)}% contra ${nf(g1.stats['2'].gap_mean)}% da HC2).`));
  out.push(h.Bullet(`**G2** (${g2.count} instâncias): todas têm *n* = 6.255 ou 8.340 e grau médio ${nf(g2.deg_min)}, mas não são cópias umas das outras. As três heurísticas praticamente empatam (${K.map((k) => `${nf(g2.stats[k].gap_mean)}%`).join(', ')}), com ligeira vantagem da HC3. Nenhuma delas atinge o Best nesse grupo.`));
  out.push(h.Bullet(`**G3** (${g3.count} instâncias) e **G5** (${g5.count} instâncias, com mais de 500 mil vértices): quase todos os vértices (${pct(g3.le2_mean, 0)}% e ${pct(g5.le2_mean, 0)}%) têm grau até 2, e alguns poucos *hubs* têm grau muito alto (até ${nint(Math.max(g3.maxdeg_max, g5.maxdeg_max))}). O Best é pequeno (${pct(g3.ratio_mean, 1)}% e ${pct(g5.ratio_mean, 1)}% dos vértices), e os *hubs* são escolhas naturais para todas as heurísticas, de modo que os gaps médios ficam abaixo de ${nf(Math.ceil(Math.max(...K.map((k) => Math.max(g3.stats[k].gap_mean, g5.stats[k].gap_mean)))), 0)}%. No G3, a HC${g3best} foi a que mais vezes atingiu o Best (${g3.stats[g3best].n_opt} de ${g3.count}); no G5, a HC${bestOf(g5)} foi a melhor em média (${nf(g5.stats[bestOf(g5)].gap_mean)}%).`));
  out.push(h.Bullet(`**G4** (${g4.count} instâncias): grupo heterogêneo, com grau médio de ${nf(g4.deg_min)} a ${nf(g4.deg_max, 1)}, e comportamento intermediário. A ordem de qualidade se mantém: HC${bestOf(g4)} é a melhor (${nf(g4.stats[bestOf(g4)].gap_mean)}%).`));
  out.push(h.Spacer(60));

  // ---- Tempo ---------------------------------------------------------------
  const r40 = row('exact_040');
  const tt = (r, k) => r[`t${k}`] + r[`tER${k}`];
  const totalHeur = K.reduce((a, k) => a + o[k].tt_total, 0);
  out.push(Figure(FIG('tempo_vs_tamanho.png'), 520, 'Tempo versus n'));
  out.push(Caption('Figura 3', 'Tempo de cada heurística somado ao da ER em função do tamanho da instância, *n* + *m* (escalas logarítmicas). A reta tracejada indica crescimento linear.'));
  out.push(P(`**Tempo de execução.** Todas as heurísticas são rápidas (Tabela 7 e Apêndice A). Na Figura 3, os pontos da HC1 e da HC3 acompanham a reta de crescimento linear em *n* + *m*, como previsto pela análise da Seção 3, e os dois métodos têm tempos parecidos: ${nf(o['1'].tt_total, 1)} s e ${nf(o['3'].tt_total, 1)} s para as ${d.n_inst} instâncias, com no máximo ${nf(Math.max(o['1'].tt_max, o['3'].tt_max))} s em uma única instância. A HC2 é sempre a mais lenta (${nf(o['2'].tt_total, 1)} s no total e até ${nf(o['2'].tt_max)} s em uma instância), e a diferença cresce com o tamanho, por causa do fator log *n* e das operações no *heap*, que recebe uma nova entrada a cada atualização de ganho. O caso extremo é a instância mais densa, a exact_040 (${nint(r40.m)} arestas), em que a HC2 levou ${nf(tt(r40, '2'))} s, contra ${nf(tt(r40, '1'))} s da HC1 e ${nf(tt(r40, '3'))} s da HC3. A ER custa pouco em todos os casos. Para comparação, o resolvedor exato gastou ${nint(Math.round(d.exact_time_total))} s no total (com limite nominal de 300 s por instância), cerca de ${nint(Math.round(d.exact_time_total / totalHeur))} vezes o tempo somado das três heurísticas.`));

  // ---- Síntese -------------------------------------------------------------
  const h3gap = Math.min(g1.stats['3'].gap_mean, g2.stats['3'].gap_mean);
  out.push(P(`**Síntese.** A HC3 + ER foi a melhor construtiva em qualidade e está entre as mais rápidas, o que a torna a candidata natural para gerar a solução inicial da busca local. A HC2, apesar da garantia teórica de aproximação, foi superada pela HC3 na maioria das instâncias, e a HC1 só é competitiva quando combinada com a ER. Como mesmo a HC3 ainda fica, em média, ${nf(Math.floor(h3gap), 0)}% ou mais acima do Best nos grupos G1 e G2, a próxima etapa deve priorizar movimentos de troca e remoção de vértices, como os usados por Casado et al. (2023), para reduzir essa distância.`));
  return out;
}

module.exports = { bestText, analysis };
