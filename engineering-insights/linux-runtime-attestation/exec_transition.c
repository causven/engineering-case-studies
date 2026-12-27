#define _GNU_SOURCE
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <unistd.h>
#include <poll.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d\n",__LINE__); exit(1); } } while(0)
int main(void) {
 int gate[2], ready[2]; CHECK(pipe(gate)==0 && pipe(ready)==0);
 pid_t p=fork(); CHECK(p>=0);
 if(p==0) { char c; close(gate[1]); close(ready[0]);
 CHECK(write(ready[1],"R",1)==1); CHECK(read(gate[0],&c,1)==1);
 CHECK(dup2(gate[0],STDIN_FILENO)>=0); CHECK(dup2(ready[1],STDOUT_FILENO)>=0);
 close(gate[0]); close(ready[1]);
 execl("/bin/sh","sh","-c","printf E; read line",(char*)NULL); _exit(127); }
 close(gate[0]); close(ready[1]); char c; CHECK(read(ready[0],&c,1)==1 && c=='R');
 int pidfd=syscall(SYS_pidfd_open,p,0); CHECK(pidfd>=0);
 char path[80]; snprintf(path,sizeof path,"/proc/%ld/exe",(long)p);
 int before=open(path,O_RDONLY|O_CLOEXEC); CHECK(before>=0); struct stat a,b,again;
 CHECK(fstat(before,&a)==0); CHECK(write(gate[1],"G",1)==1);
 CHECK(read(ready[0],&c,1)==1 && c=='E');
 int after=open(path,O_RDONLY|O_CLOEXEC); CHECK(after>=0); CHECK(fstat(after,&b)==0);
 struct pollfd q={.fd=pidfd,.events=POLLIN}; CHECK(poll(&q,1,0)==0);
 CHECK(a.st_dev!=b.st_dev || a.st_ino!=b.st_ino); CHECK(fstat(before,&again)==0);
 CHECK(a.st_dev==again.st_dev && a.st_ino==again.st_ino);
 puts("PASS: live pidfd survives exec while executable inode changes");
 puts("PASS: old executable descriptor retains original file identity");
 CHECK(write(gate[1],"X\n",2)==2); int st; CHECK(waitpid(p,&st,0)==p && WIFEXITED(st)&&WEXITSTATUS(st)==0);
 CHECK(poll(&q,1,1000)==1 && (q.revents&POLLIN)); puts("PASS: exit detected after exec");
 close(before);close(after);close(pidfd);close(gate[1]);close(ready[0]); return 0;
}
