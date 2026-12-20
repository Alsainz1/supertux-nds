#pragma once
#include "SDL.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Returns -1 when SDL's general converter/alpha/locking path is required. */
int ds_blit16(SDL_Surface* source,const SDL_Rect* part,SDL_Surface* target,SDL_Rect* position);
#ifdef __cplusplus
}
#endif
