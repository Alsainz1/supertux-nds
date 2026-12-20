#include "ds_runtime.h"
//  $Id: music_manager.cpp 827 2004-04-29 00:15:11Z grumbel $
//
//  SuperTux
//  Copyright (C) 2004 Ingo Ruhnke <grumbel@gmx.de>
//
//  This program is free software; you can redistribute it and/or
//  modify it under the terms of the GNU General Public License
//  as published by the Free Software Foundation; either version 2
//  of the License, or (at your option) any later version.
//
//  This program is distributed in the hope that it will be useful,
//  but WITHOUT ANY WARRANTY; without even the implied warranty of
//  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
//  GNU General Public License for more details.
//
//  You should have received a copy of the GNU General Public License
//  along with this program; if not, write to the Free Software
//  Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.


#include "music_manager.h"
#include "musicref.h"
#include "sound.h"
#include "globals.h"
#include "music_ids.h"
#include <maxmod9.h>
#include <nds.h>
#include <cstdio>
#include <cstring>
#include <cctype>

namespace {
MusicManager* active_owner = 0;
int active_module = -1;
FILE* stream_file = 0;
bool stream_active = false, stream_paused = false, stream_finished = false;
bool stream_loop = false;
bool module_paused=false,lid_module_resume=false,lid_stream_was_paused=false;

std::string basename_lower(const std::string& file) {
  std::string s=file.substr(file.find_last_of("/\\")+1);
  for (size_t i=0;i<s.size();++i) s[i]=std::tolower((unsigned char)s[i]);
  return s;
}
int find_module(const std::string& file) {
  std::string name=basename_lower(file);
  for (unsigned i=0;i<sizeof(music_ids)/sizeof(music_ids[0]);++i)
    if (name==music_ids[i].name) return music_ids[i].id;
  return -1;
}
mm_word refill(mm_word length, mm_addr dest, mm_stream_formats format) {
  std::memset(dest,0,length*2);
  if (!stream_file || stream_paused || stream_finished) return length;
  size_t count=std::fread(dest,2,length,stream_file);
  if (count<length && stream_loop) {
    std::rewind(stream_file);
    count+=std::fread((short*)dest+count,2,length-count,stream_file);
  }
  if(count<length) stream_finished=true;
  return length;
}
void stop_output() {
  if(stream_active) { mmStreamClose(); stream_active=false; }
  if(stream_file) { std::fclose(stream_file); stream_file=0; }
  if(active_module>=0) { mmStop(); mmUnload(active_module); active_module=-1; }
  stream_finished=false; stream_paused=false; module_paused=false;active_owner=0;
}
}

// Invoked on the main thread while drawing and during SDL delays. File I/O
// stays out of IRQ callbacks, and credits use a small stream buffer.
extern "C" void ds_music_lid_suspend(int suspended) {
  if(suspended) {
    lid_stream_was_paused=stream_paused;
    if(stream_active)stream_paused=true;
    lid_module_resume=active_module>=0 && !module_paused;
    if(lid_module_resume){mmPause();module_paused=true;}
  } else {
    if(stream_active)stream_paused=lid_stream_was_paused;
    if(lid_module_resume && active_module>=0){mmResume();module_paused=false;}
    lid_module_resume=false;
  }
}
extern "C" void ds_music_update() {
  ds_handle_lid();
  if(!stream_active) return;
  mmStreamUpdate();
  if(stream_finished) {
    mmStreamClose(); stream_active=false;
    std::fclose(stream_file); stream_file=0;
  }
}

MusicManager::MusicManager() : current_music(0), music_enabled(true) {}
MusicManager::~MusicManager() { halt_music(); }
MusicRef MusicManager::load_music(const std::string& file) {
  if(!audio_device || !exists_music(file)) return MusicRef(0);
  return MusicRef(&musics.find(file)->second);
}
bool MusicManager::exists_music(const std::string& file) {
  if(musics.find(file)!=musics.end()) return true;
  int id=find_module(file);
  const std::string name=basename_lower(file);
  const char* pcm=name=="credits.ogg"?"/music/credits.pcm":name=="salcon.mod"?"/music/SALCON.pcm":0;
  bool stream=pcm!=0;
  if(id<0 && !stream) return false;
  if(stream) {
    FILE* f=std::fopen((datadir+pcm).c_str(),"rb");
    if(!f) return false;
    std::fclose(f);
  }
  MusicResource& r=musics[file];
  r.manager=this; r.module_id=id; r.stream=stream;r.stream_path=pcm;
  return true;
}
void MusicManager::free_music(MusicResource*) {
  // Cache only metadata. Sample RAM belongs exclusively to the playing song.
}
void MusicManager::play_music(const MusicRef& ref,int loops) {
  if(!audio_device || !ref.music) return;
  if(current_music==ref.music && active_owner==this) return;
  if(current_music) --current_music->refcount;
  current_music=ref.music; ++current_music->refcount;
  stop_output();
  active_owner=this;
  if(!music_enabled) return;
  if(current_music->stream) {
    stream_file=std::fopen((datadir+current_music->stream_path).c_str(),"rb");
    if(!stream_file) return;
    stream_loop=loops<0; stream_finished=false; stream_paused=false;
    mm_stream s;
    std::memset(&s,0,sizeof(s));
    s.sampling_rate=22050; s.buffer_length=8192; s.callback=refill;
    s.format=MM_STREAM_16BIT_MONO; s.timer=MM_TIMER0; s.manual=true;
    mmStreamOpen(&s); stream_active=true;
  } else {
    active_module=current_music->module_id;
    mmLoad(active_module);
    mmSetModuleVolume(768); // Leave headroom for sound effects.
    mmStart(active_module,loops<0 ? MM_PLAY_LOOP : MM_PLAY_ONCE);
  }
}
void MusicManager::halt_music() {
  if(active_owner==this) stop_output();
  if(current_music) { --current_music->refcount; current_music=0; }
}
void MusicManager::enable_music(bool enable) {
  if(music_enabled==enable) return;
  music_enabled=enable;
  if(!enable) {
    if(active_owner==this) {
      if(stream_active) stream_paused=true;
      else if(active_module>=0) {mmPause();module_paused=true;}
    }
  } else if(current_music) {
    if(active_owner==this && stream_active) stream_paused=false;
    else if(active_owner==this && active_module>=0) {mmResume();module_paused=false;}
    else {
      MusicRef song(current_music);
      if(active_owner==this) active_owner=0;
      play_music(song);
    }
  }
}
MusicManager::MusicResource::~MusicResource() {}
