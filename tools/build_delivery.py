"""Build figures and a paginated PDF from the editable Sprint 4 Markdown."""
from pathlib import Path
import json
import re
import os
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, CondPageBreak, Table, TableStyle, Image, KeepTogether
from reportlab.platypus.tableofcontents import TableOfContents


class DeliveryDocTemplate(SimpleDocTemplate):
    """Resolve page numbers and clickable PDF navigation in multiple passes."""

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and hasattr(flowable, "section_key"):
            title = flowable.getPlainText()
            key = flowable.section_key
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=0)
            self.notify("TOCEntry", (0, title, self.page, key))

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence"
OUT = ROOT / "output/pdf"
BLUE, TEAL, INK = "#15324F", "#087F8C", "#263547"


def diagram(path, boxes, arrows, title):
    fig, ax = plt.subplots(figsize=(11, 5.4))
    ax.set(xlim=(0, 11), ylim=(0, 5.4))
    ax.axis("off")
    ax.text(.1, 5.1, title, fontsize=17, color=BLUE, weight="bold")
    for x, y, w, h, label in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc="#EEF5F8", ec=TEAL, lw=1.6))
        ax.text(x+w/2, y+h/2, label, ha="center", va="center", fontsize=11, color=INK)
    for start, end in arrows:
        ax.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1.8})
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def figures():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    diagram(EVIDENCE / "architecture.png", [
        (.1,3,2.2,1.2,"Sensores Forzy / CSV\nSimulador OPC-UA\nreal + simulado"),
        (3,3,2.2,1.2,"FastAPI\ningestão + validação\nREST / SSE"),
        (6,3,2.2,1.2,"Persistência\nPostgreSQL catálogo\nTimescaleDB séries"),
        (6,.5,2.2,1.2,"Modelos por ativo\nbaseline / AE / falha\nRUL por tendência"),
        (3,.5,2.2,1.2,"Assistente Volt / RAG\nfontes + contexto\nLLM ou extrativo"),
        (.1,.5,2.2,1.2,"Interface Next.js\nativo / modelos / Volt\ndecisão humana"),
        (8.8,1.8,2,1.1,"Manuais técnicos\nhashing local\nmemória / Chroma"),
    ], [((2.3,3.6),(3,3.6)),((5.2,3.6),(6,3.6)),((7.1,3),(7.1,1.7)),((6,1.1),(5.2,1.1)),((3,1.1),(2.3,1.1)),((8.8,2),(5.2,1.5))], "Arquitetura implementada - fluxo lógico")
    diagram(EVIDENCE / "rag_pipeline.png", [
        (.1,3,2.3,1.1,"Markdown / TXT / PDF\n+ metadata.json\naplicabilidade por ativo"),
        (3.1,3,2.3,1.1,"Chunks 800 caracteres\nsobreposição 150\nhashing 384 dimensões"),
        (6.3,3,2.3,1.1,"Índice vetorial\nmemória (validado)\nChroma (opcional)"),
        (6.3,.4,2.3,1.4,"Consulta + filtro ativo\ncosseno ≥ 0,20\ninterseção de tokens\ntop-k após filtros"),
        (3.1,.4,2.3,1.4,"Contexto operacional\nleituras / modelos\nou período histórico\nsem misturar tempos"),
        (.1,.4,2.3,1.4,"Resposta e fontes\nsem base: abstenção\noffline: extração\nLLM: opcional"),
    ], [((2.4,3.55),(3.1,3.55)),((5.4,3.55),(6.3,3.55)),((7.45,3),(7.45,1.8)),((6.3,1.1),(5.4,1.1)),((3.1,1.1),(2.4,1.1))], "RAG - preparação, recuperação e resposta")
    metrics = json.loads((EVIDENCE / "model_evaluation.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(10,4.2))
    names = ["Precisão", "Recall", "F1", "ROC-AUC", "Falso positivo"]
    keys = ["precision", "recall", "f1", "roc_auc", "fpr_normal"]
    for offset, name, label, color in [(-.18,"baseline","Isolation Forest",BLUE),(.18,"anomaly","Autoencoder 32",TEAL)]:
        bars = ax.bar([i+offset for i in range(5)], [metrics[name][k] for k in keys], width=.34, label=label, color=color)
        ax.bar_label(bars, fmt="%.2f", fontsize=9, padding=3)
    ax.set_xticks(range(5), names)
    ax.set_ylim(0,1.17)
    ax.set_title("Teste temporal em dados simulados - falsos positivos ainda elevados", loc="left", color=BLUE, fontsize=13)
    ax.legend(loc="upper left", frameon=False, ncol=2)
    ax.spines[["top","right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(EVIDENCE / "model_metrics.png", dpi=180)
    plt.close(fig)
    raw = pd.read_csv(ROOT / "backend/data/history_forzy_iolink.csv", sep=";", skiprows=3, header=None)
    times = pd.to_datetime(raw[0])
    fig, axes = plt.subplots(2,1, figsize=(10,5), sharex=True)
    for tag, col, color in [("MTR-F01",3,BLUE),("MTR-F02",6,TEAL)]:
        axes[0].plot(times, raw[col], label=tag, color=color, lw=.7, alpha=.85)
        axes[1].plot(times, raw[col+2], label=tag, color=color, lw=.7)
    axes[0].set(ylabel="Vibração RMS (mm/s)", title="Histórico real Forzy - 19/05/2026 (fuso ausente na origem)")
    axes[1].set(ylabel="Temperatura (°C)", xlabel="Horário registrado no CSV")
    axes[0].legend(frameon=False, ncol=2)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(alpha=.15)
    fig.tight_layout()
    fig.savefig(EVIDENCE / "real_history.png", dpi=180)
    plt.close(fig)


def inline(text):
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" size="8">\1</font>', text)
    text = re.sub(r"\[([^]]+)\]\((https?://[^)]+)\)",
                  lambda m: '<link href="' + m.group(2).replace('"', '&quot;') + '" color="#087F8C">' + m.group(1) + '</link>', text)
    return text


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    custom_fonts = os.environ.get("PREDICTA_FONT_DIR")
    font_dir = Path(custom_fonts) if custom_fonts else Path("C:/Windows/Fonts")
    if not (font_dir / "arial.ttf").exists():
        font_dir = Path(matplotlib.get_data_path()) / "fonts/ttf"
        filenames = ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf"]
    else:
        filenames = ["arial.ttf", "arialbd.ttf", "ariali.ttf"]
    for font, filename in zip(["Arial", "Arial-Bold", "Arial-Italic"], filenames):
        pdfmetrics.registerFont(TTFont(font, str(font_dir / filename)))
    pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-Bold")
    styles = getSampleStyleSheet()
    for name in ("Normal", "BodyText", "Heading1", "Heading2", "Heading3", "Title"):
        styles[name].fontName = "Arial-Bold" if name.startswith("Heading") or name=="Title" else "Arial"
        styles[name].textColor = colors.HexColor(INK)
    styles["BodyText"].fontSize=9.3
    styles["BodyText"].leading=14
    styles["BodyText"].spaceAfter=6
    styles["Heading1"].fontSize=19
    styles["Heading1"].leading=24
    styles["Heading1"].textColor=colors.HexColor(BLUE)
    styles["Heading2"].fontSize=12
    styles["Heading2"].leading=16
    styles.add(ParagraphStyle("Cell", fontName="Arial", fontSize=8, leading=11, spaceAfter=0, wordWrap="CJK"))
    styles.add(ParagraphStyle("CodeLine", fontName="Courier", fontSize=7, leading=10, leftIndent=8, backColor=colors.HexColor("#F1F5F8"), wordWrap="CJK"))
    styles.add(ParagraphStyle("CaptionX", fontName="Arial-Italic", fontSize=8, leading=11, textColor=colors.HexColor("#506273"), spaceAfter=10))
    story=[]
    story += [Spacer(1,65), Paragraph("PREDICTA", styles["Title"]), Spacer(1,16), Paragraph("Documentação Final da Solução de IA", styles["Heading1"]), Paragraph("Challenge FIAP × Forzy | Sprint 4",styles["Heading2"]), Paragraph("Generative IA &amp; Advanced Nets · 2º semestre · 2TIAPF",styles["BodyText"]),Spacer(1,24)]
    story.append(Paragraph("Revisão técnica e evidências | 19 de novembro de 2026",styles["BodyText"]))
    story.append(Paragraph("Código atualizado, avaliação temporal dos modelos e cenários reproduzíveis. Resultados reais de execução são separados de dados simulados e funcionalidades ainda não validadas.",styles["BodyText"]))
    story.append(Spacer(1,24))
    for name, rm in [("Augusto Oliveira Codo de Sousa","562080"),("Felipe de Oliveira Cabral","561720"),("Gabriel Tonelli Avelino dos Santos","564705"),("Sofia Bueris Netto de Souza","565818"),("Vinícius Adrian Siqueira de Oliveira","564962")]:
        story.append(Paragraph(f"{name} · RM{rm}",styles["BodyText"]))
    story += [Spacer(1,22), Paragraph("Repositório: github.com/AugustoOCS/predicta-forzy",styles["BodyText"]), Paragraph("Código-fonte, evidências e este PDF estão no ramo main do repositório e no ZIP entregue.",styles["CaptionX"]), PageBreak()]
    source=ROOT / "docs/Documentacao_Final_Sprint4.md"
    lines=source.read_text(encoding="utf-8").splitlines()
    first_section = next(i for i, line in enumerate(lines) if line.startswith("## 1."))
    lines = lines[first_section:]
    story.append(Paragraph("Conteúdo",styles["Heading1"]))
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("ContentsEntry", fontName="Arial", fontSize=10,
                                     leading=17, spaceBefore=6, textColor=colors.HexColor(BLUE))]
    story.append(toc)
    story.append(Spacer(1,20))
    story.append(Paragraph("Leitura das evidências",styles["Heading2"]))
    story.append(Paragraph("O relatório usa o código e os registros entregues em docs/evidence. Testes automatizados usam SQLite e HTTP em processo. Capturas usam uma instância local da interface, identificada em suas legendas. Nenhuma dessas evidências substitui validação operacional em campo.",styles["BodyText"]))
    story.append(PageBreak())
    paragraph=[]
    def flush():
        if paragraph:
            story.append(Paragraph(inline(" ".join(paragraph)),styles["BodyText"]))
            paragraph.clear()
    i=0
    while i < len(lines):
        line=lines[i].strip()
        if not line:
            flush(); i+=1; continue
        if line.startswith("```"):
            flush(); i+=1
            while i<len(lines) and not lines[i].startswith("```"):
                story.append(Paragraph(escape(lines[i]) or " ", styles["CodeLine"]))
                i+=1
            story.append(Spacer(1,8)); i+=1; continue
        if line.startswith("|"):
            flush(); rows=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                cells=[s.strip() for s in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[:\- ]+",cell) for cell in cells):
                    rows.append([Paragraph(inline(c), styles["Cell"]) for c in cells])
                i+=1
            n=max(map(len,rows))
            for row in rows:
                row.extend([Paragraph("",styles["Cell"])]*(n-len(row)))
            table=Table(rows, colWidths=[499/n]*n, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DCEAF0")),("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F5F8FA")]),("BOTTOMPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),7),("LINEBELOW",(0,0),(-1,0),.6,colors.HexColor(TEAL))]))
            story += [table,Spacer(1,10)]; continue
        image_match=re.fullmatch(r"!\[([^]]*)\]\(([^)]+)\)",line)
        if image_match:
            flush(); label,relative=image_match.groups()
            path=source.parent/relative
            if not path.exists():
                raise FileNotFoundError(path)
            from PIL import Image as PILImage
            with PILImage.open(path) as im: w,h=im.size
            width=min(499,w); height=width*h/w
            if height>630:
                width*=630/height; height=630
            story.append(KeepTogether([Image(str(path),width=width,height=height),Paragraph(inline(label),styles["CaptionX"])]))
            i+=1; continue
        if line.startswith("#"):
            flush(); level=len(line)-len(line.lstrip("#"))
            level=max(1,level-1)
            if level==1:
                story.append(CondPageBreak(260))
                story.append(Spacer(1,12))
            heading = Paragraph(inline(line.lstrip("# ")), styles[f"Heading{min(level,3)}"])
            if level == 1:
                heading.section_key = "section-" + str(i)
            story.append(heading)
        elif line.startswith("- "):
            flush(); story.append(Paragraph("• "+inline(line[2:]),styles["BodyText"]))
        else: paragraph.append(line)
        i+=1
    flush()
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor("#D7E1EA")); canvas.line(48,43,547,43)
        canvas.setFont("Arial",7); canvas.setFillColor(colors.HexColor("#506273"))
        canvas.drawString(48,30,"Predicta | Sprint 4 | Revisão técnica de novembro de 2026")
        canvas.drawRightString(547,30,str(doc.page))
    pdf=OUT/"Predicta_Documentacao_Final_Sprint4.pdf"
    DeliveryDocTemplate(str(pdf),pagesize=A4,rightMargin=48,leftMargin=48,topMargin=45,bottomMargin=57,title="Predicta - Documentação Final Sprint 4",author="Equipe Predicta").multiBuild(story,onFirstPage=footer,onLaterPages=footer)
    print(pdf)


if __name__ == "__main__":
    figures()
    build()
