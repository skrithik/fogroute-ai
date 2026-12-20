# FogRoute AI
"""Bundle only the web assets and Lambda code. Run from the repository root."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

output = Path("build/fogroute.zip")
output.parent.mkdir(exist_ok=True)
with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
    for name in ["backend/__init__.py", "backend/api.py", "backend/journey.py",
                 "backend/storage.py", "frontend/index.html", "frontend/styles.css",
                 "frontend/language.js", "frontend/route-map.js", "frontend/planner.js"]:
        archive.write(name)
print(output)
