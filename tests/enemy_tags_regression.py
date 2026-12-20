"""Check every runtime enemy tag, including direct bomb and old aliases."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-enemy-tags';d.mkdir(exist_ok=True)
s=(root/'arm9/src/badguy.cpp').read_text();a=s.index('BadGuyKind  badguykind_from_string(');b=s.index('BadGuy::BadGuy(',a)
h=(root/'arm9/src/badguy.h').read_text();i=h.index('enum BadGuyKind');j=h.index(';',i)+1
prefix=r'''namespace std {struct string{const char* s;string(const char* p):s(p){}const char* c_str()const{return s;}bool operator==(const char* p)const{const char* q=s;while(*q && *q==*p){q++;p++;}return *q==*p;}};}
extern "C" int printf(const char*,...){return 0;}
'''
runner=r'''extern "C" int run_regression(){
 const char* names[]={"mriceblock","jumpy","mrbomb","bomb","stalactite","flame","fish","bouncingsnowball","flyingsnowball","spiky","snowball"};
 for(int i=0;i<NUM_BadGuyKinds;i++)if(badguykind_from_string(names[i])!=i || !(badguykind_to_string((BadGuyKind)i)==names[i]))return i+1;
 if(badguykind_from_string("money")!=BAD_JUMPY || badguykind_from_string("laptop")!=BAD_MRICEBLOCK || badguykind_from_string("bsod")!=BAD_SNOWBALL)return 20;
 return 0;
}
'''
(d/'runner.cpp').write_text(prefix+h[i:j]+s[a:b]+runner)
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
