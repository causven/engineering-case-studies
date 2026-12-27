#define _GNU_SOURCE
#include <pthread.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d\n",__LINE__); exit(1); } } while(0)
static pthread_barrier_t barrier;
static pid_t tid;
static void sync_point(void) { int r=pthread_barrier_wait(&barrier); CHECK(r==0 || r==PTHREAD_BARRIER_SERIAL_THREAD); }
static void *worker(void *arg) { (void)arg; tid=(pid_t)syscall(SYS_gettid); CHECK(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)==0); sync_point(); sync_point(); return NULL; }
static int sample(pid_t t) { char path[128],line[512]; int n=-1; snprintf(path,sizeof path,"/proc/self/task/%ld/status",(long)t); FILE *f=fopen(path,"r"); CHECK(f); while(fgets(line,sizeof line,f)) if(sscanf(line,"NoNewPrivs: %d",&n)==1) break; CHECK(fclose(f)==0 && n>=0); return n; }
int main(void) { if(prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0)!=0) {puts("SKIP: inherited NoNewPrivs");return 77;} pthread_t t; CHECK(pthread_barrier_init(&barrier,NULL,2)==0); CHECK(pthread_create(&t,NULL,worker,NULL)==0); sync_point(); int a=sample(getpid()),b=sample(tid); printf("Leader NoNewPrivs=%d; worker NoNewPrivs=%d\n",a,b); CHECK(a==0&&b==1); sync_point(); CHECK(pthread_join(t,NULL)==0); CHECK(pthread_barrier_destroy(&barrier)==0); puts("PASS: leader status cannot establish thread-wide policy"); return 0; }
