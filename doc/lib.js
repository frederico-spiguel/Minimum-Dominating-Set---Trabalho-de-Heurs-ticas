// Helpers para montar o relatório com docx-js
const fs = require('fs');
const {
  Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, BorderStyle,
  AlignmentType, ShadingType, VerticalAlign, HeadingLevel, TableLayoutType, TabStopType, Tab,
} = require('docx');

const FONT = 'Cambria';
const MONO = 'Consolas';
const CONTENT_W = 9070; // A4 com margens de 2,5 cm (DXA)

// ---------------------------------------------------------------------------
// Texto com marcação leve:  **negrito**  *itálico*  _{sub}  ^{sup}  `mono`
// ---------------------------------------------------------------------------
// divide o texto em trechos, usando Cambria Math para símbolos sem glifo em Cambria
const SYM = /([←])/;
function textRuns(text, props) {
  return text.split(SYM).filter((t) => t.length > 0).map((t) => (SYM.test(t)
    ? new TextRun({ ...props, text: t, font: 'Cambria Math' })
    : new TextRun({ ...props, text: t })));
}

function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\}|`[^`]+`)/g;
  let last = 0;
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(...textRuns(text.slice(last, m.index), { font: FONT, ...base }));
    const t = m[0];
    if (t.startsWith('**')) out.push(new TextRun({ text: t.slice(2, -2), bold: true, font: FONT, ...base }));
    else if (t.startsWith('*')) out.push(new TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base }));
    else if (t.startsWith('_{')) out.push(new TextRun({ text: t.slice(2, -1), subScript: true, font: FONT, ...base }));
    else if (t.startsWith('^{')) out.push(new TextRun({ text: t.slice(2, -1), superScript: true, font: FONT, ...base }));
    else if (t.startsWith('`')) out.push(new TextRun({ text: t.slice(1, -1), font: MONO, ...base, size: (base.size || 22) - 2 }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(...textRuns(text.slice(last), { font: FONT, ...base }));
  return out;
}

const P = (text, opts = {}) => new Paragraph({
  alignment: opts.align || AlignmentType.JUSTIFIED,
  spacing: { after: opts.after ?? 120, before: opts.before ?? 0, line: 276 },
  indent: opts.indent,
  keepNext: opts.keepNext,
  children: runs(text, opts.run || {}),
});

const H1 = (text, opts = {}) => new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 360, after: 160 }, keepNext: true,
  pageBreakBefore: opts.pageBreakBefore,
  children: runs(text),
});
const H2 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_2, spacing: { before: 240, after: 120 }, keepNext: true,
  children: runs(text),
});

const Bullet = (text, level = 0) => new Paragraph({
  numbering: { reference: 'bullets', level },
  alignment: AlignmentType.JUSTIFIED,
  spacing: { after: 60, line: 276 },
  children: runs(text),
});

const Pending = (text) => P(`*${text}*`, { run: { color: '6B6B6B' } });

// ---------------------------------------------------------------------------
// Imagens
// ---------------------------------------------------------------------------
function pngSize(path) {
  const b = fs.readFileSync(path);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function image(path, widthPx, opts = {}) {
  const { w, h } = pngSize(path);
  const width = widthPx;
  const height = Math.round((h / w) * width);
  return new ImageRun({
    type: 'png', data: fs.readFileSync(path),
    transformation: { width, height },
    altText: { title: opts.title || 'figura', description: opts.title || 'figura', name: opts.title || 'figura' },
  });
}

// imagem de equação renderizada a 300 dpi, fonte 15 pt -> exibida ~12 pt
const EQ_SCALE = (96 / 300) * (12 / 15);
function eqImage(path) {
  const { w } = pngSize(path);
  return image(path, Math.round(w * EQ_SCALE), { title: 'equação' });
}

const NB = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const NO_BORDERS = { top: NB, bottom: NB, left: NB, right: NB };

// Equação centralizada com numeração à direita
function Equation(path, num) {
  const wNum = 900;
  const wEq = CONTENT_W - 2 * wNum;
  const cell = (children, w, align) => new TableCell({
    borders: NO_BORDERS, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment: align, children })],
  });
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [wNum, wEq, wNum],
    borders: { ...NO_BORDERS, insideHorizontal: NB, insideVertical: NB },
    rows: [new TableRow({
      cantSplit: true,
      children: [
        cell([new TextRun('')], wNum, AlignmentType.LEFT),
        cell([eqImage(path)], wEq, AlignmentType.CENTER),
        cell([new TextRun({ text: `(${num})`, font: FONT })], wNum, AlignmentType.RIGHT),
      ],
    })],
  });
}

// Modelo de PLI: linhas [rótulo, imagem, número]
function Model(lines) {
  const w1 = 1400, w3 = 900, w2 = CONTENT_W - w1 - w3;
  const cell = (children, w, align) => new TableCell({
    borders: NO_BORDERS, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 20, bottom: 20 },
    children: [new Paragraph({ alignment: align, children })],
  });
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [w1, w2, w3],
    borders: { ...NO_BORDERS, insideHorizontal: NB, insideVertical: NB },
    rows: lines.map(([label, path, num]) => new TableRow({
      cantSplit: true,
      children: [
        cell([new TextRun({ text: label, font: FONT, italics: false })], w1, AlignmentType.RIGHT),
        cell([new TextRun('   '), eqImage(path)], w2, AlignmentType.LEFT),
        cell([new TextRun({ text: `(${num})`, font: FONT })], w3, AlignmentType.RIGHT),
      ],
    })),
  });
}

const Figure = (path, widthPx, title) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
  children: [image(path, widthPx, { title })],
});

const Caption = (label, text) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 60, after: 200 },
  children: [
    new TextRun({ text: `${label}: `, bold: true, font: FONT, size: 20 }),
    ...runs(text, { size: 20 }),
  ],
});

// ---------------------------------------------------------------------------
// Pseudocódigo em caixa (bordas superior/inferior, estilo "algorithm")
// ---------------------------------------------------------------------------
function Algorithm(title, lines) {
  const rule = { style: BorderStyle.SINGLE, size: 8, color: '0B0B0B' };
  const thin = { style: BorderStyle.SINGLE, size: 4, color: '0B0B0B' };
  const titleCell = new TableCell({
    borders: { top: rule, bottom: thin, left: NB, right: NB },
    width: { size: CONTENT_W, type: WidthType.DXA },
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
    children: [new Paragraph({ keepNext: true, keepLines: true, children: runs(title, { size: 21 }) })],
  });
  // cada linha: "num|nível|texto" (linha numerada) ou texto livre (cabeçalho)
  const STEP = 340, NUMW = 420;
  const bodyParas = lines.map((ln) => {
    const parts = ln.split('|');
    if (parts.length < 3) {
      return new Paragraph({ keepNext: true, spacing: { after: 40, line: 264 }, children: runs(ln, { size: 20 }) });
    }
    const [num, lvl, ...rest] = parts;
    const left = NUMW + Number(lvl) * STEP;
    return new Paragraph({
      keepNext: true,
      spacing: { after: 0, line: 264 },
      indent: { left, hanging: left },
      tabStops: [{ type: TabStopType.LEFT, position: left }],
      children: [new TextRun({ text: `${num}:`, font: FONT, size: 18, color: '52514E' }), new TextRun({ children: [new Tab()] }), ...runs(rest.join('|'), { size: 20 })],
    });
  });
  const bodyCell = new TableCell({
    borders: { top: thin, bottom: rule, left: NB, right: NB },
    width: { size: CONTENT_W, type: WidthType.DXA },
    margins: { top: 60, bottom: 80, left: 80, right: 80 },
    children: bodyParas,
  });
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [CONTENT_W],
    borders: { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB },
    rows: [new TableRow({ children: [titleCell], cantSplit: true }), new TableRow({ children: [bodyCell], cantSplit: true })],
  });
}

// ---------------------------------------------------------------------------
// Tabela "booktabs": regras superior/inferior grossas, sem linhas verticais
// ---------------------------------------------------------------------------
function DataTable({ header, rows, widths, align, size = 18, headerFill = 'F2F2F0', repeatHeader = true, groupRuleAfter = [] , boldRows = [], keepTogether }) {
  if (keepTogether === undefined) keepTogether = rows.length <= 25;
  const AL = (a) => (a === 'l' ? AlignmentType.LEFT : a === 'c' ? AlignmentType.CENTER : AlignmentType.RIGHT);
  const total = widths.reduce((a, b) => a + b, 0);
  const thick = { style: BorderStyle.SINGLE, size: 10, color: '0B0B0B' };
  const thin = { style: BorderStyle.SINGLE, size: 4, color: '0B0B0B' };
  const hair = { style: BorderStyle.SINGLE, size: 2, color: 'BDBDBD' };
  const mk = (txt, w, al, borders, opts = {}) => new TableCell({ // eslint-disable-line
    width: { size: w, type: WidthType.DXA },
    borders,
    shading: opts.fill ? { fill: opts.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 20, bottom: 20, left: 50, right: 50 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({
      alignment: al, spacing: { after: 0 }, keepNext: opts.keepNext,
      children: runs(String(txt), { size, bold: opts.bold }),
    })],
  });
  const hdr = new TableRow({
    tableHeader: repeatHeader, cantSplit: true,
    children: header.map((h, i) => mk(h, widths[i], AL(align[i]),
      { top: thick, bottom: thin, left: NB, right: NB }, { fill: headerFill, bold: true, keepNext: true })),
  });
  const body = rows.map((r, ri) => new TableRow({
    cantSplit: true,
    children: r.map((c, i) => {
      const last = ri === rows.length - 1;
      const grp = groupRuleAfter.includes(ri);
      const bottom = last ? thick : (grp ? thin : NB);
      return mk(c, widths[i], AL(align[i]), { top: NB, bottom, left: NB, right: NB },
        { bold: boldRows.includes(ri), keepNext: keepTogether || ri < 2 });
    }),
  }));
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    layout: TableLayoutType.FIXED,
    alignment: AlignmentType.CENTER,
    borders: { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB },
    rows: [hdr, ...body],
  });
}

const Spacer = (after = 80) => new Paragraph({ spacing: { after }, children: [] });

module.exports = {
  FONT, MONO, CONTENT_W, runs, P, H1, H2, Bullet, Pending, image, Equation, Model, Figure, Caption,
  Algorithm, DataTable, Spacer,
};
