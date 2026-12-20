#include "ds_runtime.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct {unsigned short x,y;short vx,vy;} DemoPose;
static DemoPose* poses;
static unsigned count,step_ms,start_tick;
static int started,jump_event;
static unsigned last_frame,last_tick;
void ds_reset_title_demo(void){started=0;jump_event=0;}
int ds_title_demo_jump_event(void){int event=jump_event;jump_event=0;return event;}
void ds_sample_title_demo(unsigned now,int pose[4]) {
 if(!poses) {
  const char* path="nitro:/data/title-demo.bin";
  ds_set_stage("Loading title playback",path);
  FILE* file=fopen(path,"rb");unsigned char h[16];
  if(!file || fread(h,1,16,file)!=16 || memcmp(h,"STDEMO01",8))ds_panic("Invalid title recording",path);
  count=h[8]|h[9]<<8|h[10]<<16|h[11]<<24;step_ms=h[12]|h[13]<<8;
  if(!count || count>20000 || !step_ms || step_ms>100)ds_panic("Invalid title timing",path);
  poses=malloc(count*sizeof(DemoPose));if(!poses)ds_out_of_memory();
  if(fread(poses,sizeof(DemoPose),count,file)!=count)ds_panic("Truncated title recording",path);
  fclose(file);
 }
 jump_event=0;
 if(!started){start_tick=now;last_tick=now;last_frame=0;started=1;}
 unsigned frame=((now-start_tick)/step_ms)%count;
 if(now-last_tick<=100) {
  unsigned i=last_frame;
  while(i!=frame) {
   unsigned next=(i+1)%count;
   if(poses[next].vy<0 && poses[i].vy>=0)jump_event=1;
   i=next;
  }
 }
 last_frame=frame;last_tick=now;
 const DemoPose* p=&poses[frame];
 pose[0]=p->x;pose[1]=p->y;pose[2]=p->vx;pose[3]=p->vy;
}
