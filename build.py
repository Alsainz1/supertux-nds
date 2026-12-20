"""Build a single-file SuperTux ROM with devkitARM + libnds 2/Calico.
Run: python build.py [--jobs N]. Assets stay inside NitroFS.
"""
from pathlib import Path
import os, subprocess, concurrent.futures, sys, argparse
root=Path(__file__).resolve().parent
os.chdir(root)
dkp=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
arm=dkp/'devkitARM/bin'
suffix='.exe' if os.name=='nt' else ''
def tool(n): return str(arm/(n+suffix))
build=root/'build'; build.mkdir(exist_ok=True)
sdl=root/'vendor/SDL'
incs=[root/'arm9/include',root/'arm9/src',root/'common',root/'vendor',sdl/'include',sdl/'src/video',sdl/'src/video/nds',dkp/'libnds/include',dkp/'calico/include',dkp/'portlibs/nds/include']
flags=['-O2','-g','-march=armv5te','-mtune=arm946e-s','-mthumb','-mthumb-interwork','-ffunction-sections','-fdata-sections','-DARM9','-D__NDS__','-DNOOPENGL','-DDS_NITROFS']+['-I'+str(i) for i in incs]
dirs=['src','src/audio','src/cdrom','src/cpuinfo','src/events','src/file','src/stdlib','src/thread','src/timer','src/video','src/joystick','src/joystick/dummy','src/cdrom/dummy','src/thread/generic','src/timer/nds','src/loadso/dummy','src/audio/dummy']
sources=[f for d in dirs for f in (sdl/d).glob('*.c')]
# The game-specific backend is arm9/src/ds_video.c.
sources += list((sdl/'src/video/dummy').glob('*.c'))
sources += list((root/'arm9/src').glob('*.cpp'))+list((root/'arm9/src').glob('*.c'))
objects=[]
def compile_one(f):
 obj=build/('_'.join(f.relative_to(root).parts)+'.o')
 cpp=f.suffix=='.cpp'
 cmd=[tool('arm-none-eabi-g++' if cpp else 'arm-none-eabi-gcc')]+flags
 cmd+=['-std=gnu++98','-fno-exceptions','-fno-rtti','-fpermissive','-Wno-narrowing'] if cpp else ['-std=gnu99','-Wno-incompatible-pointer-types','-Wno-int-conversion']
 if f.name in ('ds_blit.c','ds_video.c'):cmd+=['-O3','-marm']
 cmd+=['-c',str(f),'-o',str(obj)]
 # Header changes are deliberately included in the cache invalidation.
 headers=list((root/'arm9').rglob('*.h'))+list((sdl/'include').glob('*.h'))
 newest=max([f.stat().st_mtime,Path(__file__).stat().st_mtime]+[h.stat().st_mtime for h in headers])
 if not obj.exists() or obj.stat().st_mtime<newest:
  r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  if r.returncode: return obj,r.stdout
 return obj,None
args=argparse.ArgumentParser(); args.add_argument('--jobs',type=int,default=6); opt=args.parse_args()
# Generate both the bank and its exact matching sample IDs.
modules=sorted(f for f in (root/'data/music').iterdir() if f.suffix.lower()=='.mod')
# The PC release calls these .mod, but their binary signature is XM.
# mmutil chooses its parser by extension, so stage them with the real format.
effects_dir=root/'data/sounds/ds-pcm'
if not effects_dir.exists():effects_dir=root/'data/sounds'
tracker_dir=build/'tracker'; tracker_dir.mkdir(exist_ok=True)
tracker_inputs=[]
for f in modules:
 raw=f.read_bytes()
 ext='.xm' if raw.startswith(b'Extended Module: ') else '.mod'
 staged=tracker_dir/(f.stem+ext); staged.write_bytes(raw); tracker_inputs.append(staged)
subprocess.run([str(dkp/('tools/bin/mmutil'+suffix)),'-d']+[str(f) for f in tracker_inputs]+[str(f) for f in sorted(effects_dir.glob('*.wav'))]+['-o'+str(root/'data/soundbank.bin'),'-h'+str(root/'arm9/include/soundbank.h')],check=True)
import re
bank_header=(root/'arm9/include/soundbank.h').read_text()
rows=[]
for f in modules:
 macro='MOD_'+re.sub('[^A-Z0-9_]','_',f.stem.upper())
 if not re.search(r'#define\s+'+macro+r'\s+',bank_header): raise RuntimeError('Missing music ID: '+macro)
 rows.append('{"'+f.name.lower()+'", '+macro+'}')
(root/'arm9/include/music_ids.h').write_text('#pragma once\n#include "soundbank.h"\nstruct MusicId { const char* name; int id; };\nstatic const MusicId music_ids[] = {\n'+',\n'.join(rows)+'\n};\n')
import shutil
shutil.copytree(root/'data',root/'nitrofiles/data',dirs_exist_ok=True)
errors=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=opt.jobs) as pool:
 for obj,error in pool.map(compile_one,sources):
  objects.append(obj)
  if error: errors.append(error); print(error)
if errors: sys.exit(f'{len(errors)} compilation failures')
elf=build/'supertux.elf'
cmd=[tool('arm-none-eabi-g++'),'-march=armv5te','-mthumb','-mthumb-interwork','-specs='+str(dkp/'calico/share/ds9.specs'),'-L'+str(dkp/'calico/lib'),'-L'+str(dkp/'libnds/lib'),'-L'+str(dkp/'portlibs/nds/lib'),'-Wl,-Map,'+str(build/'supertux.map')]+list(map(str,objects))+['-lmm9','-lfat','-lnds9','-lcalico_ds9','-lz','-lm','-o',str(elf)]
subprocess.run(cmd,check=True)
out=root/'supertux-single.nds'
subprocess.run([str(dkp/('tools/bin/ndstool'+suffix)),'-c',str(out),'-9',str(elf),'-7',str(dkp/'calico/bin/ds7_maine.elf'),'-b',str(root/'icon.bmp'),'SuperTux DS;Milestone 1;Single-file repair','-d',str(root/'nitrofiles')],check=True)
print(out)
