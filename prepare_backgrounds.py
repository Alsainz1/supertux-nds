"""Optional asset preparation: Python + Pillow. Prebuilt sidecars are included."""
from pathlib import Path
from PIL import Image
import hashlib,json,struct
root=Path(__file__).resolve().parent
manifest={}
for path in (root/'data/images').rglob('*'):
 if path.suffix.lower() not in ('.jpg','.jpeg'): continue
 with Image.open(path) as im:
  im=im.convert('RGB');w,h=im.size
  body=bytearray()
  for r,g,b in im.getdata(): body+=struct.pack('<H',(r>>3)|((g>>3)<<5)|((b>>3)<<10))
 output=path.with_name(path.name+'.dsbg')
 output.write_bytes(b'DSRGB555'+struct.pack('<HH',w,h)+body)
 manifest[path.relative_to(root/'data').as_posix()]={'width':w,'height':h,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'rgb555_sha256':hashlib.sha256(body).hexdigest()}
(root/'data/background-cache.json').write_text(json.dumps(manifest,indent=2))
print('Prepared',len(manifest),'backgrounds')
