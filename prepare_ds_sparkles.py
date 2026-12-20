"""Keep the original DS sparkle PNGs at native size with full RGBA alpha.
Optional --source imports the original DS data/images/shared directory.
"""
from pathlib import Path
import argparse,shutil,hashlib,json
root=Path(__file__).resolve().parent
args=argparse.ArgumentParser();args.add_argument('--source',type=Path);opt=args.parse_args()
out=root/'data/images/ds-original/shared';out.mkdir(parents=True,exist_ok=True)
manifest={}
for prefix in ('smalltux','largetux'):
    for i in range(3):
        name=f'{prefix}-star-{i}.png';target=out/name
        if opt.source:shutil.copy2(opt.source/name,target)
        manifest[name]=hashlib.sha256(target.read_bytes()).hexdigest()
(root/'data/ds-sparkles.json').write_text(json.dumps(dict(source='original DS PNGs, native size, full RGBA alpha, no RGB555 sidecar',files=manifest),indent=2)+'\n')
