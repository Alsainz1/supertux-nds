#include "ds_runtime.h"

static int normal_top=18,peek_q8=0;
static unsigned last_tick,down_since;
static int held_down,have_tick;

/* Scene changes reset the look offset, never the rendering scale. */
void ds_reset_camera(void) {
 normal_top=18;peek_q8=0;held_down=0;have_tick=0;
}
int ds_camera_offset(void) {return -normal_top-(peek_q8>>8);}

void ds_update_camera(int head,int feet,int look_down,int grounded,int active,unsigned now) {
 unsigned elapsed=have_tick?now-last_tick:0;
 last_tick=now;have_tick=1;
 if(!active){held_down=0;return;}
 if(elapsed>100)elapsed=100;
 if(head<normal_top+20)normal_top=head-20;
 else if(feet>normal_top+176)normal_top=feet-176;
 if(normal_top<0)normal_top=0;
 if(normal_top>18)normal_top=18;

 int target=0;
 if(look_down && grounded && feet<(DS_WORLD_HEIGHT-64)*DS_WORLD_SCALE) {
  if(!held_down){down_since=now;held_down=1;}
  if(now-down_since>=400)target=24*256;
 } else held_down=0;
 /* Keep the player's head visible even when peeking from a high platform. */
 int limit=head-normal_top-8;
 /* Bound the entire viewport, not just the player's position. */
 int remaining=DS_WORLD_HEIGHT*DS_WORLD_SCALE-192-normal_top;
 if(remaining<0)remaining=0;
 if(limit>remaining)limit=remaining;
 if(limit<0)limit=0;
 /* A landing or a camera safety adjustment can reduce the available room. */
 if(peek_q8>remaining*256)peek_q8=remaining*256;
 if(target>limit*256)target=limit*256;
 int step=(int)(elapsed*80*256/1000);
 if(peek_q8<target){peek_q8+=step;if(peek_q8>target)peek_q8=target;}
 else if(peek_q8>target){peek_q8-=step;if(peek_q8<target)peek_q8=target;}
}
