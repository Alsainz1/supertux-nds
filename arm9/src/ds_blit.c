#include "ds_blit.h"
#include <string.h>

int ds_blit16(SDL_Surface* source,const SDL_Rect* part,SDL_Surface* target,SDL_Rect* position) {
 if(!source || !target || !position || source==target)return -1;
 if(source->format->BitsPerPixel!=16 || target->format->BitsPerPixel!=16
    || source->format->Rmask!=target->format->Rmask
    || source->format->Gmask!=target->format->Gmask
    || source->format->Bmask!=target->format->Bmask
    || source->format->Amask || target->format->Amask
    || (source->flags&(SDL_SRCALPHA|SDL_RLEACCEL|SDL_HWSURFACE))
    || (target->flags&(SDL_RLEACCEL|SDL_HWSURFACE)))return -1;
 int sx=part?part->x:0,sy=part?part->y:0;
 int w=part?part->w:source->w,h=part?part->h:source->h;
 int x=position->x,y=position->y;
 if(sx<0){w+=sx;x-=sx;sx=0;}
 if(sy<0){h+=sy;y-=sy;sy=0;}
 if(sx+w>source->w)w=source->w-sx;
 if(sy+h>source->h)h=source->h-sy;
 int left=target->clip_rect.x,top=target->clip_rect.y;
 int right=left+target->clip_rect.w,bottom=top+target->clip_rect.h;
 if(x<left){int d=left-x;sx+=d;w-=d;x=left;}
 if(y<top){int d=top-y;sy+=d;h-=d;y=top;}
 if(x+w>right)w=right-x;
 if(y+h>bottom)h=bottom-y;
 position->x=x;position->y=y;
 if(w<=0 || h<=0){position->w=position->h=0;return 0;}
 position->w=w;position->h=h;
 const Uint16* src=(const Uint16*)((const Uint8*)source->pixels+sy*source->pitch)+sx;
 Uint16* dst=(Uint16*)((Uint8*)target->pixels+y*target->pitch)+x;
 int row;
 if(source->flags&SDL_SRCCOLORKEY) {
  Uint16 key=(Uint16)source->format->colorkey;
  for(row=0;row<h;row++) {
   int i=0;
   for(;i+3<w;i+=4) {
    Uint16 a=src[i],b=src[i+1],c=src[i+2],d=src[i+3];
    if(a!=key)dst[i]=a;if(b!=key)dst[i+1]=b;
    if(c!=key)dst[i+2]=c;if(d!=key)dst[i+3]=d;
   }
   for(;i<w;i++)if(src[i]!=key)dst[i]=src[i];
   src+=source->pitch/2;dst+=target->pitch/2;
  }
 } else {
  for(row=0;row<h;row++) {
   memcpy(dst,src,w*2);src+=source->pitch/2;dst+=target->pitch/2;
  }
 }
 return 0;
}
