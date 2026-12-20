#include <nds.h>
#include <calico.h>
#include "SDL_timer.h"
#include "ds_runtime.h"

static unsigned suspended_ms;
static bool handling_lid=false;

extern "C" unsigned ds_game_ticks(void) {return SDL_GetTicks()-suspended_ms;}

extern "C" void ds_handle_lid(void) {
 if(handling_lid || !(keysCurrent()&KEY_LID))return;
 handling_lid=true;
 unsigned before=SDL_GetTicks();
 ds_music_lid_suspend(1);
 pmSetSleepAllowed(true);
 pmEnterSleep();
 suspended_ms+=SDL_GetTicks()-before;
 ds_music_lid_suspend(0);
 // Establish held-button state without generating a new action on wake.
 scanKeys();
 handling_lid=false;
}
