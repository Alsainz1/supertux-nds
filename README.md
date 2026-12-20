# SuperTux DS v21

A Nintendo DS fork of [headshot2017/supertux-nds](https://github.com/headshot2017/supertux-nds).
The game, graphics and music fit in a single Nintendo DS ROM using NitroFS.

This version fixes the Game Over screen so the score and coin count fit
on the 256 × 192 display. To explore game mechanics, open **Bonus Levels →
Test Laboratory → Test Laboratory**.

## Build

Install Python 3 and the devkitPro Nintendo DS toolchain with devkitARM,
libnds 2.x, Calico, Maxmod, libfat, zlib for NDS, mmutil and ndstool.
Set `SUPERTUX_DEVKITPRO` if your installation is outside `C:/devkitPro`
on Windows or `/opt/devkitpro` on Linux.

From the repository root, run

```sh
python build.py
```

Copy the resulting `supertux-single.nds` to your homebrew setup or open
it in a DS emulator. No separate data directory is required.

## Credits and licenses

See [AUTHORS](AUTHORS), [COPYING](COPYING) and the [original README](README).
This fork includes [SDL 1.2](https://github.com/libsdl-org/SDL-1.2/tree/81490298a02fe6806c05ac7b5afde7d88fcc7bf9)
sources with local DS timer and video changes under the
[SDL license](vendor/SDL/COPYING). See also [stb_image](vendor/stb_image.h).
