"""Verify music/stream suspend state and preservation of an existing mute."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-lid-audio';d.mkdir(exist_ok=True)
s=(root/'arm9/src/music_manager.cpp').read_text();a=s.index('extern "C" void ds_music_lid_suspend(');b=s.index('extern "C" void ds_music_update()',a)
prefix=r'''static bool module_paused,lid_module_resume,lid_stream_was_paused,stream_active,stream_paused;
static int active_module=-1,pauses,resumes;
void mmPause(){pauses++;}void mmResume(){resumes++;}
'''
runner=r'''extern "C" int run_regression(){
 active_module=1;ds_music_lid_suspend(1);if(pauses!=1 || !module_paused)return 1;
 ds_music_lid_suspend(0);if(resumes!=1 || module_paused)return 2;
 module_paused=true;ds_music_lid_suspend(1);ds_music_lid_suspend(0);if(resumes!=1 || !module_paused)return 3;
 active_module=-1;stream_active=true;stream_paused=false;
 ds_music_lid_suspend(1);if(!stream_paused)return 4;
 ds_music_lid_suspend(0);if(stream_paused)return 5;
 stream_paused=true;ds_music_lid_suspend(1);ds_music_lid_suspend(0);if(!stream_paused)return 6;
 return 0;
}
'''
(d/'runner.cpp').write_text(prefix+s[a:b]+runner)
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
