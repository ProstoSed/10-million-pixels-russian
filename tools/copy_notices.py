import re
import shutil
import sys
from importlib.metadata import distributions
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = Path(sys.argv[1])
target.mkdir(parents=True, exist_ok=True)
requirements = (root / "requirements-build.txt").read_text(encoding="utf-8")
names = {line.partition("==")[0].lower().replace("_", "-")
         for line in requirements.splitlines() if line and not line.startswith("#")}
for dist in distributions():
    name = dist.metadata["Name"].lower().replace("_", "-")
    if name not in names:
        continue
    for member in dist.files or []:
        if ".dist-info" in str(member) and re.search(r"licen[cs]e|copying|notice", member.name, re.I):
            output = target / name / member.name
            output.parent.mkdir(exist_ok=True)
            shutil.copyfile(member.locate(), output)
    names.remove(name)
if names:
    raise SystemExit(f"Missing distributions: {', '.join(sorted(names))}")

for name in ("LICENSE.txt", "LICENSE_PYTHON.txt"):
    source = Path(sys.base_prefix) / name
    if source.is_file():
        shutil.copyfile(source, target / "Python-LICENSE.txt")
        break
else:
    raise SystemExit("Python license not found in the build interpreter's installation.")
