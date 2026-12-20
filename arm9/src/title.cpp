#include "ds_runtime.h"
//  $Id$
// 
//  SuperTux
//  Copyright (C) 2000 Bill Kendrick <bill@newbreedsoftware.com>
//  Copyright (C) 2004 Tobias Glaesser <tobi.web@gmx.de>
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
//  Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA
//  02111-1307, USA.

#include <iostream>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <SDL.h>
#include <SDL_image.h>

#ifndef WIN32
#include <sys/types.h>
#include <ctype.h>
#endif

#include <nds.h>

#include "defines.h"
#include "globals.h"
#include "title.h"
#include "screen.h"
#include "high_scores.h"
#include "menu.h"
#include "texture.h"
#include "timer.h"
#include "setup.h"
#include "level.h"
#include "gameloop.h"
//#include "leveleditor.h"
#include "scene.h"
#include "player.h"
#include "math.h"
#include "tile.h"
#include "resources.h"
#include "worldmap.h"

Surface* bkg_title;
Surface* logo;
GameSession* titleSession;
//static Surface* img_choose_subset;


static int frame;
static unsigned int last_update_time;
static unsigned int update_time;

static std::vector<LevelSubset*> contrib_subsets;
static std::string current_contrib_subset;

static string_list_type worldmap_list;

static std::string bonus_name(const std::string& path,const std::string& fallback)
{
  char title[256];
  return ds_read_menu_title(path.c_str(),title,sizeof(title))?std::string(title):fallback;
}
static void release_title_for_bonus()
{
  music_manager->halt_music();
  for(int i=0;i<NUM_SOUNDS;i++)free_chunk(sounds[i]);
  delete titleSession;titleSession=0;
  delete bkg_title;bkg_title=0;
  delete logo;logo=0;
  TileManager::destroy_instance();
}
void printCopyright();
static void restore_title_after_bonus()
{
  titleSession=new GameSession(datadir+"/levels/misc/menu.stl",0,ST_GL_DEMO_GAME);
  bkg_title=new Surface(datadir+"/images/title/background.jpg",IGNORE_ALPHA);
  logo=new Surface(datadir+"/images/title/logo.png",USE_ALPHA);
  for(int i=0;i<NUM_SOUNDS;i++)sounds[i]=load_sound(soundfilenames[i]);
  Menu::set_current(main_menu);st_pause_ticks_stop();
  printCopyright();
}

void free_contrib_menu()
{
  for(std::vector<LevelSubset*>::iterator i = contrib_subsets.begin();
      i != contrib_subsets.end(); ++i)
    delete *i;

  contrib_subsets.clear();
  contrib_menu->clear();
}

void generate_contrib_menu()
{
  ds_set_stage("Listing bonus levels","");

  string_list_type level_subsets = dsubdirs("/levels", "info");

  free_contrib_menu();

  contrib_menu->additem(MN_LABEL,"Bonus Levels",0,0);
  contrib_menu->additem(MN_HL,"",0,0);

  for (int i = 0; i < level_subsets.num_items; ++i)
    {
      LevelSubset* subset = new LevelSubset();
      subset->load(level_subsets.item[i]);
      contrib_menu->additem(MN_GOTO, subset->title.c_str(), i,
          contrib_subset_menu, i);
      contrib_subsets.push_back(subset);
    }

  for(int i = 0; i < worldmap_list.num_items; i++)
    {
    const std::string title=bonus_name(datadir+"/levels/worldmaps/"+worldmap_list.item[i],worldmap_list.item[i]);
    contrib_menu->additem(MN_ACTION,title,0,0,i+level_subsets.num_items);
    }

  contrib_menu->additem(MN_HL,"",0,0);
  contrib_menu->additem(MN_BACK,"Back",0,0);

  string_list_free(&level_subsets);
}

void check_contrib_menu()
{
  int index = contrib_menu->check();
  if (index == -1)
    return;

  if (index < (int)contrib_subsets.size())
    {
      // FIXME: This shouln't be busy looping
      LevelSubset& subset = * (contrib_subsets[index]);

      current_contrib_subset = subset.name;
 
      contrib_subset_menu->clear();
 
      contrib_subset_menu->additem(MN_LABEL, subset.title, 0,0);
      contrib_subset_menu->additem(MN_HL,"",0,0);

      for (int i = 0; i < subset.levels; ++i)
        {
        /** get level's title */
        char relative[512];snprintf(relative,sizeof(relative),"/levels/%s/level%d.stl",subset.name.c_str(),i+1);
        std::string path=std::string(st_dir)+relative;
        if(!faccessible(path.c_str()))path=datadir+relative;
        char fallback[32];snprintf(fallback,sizeof(fallback),"Level %d",i+1);
        contrib_subset_menu->additem(MN_ACTION,bonus_name(path,fallback),0,0,i+1);
        }

      contrib_subset_menu->additem(MN_HL,"",0,0);      
      contrib_subset_menu->additem(MN_BACK, "Back", 0, 0);
      }
    else if(index < worldmap_list.num_items + (int)contrib_subsets.size())
      {
      // Loading fade
      fadeout();

      release_title_for_bonus();
      {
      WorldMapNS::WorldMap worldmap;
      worldmap.loadmap(worldmap_list.item[index - contrib_subsets.size()]);
//      worldmap.set_levels_as_solved();
      std::string savegame = worldmap_list.item[index - contrib_subsets.size()];
      // remove .stwm...
      savegame = savegame.substr(0, savegame.size()-5);
      savegame = std::string(st_save_dir) + "/" + savegame + ".stsg";
      std::cout << "SaveGameName: " << savegame << "\n";
      worldmap.loadgame(savegame.c_str());

      worldmap.display();
      } // Free the bonus map before recreating the title.
      restore_title_after_bonus();

      Menu::set_current(main_menu);
      }
}

void check_contrib_subset_menu()
{
  int index = contrib_subset_menu->check();
  if (index != -1)
    {
      if (contrib_subset_menu->get_item_by_id(index).kind == MN_ACTION)
        {
          std::cout << "Starting level: " << index << std::endl;
          release_title_for_bonus();
          player_status.reset();
          {
          GameSession session(current_contrib_subset,index,ST_GL_PLAY);
          for(int i=0;i<NUM_SOUNDS;i++)sounds[i]=load_sound(soundfilenames[i]);
          session.run();
          for(int i=0;i<NUM_SOUNDS;i++)free_chunk(sounds[i]);
          }
          restore_title_after_bonus();
          player_status.reset();
          Menu::set_current(main_menu);
        }
    }  
}

void draw_background()
{
  /* Draw the title background: */

  bkg_title->draw_bg();
}

void draw_demo(GameSession* session, double frame_ratio)
{
  World* world  = session->get_world();
  World::set_current(world);
  Level* plevel = session->get_level();
  Player* tux = world->get_tux();

  world->play_music(LEVEL_MUSIC);
  
  global_frame_counter=st_get_ticks()/25;
  int pose[4];ds_sample_title_demo(st_get_ticks(),pose);
  if(ds_title_demo_jump_event())play_sound(sounds[SND_JUMP],SOUND_CENTER_SPEAKER);
  float x=pose[0]/4.0f,y=pose[1]/4.0f;
  if(x<tux->base.x)scroll_x=0; // The recorded route has looped.
  tux->size=SMALL;tux->got_coffee=false;tux->duck=false;
  tux->base.width=tux->base.height=32;
  tux->base.x=x;tux->base.y=y;
  tux->previous_base=tux->old_base=tux->base;
  tux->dir=tux->old_dir=RIGHT;
  tux->physic.set_velocity(pose[2]/256.0f,-pose[3]/256.0f);
  tux->input.right=DOWN;tux->input.left=UP;
  tux->jumping=pose[3]!=0;tux->dying=DYING_NOT;
  // Playback draws the PC level without changing the real game's score or coins.
  world->scrolling(frame_ratio);
  ds_world_y_offset=DS_LEVEL_DRAW_Y;
  world->draw();
  ds_world_y_offset=0;
}

void printCopyright()
{
	consoleClear();
	iprintf("\x1b[39;0m SuperTux " VERSION "\n"
			"Copyright (c) 2003\n"
			"SuperTux Devel Team\n\n"
			"This game comes with\n"
			"ABSOLUTELY NO WARRANTY.\n\n"
			"This is free software, and you\n"
			"are welcome to redistribute it\n"
			"under certain conditions;\n"
			"see the file COPYING for details\n\n");
}

/* --- TITLE SCREEN --- */
void title(void)
{

  st_pause_ticks_init();

  titleSession = new GameSession(datadir + "/levels/misc/menu.stl", 0, ST_GL_DEMO_GAME);

  /* Load images: */
  bkg_title = new Surface(datadir + "/images/title/background.jpg", IGNORE_ALPHA);
  logo = new Surface(datadir + "/images/title/logo.png", USE_ALPHA);
  //img_choose_subset = new Surface(datadir + "/images/status/choose-level-subset.png", USE_ALPHA);

  /* Generating contrib maps by only using a string_list */
  // Since there isn't any world dir or anything, add a hardcoded entry for Bonus Island
  string_list_init(&worldmap_list);

  string_list_type files = dfiles("levels/worldmaps/", ".stwm", "couldn't list worldmaps");
  for(int i = 0; i < files.num_items; ++i) {
    if(strcmp(files.item[i], "world1.stwm") == 0)
      continue;
    string_list_add_item(&worldmap_list, files.item[i]);
  }
  string_list_free(&files);

  /* --- Main title loop: --- */
  frame = 0;

  /* Draw the title background: */
  bkg_title->draw_bg();

  update_time = st_get_ticks();

  printCopyright();

  Menu::set_current(main_menu);
  while (Menu::current())
    {
      // if we spent to much time on a menu entry
      if( (update_time - last_update_time) > 1000)
        update_time = last_update_time = st_get_ticks();

      // Calculate the movement-factor
      double frame_ratio = ((double)(update_time-last_update_time))/((double)FRAME_RATE);
      if(frame_ratio > 1.5) /* Quick hack to correct the unprecise CPU clocks a little bit. */
        frame_ratio = 1.5 + (frame_ratio - 1.5) * 0.85;
      /* Lower the frame_ratio that Tux doesn't jump to hectically throught the demo. */
      frame_ratio /= 2;

      Menu::current()->event();

      /* Draw the background: */
      draw_demo(titleSession, frame_ratio);
      
      if (Menu::current() == main_menu)
        logo->draw( 160/2.5, 30/2.5);

		// copyright message moved to bottom screen

      /* Don't draw menu, if quit is true */
      Menu* menu = Menu::current();
      if(menu)
        {
          menu->draw();
          menu->action();
        
          if(menu == main_menu)
            {
              MusicManager* music_manager;
	      MusicRef menu_song;
              switch (main_menu->check())
                {
                case MNID_STARTGAME:
                  // Start Game, ie. goto the slots menu
                  update_load_save_game_menu(load_game_menu);
                  break;
                case MNID_CONTRIB:
                  // Contrib Menu
                  //puts("Entering contrib menu");
                  generate_contrib_menu();
				  //printCopyright();
                  break;
                case MNID_LEVELEDITOR:
//                  leveleditor();
                  Menu::set_current(main_menu);
                  break;
                case MNID_CREDITS:
                  music_manager = new MusicManager();
                  menu_song  = music_manager->load_music(datadir + "/music/credits.ogg");
                  music_manager->halt_music();
                  music_manager->play_music(menu_song,0);
                  display_text_file("CREDITS", bkg_title, SCROLL_SPEED_CREDITS);
                  music_manager->halt_music();
                  // Release the reference before its owning temporary manager.
                  menu_song = MusicRef();
                  delete music_manager;
                  Menu::set_current(main_menu);
                  break;
                case MNID_QUITMAINMENU:
                  Menu::set_current(0);
                  break;
                }
            }
          else if(menu == options_menu)
            {
              process_options_menu();
            }
          else if(menu == load_game_menu)
            {
			  u32 key = keysDown();
              if(key & KEY_SELECT)
                {
                int slot = menu->get_active_item_id();
                char str[1024];
                sprintf(str,"Are you sure you want to delete slot %d?", slot);
                
                draw_background();

                if(confirm_dialog(str))
                  {
                  sprintf(str,"%s/slot%d.stsg", st_save_dir, slot);
                  printf("Removing: %s\n",str);
                  remove(str);
                  }

                update_load_save_game_menu(load_game_menu);
                update_time = st_get_ticks();
                Menu::set_current(main_menu);
                }
              else if (process_load_game_menu())
                {
                  // FIXME: shouldn't be needed if GameSession doesn't relay on global variables
                  // reset tux
                  scroll_x = 0;
                  //titletux.level_begin();
                  update_time = st_get_ticks();
				  printCopyright();
                }
            }
          else if(menu == contrib_menu)
            {
              check_contrib_menu();
            }
          else if (menu == contrib_subset_menu)
            {
              check_contrib_subset_menu();
            }
        }

      if (mouse_cursor) mouse_cursor->draw();
      
      flipscreen();

      /* Set the time of the last update and the time of the current update */
      last_update_time = update_time;
      update_time = st_get_ticks();

      /* Pause: */
      frame++;
      // The page flip already waits for VBlank.
    }
  /* Free surfaces: */

  free_contrib_menu();
  string_list_free(&worldmap_list);
  delete bkg_title;
  delete logo;
  //delete img_choose_subset;
}

// EOF //

