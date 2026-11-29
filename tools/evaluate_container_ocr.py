"""Run the two previously skipped image-OCR checks in the delivered image."""
from pathlib import Path
import json
import subprocess
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
script = r'''
import io,json,subprocess
from pathlib import Path
from PIL import Image
from app.modules.vision.plate_ocr import extract_nameplate,get_ocr_engine,preprocess_image
engine=get_ocr_engine()
assert engine is not None
results=[]
paths=sorted(Path('/samples').glob('placa_*.png'))
assert len(paths)==4
for path in paths:
    result=extract_nameplate(path.read_bytes())
    fields={f.field:f.value for f in result.fields if f.value}
    passed=bool(result.raw_text.strip()) and result.coverage>=.8 and all(k in fields for k in ('manufacturer','power_kw','voltage_v','nominal_rpm'))
    results.append(dict(file=path.name,coverage=result.coverage,fields=fields,passed=passed))
rotated=Image.open(paths[0]).rotate(12,expand=True,fillcolor=255)
buffer=io.BytesIO(); rotated.convert('RGB').save(buffer,format='PNG')
image=preprocess_image(buffer.getvalue())
plain,_=engine._read(image,config='')
fallback,_=engine.read_text(image)
original_read=engine._read
calls=[]
def force_first_empty(image,config):
    calls.append(config)
    return ('',0.0) if not config else original_read(image,config)
engine._read=force_first_empty
forced,_=engine.read_text(image)
print(json.dumps(dict(tesseract=subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0],plates=results,plate_test_passed=all(x['passed'] for x in results),rotated_default_empty=not plain.strip(),rotated_read_nonempty=bool(fallback.strip()),fallback_test_passed=bool(forced.strip()) and calls==['','--psm 6'],fallback_protocol='First empty result injected; second PSM6 uses real Tesseract',fallback_calls=calls)))
'''
result=subprocess.run(['docker','run','--rm','--network','none','--cpus','1','--memory','512m','-e','OMP_THREAD_LIMIT=1','--entrypoint','python','--mount',f'type=bind,source={ROOT / "assets/nameplates_samples"},target=/samples,readonly','-i','predicta-validation-backend','-'],input=script,text=True,capture_output=True)
if result.returncode:
    raise SystemExit(result.stderr)
report=json.loads(result.stdout)
report.update(executed_at=datetime.now(timezone.utc).isoformat(),origin='Generated repository sample plates; real Tesseract engine; not photographs from the field',image=subprocess.check_output(['docker','image','inspect','predicta-validation-backend','--format','{{.Id}}'],text=True).strip())
(ROOT/'docs/evidence/container_ocr.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
raise SystemExit(0 if report['plate_test_passed'] and report['fallback_test_passed'] else 1)
