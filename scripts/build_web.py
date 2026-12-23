"""Prepare the self-contained quiz for GitHub Pages after build.py."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'dist' / 'Свой круг.html'
if not source.is_file():
    raise SystemExit('Run python scripts/build.py first')
site = ROOT / '.build' / 'site'
site.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source, site / 'index.html')
(site / '.nojekyll').write_text('', encoding='utf-8')
print('GitHub Pages site prepared:', site)
