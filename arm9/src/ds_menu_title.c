#include "ds_runtime.h"
#include <stdio.h>
#include <string.h>
#include <ctype.h>

/* Menu labels do not require allocating the level's tile lists or graphics. */
int ds_read_menu_title(const char* path,char* output,unsigned capacity) {
 if(!capacity)return 0;
 output[0]=0;FILE* file=fopen(path,"rb");if(!file)return 0;
 int c,quoted=0,comment=0;unsigned budget=65536;
 while(budget-- && (c=fgetc(file))!=EOF) {
  if(comment){if(c=='\n')comment=0;continue;}
  if(quoted){if(c=='\\')fgetc(file);else if(c=='"')quoted=0;continue;}
  if(c==';'){comment=1;continue;}
  if(c=='"'){quoted=1;continue;}
  if(c!='(')continue;
  do{c=fgetc(file);}while(c!=EOF && isspace((unsigned char)c));
  char key[32];unsigned n=0;
  while(c!=EOF && c!='(' && c!=')' && !isspace((unsigned char)c)) {
   if(n+1<sizeof(key))key[n++]=c;
   c=fgetc(file);
  }
  key[n]=0;
  if(strcmp(key,"name")){if(c!=EOF)ungetc(c,file);continue;}
  while(c!=EOF && isspace((unsigned char)c))c=fgetc(file);
  if(c!='"')continue;
  n=0;int valid=1;
  while((c=fgetc(file))!=EOF && c!='"') {
   if(c=='\\') {
    c=fgetc(file);if(c==EOF)break;
    if(c=='n')c='\n';else if(c=='t')c='\t';
   }
   if(n+1<capacity)output[n++]=c;else valid=0;
  }
  output[n]=0;fclose(file);return c=='"' && valid && n>0;
 }
 fclose(file);return 0;
}
