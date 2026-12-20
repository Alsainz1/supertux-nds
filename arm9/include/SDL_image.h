#pragma once
#include "SDL.h"
#ifdef __cplusplus
extern "C" {
#endif
SDL_Surface *IMG_Load(const char *filename);
#define IMG_GetError SDL_GetError
#ifdef __cplusplus
}
#endif
