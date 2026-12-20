"""Run the actual wrapping function against intro/credits and narrow columns."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-text-wrap';out.mkdir(exist_ok=True)
source=(root/'arm9/src/ds_text_wrap.c').read_text();source=source[source.index('int ds_wrap_text_next('):]
fixtures=[]
for file in [root/'data/CREDITS',root/'data/intro.txt']:
 for line in file.read_text().splitlines():
  if line[:1] in (' ','\t','-'):line=line[1:]
  fixtures.append(line)
fixtures+=['AReallyLongWordWithoutAnySpaces0123456789','word     word','  trailing spaces  ','']
prefix=r'''#include <stddef.h>
+size_t strlen(const char* s){size_t n=0;while(s[n])n++;return n;}
+void* memcpy(void* d,const void* s,size_t n){unsigned char* a=d;const unsigned char* b=s;while(n--)*a++=*b++;return d;}
+'''.replace('\n+','\n')
prefix+='static const char* texts[]={'+','.join(json.dumps(x) for x in fixtures)+'};\n'
runner=r'''int run_regression(void){
+ for(unsigned i=0;i<sizeof(texts)/sizeof(texts[0]);i++)for(unsigned columns=11;columns<=29;columns+=9) {
+  unsigned offset=0,read=0,old=0;char line[32];
+  while(ds_wrap_text_next(texts[i],columns,&offset,line,sizeof(line))) {
+   if(strlen(line)>columns || offset<=old)return 1;old=offset;
+   for(unsigned j=0;line[j];j++) {
+    if(line[j]==' ' || line[j]=='\t')continue;
+    while(texts[i][read]==' ' || texts[i][read]=='\t')read++;
+    if(line[j]!=texts[i][read++])return 2;
+   }
+  }
+  while(texts[i][read]==' ' || texts[i][read]=='\t')read++;
+  if(texts[i][read])return 3;
+ }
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
