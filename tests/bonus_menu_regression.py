"""Run the bounded menu-name reader against shipped bonus/level headers."""
from pathlib import Path
import json,os,struct,subprocess,re
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-bonus';out.mkdir(exist_ok=True)
source=(root/'arm9/src/ds_menu_title.c').read_text();source=source[source.index('int ds_read_menu_title('):]
fixtures=[]
for file in sorted((root/'data/levels').rglob('*')):
 if file.suffix not in ('.stl','.stwm'):continue
 text=file.read_text(errors='replace');match=re.search(r'\(name\s+"((?:\\.|[^"\\])*)"',text)
 if match and match.end()<1024:fixtures.append((text[:match.end()]+')\n',match[1]))
assert fixtures
prefix=r'''#include <stddef.h>
#define EOF (-1)
typedef struct{const char* text;unsigned position;}FILE;
static FILE input;static int absent,reads;
FILE* fopen(const char* path,const char* mode){input.position=0;reads=0;return absent?0:&input;}
int fclose(FILE* f){return 0;}
int fgetc(FILE* f){reads++;return f->text[f->position]?(unsigned char)f->text[f->position++]:EOF;}
int ungetc(int c,FILE* f){if(f->position)--f->position;return c;}
int isspace(int c){return c==' ' || c=='\n' || c=='\r' || c=='\t';}
int strcmp(const char* a,const char* b){while(*a && *a==*b){a++;b++;}return (unsigned char)*a-(unsigned char)*b;}
'''
prefix+='static const char* texts[]={'+','.join(json.dumps(x[0],ensure_ascii=True) for x in fixtures)+'};\n'
prefix+='static const char* names[]={'+','.join(json.dumps(x[1],ensure_ascii=True) for x in fixtures)+'};\n'
runner=r'''int run_regression(void){
 char output[256];
 for(unsigned i=0;i<sizeof(texts)/sizeof(texts[0]);i++) {
  input.text=texts[i];if(!ds_read_menu_title("x",output,sizeof(output)) || strcmp(output,names[i]) || reads>1024)return 1;
 }
 input.text="(name \"Too long\")";
 if(ds_read_menu_title("x",output,2))return 2;
 input.text="; (name \"wrong\")\n(properties (name \"Correct\"))";
 if(!ds_read_menu_title("x",output,sizeof(output)) || strcmp(output,"Correct"))return 3;
 input.text="(properties (name \"Unfinished";if(ds_read_menu_title("x",output,sizeof(output)))return 4;
 absent=1;if(ds_read_menu_title("x",output,sizeof(output)))return 5;
 return 0;
}
'''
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
