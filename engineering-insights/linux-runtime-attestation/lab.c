#define _GNU_SOURCE
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d\n",__LINE__); exit(1); } } while(0)
static int nnp(pid_t p) {
 char path[80], line[256]; int v=-1;
 snprintf(path,sizeof path,"/proc/%ld/status",(long)p);
 FILE *f=fopen(path,"r"); CHECK(f);
 while(fgets(line,sizeof line,f)) if(sscanf(line,"NoNewPrivs: %d",&v)==1) break;
 fclose(f); CHECK(v>=0); return v;
}
int main(void) {
 int cmd[2],ack[2]; CHECK(pipe(cmd)==0 && pipe(ack)==0);
 pid_t p=fork(); CHECK(p>=0);
 if(!p) { char c; close(cmd[1]); close(ack[0]);
 CHECK(write(ack[1],"R",1)==1); CHECK(read(cmd[0],&c,1)==1);
 CHECK(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)==0);
 CHECK(write(ack[1],"D",1)==1); CHECK(read(cmd[0],&c,1)==1); _exit(0); }
 close(cmd[0]); close(ack[1]); char c;
 CHECK(read(ack[0],&c,1)==1);
 int fd=syscall(SYS_pidfd_open,p,0); CHECK(fd>=0);
 struct pollfd q={.fd=fd,.events=POLLIN}; CHECK(poll(&q,1,0)==0);
 int before=nnp(p); CHECK(write(cmd[1],"G",1)==1); CHECK(read(ack[0],&c,1)==1);
 int after=nnp(p); CHECK(poll(&q,1,0)==0); CHECK(after==1);
 printf("Same live pidfd; NoNewPrivs before=%d after=%d\n",before,after);
 CHECK(write(cmd[1],"X",1)==1); int status; CHECK(waitpid(p,&status,0)==p); CHECK(WIFEXITED(status)&&WEXITSTATUS(status)==0);
 CHECK(poll(&q,1,1000)==1 && (q.revents&POLLIN)); close(fd); close(cmd[1]); close(ack[0]);
 puts("PASS: exit observable through pidfd");
 if(before==after) { puts("SKIP: inherited NoNewPrivs already enabled"); return 77; }
 puts("PASS: stable process identity does not imply stable security state"); return 0;
}
