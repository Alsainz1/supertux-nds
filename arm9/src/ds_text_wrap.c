#include "ds_runtime.h"
#include <string.h>

/* Each call emits one bounded visual line and advances through the source. */
int ds_wrap_text_next(const char* text,unsigned columns,unsigned* offset,char* line,unsigned capacity) {
 if(!columns || capacity<2)return 0;
 if(columns>=capacity)columns=capacity-1;
 unsigned size=strlen(text),start=*offset;
 while(start<size && (text[start]==' ' || text[start]=='\t'))start++;
 if(start>=size)return 0;
 unsigned end=start+columns;
 if(end>size)end=size;
 if(end<size && text[end]!=' ' && text[end]!='\t') {
  unsigned split=end;
  while(split>start && text[split]!=' ' && text[split]!='\t')split--;
  if(split>start)end=split;
 }
 unsigned trimmed=end;
 while(trimmed>start && (text[trimmed-1]==' ' || text[trimmed-1]=='\t'))trimmed--;
 memcpy(line,text+start,trimmed-start);line[trimmed-start]=0;
 *offset=end;
 return 1;
}
