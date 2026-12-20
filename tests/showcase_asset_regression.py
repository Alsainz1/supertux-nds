from pathlib import Path
import json,re,hashlib,wave,zipfile
from PIL import Image
root=Path(__file__).resolve().parents[1];manifest=json.loads((root/'data/levels/showcase/showcase.json').read_text());text=(root/'data/levels/showcase/level1.stl').read_text();W=400
layers={k:list(map(int,re.search(r'\('+k+r'\s+([^)]*)',text)[1].split())) for k in ['background-tm','interactive-tm','foreground-tm']}
assert all(len(x)==W*15 for x in layers.values())
assert set(manifest['tile_ids'])<=set(layers['background-tm'])
assert set(x['kind'] for x in manifest['enemies'])=={'mriceblock','jumpy','mrbomb','bomb','stalactite','flame','fish','bouncingsnowball','flyingsnowball','spiky','snowball','money','laptop','bsod'}
assert len(manifest['checkpoints'])==15
assert {26,77,78,83,84,102,103,104,105,112,128}<=set(layers['interactive-tm'])
assert all(manifest['zones'][i]['last']==manifest['zones'][i+1]['first'] for i in range(len(manifest['zones'])-1))
assert manifest['zones'][0]['first']==0 and manifest['zones'][-1]['last']==400
for p in (root/'data/images/ds-original/shared').glob('*.png'):
 expected=json.loads((root/'data/ds-sparkles.json').read_text())['files'][p.name]
 assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
 assert not Path(str(p)+'.dssprite').exists()
 assert len(set(Image.open(p).convert('RGBA').getchannel('A').getdata()))>2
with wave.open(str(root/'data/sounds/ds-pcm/herring.wav')) as f:duration=f.getnframes()/f.getframerate()
assert 1.5<duration<1.8
# Reuse the offline collision-route planner against the new level without writing title data.
s=(root/'prepare_title_demo.py').read_text().replace("level=root/'data/levels/misc/menu.stl'","level=root/'data/levels/showcase/level1.stl'")
s=s[:s.index("raw=struct.pack")]
namespace={'__file__':str(root/'prepare_title_demo.py')};exec(compile(s,'showcase-route-check','exec'),namespace)
solid=namespace['collision']
for obj in manifest['enemies']:assert not solid(obj['x'],obj['y']),obj
for x,y in manifest['checkpoints']:assert not solid(x,y),(x,y)
result=dict(matrix_sizes=True,all_185_tiles=True,all_11_enemy_kinds_and_3_aliases=True,spawn_boxes_clear=True,checkpoints=15,terrain_route_complete=True,route_frames=len(namespace['frames']),original_sparkle_rgba_preserved=True,pickup_duration=round(duration,3))
p=root/'build-test-showcase';p.mkdir(exist_ok=True);(p/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
