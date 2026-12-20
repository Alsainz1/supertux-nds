"""Record a collision-checked title route through the original PC menu level."""
from pathlib import Path
import re, math, heapq, struct, json, hashlib
root=Path(__file__).resolve().parent
level=root/'data/levels/misc/menu.stl'
text=level.read_text()
width=int(re.search(r'\(width\s+(\d+)',text)[1])
grid=list(map(int,re.search(r'\(interactive-tm\s+([^)]*)',text)[1].split()))
definitions=(root/'data/images/tilesets/supertux.stgt').read_text()
solid=set()
for match in re.finditer(r'\(tile\s+\(id\s+(\d+)\)',definitions):
    depth=0;end=match.start()
    for end in range(match.start(),len(definitions)):
        depth+=(definitions[end]=='(')-(definitions[end]==')')
        if depth==0:break
    if re.search(r'\(solid\s+#t\)',definitions[match.start():end+1]):solid.add(int(match[1]))
assert len(grid)==width*15
def occupied(x,y):
    col,row=math.floor(x/32),math.floor(y/32)
    return col<0 or col>=width or row>=15 or (row>=0 and grid[row*width+col] in solid)
def collision(x,y):
    return any(occupied(cx,cy) for cx in (x+.01,x+16,x+31.99) for cy in (y+.01,y+16,y+31.99))
def grounded(x,y):return any(occupied(cx,y+32.01) for cx in (x+.01,x+16,x+31.99))
def segment(x,y,speed,jump):
    vy=-5.8 if jump else 0.;frames=[]
    for n in range(160 if jump else 100):
        nx=x+speed
        if collision(nx,y):return None
        ny=y+vy
        if collision(nx,ny):
            if vy<=0:return None
            candidates=[r*32-32 for r in range(15) if y+31.99<=r*32<=ny+32.01 and any(occupied(cx,r*32+.01) for cx in (nx+.01,nx+16,nx+31.99))]
            if not candidates:return None
            ny=min(candidates);vy=0.
        if ny<0 or ny>448:return None
        frames.append((nx,ny,speed,vy))
        x,y=nx,ny
        on_floor=grounded(x,y)
        if on_floor and vy>=0:
            vy=0.
            if jump or n>=3:return frames
        else:vy+=.1
    return None
start=(100.,next(float(row*32-32) for row in range(1,15) if grounded(100.,row*32-32) and not collision(100.,row*32-32)))
assert grounded(*start) and not collision(*start)
goal=width*32-320
def key(p):return (round(p[0]/8),round(p[1]))
nodes=[(start,0,None,None)]
queue=[((goal-start[0])/3.2,0)];best={key(start):0};finish=None
while queue:
    _,index=heapq.heappop(queue);(x,y),cost,parent,record=nodes[index]
    if x>=goal:finish=index;break
    for jump,speed in ((False,3.2),(True,3.2),(True,2.3),(True,1.6),(True,.8)):
        frames=segment(x,y,speed,jump)
        if not frames:continue
        end=frames[-1][:2];new_cost=cost+len(frames);k=key(end)
        if new_cost>=best.get(k,1e12):continue
        best[k]=new_cost;nodes.append((end,new_cost,index,frames))
        heapq.heappush(queue,(new_cost+max(0,goal-end[0])/3.2,len(nodes)-1))
assert finish is not None,'No complete collision-free title route'
segments=[]
while nodes[finish][2] is not None:
    segments.append(nodes[finish][3]);finish=nodes[finish][2]
frames=[(start[0],start[1],3.2,0.)]+[f for segment_ in reversed(segments) for f in segment_]
assert all(not collision(x,y) for x,y,_,_ in frames)
assert all(frames[i][0]>frames[i-1][0] for i in range(1,len(frames)))
raw=struct.pack('<8sIHH',b'STDEMO01',len(frames),20,0)
raw+=b''.join(struct.pack('<HHhh',round(x*4),round(y*4),round(vx*256),round(vy*256)) for x,y,vx,vy in frames)
out=root/'data/title-demo.bin';out.write_bytes(raw)
metadata=dict(frames=len(frames),step_ms=20,duration_seconds=len(frames)*.02,level_sha256=hashlib.sha256(level.read_bytes()).hexdigest(),sha256=hashlib.sha256(raw).hexdigest(),collision_free=True,strictly_forward=True,start=list(start),end=list(frames[-1][:2]))
(root/'data/title-demo.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(metadata,indent=2))
