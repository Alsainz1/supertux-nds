"""Build a complete, annotated Milestone 1 entity and tile test laboratory."""
from pathlib import Path
import re,json,struct,math
root=Path(__file__).resolve().parent
tiles_text=(root/'data/images/tilesets/supertux.stgt').read_text()
tile_ids=sorted(set(map(int,re.findall(r'\(tile\s+\(id\s+(\d+)\)',tiles_text))))
width=400
bg=[[0]*width for _ in range(15)]
ia=[[0]*width for _ in range(15)]
fg=[[0]*width for _ in range(15)]
for row in (13,14):ia[row]=[27]*width
objects=[];zones=[]
def zone(first,last,title,hint1,hint2):
    assert all(len(s)<=30 for s in (title,hint1,hint2)),(title,hint1,hint2)
    zones.append(dict(first=first,last=last,title=title,hint1=hint1,hint2=hint2))
zone(0,20,'Test Laboratory','Every supported entity + tile','B: jump. Y: run / fire / grab.')
for x in range(8,16):ia[11][x]=44
boxes=[(102,'Growth / flower','First makes Tux big.','Next one gives fire power.'),
       (102,'Fire flower','Collect growth, then open me.','Y fires bouncing fireballs.'),
       (102,'Fireball practice','Shoot walls and enemies.','Fireballs bounce on the floor.'),
       (103,'Invincibility star','Collect for music + sparkles.','The theme stays unchanged.'),
       (128,'Extra life','Open for a 1-up pickup.','Tux life icons update below.'),
       (26,'Coin block (old variant)','Bump from below for a coin.','Watch the bouncing coin.'),
       (83,'Coin block','Bump from below for a coin.','The box becomes empty.'),
       (77,'Breakable brick','Small Tux bumps; big breaks.','Breaking produces debris.'),
       (78,'Second brick style','Try small and big Tux.','Watch the brick animation.'),
       (104,'Coin brick','Repeatedly bump for coins.','Becomes a used block.'),
       (105,'Second coin brick','Repeatedly bump for coins.','Watch score and coin count.'),
       (84,'Used block','Already empty and solid.','Try jumping onto it.'),
       (112,'Invisible empty block','The hidden block is overhead.','Jump directly below it.'),
       (103,'Spare star','Another invincibility test.','Original DS sparkle artwork.'),
       (128,'Spare extra life','Another 1-up dispenser.','Useful before the enemy pens.')]
for i,(tile,title,h1,h2) in enumerate(boxes):
    x=22+i*3;ia[10][x]=tile
    zone(20+i*3,23+i*3,title,h1,h2)
zone(65,72,'Block station exit','Every box content is present.','Enemy pens are ahead.')
for x in range(72,84):ia[13][x]=10;ia[14][x]=13
zone(72,84,'Snow terrain','Regular snow surface.','Check walking and jumping.')
for x in range(84,96):ia[13][x]=11
zone(84,96,'Slippery ice','Change direction on the ice.','Compare stopping distance.')
for x in range(96,104):ia[13][x]=47
zone(96,104,'Stone blocks','A different solid surface.','Floor remains continuous.')
for x,h in [(105,1),(106,1),(107,2),(108,2),(109,3),(110,2),(111,1)]:
    for y in range(13-h,13):ia[y][x]=27
zone(104,114,'Stairs and platforms','Climb the three-step platform.','No bottomless pits in the lab.')
for x in (116,117):ia[11][x]=53+(x%2);ia[12][x]=55+(x%2)
zone(114,122,'Pipes','Jump across the solid pipe.','The gallery includes all art.')
for x in range(123,127):ia[13][x]=76
zone(122,128,'Water','The pool has a solid bottom.','Jump across or walk through.')
enemies=[('mriceblock','Mr Iceblock','Stomp. Hold Y to grab/release.','Kick it to hit other enemies.'),
         ('jumpy','Jumpy','A jumping enemy.','Try a stomp or a fireball.'),
         ('mrbomb','Mr Bomb','Stomp to create a primed bomb.','Then watch the explosion.'),
         ('bomb','Bomb: unused direct spawn','Already primed; watch the fuse','Spawns only when it is visible'),
         ('stalactite','Stalactite','Walk underneath the ceiling.','Watch it shake and fall.'),
         ('flame','Orbiting flame','Invulnerable rotating flame.','Use the star or jump past.'),
         ('fish','Fish','A jumping fish in a water pool','The pool has a safe bottom.'),
         ('bouncingsnowball','Bouncing snowball','Bounces while moving.','Stomp to see its flat state.'),
         ('flyingsnowball','Flying snowball','Moves vertically through air.','Stomp from above or shoot.'),
         ('spiky','Spiky','Its spikes punish stomping.','Try fireballs or a star.'),
         ('snowball','Snowball','A walking snowball enemy.','Watch stomp and defeat states.'),
         ('money','Legacy name: money','Old-map alias for Jumpy.','Same behavior, old entity tag.'),
         ('laptop','Legacy name: laptop','Old-map alias for Iceblock.','Try grabbing and kicking.'),
         ('bsod','Legacy name: bsod','Old-map alias for Snowball.','Same behavior, old entity tag.')]
for i,(kind,title,h1,h2) in enumerate(enemies):
    first=128+i*8;x=first+4;y=384
    for wall in (first,first+7):ia[11][wall]=ia[12][wall]=27
    if kind=='stalactite':
        y=160
        for col in range(x-2,x+3):ia[4][col]=47
    if kind=='flame':y=304
    if kind=='flyingsnowball':y=256
    if kind=='fish':
        for col in range(x-2,x+3):ia[13][col]=76
    objects.append(dict(kind=kind,x=x*32,y=y,stay=True))
    zone(first,first+8,title,h1,h2)
# Small samples use six rows; multi-tile scenery gets its own full-height bays.
def art_size(tile):
    match=re.search(r'\(tile\s+\(id\s+'+str(tile)+r'\)',tiles_text)
    tail=tiles_text[match.start():];image=re.search(r'\(images\s+"([^\"]+)"',tail.split('\n (tile ',1)[0])
    if not image:return (14,14)
    cache=root/'data/images/tilesets'/(image[1]+'.dssprite')
    if cache.exists():return struct.unpack('<HH',cache.read_bytes()[8:12])
    return (14,14)
small=[tile for tile in tile_ids if max(art_size(tile))<=28]
large=[tile for tile in tile_ids if tile not in small]
gallery=244
for i,tile in enumerate(small):bg[2+(i%6)*2][gallery+(i//6)*2]=tile
zone(240,244,'Tile catalog','All 185 original tile IDs.','Six rows; large art follows.')
for i in range((len(small)+5)//6):
    ids=small[i*6:i*6+6]
    zone(gallery+i*2,gallery+i*2+2,'IDs '+ '/'.join(map(str,ids)),'Read six rows: top to bottom','Unused and animated art, too.')
column=gallery+((len(small)+5)//6)*2
zone(column,column+2,'Large scenery','Multi-tile artwork ahead.','Gallery items are non-solid.')
column+=2
for tile in large:
    w,h=art_size(tile);columns=math.ceil(w/14)+1
    bg[max(2,13-math.ceil(h/14))][column]=tile
    zone(column,column+columns,'Scenery ID '+str(tile),'Original multi-tile artwork.','Gallery items are non-solid.')
    column+=columns
assert column<368,column
zone(column,368,'Catalog end','All original tile IDs shown.','The exit is just ahead.')
zone(368,380,'Weather and effects','Snow + clouds run in the lab.','Bricks, coins, shots make FX.')
for x in (382,385):ia[10][x]=128
zone(380,388,'Finish and extra lives','Collect another life if needed','The flag is the normal exit.')
bg[11][389]=129;bg[12][389]=130;ia[12][389]=133;ia[12][394]=132
zone(388,400,'Test complete','Walk right to leave the lab.','Pause -> Abort also exits.')
checkpoints=[]
for col in (4,20,72,96,124,138,154,170,186,202,218,242,300,366,380):
    while ia[12][col] or ia[11][col]:col+=1
    checkpoints.append((col*32,384))
folder=root/'data/levels/showcase';folder.mkdir(exist_ok=True)
(folder/'info').write_text('(supertux-level-subset\n (title "Test Laboratory")\n (description "All enemies, tiles, blocks and effects, including unused variants.")\n)\n')
def matrix(name,rows):return ' ('+name+'\n'+'\n'.join('  '+' '.join(map(str,row)) for row in rows)+')\n'
text='''; DS entity and tile laboratory, generated by prepare_showcase.py
(supertux-level
 (version 1)
 (name "Test Laboratory")
 (author "Alsainz / SuperTux")
 (music "theme.mod")
 (background "arctis2.jpg")
 (particle_system "showcase")
 (bkgd_speed 15)
 (time 3600)
 (width 400)
 (start_pos_x 128)
 (start_pos_y 384)
 (back_scrolling #t)
 (gravity 10.0)
'''
text+=matrix('background-tm',bg)+matrix('interactive-tm',ia)+matrix('foreground-tm',fg)
text+=' (reset-points\n'+''.join(f'  (point (x {x}) (y {y}))\n' for x,y in checkpoints)+')\n'
text+=' (objects\n'+''.join(f'  ({o["kind"]} (x {o["x"]}) (y {o["y"]}) (stay-on-platform #t))\n' for o in objects)+')\n)\n'
(folder/'level1.stl').write_text(text)
manifest=dict(width=width,height=15,tile_ids=tile_ids,enemies=objects,zones=zones,checkpoints=checkpoints,box_types=sorted(set(x[0] for x in boxes)),particle_systems=['snow','clouds'])
(folder/'showcase.json').write_text(json.dumps(manifest,indent=2)+'\n')
header='#pragma once\nstruct ShowcaseZone {int first,last;const char *title,*hint1,*hint2;};\nstatic const ShowcaseZone showcase_zones[]={\n'
for z in zones:header+=' {'+f'{z["first"]},{z["last"]},'+','.join(json.dumps(z[k]) for k in ('title','hint1','hint2'))+'},\n'
header+='};\n'
(root/'arm9/include/showcase_zones.h').write_text(header)
print(f'Created Test Laboratory: {width} tiles wide, {len(objects)} enemy exhibits, {len(tile_ids)} tile IDs, {len(checkpoints)} checkpoints.')
