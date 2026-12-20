from pathlib import Path
import subprocess,struct,json,os,re
from unicorn import Uc,UcError,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-camera';d.mkdir(exist_ok=True)
full=(root/'arm9/src/world.cpp').read_text();a=full.index('void World::scrolling(double frame_ratio)');b=full.index('\nvoid\nWorld::collision_handler()',a);source=full[a:b]
# The previous DS camera's thresholds used screen pixels as world units.
baseline=source.replace('const int view_width=DS_VIEW_WORLD_WIDTH;','const int view_width=512;')
header=r'''#define DS_VIEW_WORLD_WIDTH 585
enum Direction{LEFT,RIGHT};
struct Screen{int w,h;};extern Screen* screen;extern float scroll_x;extern int ds_level_view_active;extern bool debug_mode;
struct Level{int hor_autoscroll_speed,width;bool back_scrolling;};
struct Phys{float vx,ax;float get_velocity_x(){return vx;}float get_acceleration_x(){return ax;}};
struct Tux{struct{float x,width;}base;Direction dir,old_dir;Phys physic;};
struct Clock{bool active;void start(int){active=true;}bool check(){return active;}};
class World{public:Level* level;Tux tux;Clock scrolling_timer;void scrolling(double);};
#define CHANGE_DIR_SCROLL_SPEED 2000
'''
(d/'camera_test.h').write_text(header);prefix='#include "camera_test.h"\n'
(d/'runner.cpp').write_text(r'''#include "camera_test.h"
Screen display={256,192};Screen* screen=&display;float scroll_x=0;int ds_level_view_active=1;bool debug_mode=false;
extern "C" void* memset(void* d,int v,unsigned n){volatile unsigned char* p=(volatile unsigned char*)d;while(n--)*p++=v;return d;}
static void setup(World& w,Level& l,float center,Direction dir){w.level=&l;w.tux.base.x=center-16;w.tux.base.width=32;w.tux.dir=w.tux.old_dir=dir;w.tux.physic.vx=dir==RIGHT?6:-6;w.tux.physic.ax=0;w.scrolling_timer.active=false;}
extern "C" int run_regression(){
 World w;Level l={0,100,false};setup(w,l,100,RIGHT);scroll_x=0;w.scrolling(1);if(scroll_x!=0)return 1;
 setup(w,l,300,RIGHT);w.scrolling(1);if(scroll_x!=66)return 2;
 setup(w,l,100,LEFT);w.scrolling(1);if(scroll_x!=66)return 3;
 l.back_scrolling=true;setup(w,l,100,LEFT);w.scrolling(1);if(scroll_x!=0)return 4;
 l.back_scrolling=false;setup(w,l,3190,RIGHT);w.scrolling(1);if(scroll_x!=2615)return 5;
 l.width=8;setup(w,l,200,RIGHT);w.scrolling(1);if(scroll_x!=0)return 6;
 l.width=100;l.back_scrolling=true;setup(w,l,300,RIGHT);scroll_x=1000;w.scrolling_timer.active=true;w.scrolling(0);if(scroll_x!=scroll_x || scroll_x<0 || scroll_x>2615)return 7;
 ds_level_view_active=0;setup(w,l,300,RIGHT);scroll_x=0;w.scrolling(1);if(scroll_x!=66)return 8;
 return 0;
}
''')
dkp=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gpp=str(dkp/('devkitARM/bin/arm-none-eabi-g++'+('.exe' if os.name=='nt' else '')));results={}
for variant,code in [('before',baseline),('after',source)]:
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
assert results['before']=={'result':2},results
assert results['after']=={'result':0},results
(d/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

