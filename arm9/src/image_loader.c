/* DS image loader: PNG/JPEG decoding using stb_image (public domain/MIT). */
#include "SDL_image.h"
#define STB_IMAGE_IMPLEMENTATION
#define STBI_ONLY_PNG
#define STBI_ONLY_JPEG
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#include "stb_image.h"
/* Opaque backgrounds are stored in their final DS format at build time.
 * Read directly into the final 16-bit surface: no JPEG decode or RGBA copies. */
static SDL_Surface *load_background_cache(const char *filename,int *present) {
 char path[512]; unsigned char h[12]; int y,w,height;
 *present=0;
 SDL_snprintf(path,sizeof(path),"%s.dsbg",filename);
 FILE *f=fopen(path,"rb"); if(!f)return NULL;
 *present=1;
 if(fread(h,1,12,f)!=12 || SDL_memcmp(h,"DSRGB555",8)) {
  fclose(f);SDL_SetError("Invalid background cache");return NULL;
 }
 w=h[8]|(h[9]<<8);height=h[10]|(h[11]<<8);
 if(w<=0 || height<=0 || w>1024 || height>1024) {
  fclose(f);SDL_SetError("Invalid background dimensions");return NULL;
 }
 SDL_Surface *s=SDL_CreateRGBSurface(SDL_SWSURFACE,w,height,16,31,31<<5,31<<10,0);
 if(!s){fclose(f);return NULL;}
 for(y=0;y<height;y++) if(fread((Uint8*)s->pixels+y*s->pitch,2,w,f)!=(size_t)w) {
  SDL_FreeSurface(s);fclose(f);SDL_SetError("Truncated background cache");return NULL;
 }
 fclose(f);return s;
}
static SDL_Surface *load_sprite_cache(const char *filename,int *present) {
 char path[512];unsigned char header[12];int y,w,h;
 *present=0;SDL_snprintf(path,sizeof(path),"%s.dssprite",filename);
 FILE* f=fopen(path,"rb");if(!f)return NULL;
 *present=1;
 if(fread(header,1,12,f)!=12 || SDL_memcmp(header,"DSSPR001",8)) {
  fclose(f);SDL_SetError("Invalid PC sprite cache");return NULL;
 }
 w=header[8]|(header[9]<<8);h=header[10]|(header[11]<<8);
 if(w<1 || h<1 || w>512 || h>512){fclose(f);SDL_SetError("Invalid sprite size");return NULL;}
 SDL_Surface* s=SDL_CreateRGBSurface(SDL_SWSURFACE,w,h,16,31,31<<5,31<<10,0);
 if(!s){fclose(f);return NULL;}
 for(y=0;y<h;y++)if(fread((Uint8*)s->pixels+y*s->pitch,2,w,f)!=(size_t)w) {
  SDL_FreeSurface(s);fclose(f);SDL_SetError("Truncated PC sprite");return NULL;
 }
 fclose(f);
 int keyed=0,x;for(y=0;y<h && !keyed;y++) {
  const Uint16* row=(const Uint16*)((const Uint8*)s->pixels+y*s->pitch);
  for(x=0;x<w;x++)if(row[x]==0x7c1f){keyed=1;break;}
 }
 if(keyed)SDL_SetColorKey(s,SDL_SRCCOLORKEY,0x7c1f);
 return s;
}
SDL_Surface *IMG_Load(const char *filename) {
 int sprite_present=0;
 SDL_Surface* sprite=load_sprite_cache(filename,&sprite_present);
 if(sprite_present)return sprite;
 size_t name_len=SDL_strlen(filename);
 if((name_len>=4 && !SDL_strcasecmp(filename+name_len-4,".jpg"))
    || (name_len>=5 && !SDL_strcasecmp(filename+name_len-5,".jpeg"))) {
  int cached=0;
  SDL_Surface *background=load_background_cache(filename,&cached);
  if(cached)return background;
 }
 int w,h,n,y; unsigned char *pixels=stbi_load(filename,&w,&h,&n,4);
 if (!pixels) { SDL_SetError("%s",stbi_failure_reason()); return NULL; }
 int pc_sprite=SDL_strstr(filename,"/images/pc/shared/")!=NULL;
 int out_w=pc_sprite?(w*7+15)/16:w, out_h=pc_sprite?(h*7+15)/16:h;
 SDL_Surface *s=SDL_CreateRGBSurface(SDL_SWSURFACE,out_w,out_h,32,0xff,0xff00,0xff0000,0xff000000);
 if(s) {
  if(pc_sprite) {
   int x;
   for(y=0;y<out_h;y++) for(x=0;x<out_w;x++) {
    int sx=(x*16+8)/7, sy=(y*16+8)/7;
    if(sx>=w)sx=w-1; if(sy>=h)sy=h-1;
    SDL_memcpy((Uint8*)s->pixels+y*s->pitch+x*4,pixels+(sy*w+sx)*4,4);
   }
  } else for(y=0;y<h;y++) SDL_memcpy((Uint8*)s->pixels+y*s->pitch,pixels+y*w*4,w*4);
 }
 stbi_image_free(pixels); return s;
}
