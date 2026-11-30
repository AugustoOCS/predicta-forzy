# -*- coding: utf-8 -*-
"""Gera o PDF final no formato acadêmico FIAP (capa, folha de rosto, resumo, sumário,
listas de tabelas e figuras, corpo numerado e referências).

Fonte do conteúdo: docs/Documentacao_Final_Sprint4.md
Saída:             output/pdf/Predicta_Documentacao_Final_Sprint4.pdf

Uso:  python tools/build_pdf_fiap.py
Requer: reportlab, pillow (tools/requirements-docs.txt) e a fonte Liberation Sans
(equivalente métrica da Arial) instalada no sistema.
"""
import os
import re
import sys
import hashlib

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Preformatted, Spacer, Table,
                                TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "docs", "Documentacao_Final_Sprint4.md")
OUT = os.path.join(ROOT, "output", "pdf", "Predicta_Documentacao_Final_Sprint4.pdf")

# ----------------------------------------------------------------- dados da capa
FACULDADE = "FACULDADE DE INFORMÁTICA E ADMINISTRAÇÃO PAULISTA - FIAP"
CURSO = "TECNÓLOGO EM INTELIGÊNCIA ARTIFICIAL – 2TIAPF"
DISCIPLINA = "GENERATIVE IA &amp; ADVANCED NETS"
CHALLENGE = "CHALLENGE SPRINT 04 - FORZY"
TITULO = "PREDICTA – DOCUMENTAÇÃO FINAL DA SOLUÇÃO DE INTELIGÊNCIA ARTIFICIAL"
GRUPO = "GRUPO PREDICTA"
INTEGRANTES = ["562080 – Augusto Oliveira", "561720 – Felipe Cabral", "564705 – Gabriel Tonelli",
               "565818 – Sofia Bueris", "564962 – Vinicius Adrian"]
# Seções opcionais do pré-texto (True para incluir)
INCLUIR_FOLHA_ROSTO = False
INCLUIR_RESUMO = False
INCLUIR_LISTAS = False  # lista de tabelas e lista de figuras

PROFESSOR = None  # ex.: "Prof.: Nome Sobrenome" (a linha só aparece se preenchida)
CIDADE, ANO = "SÃO PAULO, SP", "2026"
FONTE = "Fonte: Elaborado pelo grupo Predicta (2026)."

RESUMO = (
    "Como transformar dados de sensores, documentação técnica e histórico operacional em apoio confiável "
    "à manutenção de motores industriais? Este trabalho documenta o Predicta, plataforma de gêmeo digital "
    "desenvolvida pelo grupo para a Forzy. A solução reúne ingestão e histórico de telemetria, modelos de "
    "baseline e detecção de anomalias, estimativa de prazo de inspeção por tendência e um assistente "
    "conversacional que combina a recuperação de documentos técnicos (RAG) com dados operacionais do ativo, "
    "mantendo a decisão final sob responsabilidade humana. O documento descreve os dados, a arquitetura, os "
    "modelos, o RAG, as funcionalidades, os testes, a instalação e as limitações, distinguindo o que foi "
    "implementado e validado do que permanece como melhoria futura."
)
PALAVRAS = ("Manutenção Preditiva. Detecção de Anomalias. Geração Aumentada por Recuperação (RAG). "
            "Assistente Conversacional. Motores Industriais.")

TABLE_TITLES = [
    "Estatísticas descritivas das variáveis numéricas do histórico real IO-Link",
    "Configuração dos modelos: pipeline offline e serving por ativo",
    "Correspondência entre as variáveis do CSV sintético e os nomes canônicos da aplicação",
    "Avaliação temporal offline dos modelos de anomalia (dados sintéticos)",
    "Materiais da entrega e finalidade",
]

REFERENCIAS = [
    "BRASIL. <b>Lei nº 13.709, de 14 de agosto de 2018</b>. Lei Geral de Proteção de Dados Pessoais (LGPD). "
    "Brasília, DF: Presidência da República, 2018.",
    "FERRAIOLO, D. F. et al. Proposed NIST standard for role-based access control. <b>ACM Transactions on "
    "Information and System Security</b>, New York, v. 4, n. 3, p. 224-274, 2001.",
    "INTERNATIONAL ORGANIZATION FOR STANDARDIZATION. <b>ISO 10816-1</b>: mechanical vibration: evaluation of "
    "machine vibration by measurements on non-rotating parts: part 1: general guidelines. Geneva: ISO, 1995. "
    "Norma cancelada e substituída pela ISO 20816-1:2016.",
    "INTERNATIONAL ORGANIZATION FOR STANDARDIZATION. <b>ISO 20816-1</b>: mechanical vibration: measurement "
    "and evaluation of machine vibration: part 1: general guidelines. Geneva: ISO, 2016.",
    "IO-LINK COMMUNITY. <b>IO-Link interface and system specification</b>. Version 1.1.3. Karlsruhe: "
    "IO-Link Community, 2019. (Order No. 10.002).",
    "LEWIS, P. et al. Retrieval-augmented generation for knowledge-intensive NLP tasks. In: ADVANCES IN "
    "NEURAL INFORMATION PROCESSING SYSTEMS, 33., 2020, Vancouver. <b>Proceedings</b> [...]. Red Hook: "
    "Curran Associates, 2020. p. 9459-9474.",
    "LIU, F. T.; TING, K. M.; ZHOU, Z.-H. Isolation forest. In: IEEE INTERNATIONAL CONFERENCE ON DATA "
    "MINING, 8., 2008, Pisa. <b>Proceedings</b> [...]. Los Alamitos: IEEE Computer Society, 2008. "
    "p. 413-422.",
    "PEDREGOSA, F. et al. Scikit-learn: machine learning in Python. <b>Journal of Machine Learning "
    "Research</b>, [S. l.], v. 12, p. 2825-2830, 2011.",
]

# ----------------------------------------------------------------- fontes e estilos
LIB = "/usr/share/fonts/truetype/liberation/"
for name, fn in [("AR", "LiberationSans-Regular"), ("AR-B", "LiberationSans-Bold"),
                 ("AR-I", "LiberationSans-Italic"), ("AR-BI", "LiberationSans-BoldItalic"),
                 ("MONO", "LiberationMono-Regular")]:
    pdfmetrics.registerFont(TTFont(name, LIB + fn + ".ttf"))
pdfmetrics.registerFontFamily("AR", normal="AR", bold="AR-B", italic="AR-I", boldItalic="AR-BI")

NAVY = colors.HexColor("#1F3863")
PALE = colors.HexColor("#EBF5FA")
GRID = colors.HexColor("#A6A6A6")

PAGE_W, PAGE_H = A4
LM, RM, TM, BM = 2.75 * cm, 1.75 * cm, 2.8 * cm, 2.0 * cm
FRAME_W = PAGE_W - LM - RM

ST = {
    "body": ParagraphStyle("body", fontName="AR", fontSize=12, leading=18, alignment=TA_JUSTIFY,
                           firstLineIndent=1.5 * cm, spaceBefore=0, spaceAfter=6),
    "body0": ParagraphStyle("body0", fontName="AR", fontSize=12, leading=18, alignment=TA_JUSTIFY),
    "h1": ParagraphStyle("h1", fontName="AR-B", fontSize=12, leading=16, leftIndent=1.0 * cm,
                         firstLineIndent=-1.0 * cm, spaceBefore=0, spaceAfter=12, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="AR-B", fontSize=12, leading=16, spaceBefore=10, spaceAfter=8,
                         keepWithNext=1),
    "center_b": ParagraphStyle("center_b", fontName="AR-B", fontSize=12, leading=16, alignment=TA_CENTER,
                               spaceAfter=12),
    "cap_t": ParagraphStyle("cap_t", fontName="AR-BI", fontSize=10.5, leading=14, alignment=TA_CENTER,
                            spaceBefore=8, spaceAfter=5, keepWithNext=1),
    "cap_f": ParagraphStyle("cap_f", fontName="AR-I", fontSize=10, leading=13, alignment=TA_CENTER,
                            spaceBefore=4, spaceAfter=2),
    "src": ParagraphStyle("src", fontName="AR", fontSize=9, leading=12, alignment=TA_CENTER,
                          spaceBefore=2, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName="AR", fontSize=9.5, leading=12, alignment=TA_LEFT),
    "cell_h": ParagraphStyle("cell_h", fontName="AR-B", fontSize=9.5, leading=12, alignment=TA_CENTER,
                             textColor=colors.white),
    "cell_b": ParagraphStyle("cell_b", fontName="AR-B", fontSize=9.5, leading=12, alignment=TA_LEFT),
    "code": ParagraphStyle("code", fontName="MONO", fontSize=8.5, leading=10.5, backColor=colors.HexColor("#F2F2F2"),
                           borderColor=GRID, borderWidth=0.5, borderPadding=5, leftIndent=6, rightIndent=6,
                           spaceBefore=4, spaceAfter=10),
    "ref": ParagraphStyle("ref", fontName="AR", fontSize=12, leading=14, alignment=TA_LEFT, spaceAfter=12),
    "toc0": ParagraphStyle("toc0", fontName="AR-B", fontSize=11, leading=17, leftIndent=0, firstLineIndent=0),
    "toc1": ParagraphStyle("toc1", fontName="AR", fontSize=10.5, leading=14, leftIndent=0.9 * cm, firstLineIndent=0),
    "tol": ParagraphStyle("tol", fontName="AR", fontSize=10.5, leading=15, leftIndent=0, firstLineIndent=0),
}


# ----------------------------------------------------------------- utilidades de texto
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(s):
    """Converte o Markdown inline simples (código, negrito, itálico, link) em marcação do ReportLab."""
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    s = re.sub(r"`([^`]+)`", keep, s)
    s = esc(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<link href="\2" color="#1F3863">\1</link>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: '<font name="MONO" size="9.5">%s</font>' % esc(codes[int(m.group(1))]), s)
    return s


def plain(s):
    return re.sub(r"<[^>]+>", "", s).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")


# ----------------------------------------------------------------- flowables com registro no sumário
class Head(Paragraph):
    def __init__(self, text, style, level, label):
        super().__init__(text, style)
        self.level, self.label = level, label


class Cap(Paragraph):
    def __init__(self, text, style, kind, label, short=None):
        super().__init__(text, style)
        self.kind, self.label, self.short = kind, label, short or label


class ListOf(TableOfContents):
    """Lista de tabelas ou de figuras, com número de página resolvido em duas passagens."""

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.levelStyles = [ST["tol"]]
        self.dotsMinLevel = 0

    def notify(self, kind, stuff):
        if kind == self.kind:
            self.addEntry(*stuff)


class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4, leftMargin=LM, rightMargin=RM, topMargin=TM, bottomMargin=BM,
                         title="Predicta — Documentação Final da Solução (Sprint 4)",
                         author="Grupo Predicta — FIAP 2TIAPF", subject="Challenge Forzy — Sprint 4")
        fr = Frame(LM, BM, FRAME_W, PAGE_H - TM - BM, id="f", leftPadding=0, rightPadding=0, topPadding=0,
                   bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[fr], onPage=self.draw_cover),
            PageTemplate(id="title", frames=[fr], onPage=self.draw_title),
            PageTemplate(id="main", frames=[fr], onPage=self.draw_page),
        ])
        self._n = 0

    # capa
    def draw_cover(self, c, d):
        c.saveState()
        c.setFont("AR-B", 12)
        cx = LM + FRAME_W / 2 - 0.5 * cm
        c.drawCentredString(cx, PAGE_H - 2.9 * cm, FACULDADE)
        c.drawCentredString(cx, PAGE_H - 4.1 * cm, CURSO)
        c.drawCentredString(cx, PAGE_H / 2 + 1.0 * cm, plain(DISCIPLINA))
        c.drawCentredString(cx, PAGE_H / 2 - 0.2 * cm, CHALLENGE)
        c.drawCentredString(cx, 3.6 * cm, CIDADE)
        c.drawCentredString(cx, 2.6 * cm, ANO)
        c.restoreState()

    # folha de rosto
    def draw_title(self, c, d):
        c.saveState()
        cx = LM + FRAME_W / 2 - 0.5 * cm
        c.setFont("AR-B", 12)
        c.drawCentredString(cx, PAGE_H - 2.9 * cm, plain(DISCIPLINA))
        c.drawCentredString(cx, PAGE_H - 9.0 * cm, CHALLENGE)
        t = Paragraph(TITULO, ParagraphStyle("t", fontName="AR-B", fontSize=12, leading=16, alignment=TA_CENTER))
        w, h = t.wrap(FRAME_W - 2 * cm, 4 * cm)
        t.drawOn(c, LM + 1 * cm, PAGE_H - 9.0 * cm - 0.9 * cm - h)
        x = LM + FRAME_W * 0.52
        y = 11.4 * cm
        c.setFont("AR", 12)
        c.drawString(x, y, "Integrantes: " + GRUPO)
        y -= 1.0 * cm
        for it in INTEGRANTES:
            c.drawString(x + 0.9 * cm, y, it)
            y -= 0.55 * cm
        if PROFESSOR:
            c.drawString(x + 0.9 * cm, y - 0.9 * cm, PROFESSOR)
        c.setFont("AR-B", 12)
        c.drawCentredString(cx, 2.6 * cm, ANO)
        c.restoreState()

    # páginas de texto: número no canto superior direito (a contagem inclui a capa)
    def draw_page(self, c, d):
        c.saveState()
        c.setFont("AR", 10)
        c.drawRightString(PAGE_W - RM, PAGE_H - 1.6 * cm, str(d.page))
        c.restoreState()

    def afterFlowable(self, f):
        if isinstance(f, Head):
            key = "h_" + hashlib.md5(f.label.encode("utf-8")).hexdigest()[:10]
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.label, key, level=f.level, closed=False)
            self.notify("TOCEntry", (f.level, f.label, self.page, key))
        elif isinstance(f, Cap):
            key = "c_" + hashlib.md5(f.label.encode("utf-8")).hexdigest()[:10]
            self.canv.bookmarkPage(key)
            self.notify("TOT" if f.kind == "tab" else "TOF", (0, f.short, self.page, key))


# ----------------------------------------------------------------- leitura do Markdown
def read_md():
    t = open(SRC, encoding="utf-8").read().replace("\r\n", "\n")
    return t.split("\n")


def table_flowables(rows, number):
    head, body = rows[0], rows[1:]
    ncol = len(head)
    data = [[Paragraph(inline(c), ST["cell_h"]) for c in head]]
    for r in body:
        r = (r + [""] * ncol)[:ncol]
        data.append([Paragraph(inline(c), ST["cell_b"] if i == 0 else ST["cell"]) for i, c in enumerate(r)])
    # larguras proporcionais ao conteúdo
    w = []
    for i in range(ncol):
        cells = [plain(inline(row[i] if i < len(row) else "")) for row in [head] + body]
        L = max(len(c) for c in cells)
        tok = max(len(t) for c in cells for t in (c.split() or [""]))
        w.append(max(min(max(L, 8), 46), tok * 1.3) + 6)
    tot = float(sum(w))
    widths = [max(FRAME_W * x / tot, 1.9 * cm) for x in w]
    k = FRAME_W / sum(widths)
    widths = [x * k for x in widths]
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("BACKGROUND", (0, 1), (0, -1), PALE),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    t.setStyle(TableStyle(st))
    label = "Tabela %d – %s" % (number, TABLE_TITLES[number - 1] if number - 1 < len(TABLE_TITLES)
                                else "Quadro de apoio")
    return [Cap(esc(label), ST["cap_t"], "tab", label), t, Paragraph(FONTE, ST["src"])]


def figure_flowables(alt, path, number):
    iw, ih = PILImage.open(path).size
    maxw, maxh = FRAME_W, 10.0 * cm
    s = min(maxw / iw, maxh / ih)
    img = Image(path, width=iw * s, height=ih * s)
    label = "Figura %d – %s" % (number, alt)
    first = re.split(r"[.;] ", alt)[0].strip().rstrip(".")
    short = "Figura %d – %s" % (number, first)
    cap = Cap(esc(label) + " " + "<font size='9'>" + FONTE + "</font>", ST["cap_f"], "fig", label, short)
    return [KeepTogether([img, cap]), Spacer(1, 8)]


def build_story(lines):
    # --- localizar o início do corpo e a nota de escopo
    first = next(i for i, l in enumerate(lines) if l.startswith("## "))
    nota = next((l for l in lines[:first] if l.startswith("**Data da consolidação")), None)

    story = []
    # a capa (e a folha de rosto, se incluída) são desenhadas no canvas
    if INCLUIR_FOLHA_ROSTO:
        story += [Spacer(1, 1), NextPageTemplate("title"), PageBreak()]
    story += [Spacer(1, 1), NextPageTemplate("main"), PageBreak()]
    # resumo
    if INCLUIR_RESUMO:
        story += [Paragraph("RESUMO", ST["center_b"]), Paragraph(esc(RESUMO), ST["body0"]), Spacer(1, 18),
                  Paragraph("Palavras-chave: " + esc(PALAVRAS), ST["body0"]), PageBreak()]
    # sumário e listas
    toc = TableOfContents()
    toc.levelStyles = [ST["toc0"], ST["toc1"]]
    toc.dotsMinLevel = 0
    story += [Paragraph("SUMÁRIO", ST["center_b"]), toc, PageBreak()]
    if INCLUIR_LISTAS:
        story += [Paragraph("LISTA DE TABELAS", ST["center_b"]), ListOf("TOT"), PageBreak()]
        story += [Paragraph("LISTA DE FIGURAS", ST["center_b"]), ListOf("TOF"), PageBreak()]

    # --- corpo
    sec = 0
    sub = 0
    ntab = 0
    nfig = 0
    i = first
    n = len(lines)
    first_h1 = True
    while i < n:
        l = lines[i]
        if not l.strip():
            i += 1
            continue
        if l.startswith("## "):
            sec += 1
            sub = 0
            title = re.sub(r"^\d+\.\s*", "", l[3:].strip())
            label = "%d. %s" % (sec, title.upper())
            if not first_h1:
                story.append(PageBreak())
            first_h1 = False
            story.append(Head(esc(label), ST["h1"], 0, label))
            if sec == 1 and nota:
                story.append(Paragraph(inline(nota), ST["body"]))
            i += 1
        elif l.startswith("### "):
            sub += 1
            label = "%d.%d %s" % (sec, sub, l[4:].strip())
            story.append(Head(esc(label), ST["h2"], 1, label))
            i += 1
        elif l.startswith("```"):
            j = i + 1
            buf = []
            while j < n and not lines[j].startswith("```"):
                buf.append(lines[j])
                j += 1
            wrapped = []
            for ln in buf:
                while len(ln) > 92:
                    wrapped.append(ln[:92] + " \\")
                    ln = "    " + ln[92:]
                wrapped.append(ln)
            story.append(Preformatted("\n".join(wrapped), ST["code"]))
            i = j + 1
        elif l.startswith("|"):
            j = i
            rows = []
            while j < n and lines[j].startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                j += 1
            ntab += 1
            story += table_flowables(rows, ntab)
            i = j
        elif l.startswith("!["):
            m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", l)
            path = os.path.join(ROOT, "docs", m.group(2))
            nfig += 1
            story += figure_flowables(m.group(1), path, nfig)
            i += 1
        else:
            if l.startswith("**Data da consolidação"):  # já usada na seção 1
                i += 1
                continue
            story.append(Paragraph(inline(l.strip()), ST["body"]))
            i += 1

    # --- referências
    story += [PageBreak(), Head("REFERÊNCIAS", ParagraphStyle("hr", parent=ST["center_b"], spaceAfter=12), 0,
                                "REFERÊNCIAS")]
    for r in REFERENCIAS:
        story.append(Paragraph(r, ST["ref"]))
    return story, sec, ntab, nfig


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = read_md()
    story, sec, ntab, nfig = build_story(lines)
    doc = Doc(OUT)
    doc.multiBuild(story)
    print("PDF gerado:", OUT, "| seções:", sec, "| tabelas:", ntab, "| figuras:", nfig)


if __name__ == "__main__":
    main()
