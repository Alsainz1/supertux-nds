/* Replacement DS backend, 2026: RAM framebuffer, no byte writes to VRAM.
 * Uses SDL 1.2's software renderer and the current libnds/Calico runtime. */
#include "SDL_config.h"
#include <nds.h>
#include "SDL_video.h"
#include "../SDL_sysvideo.h"
#include "../SDL_pixels_c.h"
#include "SDL_ndsvideo.h"
extern void ds_music_update(void);
static int front_page=0;
static int gameplay_zoom=0, view_top=48;
void ds_set_gameplay_zoom(int enabled) {
 if(enabled && !gameplay_zoom)view_top=48;
 gameplay_zoom=enabled;
}
void ds_keep_player_visible(int head,int feet) {
 if(!gameplay_zoom)return;
 if(head<view_top+20)view_top=head-20;
 else if(feet>view_top+128)view_top=feet-128;
 if(view_top<0)view_top=0; if(view_top>48)view_top=48;
}
static int available(void) { return 1; }
static int init(_THIS, SDL_PixelFormat *f) {
 f->BitsPerPixel=16; f->BytesPerPixel=2;
 f->Rmask=31; f->Gmask=31<<5; f->Bmask=31<<10;
 vramSetBankA(VRAM_A_MAIN_BG_0x06000000);
 vramSetBankB(VRAM_B_MAIN_BG_0x06020000);
 videoSetMode(MODE_5_2D);
 bgInit(3,BgType_Bmp16,BgSize_B16_256x256,0,0);
 bgSetScale(3,256,256);bgSetScroll(3,0,0);bgUpdate();
 front_page=0;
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
 void *dst=(void*)(0x06000000+next_page*0x20000);
 /* Cached word operations set the bitmap opacity bits. Scaling is done
  * by the display hardware, not a per-pixel CPU resampling loop. */
 int i;for(i=0;i<256*192/2;i++) src[i]|=0x80008000;
 DC_FlushRange(src,256*192*2);
 dmaCopyWords(3,src,dst,256*192*2);
 swiWaitForVBlank();
 bgSetMapBase(3,next_page*8);
 bgSetScale(3,gameplay_zoom?192:256,gameplay_zoom?192:256);
 bgSetScroll(3,0,gameplay_zoom?view_top:0);
 bgUpdate();
 front_page=next_page;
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
