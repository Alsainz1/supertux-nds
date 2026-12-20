"""Check actual page presentation ordering, pixel preservation and VBlank waits."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-present';out.mkdir(exist_ok=True)
source=(root/'arm9/src/ds_video.c').read_text()
update=source[source.index('static void update('):source.index('static int colors(')]
prefix=r'''
#include <stddef.h>
typedef struct {int unused;}SDL_Rect;
typedef struct {void* buffer;}Hidden;
typedef struct {Hidden* hidden;}Device;
#define _THIS Device* this
#define MODE_FB0 0x20000
#define MODE_FB1 0x60000
static int front_page=0,mode=MODE_FB0,waits=0,bad=0,presents=0,stage=0;
typedef unsigned long long u64;
#define TICK_FREQ 1000000
static u64 last_present_tick,clock_tick;
static int presentation_started=0,sleeps=0;
static unsigned short REG_VCOUNT;
static void set_clock(u64 value){clock_tick=value;REG_VCOUNT=(192+(clock_tick%16716)*263/16716)%263;}
u64 tickGetCount(void){return clock_tick;}
void threadSleep(unsigned usec){set_clock(clock_tick+usec);++sleeps;}
static unsigned pixels[256*192/2];
void ds_music_update(void){}
void DC_FlushRange(void* p,unsigned n){if(p!=pixels || n!=256*192*2)bad=1;}
void dmaCopyWords(int channel,void* src,void* dst,unsigned n){
 unsigned address=(unsigned)dst;
 if(channel!=3 || n!=98304 || address!=(unsigned)(mode==MODE_FB0?0x06820000:0x06800000))bad=2;
 volatile unsigned* target=dst;const unsigned* from=src;for(unsigned i=0;i<n/4;i++)target[i]=from[i];stage=1;
}
void swiWaitForVBlank(void){if(stage!=1)bad=3;set_clock((clock_tick/16716+1)*16716);++waits;}
void videoSetMode(int value){if(stage!=1 || REG_VCOUNT<192 || REG_VCOUNT>=260)bad=4;mode=value;stage=2;}
unsigned ds_game_ticks(void){return clock_tick/1000;}
void ds_presented_frame(unsigned now){if(stage!=2)bad=5;++presents;stage=0;}
'''
runner=r'''
int run_regression(void){
 Hidden h={pixels};Device device={&h};
 unsigned render_times[5]={0,5000,10000,45000,1000};
 u64 previous=0;
 for(int pass=0;pass<5;pass++) {
  for(unsigned i=0;i<256*192/2;i++)pixels[i]=(i+pass)&0x7fff;
  set_clock(clock_tick+render_times[pass]);update(&device,0,0);
  if(bad)return bad;
  if(presents!=pass+1)return 6;
  if(pass && clock_tick-previous<33334)return 8;
  if(pass==3 && sleeps!=2)return 9; // A slow render does not add another frame interval.
  previous=clock_tick;
  unsigned* shown=(unsigned*)(mode==MODE_FB0?0x06800000:0x06820000);
  for(unsigned i=0;i<256*192/2;i++)if(pixels[i]!=((i+pass)&0x7fff) || shown[i]!=pixels[i])return 7;
 }
 if(sleeps!=3)return 10; // Next fast frame is paced normally after a slow one.
 return 0;
}
'''
(out/'runner.c').write_text(prefix+update+runner)
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-gcc'+('.exe' if os.name=='nt' else ''))
elf=out/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu99','-fno-builtin','-nostdlib',
 '-I'+str(root/'arm9/src'),'-Wl,-Ttext=0x10000,-e,run_regression',
 str(out/'runner.c'),'-lgcc','-o',str(elf)],check=True)
raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0]
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42)
uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
uc.mem_map(0x06800000,0x40000);uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
for i in range(phnum):
 typ,off,va,pa,size,memsize,flags,align=struct.unpack_from('<8I',raw,phoff+i*phsize)
 if typ==1 and size:uc.mem_write(va,raw[off:off+size])
uc.reg_write(UC_ARM_REG_SP,0x2000fff0);uc.reg_write(UC_ARM_REG_LR,0x80001)
uc.emu_start(entry|1,0x80000,count=5000000)
result={'result':uc.reg_read(UC_ARM_REG_R0)}
assert result['result']==0,result
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
