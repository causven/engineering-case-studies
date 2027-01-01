"""Rebuild the offline HTML from the recorded fixture and results JSON."""
import json
from pathlib import Path
d = Path(__file__).resolve().parent
fixtures=json.loads((d/"scenarios.json").read_text())
results=json.loads((d/"results.json").read_text())
assert [f["id"] for f in fixtures] == [r["id"] for r in results["scenarios"]]
data=json.dumps({"fixtures":fixtures,"results":results},ensure_ascii=True).replace("<","\\u003c")
template=(d/"demo-template.html.in").read_text()
assert template.count("/* DATA */")==1
(d/"interactive-demo.html").write_text(template.replace("/* DATA */",data))
