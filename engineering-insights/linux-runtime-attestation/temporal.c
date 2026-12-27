#define _GNU_SOURCE
#include <sys/prctl.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <poll.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d\n",__LINE__); exit(1); } } while(0)
static int field(int dir, const char *name) {
 int fd=openat(dir,"status",O_RDONLY|O_CLOEXEC|O_NOFOLLOW); CHECK(fd>=0);
 FILE *f=fdopen(fd,"r"); CHECK(f); char line[512]; int v=-1;
 while(fgets(line,sizeof line,f)) { char key[128]; int value; if(sscanf(line,"%127[^:]: %d",key,&value)==2) { if(strcmp(key,name)==0) {v=value;break;} } }
 CHECK(fclose(f)==0); CHECK(v>=0); return v;
}
int main(void) {
 int cmd[2],ack[2]; CHECK(pipe(cmd)==0 && pipe(ack)==0);
 pid_t p=fork(); CHECK(p>=0); char c;
 if(!p) { close(cmd[1]);close(ack[0]);
 CHECK(prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0)>=0);
 CHECK(write(ack[1],"R",1)==1); CHECK(read(cmd[0],&c,1)==1);
 CHECK(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)==0);
 CHECK(write(ack[1],"D",1)==1); CHECK(read(cmd[0],&c,1)==1); _exit(0); }
 close(cmd[0]);close(ack[1]); CHECK(read(ack[0],&c,1)==1);
 int pidfd=syscall(SYS_pidfd_open,p,0); CHECK(pidfd>=0);
 char path[80]; snprintf(path,sizeof path,"/proc/%ld",(long)p);
 int dir=open(path,O_PATH|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW); CHECK(dir>=0);
 struct pollfd q={.fd=pidfd,.events=POLLIN}; CHECK(poll(&q,1,0)==0);
 int a=field(dir,"NoNewPrivs"); CHECK(write(cmd[1],"G",1)==1); CHECK(read(ack[0],&c,1)==1);
 int b=field(dir,"NoNewPrivs"); CHECK(poll(&q,1,0)==0);
 CHECK(write(cmd[1],"X",1)==1); int st; CHECK(waitpid(p,&st,0)==p); CHECK(WIFEXITED(st)&&WEXITSTATUS(st)==0);
 CHECK(poll(&q,1,1000)==1 && (q.revents&POLLIN)); close(dir);close(pidfd);close(cmd[1]);close(ack[0]);
 if(a==b) {puts("SKIP: inherited NoNewPrivs");return 77;}
 CHECK(a==0&&b==1); printf("Samples from same live subject: %d, %d\n",a,b);
 puts("PASS: descriptor-relative reads do not freeze subject state");
 puts("INDETERMINATE: inconsistent samples cannot represent one instant");return 0;
}
