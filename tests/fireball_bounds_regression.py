from pathlib import Path
import subprocess,struct,json,os
from unicorn import Uc,UcError,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-fireballs';d.mkdir(exist_ok=True)
full=(root/'arm9/src/special.cpp').read_text()
a=full.index('void\nBullet::action(');b=full.index('void \nBullet::draw()',a)
source=full[a:b]
header=r'''struct Box {float x,y,xm,ym,width,height;};
struct Screen {int w,h;};
extern Screen* screen; extern float scroll_x; extern int ds_level_view_active;
enum {DS_WORLD_HEIGHT=480,DS_VIEW_WORLD_WIDTH=585};
static bool issolid(float,float){return false;}
static void collision_swept_object_map(Box*,Box*){}
class Bullet {public: Box base,old_base; int life_count; bool removed;
 void action(double); void remove_me(){removed=true;}
};
'''
(d/'bullet_test.h').write_text(header)
prefix='#include "bullet_test.h"\n'
(d/'runner.cpp').write_text(r'''#include "bullet_test.h"
Screen display={256,192}; Screen* screen=&display; float scroll_x=0; int ds_level_view_active=1;
extern "C" void* memset(void* dst,int v,unsigned n){volatile unsigned char* p=(volatile unsigned char*)dst;while(n--)*p++=(unsigned char)v;return dst;}
extern "C" void* memcpy(void* d,const void* s,unsigned n){volatile unsigned char* a=(volatile unsigned char*)d;const volatile unsigned char* b=(const volatile unsigned char*)s;while(n--)*a++=*b++;return d;}
static bool remains(float x,float y){Bullet b;b.base.x=x;b.base.y=y;b.base.xm=6;b.base.ym=0;b.base.width=4;b.base.height=4;b.old_base=b.base;b.life_count=3;b.removed=false;b.action(1.0);return !b.removed;}
extern "C" int run_regression(){
 if(!remains(100,400))return 1; // Ground-level shot is visible.
 if(!remains(400,100))return 2; // Right half of the scaled viewport is visible.
 if(remains(100,481))return 3; // Below the level is removed.
 if(remains(700,100))return 4;
 if(remains(590,100))return 6;
 if(!remains(580,100))return 7; // Beyond the right edge is removed.
 if(remains(-20,100))return 5; // Behind the left edge is removed.
 return 0;
}
''')
dkp=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gpp=str(dkp/('devkitARM/bin/arm-none-eabi-g++'+('.exe' if os.name=='nt' else '')));results={}
for variant,code in [('before',source.replace('DS_VIEW_WORLD_WIDTH','screen->w').replace('DS_WORLD_HEIGHT','screen->h')),('after',source)]:
 impl=d/(variant+'.cpp');impl.write_text(prefix+code);elf=d/(variant+'.elf')
 cmd=[gpp,'-Os','-mthumb','-march=armv5te','-ffunction-sections','-fdata-sections','-fno-exceptions','-fno-rtti','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-nostdlib','-Wl,-Ttext=0x10000,-e,run_regression,--gc-sections',str(impl),str(d/'runner.cpp'),'-lgcc','-o',str(elf)]
 subprocess.run(cmd,check=True)
 raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0];phoff=struct.unpack_from('<I',raw,28)[0];phentsize,phnum=struct.unpack_from('<HH',raw,42)
 uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB);uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
 for i in range(phnum):
  typ,off,va,pa,sz,ms,flags,align=struct.unpack_from('<8I',raw,phoff+i*phentsize)
  if typ==1 and sz:uc.mem_write(va,raw[off:off+sz])
 uc.reg_write(UC_ARM_REG_SP,0x2000fff0);uc.reg_write(UC_ARM_REG_LR,0x80001)
 try:
  uc.emu_start(entry|1,0x80000,count=100000)
  results[variant]={'result':uc.reg_read(UC_ARM_REG_R0)}
 except UcError as error:results[variant]={'exception':str(error)}
assert results['before']=={'result':1},results
assert results['after']=={'result':0},results
(d/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

