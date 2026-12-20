"""Exercise the production jump handler: coyote time, buffering and no extra jumps."""
from pathlib import Path
import subprocess,struct,json,os
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
root=Path(__file__).resolve().parents[1];d=root/'build-test-jump';d.mkdir(exist_ok=True)
source=(root/'arm9/src/player.cpp').read_text()
a=source.index('void\nPlayer::handle_vertical_input()');b=source.index('void\nPlayer::handle_input()',a)
method=source[a:b]
a=source.index('void\nPlayer::jump_of_badguy(');b=source.index('void\nPlayer::grabdistros()',a)
bounce=source[a:b]
header=r'''
#define UP 0
#define DOWN 1
#define SMALL 0
#define MAX_WALK_XM 2.3
#define SND_JUMP 0
#define SND_BIGJUMP 1
#define SOUND_CENTER_SPEAKER 0
#define fabs(x) ((x)<0?-(x):(x))
static unsigned clock_ms;static int sounds[2]={10,11},sound_calls;
unsigned st_get_ticks(){return clock_ms;}
void play_sound(int,int){++sound_calls;}
struct Physic{float vx,vy;float get_velocity_x(){return vx;}float get_velocity_y(){return vy;}void set_velocity_y(float v){vy=v;}};
struct BadGuy{struct{float y;}base;};
class Player{public:
 struct{int up,old_up;}input;struct{float y,height;}base;Physic physic;
 bool jumping,can_jump,jump_ground_valid,jump_press_pending,grounded;int size;
 unsigned jump_last_grounded,jump_last_pressed;
 bool on_ground(){return grounded;}
 void handle_vertical_input();void jump_of_badguy(BadGuy*);
};
static void reset(Player& p){p.input.up=p.input.old_up=UP;p.base.y=100;p.base.height=32;p.physic.vx=p.physic.vy=0;p.jumping=false;p.can_jump=true;p.jump_ground_valid=p.jump_press_pending=false;p.grounded=false;p.size=SMALL;p.jump_last_grounded=p.jump_last_pressed=0;clock_ms=0;sound_calls=0;}
static void step(Player& p,unsigned t,int button,bool ground){clock_ms=t;p.input.up=button;p.grounded=ground;p.handle_vertical_input();}
'''
runner=r'''
extern "C" int run_regression(){
 Player p;reset(p);step(p,0,UP,true);step(p,75,DOWN,false);
 if(sound_calls!=1 || p.physic.vy<5.19 || p.physic.vy>5.21)return 1;
 step(p,160,UP,false);step(p,170,DOWN,false);if(sound_calls!=1)return 2;
 reset(p);step(p,0,UP,true);step(p,76,DOWN,false);if(sound_calls)return 3;
 reset(p);step(p,100,DOWN,false);step(p,133,UP,false);p.physic.vy=-2;step(p,200,UP,true);
 if(sound_calls!=1 || p.physic.vy<5)return 4;
 step(p,233,UP,false);if(p.physic.vy!=0)return 5;
 reset(p);step(p,100,DOWN,false);step(p,133,UP,false);step(p,221,UP,true);if(sound_calls)return 6;
 reset(p);step(p,0,DOWN,true);step(p,33,DOWN,false);p.physic.vy=0;step(p,600,DOWN,true);
 if(sound_calls!=1)return 7;
 step(p,633,UP,true);step(p,666,DOWN,true);if(sound_calls!=2)return 8;
 reset(p);p.physic.vx=3;step(p,0,DOWN,true);if(p.physic.vy<5.79 || p.physic.vy>5.81)return 9;
 reset(p);step(p,1000,UP,true);step(p,1075,DOWN,false);if(sound_calls!=1)return 10;
 reset(p);step(p,0,UP,true);BadGuy enemy;enemy.base.y=100;p.jump_of_badguy(&enemy);step(p,30,DOWN,false);
 if(sound_calls || p.jump_ground_valid || p.physic.vy!=2)return 11;
 return 0;
}
'''
(d/'runner.cpp').write_text(header+method+bounce+runner)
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
