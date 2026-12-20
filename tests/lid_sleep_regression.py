"""Test the production lid hook and sleep-excluding clock with simulated hardware."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-lid';d.mkdir(exist_ok=True)
source=(root/'arm9/src/ds_lid.cpp').read_text();source=source[source.index('static unsigned suspended_ms;'):]
prefix=r'''#define KEY_LID 4096
static unsigned raw_time=1000,keys,sleeps,scans,stage,error;
extern "C" void ds_handle_lid(void);
unsigned SDL_GetTicks(){return raw_time;}
unsigned keysCurrent(){return keys;}
void scanKeys(){scans++;}
void pmSetSleepAllowed(bool allowed){if(!allowed || stage!=1)error=1;}
void pmEnterSleep(){if(stage!=1)error=2;stage=2;raw_time+=60000;sleeps++;keys=0;}
extern "C" void ds_music_lid_suspend(int suspended){if(suspended){if(stage)error=3;stage=1;ds_handle_lid();}else{if(stage!=2)error=4;stage=0;}}
'''
runner=r'''extern "C" int run_regression(){
 if(ds_game_ticks()!=1000)return 1;
 ds_handle_lid();if(sleeps)return 2;
 keys=KEY_LID;ds_handle_lid();if(error || sleeps!=1 || scans!=1 || ds_game_ticks()!=1000)return 3;
 raw_time+=33;if(ds_game_ticks()!=1033)return 4;
 keys=KEY_LID;ds_handle_lid();if(error || sleeps!=2 || ds_game_ticks()!=1033)return 5;
 raw_time=0xfffffff0u;unsigned before=ds_game_ticks();keys=KEY_LID;ds_handle_lid();if(ds_game_ticks()!=before)return 6;
 return 0;
}
'''
(d/'runner.cpp').write_text(prefix+source+runner)
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-g++'+('.exe' if os.name=='nt' else ''))
elf=d/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu++98','-fno-exceptions','-fno-rtti','-nostdlib',
 '-I'+str(root/'arm9/src'),'-Wl,-Ttext=0x10000,-e,run_regression',
 str(d/'runner.cpp'),'-lgcc','-o',str(elf)],check=True)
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
(d/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
