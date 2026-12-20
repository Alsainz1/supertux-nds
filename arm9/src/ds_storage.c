#include "ds_runtime.h"
#include <sys/iosupport.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

static char save_home[128];
static const char* use_save_device(const devoptab_t* device) {
 if(!device || !device->name || !device->name[0] || !device->mkdir_r
    || !device->open_r || !device->write_r || !device->stat_r)return NULL;
 if(strlen(device->name)>48 || strchr(device->name,':')
    || strchr(device->name,'/') || strchr(device->name,'\\'))return NULL;
 snprintf(save_home,sizeof(save_home),"%s:/data",device->name);
 return save_home;
}

/* Capture the real FAT device before NitroFS may change the default device.
 * DS flashcards and DSi/2DS SD loaders do not always use the same mount name. */
const char* ds_find_save_home(int storage_mounted) {
 if(!storage_mounted)return NULL;
 const char* home=use_save_device(GetDeviceOpTab("."));
 if(home)return home;
 int i;
 for(i=3;i<STD_MAX;i++) {
  home=use_save_device(devoptab_list[i]);
  if(home)return home;
 }
 return NULL;
}

static int ensure_save_directory(const char* path) {
 /* The SDK mkdir wrapper dereferences a missing device. Validate first. */
 const devoptab_t* device=GetDeviceOpTab(path);
 if(!device || !device->mkdir_r || !device->stat_r)return 0;
 if(mkdir(path,0755)==0)return 1;
 if(errno!=EEXIST)return 0;
 struct stat info;
 return stat(path,&info)==0 && S_ISDIR(info.st_mode);
}

int ds_prepare_save_directories(const char* home) {
 static const char* const suffixes[]={"","/supertuxSaves","/supertuxSaves/save","/supertuxSaves/levels"};
 char path[256];int i;
 if(!home)return 0;
 for(i=0;i<4;i++) {
  int length=snprintf(path,sizeof(path),"%s%s",home,suffixes[i]);
  if(length<0 || (unsigned)length>=sizeof(path) || !ensure_save_directory(path))return 0;
 }
 return 1;
}
