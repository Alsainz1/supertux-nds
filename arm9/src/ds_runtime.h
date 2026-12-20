#pragma once
#ifdef __cplusplus
extern "C" {
#endif
void ds_set_bottom_screen(int enabled);

enum { DS_TILE_PIXELS = 14, DS_WORLD_HEIGHT = 480, DS_LEVEL_DRAW_Y = -18 };
#define DS_WORLD_SCALE (DS_TILE_PIXELS/32.0f)
#define DS_VIEW_WORLD_WIDTH (256*32/DS_TILE_PIXELS)
extern int ds_world_y_offset;
extern int ds_level_view_active;
const char* ds_find_save_home(int storage_mounted);
int ds_prepare_save_directories(const char* home);
int ds_read_menu_title(const char* path,char* output,unsigned capacity);
void ds_reset_camera(void);
void ds_reset_title_demo(void);
void ds_sample_title_demo(unsigned now,int pose[4]);
int ds_title_demo_jump_event(void);
unsigned ds_game_ticks(void);
void ds_handle_lid(void);
void ds_music_lid_suspend(int suspended);
int ds_wrap_text_next(const char* text,unsigned columns,unsigned* offset,char* line,unsigned capacity);
void ds_update_camera(int head,int feet,int look_down,int grounded,int active,unsigned now);
int ds_camera_offset(void);
void ds_presented_frame(unsigned now);
int ds_measured_fps(void);
/* No countdown is shown on the island map. */
#define DS_HUD_NO_TIMER (-2147483647 - 1)
void ds_draw_game_hud(int score,int time,int coins,int lives);
void ds_draw_level_note(const char* title,const char* line1,const char* line2);
void ds_set_bottom_background(const unsigned short* pixels,int w,int h,int pitch,unsigned short top,unsigned short bottom);
void ds_clear_bottom_background(void);
void ds_set_stage(const char* phase, const char* detail);
void ds_panic(const char* reason, const char* detail) __attribute__((noreturn));
void ds_install_exception_handler(void);
void ds_out_of_memory(void);
#ifdef __cplusplus
}
#endif
