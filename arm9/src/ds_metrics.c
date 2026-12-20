#include "ds_runtime.h"
static unsigned window_start,frames;
static int ready,fps;
void ds_presented_frame(unsigned now) {
 if(!ready){window_start=now;frames=0;ready=1;return;}
 ++frames;
 unsigned elapsed=now-window_start;
 if(elapsed>=500){fps=(int)((frames*1000+elapsed/2)/elapsed);frames=0;window_start=now;}
}
int ds_measured_fps(void){return fps;}
