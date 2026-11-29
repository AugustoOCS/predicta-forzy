"""Render every final PDF page and contact sheets for visual review."""
from pathlib import Path
import fitz
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "tmp/pdf-review"
out.mkdir(parents=True, exist_ok=True)
document = fitz.open(ROOT / "output/pdf/Predicta_Documentacao_Final_Sprint4.pdf")
paths = []
for index, page in enumerate(document):
    path = out / f"page-{index+1:02}.png"
    page.get_pixmap(matrix=fitz.Matrix(1,1)).save(path)
    paths.append(path)
    for block in page.get_text("blocks"):
        assert block[0] >= 25 and block[2] <= 570, (index, block[:4])
        assert block[1] >= 20 and block[3] <= 820, (index, block[:4])
for batch in range(0, len(paths), 6):
    sheet = Image.new("RGB", (1200,1200), "#dddddd")
    for index, path in enumerate(paths[batch:batch+6]):
        im = Image.open(path)
        im.thumbnail((390,550))
        xy = ((index%3)*400, (index//3)*600)
        sheet.paste(im,xy)
        ImageDraw.Draw(sheet).text((xy[0]+8,xy[1]+560),path.stem,fill="black")
    sheet.save(out / f"sheet-{batch//6}.png")
print(f"Rendered {len(paths)} pages; text bounds verified")
