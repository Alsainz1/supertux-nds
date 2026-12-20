"""Run the production camera and presentation counter as isolated ARM code."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-peek-fps';out.mkdir(exist_ok=True)
(out/'runner.c').write_text(r'''
#include "ds_runtime.h"
static void update(unsigned now,int down,int ground,int active) {
 ds_update_camera(126,140,down,ground,active,now);
}
int run_regression(void) {
 // A player above the floor is not enough: the viewport itself is already bottom-aligned.
 ds_reset_camera();for(unsigned t=0;t<=1000;t+=20)update(t,1,1,1);
 if(ds_camera_offset()!=-18)return 1;
 // Move the normal view upward, then look down only through the remaining 18 pixels.
 ds_reset_camera();ds_update_camera(20,34,0,1,1,0);update(0,1,1,1);
 update(399,1,1,1);if(ds_camera_offset()!=0)return 2;
 for(unsigned t=400;t<=800;t+=20)update(t,1,1,1);
 if(ds_camera_offset()!=-18)return 3;
 update(900,1,1,0);if(ds_camera_offset()!=-18)return 4;
 for(unsigned t=1000;t<=1400;t+=20)update(t,0,1,1);
 if(ds_camera_offset()!=0)return 5;
 ds_reset_camera();ds_update_camera(20,34,0,1,1,0);
 for(unsigned t=0;t<=1000;t+=20)update(t,1,0,1);
 if(ds_camera_offset()!=0)return 6;
 ds_reset_camera();
 for(unsigned t=0;t<=1000;t+=20)ds_update_camera(30,44,1,1,1,t);
 if(ds_camera_offset()!=-18)return 7;
 ds_reset_camera();if(ds_camera_offset()!=-18)return 10;
 for(int feet=182;feet<=210;feet+=14) {
  ds_reset_camera();
  for(unsigned t=0;t<=1000;t+=20)ds_update_camera(feet-14,feet,1,1,1,t);
  if(ds_camera_offset()!=-18)return 11;
 }
 // Changing the normal view while peeking must not carry an old offset past the bottom.
 ds_reset_camera();ds_update_camera(20,34,0,1,1,0);
 for(unsigned t=0;t<=1000;t+=20)update(t,1,1,1);
 ds_update_camera(180,194,1,1,1,1020);if(ds_camera_offset()!=-18)return 12;
 ds_presented_frame(0);
 for(unsigned i=1;i<=60;i++)ds_presented_frame(i*1000/60);
 if(ds_measured_fps()!=60)return 8;
 for(unsigned i=1;i<=20;i++)ds_presented_frame(1000+i*50);
 if(ds_measured_fps()!=20)return 9;
 return 0;
}
''')
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-gcc'+('.exe' if os.name=='nt' else ''))
elf=out/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu99','-nostdlib',
 '-I'+str(root/'arm9/src'),'-Wl,-Ttext=0x10000,-e,run_regression',
 str(root/'arm9/src/ds_camera.c'),str(root/'arm9/src/ds_metrics.c'),str(out/'runner.c'),'-lgcc','-o',str(elf)],check=True)
raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0]
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42)
uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
for i in range(phnum):
 typ,off,va,pa,size,memsize,flags,align=struct.unpack_from('<8I',raw,phoff+i*phsize)
 if typ==1 and size:uc.mem_write(va,raw[off:off+size])
uc.reg_write(UC_ARM_REG_SP,0x2000fff0);uc.reg_write(UC_ARM_REG_LR,0x80001)
uc.emu_start(entry|1,0x80000,count=1000000)
result={'result':uc.reg_read(UC_ARM_REG_R0)}
assert result['result']==0,result
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
