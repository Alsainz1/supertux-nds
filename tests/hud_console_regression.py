"""Exercise the actual HUD writer and console isolation using mapped VRAM."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-hud';out.mkdir(exist_ok=True)
source=(root/'arm9/src/ds_runtime.c').read_text()
globals=source[source.index('static int bottom_background_active'):source.index('static void load_game_hud_font(void);')]
quiet=source[source.index('static PrintConsole quiet_console;'):source.index('void ds_set_bottom_background(')]
hud=source[source.index('static void hud_text('):]
cache=(root/'data/images/status/ds-game-hud.bin').read_bytes()
colors=struct.unpack_from('<H',cache,12)[0]
assert not any(cache[16+colors*2:16+colors*2+128]) # Empty initial tiles remain invisible.
assert source.index('for(i=0;i<1024;i++)map[i]=0;')<source.index('bgInitSub(0,BgType_Text8bpp')
prefix=r'''
#include "ds_runtime.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdarg.h>
typedef struct {unsigned short* fontBgMap;bool(*PrintChar)(void*,char);bool consoleInitialised;}PrintConsole;
static PrintConsole default_console={(unsigned short*)0x06207800,0,true};
static PrintConsole* selected=&default_console;
PrintConsole* consoleGetDefault(void){return &default_console;}
PrintConsole* consoleSelect(PrintConsole* c){PrintConsole* old=selected;selected=c;return old;}
size_t strlen(const char* p){size_t n=0;while(p[n])++n;return n;}
int snprintf(char* target,size_t n,const char* format,...){
 va_list args;va_start(args,format);unsigned v=va_arg(args,int);va_end(args);
 char temp[16];int i=0;do{temp[i++]='0'+v%10;v/=10;}while(v);
 int len=i,j=0;while(i && j+1<(int)n)target[j++]=temp[--i];if(format[2]=='x' && j+1<(int)n)target[j++]='x';if(n)target[j]=0;return len;
}
'''
runner=r'''
int run_regression(void){
 volatile unsigned short* map=(volatile unsigned short*)0x06207800;
 bottom_background_active=hud_font_ready=1;hud_valid=0;
 ds_draw_game_hud(2100,221,67,5);
 if(map[1]!=('S'-32)*2 || map[5*32+1]!=('C'-32)*2)return 1;
 unsigned short saved[1024];for(int i=0;i<1024;i++)saved[i]=map[i];
 isolate_console();if(selected->fontBgMap==(unsigned short*)map)return 2;
 for(int i=0;i<100;i++) {
  if(!selected->PrintChar || !selected->PrintChar(selected,'0'))selected->fontBgMap[i]=100;
 }
 for(int i=0;i<1024;i++)selected->fontBgMap[i]=99; // Console clear/scroll controls also target RAM.
 for(int i=0;i<1024;i++)if(saved[i]!=map[i])return 3;
 ds_draw_game_hud(2100,221,67,5);
 for(int i=0;i<1024;i++)if(saved[i]!=map[i])return 4;
 ds_draw_game_hud(2200,220,68,4);
 if(map[2*32+2]!=192+('2'-32)*2)return 5;
 if(map[5*32+1]!=('C'-32)*2)return 6;
 ds_draw_game_hud(2200,DS_HUD_NO_TIMER,68,4);
 if(map[2*32+20]!=192+('-'-32)*2 || map[2*32+21]!=192+('-'-32)*2)return 7;
 if(map[1]!=('S'-32)*2 || map[5*32+20]!=('L'-32)*2)return 8;
 ds_draw_game_hud(2200,300,68,4);
 if(map[2*32+20]!=192+('3'-32)*2)return 9;
 ds_draw_game_hud(2200,-10,68,4);
 if(map[2*32+20]!=192+('0'-32)*2)return 10;
 ds_draw_game_hud(0,300,0,4);
 for(int x=20;x<28;x+=2)if(map[7*32+x]!=384 || map[8*32+x+1]!=387)return 11;
 ds_draw_game_hud(0,300,0,5);
 if(map[7*32+20]!=192+('5'-32)*2 || map[7*32+21]!=192+('x'-32)*2 || map[7*32+24]!=384)return 12;
 ds_draw_game_hud(0,300,0,0);if(map[7*32+20]!=192 || map[7*32+24]!=192)return 13;
 ds_draw_level_note("Bomb","Watch fuse","Jump");
 if(map[12*32+1]!=('B'-32)*2 || map[15*32+1]!=192+('W'-32)*2)return 14;
 return 0;
}
'''
(out/'runner.c').write_text(prefix+globals+quiet+hud+runner)
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-gcc'+('.exe' if os.name=='nt' else ''))
elf=out/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu99','-fno-builtin','-nostdlib',
 '-I'+str(root/'arm9/src'),'-Wl,-Ttext=0x10000,-e,run_regression',
 str(out/'runner.c'),'-lgcc','-o',str(elf)],check=True)
raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0]
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42)
uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
uc.mem_map(0x06200000,0x20000);uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
for i in range(phnum):
 typ,off,va,pa,size,memsize,flags,align=struct.unpack_from('<8I',raw,phoff+i*phsize)
 if typ==1 and size:uc.mem_write(va,raw[off:off+size])
uc.reg_write(UC_ARM_REG_SP,0x2000fff0);uc.reg_write(UC_ARM_REG_LR,0x80001)
try:uc.emu_start(entry|1,0x80000,count=1000000)
except Exception:
 from unicorn.arm_const import UC_ARM_REG_PC
 print('PC',hex(uc.reg_read(UC_ARM_REG_PC)),'SP',hex(uc.reg_read(UC_ARM_REG_SP)))
 raise
result={'result':uc.reg_read(UC_ARM_REG_R0)}
assert result['result']==0,result
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
