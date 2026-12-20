"""Test save setup with real SDK device structures and simulated mount layouts."""
from pathlib import Path
import json,os,struct,subprocess
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1]
out=root/'build-test-storage';out.mkdir(exist_ok=True)
(out/'runner.c').write_text(r'''
#include "ds_runtime.h"
#include <sys/iosupport.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdarg.h>
#include <string.h>
static int error_value,mode,calls,invalid_call;
int* __errno(void){return &error_value;}
void* memset(void* d,int value,size_t n){volatile unsigned char* p=d;while(n--)*p++=value;return d;}
size_t strlen(const char* s){size_t n=0;while(s[n])n++;return n;}
char* strchr(const char* s,int c){do{if(*s==c)return (char*)s;}while(*s++);return 0;}
int strcmp(const char* a,const char* b){while(*a && *a==*b){a++;b++;}return (unsigned char)*a-(unsigned char)*b;}
int snprintf(char* out,size_t n,const char* format,...){va_list ap;va_start(ap,format);int i=0;while(*format){if(format[0]=='%' && format[1]=='s'){const char* p=va_arg(ap,const char*);while(*p){if(i+1<(int)n)out[i]=*p;i++;p++;}format+=2;}else{if(i+1<(int)n)out[i]=*format;i++;format++;}}if(n)out[i<(int)n?i:(int)n-1]=0;va_end(ap);return i;}
static devoptab_t writable,readonly;
const devoptab_t* devoptab_list[STD_MAX];
static const devoptab_t* current;
const devoptab_t* GetDeviceOpTab(const char* path){
 if(!strcmp(path,"."))return current;
 for(int i=3;i<STD_MAX;i++) {
  const devoptab_t* d=devoptab_list[i];if(!d || !d->name)continue;
  int j=0;while(d->name[j] && path[j]==d->name[j])j++;
  if(!d->name[j] && path[j]==':')return d;
 }
 return 0;
}
int mkdir(const char* path,mode_t permissions){
 calls++;const devoptab_t* d=GetDeviceOpTab(path);
 if(!d || !d->mkdir_r){invalid_call=1;return -1;}
 if(mode==1){error_value=EEXIST;return -1;}
 if(mode==2){error_value=EROFS;return -1;}
 if(mode==3){error_value=EEXIST;return -1;}
 return 0;
}
int stat(const char* path,struct stat* result){result->st_mode=mode==3?S_IFREG:S_IFDIR;return 0;}
static void setup(const char* name){
 memset(devoptab_list,0,sizeof(devoptab_list));memset(&writable,0,sizeof(writable));memset(&readonly,0,sizeof(readonly));
 writable.name=name;writable.mkdir_r=(void*)1;writable.open_r=(void*)1;writable.write_r=(void*)1;writable.stat_r=(void*)1;
 readonly.name="nitro";devoptab_list[3]=&writable;devoptab_list[4]=&readonly;current=&writable;mode=calls=invalid_call=0;
}
int run_regression(void){
 setup("sd");const char* home=ds_find_save_home(1);
 if(!home || strcmp(home,"sd:/data") || !ds_prepare_save_directories(home) || calls!=4 || invalid_call)return 1;
 setup("fat");home=ds_find_save_home(1);
 if(!home || strcmp(home,"fat:/data") || !ds_prepare_save_directories(home) || invalid_call)return 2;
 setup("sd");current=&readonly;home=ds_find_save_home(1);
 if(!home || strcmp(home,"sd:/data"))return 3;
 setup("flashcard");home=ds_find_save_home(1);if(!home || strcmp(home,"flashcard:/data"))return 4;
 setup("sd");if(ds_find_save_home(0) || ds_prepare_save_directories(0) || calls)return 5;
 setup("sd");home=ds_find_save_home(1);mode=1;if(!ds_prepare_save_directories(home) || calls!=4)return 6;
 setup("sd");home=ds_find_save_home(1);mode=2;if(ds_prepare_save_directories(home) || calls!=1)return 7;
 setup("sd");home=ds_find_save_home(1);devoptab_list[3]=0;if(ds_prepare_save_directories(home) || calls)return 8;
 setup("sd");home=ds_find_save_home(1);mode=3;if(ds_prepare_save_directories(home))return 9;
 setup("sd");writable.mkdir_r=0;if(ds_find_save_home(1) || calls)return 10;
 return 0;
}
''')
sdk=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gcc=sdk/('devkitARM/bin/arm-none-eabi-gcc'+('.exe' if os.name=='nt' else ''))
elf=out/'regression.elf'
subprocess.run([str(gcc),'-Os','-mthumb','-march=armv5te','-std=gnu99','-fno-builtin','-nostdlib',
 '-I'+str(root/'arm9/src'),'-Wl,-Ttext=0x10000,-e,run_regression',
 str(root/'arm9/src/ds_storage.c'),str(out/'runner.c'),'-lgcc','-o',str(elf)],check=True)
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
