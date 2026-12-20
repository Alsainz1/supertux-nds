"""Check fresh map entry presses using the actual WorldMap input function."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-map-input';d.mkdir(exist_ok=True)
source=(root/'arm9/src/worldmap.cpp').read_text();a=source.index('void\nWorldMap::get_input()');b=source.index('\nPoint\n',a+10);method=source[a:b]
prefix=r'''typedef unsigned u32;
enum {KEY_A=1,KEY_LEFT=2,KEY_RIGHT=4,KEY_UP=8,KEY_DOWN=16,KEY_START=32};
enum {D_NONE,D_WEST,D_EAST,D_NORTH,D_SOUTH};
static unsigned held,down,pauses;
void scanKeys(){}unsigned keysHeld(){return held;}unsigned keysDown(){return down;}
class Menu{public:static Menu* current(){return 0;}void event(){}};
class WorldMap{public:bool enter_level;int input_direction;void get_input();void on_escape_press(){++pauses;}};
'''
runner=r'''extern "C" int run_regression(){
 WorldMap map;held=KEY_A;down=0;map.get_input();if(map.enter_level)return 1;
 down=KEY_A;map.get_input();if(!map.enter_level)return 2;
 down=0;map.get_input();if(map.enter_level)return 3;
 held=0;down=KEY_START;map.get_input();if(pauses!=1)return 4;
 held=KEY_LEFT;down=0;map.get_input();if(map.input_direction!=D_WEST || map.enter_level)return 5;
 return 0;
}
'''
(d/'runner.cpp').write_text(prefix+method+runner)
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
