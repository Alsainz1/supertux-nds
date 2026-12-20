from pathlib import Path
import subprocess,struct,json
from unicorn import Uc,UcError,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-musicref';d.mkdir(exist_ok=True)
source=(root/'arm9/src/musicref.cpp').read_text()
(d/'musicref.h').write_text('''class MusicManager {
public:
 struct MusicResource { MusicManager* manager; int module_id; bool stream; int refcount; };
 int releases; MusicResource* last;
 void free_music(MusicResource* r) { ++releases; last=r; }
};
class MusicRef {
 MusicManager::MusicResource* music;
public:
 MusicRef(); MusicRef(MusicManager::MusicResource*);
 MusicRef(const MusicRef&); ~MusicRef();
 MusicRef& operator=(const MusicRef&);
};
''')
(d/'runner.cpp').write_text('''#include "musicref.h"
extern "C" void* memset(void* dst,int v,unsigned n) { volatile unsigned char* p=(volatile unsigned char*)dst; while(n--) *p++=(unsigned char)v; return dst; }
extern "C" int run_regression() {
 MusicManager a={0,0}, b={0,0};
 MusicManager::MusicResource ra={&a,0,false,0}, rb={&b,1,false,0};
 {
  MusicRef first(&ra), empty;
  first=empty; // Exact credits cleanup: release the last song through a null replacement.
  if(ra.refcount!=0 || a.releases!=1 || a.last!=&ra) return 1;
  first=empty;
  if(a.releases!=1) return 2;
 }
 {
  MusicRef first(&ra), second(&rb);
  first=second; // Old and new resources belong to different managers.
  if(ra.refcount!=0 || a.releases!=2 || a.last!=&ra) return 3;
  if(rb.refcount!=2 || b.releases!=0) return 4;
  first=first; // Self-assignment preserves the reference count.
  if(rb.refcount!=2 || b.releases!=0) return 5;
  first=second; // Assignment of another reference to the same resource.
  if(rb.refcount!=2 || b.releases!=0) return 6;
  { MusicRef copy(first); if(rb.refcount!=3)return 7; }
  if(rb.refcount!=2)return 8;
 }
 if(rb.refcount!=0 || b.releases!=1 || b.last!=&rb)return 9;
 return 0;
}
''')
import os
dkp=Path(os.environ.get('SUPERTUX_DEVKITPRO','C:/devkitPro' if os.name=='nt' else '/opt/devkitpro'))
gpp=str(dkp/('devkitARM/bin/arm-none-eabi-g++'+('.exe' if os.name=='nt' else '')));results={}
for variant,code in [('before',source.replace('oldres->manager->free_music(oldres);','music->manager->free_music(music);')),('after',source)]:
 impl=d/(variant+'.cpp');impl.write_text(code);elf=d/(variant+'.elf')
 cmd=[gpp,'-Os','-mthumb','-march=armv5te','-ffunction-sections','-fdata-sections','-fno-exceptions','-fno-rtti','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-nostdlib','-Wl,-Ttext=0x10000,-e,run_regression,--gc-sections',str(impl),str(d/'runner.cpp'),'-o',str(elf)]
 subprocess.run(cmd,check=True)
 raw=elf.read_bytes();entry=struct.unpack_from('<I',raw,24)[0];phoff=struct.unpack_from('<I',raw,28)[0];phentsize,phnum=struct.unpack_from('<HH',raw,42)
 uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB);uc.mem_map(0x10000,0x40000);uc.mem_map(0x80000,0x1000);uc.mem_map(0x20000000,0x10000)
 for i in range(phnum):
  typ,off,va,pa,sz,ms,flags,align=struct.unpack_from('<8I',raw,phoff+i*phentsize)
  if typ==1 and sz:uc.mem_write(va,raw[off:off+sz])
 uc.reg_write(UC_ARM_REG_SP,0x2000fff0);uc.reg_write(UC_ARM_REG_LR,0x80001)
 try:
  uc.emu_start(entry|1,0x80000,count=100000)
  results[variant]={'result':uc.reg_read(UC_ARM_REG_R0)}
 except UcError as error:results[variant]={'exception':str(error)}
assert 'exception' in results['before'],results
assert results['after']=={'result':0},results
(d/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

