/* DS diagnostics use fixed storage, including on an allocation failure. */
#include <nds.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ds_runtime.h"
static char phase_text[96]="Starting";
static char detail_text[160]="";
static volatile int panicking=0;
void ds_set_stage(const char* phase,const char* detail) {
 snprintf(phase_text,sizeof(phase_text),"%s",phase?phase:"");
 snprintf(detail_text,sizeof(detail_text),"%s",detail?detail:"");
}
void ds_panic(const char* reason,const char* detail) {
 if(!panicking) {
  panicking=1;
  consoleDemoInit(); consoleClear();
  iprintf("SuperTux DS v21 stopped\n\n%s\n%s\n\nStage: %s\n%s\n\nPlease report this screen.\n",reason?reason:"Error",detail?detail:"",phase_text,detail_text);
 }
 for(;;) swiWaitForVBlank();
}
static void ds_exception(ExcptContext* ctx,unsigned flags) {
 char text[96];
 snprintf(text,sizeof(text),"PC %08lX LR %08lX\nSP %08lX flags %u",(unsigned long)ctx->r[15],(unsigned long)ctx->r[14],(unsigned long)ctx->r[13],flags);
 ds_panic("CPU exception",text);
}
void ds_install_exception_handler(void) { setExceptionHandler(ds_exception); }
void abort(void) { ds_panic("Allocation failure or abort",""); }
void __assert_func(const char* file,int line,const char* func,const char* expr) {
 char text[160];
 const char* name=file?file:"";
 const char* slash=strrchr(name,'/'); if(slash)name=slash+1;
 slash=strrchr(name,'\\'); if(slash)name=slash+1;
 snprintf(text,sizeof(text),"%s:%d\n%s\n%s",name,line,func?func:"",expr?expr:"");
 ds_panic("Assertion failed",text);
}

void ds_out_of_memory(void) { ds_panic("Out of memory","Not enough free DS RAM."); }

/* This is a render translation only; physics remains in the original world. */
int ds_world_y_offset=0;
int ds_level_view_active=0;
static int bottom_background_active=0;
static int hud_font_ready=0,hud_valid=0;
static int hud_score,hud_time,hud_coins,hud_lives;
static void load_game_hud_font(void);
/* The legacy console must never write into the HUD's tile map or font. */
static PrintConsole quiet_console;
static unsigned short quiet_map[32*32];
static bool discard_console_char(void* con,char c){(void)con;(void)c;return true;}
static void isolate_console(void) {
 quiet_console=*consoleGetDefault();
 quiet_console.fontBgMap=quiet_map;
 quiet_console.PrintChar=discard_console_char;
 quiet_console.consoleInitialised=true;
 consoleSelect(&quiet_console);
}
void ds_set_bottom_background(const unsigned short* pixels,int w,int h,int pitch,unsigned short top,unsigned short bottom) {
 // The font uses the first 32 KB. Visible bitmap rows occupy 32..128 KB.
 vramSetBankC(VRAM_C_SUB_BG);
 videoSetModeSub(MODE_5_2D);
 if(!bottom_background_active) {
  isolate_console();
  load_game_hud_font();
 }
 int bg=bgInitSub(3,BgType_Bmp16,BgSize_B16_256x256,2,0);
 bgHide(bg);
 bgSetPriority(bg,3); bgSetPriority(4,0);
 bgSetScale(bg,256,256); bgSetScroll(bg,0,0); bgUpdate();
 volatile unsigned short* dest=(volatile unsigned short*)bgGetGfxPtr(bg);
 int x,y;
 for(y=0;y<192;y++) {
  unsigned short color;
  int r=((top&31)*(191-y)+(bottom&31)*y)/191;
  int g=(((top>>5)&31)*(191-y)+((bottom>>5)&31)*y)/191;
  int b=(((top>>10)&31)*(191-y)+((bottom>>10)&31)*y)/191;
  color=RGB15(r,g,b);
  const unsigned short* row=pixels && w>0 && h>0 ? (const unsigned short*)((const unsigned char*)pixels+(y%h)*pitch):NULL;
  for(x=0;x<256;x++) dest[y*256+x]=(row?row[x%w]:color)|0x8000;
 }
 bgShow(bg);bgShow(4);
 bottom_background_active=1;
 hud_valid=0;
}
void ds_clear_bottom_background(void) {
 if(!bottom_background_active)return;
 consoleDemoInit();
 setBackdropColorSub(RGB15(4,9,15));
 bottom_background_active=0;
 hud_font_ready=0;hud_valid=0;
}

static void load_game_hud_font(void) {
 const char* path="nitro:/data/images/status/ds-game-hud.bin";
 FILE* f=fopen(path,"rb");unsigned char h[16];
 if(!f)ds_panic("HUD font missing",path);
 if(fread(h,1,16,f)!=16 || memcmp(h,"STHUD001",8))ds_panic("Invalid HUD font",path);
 unsigned bytes=h[8]|(h[9]<<8)|(h[10]<<16)|(h[11]<<24);
 unsigned colors=h[12]|(h[13]<<8);
 if(bytes!=24832 || colors>256)ds_panic("Invalid HUD font size",path);
 int i;
 for(i=0;i<256;i++) BG_PALETTE_SUB[i]=0;
 for(i=0;i<(int)colors;i++) {
  unsigned char c[2];if(fread(c,1,2,f)!=2)ds_panic("Truncated HUD palette",path);
  BG_PALETTE_SUB[i]=c[0]|(c[1]<<8);
 }
 volatile unsigned short* dest=(volatile unsigned short*)0x06200000;
 unsigned short buffer[256];
 while(bytes) {
  unsigned take=bytes>sizeof(buffer)?sizeof(buffer):bytes;
  if(fread(buffer,1,take,f)!=take)ds_panic("Truncated HUD font",path);
  for(i=0;i<(int)(take/2);i++)*dest++=buffer[i];
  bytes-=take;
 }
 fclose(f);
 volatile unsigned short* map=(volatile unsigned short*)(0x06200000+15*2048);
 for(i=0;i<1024;i++)map[i]=0;
 bgInitSub(0,BgType_Text8bpp,BgSize_T_256x256,15,0);
 hud_font_ready=1;
}
static void hud_text(int x,int y,const char* text,int gold,int width) {
 volatile unsigned short* map=(volatile unsigned short*)(0x06200000+15*2048);
 int i,len=strlen(text);
 for(i=0;i<width;i++) {
  int c=i<len?(unsigned char)text[i]:' ';
  if(c<32 || c>127)c=' ';
  int tile=(gold?192:0)+(c-32)*2;
  map[y*32+x+i]=tile;map[(y+1)*32+x+i]=tile+1;
 }
}
void ds_draw_game_hud(int score,int time,int coins,int lives) {
 if(!bottom_background_active || !hud_font_ready)return;
 if(time<0 && time!=DS_HUD_NO_TIMER)time=0;
 if(hud_valid && score==hud_score && time==hud_time && coins==hud_coins && lives==hud_lives)return;
 char value[24];
 if(!hud_valid) {
  volatile unsigned short* map=(volatile unsigned short*)(0x06200000+15*2048);
  int i;for(i=0;i<1024;i++)map[i]=0;
  hud_text(1,0,"SCORE",0,5);hud_text(20,0,"TIME",0,4);
  hud_text(1,5,"COINS",0,5);hud_text(20,5,"LIVES",0,5);
 }
 if(!hud_valid || score!=hud_score){snprintf(value,sizeof(value),"%d",score);hud_text(1,2,value,1,16);}
 if(!hud_valid || time!=hud_time){
  if(time==DS_HUD_NO_TIMER)hud_text(20,2,"--",1,10);
  else {snprintf(value,sizeof(value),"%d",time);hud_text(20,2,value,1,10);}
 }
 if(!hud_valid || coins!=hud_coins){snprintf(value,sizeof(value),"%d",coins);hud_text(1,7,value,1,16);}
 if(!hud_valid || lives!=hud_lives){
  hud_text(20,7,"",1,10);
  volatile unsigned short* map=(volatile unsigned short*)(0x06200000+15*2048);
  int icons=lives<5?lives:1,first=lives<5?20:24;
  if(lives>=5){snprintf(value,sizeof(value),"%dx",lives);hud_text(20,7,value,1,4);}
  int i;for(i=0;i<icons;i++) {
   int x=first+i*2;
   map[7*32+x]=384;map[7*32+x+1]=385;
   map[8*32+x]=386;map[8*32+x+1]=387;
  }
 }
 hud_score=score;hud_time=time;hud_coins=coins;hud_lives=lives;hud_valid=1;
}
void ds_draw_level_note(const char* title,const char* line1,const char* line2) {
 if(!bottom_background_active || !hud_font_ready)return;
 hud_text(1,12,title,0,30);
 hud_text(1,15,line1,1,30);
 hud_text(1,18,line2,0,30);
}
