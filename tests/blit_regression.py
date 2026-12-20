"""Verify clipped native blits against an independent per-pixel reference."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-blit';out.mkdir(exist_ok=True)
(out/'runner.c').write_text(r'''
#include "ds_blit.h"
void* memset(void* d,int v,unsigned n){volatile unsigned char* p=d;while(n--)*p++=v;return d;}
void* memcpy(void* d,const void* s,unsigned n){volatile unsigned char* a=d;const volatile unsigned char* b=s;while(n--)*a++=*b++;return d;}
static Uint16 source[40],target[110],expected[110];
static int sample(int keyed,int x,int y,int partno) {
 SDL_PixelFormat format={0};format.BitsPerPixel=16;format.BytesPerPixel=2;format.Rmask=31;format.Gmask=31<<5;format.Bmask=31<<10;format.colorkey=0x7c1f;
 SDL_Surface src={0},dst={0};src.w=7;src.h=5;src.pitch=16;src.pixels=source;src.format=&format;src.flags=keyed?SDL_SRCCOLORKEY:0;
 dst.w=11;dst.h=9;dst.pitch=24;dst.pixels=target+1;dst.format=&format;dst.clip_rect.x=1;dst.clip_rect.y=1;dst.clip_rect.w=9;dst.clip_rect.h=7;
 SDL_Rect parts[4]={{0,0,7,5},{-2,-1,10,8},{5,3,6,6},{8,8,1,1}};
 SDL_Rect dest={x,y,7,5},part=parts[partno];
 for(int i=0;i<40;i++)source[i]=(i%3==0)?0x7c1f:(Uint16)(i+1);
 for(int i=0;i<110;i++)expected[i]=target[i]=0x1234;
 for(int py=0;py<part.h;py++)for(int px=0;px<part.w;px++) {
  int sx=part.x+px,sy=part.y+py,dx=x+px,dy=y+py;
  if(sx<0 || sy<0 || sx>=7 || sy>=5 || dx<1 || dy<1 || dx>=10 || dy>=8)continue;
  Uint16 pixel=source[sy*8+sx];if(!keyed || pixel!=0x7c1f)expected[1+dy*12+dx]=pixel;
 }
 if(ds_blit16(&src,&part,&dst,&dest)!=0)return 1;
 for(int i=0;i<110;i++)if(expected[i]!=target[i])return 2;
 src.flags=SDL_SRCALPHA;dest.x=x;dest.y=y;
 if(ds_blit16(&src,&part,&dst,&dest)!=-1)return 3;
 return 0;
}
int run_regression(void) {
 for(int k=0;k<2;k++)for(int p=0;p<4;p++)for(int y=-6;y<13;y+=2)for(int x=-8;x<16;x+=2) {
  int result=sample(k,x,y,p);if(result)return result;
 }
 return 0;
}
''')
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-gcc'+('.exe' if os.name=='nt' else ''))
elf=out/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu99','-nostdlib',
 '-I'+str(root/'arm9/src'),'-I'+str(root/'vendor/SDL/include'),'-marm','-D__NDS__','-fno-builtin','-Wl,-Ttext=0x10000,-e,run_regression',
 str(root/'arm9/src/ds_blit.c'),str(out/'runner.c'),'-lgcc','-o',str(elf)],check=True)
raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0]
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42)
uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
for i in range(phnum):
 typ,off,va,pa,size,memsize,flags,align=struct.unpack_from('<8I',raw,phoff+i*phsize)
 if typ==1 and size:uc.mem_write(va,raw[off:off+size])
uc.reg_write(UC_ARM_REG_SP,0x2000fff0);uc.reg_write(UC_ARM_REG_LR,0x80001)
uc.emu_start(entry,0x80000,count=50000000)
result={'result':uc.reg_read(UC_ARM_REG_R0)}
assert result['result']==0,result
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
