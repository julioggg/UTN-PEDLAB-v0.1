#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

echo "UTN-PEDLAB 8 manuscript figures | Git $(git rev-parse --short HEAD)"
BASE="reports/manuscript_figures_v0.1"
EXTRA="reports/manuscript_figures_advanced_v0.1"
BACKUPS="results/phase36_visual_review_backups_private"
mkdir -p "$BACKUPS"
git check-ignore -q "$BACKUPS" || {
  echo "STOP: private backup folder must remain gitignored" >&2
  exit 3
}
for folder in "$BASE" "$EXTRA"; do
  if [[ -d "$folder" ]]; then
    name="$(basename "$folder")"
    destination="$BACKUPS/$name"_$(date +%Y%m%d_%H%M%S)
    if [[ -e "$destination" ]]; then
      echo "STOP: existing backup path, refusing overwrite: $destination" >&2
      exit 4
    fi
    mv "$folder" "$destination"
    echo "Previous figures preserved: $destination"
  fi
done

bash hpc/36_build_manuscript_figures.sh
echo "=== ADVANCED FIGURE TESTS ==="
python3 -m unittest discover -s tests -p "test_advanced_figures_v36b.py" -v
python3 -m pedlab.advanced_figures_v36b

python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from datetime import datetime, timezone
import hashlib
import json
import re

folders = {
    "FIGURAS_BASE": Path("reports/manuscript_figures_v0.1"),
    "FIGURAS_ADICIONALES": Path("reports/manuscript_figures_advanced_v0.1"),
}
expected = {
    "FIGURAS_BASE": {
        "FIGURE_1_DOCUMENTARY_GRADES.svg",
        "FIGURE_2_DEDUPLICATED_ENTITIES.svg",
        "FIGURE_3_SYNTHETIC_BUDGET_WINNERS.svg",
        "FIGURE_4_SYNTHETIC_CONTRASTS.svg",
        "TABLE_4_GRADES_BY_POLICY_DOMAIN.csv",
        "TABLE_5_SYNTHETIC_WINNERS_BY_BUDGET.csv",
        "FIGURE_CAPTIONS.md", "audit.json",
    },
    "FIGURAS_ADICIONALES": {
        "FIGURE_5_THREE_FIELD_ALLUVIAL.svg",
        "FIGURE_6_DOCUMENTARY_HEATMAP.svg",
        "FIGURE_7_SYNTHETIC_BUBBLE_LANDSCAPE.svg",
        "FIGURE_8_EXPLORATORY_LITERATURE_FLOW.svg",
        "TABLE_6_JOINT_THREE_FIELD_COUNTS.csv",
        "TABLE_7_SYNTHETIC_BUBBLE_SUMMARY.csv",
        "ADDITIONAL_FIGURE_CAPTIONS.md", "audit.json",
    }
}
for name, folder in folders.items():
    assert folder.is_dir(), "Missing output folder " + str(folder)
    actual = {p.name for p in folder.iterdir() if p.is_file()}
    assert actual == expected[name], (name, actual ^ expected[name])
    audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
    if name == "FIGURAS_ADICIONALES":
        assert audit["synthetic_joint_scenarios"] == 1024
        assert audit["synthetic_policy_scenario_points"] == 4096
        assert audit["read_private_records"] is False
    for path in folder.iterdir():
        assert not re.search(r"UTN-[0-9a-f]{18}", path.read_text(
            encoding="utf-8-sig"), re.I), "Potential private case ID"

outdir = Path.home() / "PEDLAB_PARA_DESCARGAR_FASE36"
outdir.mkdir(parents=True, exist_ok=True)
zip_file = outdir / "UTN_PEDLAB_FASE36_OCHO_FIGURAS_EDITABLES.zip"
if zip_file.exists():
    # Preserve previously downloaded versions; never overwrite without backup.
    archive = Path("results/phase36_visual_review_backups_private")
    archive.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    previous = archive / (zip_file.stem + "_previous_" + stamp + zip_file.suffix)
    if previous.exists():
        raise FileExistsError("Refusing to replace existing ZIP backup")
    zip_file.replace(previous)
    print("Previous ZIP preserved:", previous)

with ZipFile(zip_file, "w", ZIP_DEFLATED, compresslevel=6) as z:
    for label, directory in folders.items():
        for p in sorted(directory.iterdir()):
            z.write(p, arcname=label + "/" + p.name)
with ZipFile(zip_file) as z:
    assert z.testzip() is None

print("SUCCESS: 8 SVG figures + 4 tables + 2 caption files + 2 audits")
print("ZIP TO DOWNLOAD:", zip_file)
print("SHA256:", hashlib.sha256(zip_file.read_bytes()).hexdigest())
print("No case-level or private material included")
PY

git status --short
echo "Do not stage or push generated figures until editorial review."
