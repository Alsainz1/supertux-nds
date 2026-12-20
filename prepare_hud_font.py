"""Build the DS tiled HUD from the original SuperTux font (requires Pillow)."""
from pathlib import Path
from PIL import Image
import hashlib, json, struct

root = Path(__file__).resolve().parent / 'data/images/status'
palette = [0]
tiles = bytearray()
for variant in ('white', 'gold'):
    atlas = Image.open(root / f'letters-{variant}-small.png').convert('RGBA')
    for glyph in range(96):
        for tile_y in range(2):
            for y in range(8):
                for x in range(8):
                    row = tile_y * 8 + y
                    index = 0
                    if row < 9:
                        r, g, b, a = atlas.getpixel(((glyph % 16)*8+x, (glyph//16)*9+row))
                        if a >= 96:
                            color = (r>>3) | ((g>>3)<<5) | ((b>>3)<<10)
                            # Index zero is transparent, including for opaque black.
                            if color not in palette[1:]: palette.append(color)
                            index = palette.index(color, 1)
                    tiles.append(index)
# The original PC Tux life icon occupies four extra 8x8 tiles.
icon=Image.open(root.parent/'pc/shared/tux-life.png').convert('RGBA').resize((16,16),Image.Resampling.NEAREST)
for ty in range(2):
    for tx in range(2):
        for y in range(8):
            for x in range(8):
                r,g,b,a=icon.getpixel((tx*8+x,ty*8+y));index=0
                if a>=96:
                    color=(r>>3)|((g>>3)<<5)|((b>>3)<<10)
                    if color not in palette[1:]:palette.append(color)
                    index=palette.index(color,1)
                tiles.append(index)
assert len(palette) <= 256
raw = struct.pack('<8sIHH', b'STHUD001', len(tiles), len(palette), 0)
raw += struct.pack('<'+'H'*len(palette), *palette) + tiles
(root/'ds-game-hud.bin').write_bytes(raw)
metadata = dict(glyph_size=[8,9], tile_cell_size=[8,16], characters=96,
                variants=['white','gold'], palette_colors=len(palette),
                life_icon_tile=384,life_icon_size=[16,16],tile_bytes=len(tiles), sha256=hashlib.sha256(raw).hexdigest())
(root/'ds-game-hud.json').write_text(json.dumps(metadata, indent=2)+'\n')
print(json.dumps(metadata, indent=2))
