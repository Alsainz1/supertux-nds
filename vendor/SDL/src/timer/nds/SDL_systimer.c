/* Use Calico's clock; do not overwrite runtime-owned hardware timers. */
#include "SDL_config.h"
#include <calico.h>
#include "SDL_timer.h"
#include "SDL_error.h"
static u64 start;
void SDL_StartTicks(void) { start=tickGetCount(); }
Uint32 SDL_GetTicks(void) { return (tickGetCount()-start)*1000/TICK_FREQ; }
extern void ds_music_update(void);
void SDL_Delay(Uint32 ms) {
 while(ms) { Uint32 step=ms>10?10:ms; ds_music_update(); threadSleep(step*1000); ms-=step; }
}
int SDL_SYS_TimerInit(void) { return 0; }
void SDL_SYS_TimerQuit(void) {}
int SDL_SYS_StartTimer(void) { SDL_SetError("SDL callbacks unavailable"); return -1; }
void SDL_SYS_StopTimer(void) {}
