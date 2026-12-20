"""Test the production title playback sampler against the complete recording."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-title';out.mkdir(exist_ok=True)
raw=(root/'data/title-demo.bin').read_bytes();magic,count,step,_=struct.unpack('<8sIHH',raw[:16]);assert magic==b'STDEMO01' and len(raw)==16+count*8
source=(root/'arm9/src/ds_title_demo.c').read_text();source=source[source.index('typedef struct'):]
prefix='''#include <stddef.h>
+typedef struct{unsigned position;}FILE;
+static FILE rom;static unsigned char storage[160000];
+void ds_set_stage(const char* a,const char* b){}
+void ds_panic(const char* a,const char* b){for(;;);}
+void ds_out_of_memory(void){for(;;);}
+void* malloc(size_t n){return storage;}
+int memcmp(const void* a,const void* b,size_t n){const unsigned char* x=a;const unsigned char* y=b;while(n--){if(*x!=*y)return *x-*y;x++;y++;}return 0;}
+'''.replace('\n+','\n')
prefix+='static const unsigned char recording[]={'+','.join(map(str,raw))+'};\n'
prefix+='''FILE* fopen(const char* path,const char* mode){rom.position=0;return &rom;}
+size_t fread(void* target,size_t size,size_t count,FILE* f){unsigned available=(sizeof(recording)-f->position)/size;if(count>available)count=available;unsigned char* out=target;for(unsigned n=0;n<size*count;n++)out[n]=recording[f->position++];return count;}
+int fclose(FILE* file){return 0;}
+'''.replace('\n+','\n')
runner='''int run_regression(void){
+ int pose[4];ds_reset_title_demo();ds_sample_title_demo(100,pose);
+ if(pose[0]!=400 || pose[1]!=1408)return 1;
+ ds_sample_title_demo(119,pose);if(pose[0]!=400)return 2;
+ ds_sample_title_demo(120,pose);if(pose[0]<=400)return 3;
+ ds_sample_title_demo(100+count*step_ms,pose);if(pose[0]!=400)return 4;
+ ds_reset_title_demo();ds_sample_title_demo(123456,pose);if(pose[0]!=400)return 5;
+ unsigned last=0;
+ int prior_vy=0;unsigned events=0;
 for(unsigned i=0;i<count;i++){
  ds_sample_title_demo(123456+i*step_ms,pose);if(pose[0]<last)return 6;last=pose[0];
  int event=ds_title_demo_jump_event();if(event!=(pose[3]<0 && prior_vy>=0))return 7;
  if(ds_title_demo_jump_event())return 8;
  events+=event;prior_vy=pose[3];
 }
 if(!events)return 9;
+ return 0;
+}
+'''.replace('\n+','\n')
(out/'runner.c').write_text(prefix+source+runner)
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-gcc'+('.exe' if os.name=='nt' else ''))
elf=out/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu99','-fno-builtin','-nostdlib',
 '-I'+str(root/'arm9/src'),'-Wl,-Ttext=0x10000,-e,run_regression',
 str(out/'runner.c'),'-lgcc','-o',str(elf)],check=True)
raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0]
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42)
uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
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
