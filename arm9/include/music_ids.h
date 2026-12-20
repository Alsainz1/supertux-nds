#pragma once
#include "soundbank.h"
struct MusicId { const char* name; int id; };
static const MusicId music_ids[] = {
{"cave-fast.mod", MOD_CAVE_FAST},
{"cave.mod", MOD_CAVE},
{"fortress-fast.mod", MOD_FORTRESS_FAST},
{"fortress.mod", MOD_FORTRESS},
{"fortress2-fast.mod", MOD_FORTRESS2_FAST},
{"fortress2.mod", MOD_FORTRESS2},
{"leveldone.mod", MOD_LEVELDONE},
{"mortimers_chipdisko-fast.mod", MOD_MORTIMERS_CHIPDISKO_FAST},
{"mortimers_chipdisko.mod", MOD_MORTIMERS_CHIPDISKO},
{"salcon-fast.mod", MOD_SALCON_FAST},
{"salcon.mod", MOD_SALCON},
{"theme.mod", MOD_THEME}
};
