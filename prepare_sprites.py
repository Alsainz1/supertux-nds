"""Prepare final-size RGB555 sprite caches from unmodified PC artwork.

python prepare_sprites.py [--pc-images PATH]
The optional path imports the supplied PC shared/tilesets/worldmap originals.
Once imported, generation is reproducible from data/images/pc alone.
"""
from pathlib import Path
from PIL import Image, ImageFilter
import argparse, hashlib, json, shutil, struct

root=Path(__file__).resolve().parent
images=root/'data/images'
args=argparse.ArgumentParser()
args.add_argument('--pc-images',type=Path)
opt=args.parse_args()
manifest={}
for folder in ('shared','tilesets','worldmap'):
    targets=sorted((images/folder).rglob('*.png'))
    for target in targets:
        relative=target.relative_to(images/folder)
        if folder=='tilesets' and relative.parts[0]=='showcase':continue
        original=images/'pc'/folder/relative
        if opt.pc_images:
            supplied=opt.pc_images/folder/relative
            if not supplied.exists(): raise FileNotFoundError(supplied)
            original.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(supplied,original)
        if not original.exists(): raise FileNotFoundError(original)
        full=Image.open(original).convert('RGBA')
        size=tuple((d*7+15)//16 for d in full.size)
        # One alpha-aware reduction, with a mild edge sharpen. Never enlarge
        # an already reduced DS sprite or apply a runtime smoothing filter.
        small=full.resize(size,Image.Resampling.LANCZOS)
        rgb=small.convert('RGB').filter(ImageFilter.UnsharpMask(radius=.5,percent=90,threshold=3))
        alpha=small.getchannel('A')
        pixels=[]
        for y in range(size[1]):
            for x in range(size[0]):
                if alpha.getpixel((x,y))<96: value=0x7c1f
                else:
                    r,g,b=rgb.getpixel((x,y))
                    value=(r>>3)|((g>>3)<<5)|((b>>3)<<10)
                    if value==0x7c1f:value^=1
                pixels.append(value)
        raw=struct.pack('<8sHH',b'DSSPR001',*size)+struct.pack('<'+'H'*len(pixels),*pixels)
        # Both descriptor references and older direct paths resolve to PC art.
        for path in (target,original):
            Path(str(path)+'.dssprite').write_bytes(raw)
        manifest[str(target.relative_to(root/'data')).replace('\\','/')]=dict(
            source=str(original.relative_to(root/'data')).replace('\\','/'),
            source_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
            original_size=list(full.size),size=list(size),cache_sha256=hashlib.sha256(raw).hexdigest())
(root/'data/pc-render-assets.json').write_text(json.dumps(dict(tile_pixels=14,world_tile=32,
    conversion='single alpha-aware Lanczos reduction with mild edge sharpening; binary transparency',
    assets=manifest),indent=2)+'\n')
print(f'Prepared {len(manifest)} PC assets at 14 pixels per tile.')
