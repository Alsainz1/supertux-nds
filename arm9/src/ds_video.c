/* Replacement DS backend, 2026: RAM framebuffer, no byte writes to VRAM.
 * Uses SDL 1.2's software renderer and the current libnds/Calico runtime. */
#include "SDL_config.h"
#include <nds.h>
#include <calico.h>
#include "SDL_video.h"
#include "SDL_timer.h"
#include "ds_runtime.h"
#include "SDL_sysvideo.h"
#include "SDL_pixels_c.h"
#include "SDL_ndsvideo.h"
extern void ds_music_update(void);
void ds_set_bottom_screen(int enabled) {
 if(enabled) lcdMainOnBottom(); else lcdMainOnTop();
}
static int front_page=0;
static u64 last_present_tick;
static int presentation_started=0;
static int available(void) { return 1; }
static int init(_THIS, SDL_PixelFormat *f) {
 f->BitsPerPixel=16; f->BytesPerPixel=2;
 f->Rmask=31; f->Gmask=31<<5; f->Bmask=31<<10;
 vramSetBankA(VRAM_A_LCD);
 vramSetBankB(VRAM_B_LCD);
 videoSetMode(MODE_FB0);
 front_page=0;presentation_started=0;
 lcdMainOnTop(); return 0;
}
static SDL_Rect **modes(_THIS,SDL_PixelFormat *f,Uint32 flags) { return (SDL_Rect**)-1; }
static SDL_Surface *setmode(_THIS,SDL_Surface *s,int w,int h,int bpp,Uint32 flags) {
 if(w!=256 || h!=192) { SDL_SetError("DS requires 256x192"); return NULL; }
 if(!SDL_ReallocFormat(s,16,31,31<<5,31<<10,0)) return NULL;
 if(this->hidden->buffer) SDL_free(this->hidden->buffer);
 this->hidden->buffer=SDL_calloc(256*192,2);
 if(!this->hidden->buffer) { SDL_OutOfMemory(); return NULL; }
 s->flags=SDL_FULLSCREEN|SDL_SWSURFACE; s->w=w; s->h=h;
 s->pitch=512; s->pixels=this->hidden->buffer; return s;
}
static void update(_THIS,int n,SDL_Rect *r) {
 ds_music_update();
 if (!this->hidden->buffer) return;
 int next_page=front_page^1;
 unsigned int *src=this->hidden->buffer;
 void *dst=(void*)(0x06800000+next_page*0x20000);
 /* Native RGB555 scanout does not need a full-frame opacity-bit pass. */
 DC_FlushRange(src,256*192*2);
 dmaCopyWords(3,src,dst,256*192*2);
 /* Limit completed presentations to 30 Hz using the monotonic clock.
  * Rendering time counts toward the interval; long frames never catch up
  * with a burst of short frames. The subsequent flip still occurs in VBlank. */
 if(presentation_started) {
  const u64 interval=(TICK_FREQ+29)/30;
  u64 elapsed=tickGetCount()-last_present_tick;
  if(elapsed<interval) {
   threadSleep(((interval-elapsed)*1000000+TICK_FREQ-1)/TICK_FREQ);
   ds_music_update();
  }
 }
 /* A completed hidden page may be flipped in the current blank interval. */
 if(REG_VCOUNT<192 || REG_VCOUNT>=260)swiWaitForVBlank();
 videoSetMode(next_page?MODE_FB1:MODE_FB0);
 front_page=next_page;
 last_present_tick=tickGetCount();presentation_started=1;
 ds_presented_frame(ds_game_ticks());
}
static int colors(_THIS,int first,int n,SDL_Color *c) { return 1; }
static int allocsurf(_THIS,SDL_Surface *s) { return -1; }
static int locksurf(_THIS,SDL_Surface *s) { return 0; }
static void unlocksurf(_THIS,SDL_Surface *s) {}
static void freesurf(_THIS,SDL_Surface *s) {}
static int flip(_THIS,SDL_Surface *s) { update(this,0,NULL); return 0; }
static void quit(_THIS) {
 SDL_free(this->hidden->buffer); this->hidden->buffer=NULL;
 if(this->screen) this->screen->pixels=NULL;
}
static void events(_THIS) {} /* Game reads DS buttons directly. */
static void keymap(_THIS) {}
static void destroy(SDL_VideoDevice *d) { SDL_free(d->hidden); SDL_free(d); }
static SDL_VideoDevice *create(int index) {
 SDL_VideoDevice *d=SDL_calloc(1,sizeof(*d)); if(!d) return NULL;
 d->hidden=SDL_calloc(1,sizeof(*d->hidden));
 if(!d->hidden) { SDL_free(d); return NULL; }
 d->VideoInit=init; d->ListModes=modes; d->SetVideoMode=setmode;
 d->UpdateRects=update; d->SetColors=colors; d->VideoQuit=quit;
 d->AllocHWSurface=allocsurf; d->FreeHWSurface=freesurf;
 d->LockHWSurface=locksurf; d->UnlockHWSurface=unlocksurf;
 d->FlipHWSurface=flip; d->PumpEvents=events; d->InitOSKeymap=keymap;
 d->free=destroy; return d;
}
VideoBootStrap NDS_bootstrap={"nds","Nintendo DS",available,create};
