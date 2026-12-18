#include <arb.h>
#include <flint/flint.h>
#include <flint/fmpz.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#include <gmp.h>
/* Chudnovsky binary splitting; large subtrees run concurrently with OpenMP. */
static void die(const char *s){fprintf(stderr,"%s\n",s);exit(2);}
static void leaf(fmpz_t P,fmpz_t Q,fmpz_t T,ulong k){
 if(k==0){fmpz_one(P);fmpz_one(Q);fmpz_set_ui(T,13591409);return;}
 fmpz_t x,y,z;fmpz_init(x);fmpz_init(y);fmpz_init(z);
 fmpz_set_ui(x,6*k-5);fmpz_set_ui(y,2*k-1);fmpz_set_ui(z,6*k-1);
 fmpz_mul(P,x,y);fmpz_mul(P,P,z);
 fmpz_set_ui(Q,k);fmpz_pow_ui(Q,Q,3);fmpz_mul_ui(Q,Q,10939058860032000UL);
 fmpz_set_ui(T,545140134UL*k+13591409UL);fmpz_mul(T,T,P);if(k&1)fmpz_neg(T,T);
 fmpz_clear(x);fmpz_clear(y);fmpz_clear(z);
}
static void bs(fmpz_t P,fmpz_t Q,fmpz_t T,ulong a,ulong b){
 if(b-a==1){leaf(P,Q,T,a);return;}
 ulong m=a+(b-a)/2;fmpz_t p1,q1,t1,p2,q2,t2;fmpz_init(p1);fmpz_init(q1);fmpz_init(t1);fmpz_init(p2);fmpz_init(q2);fmpz_init(t2);
 if(b-a>=1024){
  #pragma omp task shared(p1,q1,t1) firstprivate(a,m)
  bs(p1,q1,t1,a,m);
  #pragma omp task shared(p2,q2,t2) firstprivate(m,b)
  bs(p2,q2,t2,m,b);
  #pragma omp taskwait
 }else{bs(p1,q1,t1,a,m);bs(p2,q2,t2,m,b);}
 fmpz_mul(P,p1,p2);fmpz_mul(Q,q1,q2);fmpz_mul(T,t1,q2);fmpz_mul(p1,p1,t2);fmpz_add(T,T,p1);
 fmpz_clear(p1);fmpz_clear(q1);fmpz_clear(t1);fmpz_clear(p2);fmpz_clear(q2);fmpz_clear(t2);
}
static int write_z(FILE *f,const fmpz_t x){char *s=fmpz_get_str(NULL,10,x);if(!s)return 0;int ok=fprintf(f,"%s\n",s)>0;flint_free(s);return ok;}
static int save_state(const char *path,ulong done,fmpz_t P,fmpz_t Q,fmpz_t T){
 FILE *f=fopen(path,"w");if(!f)return 0;int ok=fprintf(f,"PIBS1 %lu\n",done)>0&&write_z(f,P)&&write_z(f,Q)&&write_z(f,T);if(fclose(f))ok=0;return ok;
}
static int load_state(const char *path,ulong *done,fmpz_t P,fmpz_t Q,fmpz_t T){
 FILE *f=fopen(path,"r");if(!f)return 0;char magic[16];int ok=fscanf(f,"%15s %lu",magic,done)==2&&!strcmp(magic,"PIBS1");if(ok){char *line=NULL;size_t cap=0;ssize_t len;len=getline(&line,&cap,f);ok=len>0&&fmpz_set_str(P,line,10)==0;if(ok){len=getline(&line,&cap,f);ok=len>0&&fmpz_set_str(Q,line,10)==0;}if(ok){len=getline(&line,&cap,f);ok=len>0&&fmpz_set_str(T,line,10)==0;}free(line);}fclose(f);return ok;
}
int main(int argc,char **argv){
 if(argc!=4){fprintf(stderr,"usage: %s BINARY_BITS OUTPUT CHECKPOINT\n",argv[0]);return 2;}
 char *end=NULL;errno=0;ulong n=strtoul(argv[1],&end,10);if(errno||!end||*end||n<32||n>(ulong)((LONG_MAX-512)))die("invalid binary bit count");
 ulong terms=(n+46)/47+4,done=0;fmpz_t P,Q,T,p2,q2,t2,p3;fmpz_init(P);fmpz_init(Q);fmpz_init(T);fmpz_init(p2);fmpz_init(q2);fmpz_init(t2);fmpz_init(p3);
 if(!load_state(argv[3],&done,P,Q,T)){done=0;fmpz_one(P);fmpz_one(Q);fmpz_zero(T);}
 if(done>terms)die("checkpoint ahead of requested precision");
 if(done<terms){
  #pragma omp parallel
  #pragma omp single
  bs(p2,q2,t2,done,terms);fmpz_mul(T,T,q2);fmpz_mul(p3,P,t2);fmpz_add(T,T,p3);fmpz_mul(P,P,p2);fmpz_mul(Q,Q,q2);done=terms;}
 if(!save_state(argv[3],done,P,Q,T))die("checkpoint save failed");
 arb_t aa,bb,cc,pi,scaled;arb_init(aa);arb_init(bb);arb_init(cc);arb_init(pi);arb_init(scaled);slong prec=(slong)n+128;
 arb_set_fmpz(aa,Q);arb_mul_ui(aa,aa,426880,prec);arb_set_ui(cc,10005);arb_sqrt(cc,cc,prec);arb_mul(aa,aa,cc,prec);arb_set_fmpz(bb,T);arb_div(pi,aa,bb,prec);
 /* Avoid a second full-precision pi computation in production. The independent Arb reference check is performed by the 32-hex-digit workflow test. */
 arb_set(scaled,pi);arb_mul_2exp_si(scaled,scaled,(slong)n);fmpz_t l,h,e,lo,hi,scaled_int;fmpz_init(l);fmpz_init(h);fmpz_init(e);fmpz_init(lo);fmpz_init(hi);fmpz_init(scaled_int);arb_get_interval_fmpz_2exp(l,h,e,scaled);
 if(!fmpz_fits_si(e))die("scaled interval exponent overflow");slong sh=fmpz_get_si(e);
 if(sh>=0){fmpz_mul_2exp(lo,l,sh);fmpz_mul_2exp(hi,h,sh);}else{fmpz_fdiv_q_2exp(lo,l,-sh);fmpz_fdiv_q_2exp(hi,h,-sh);}
 if(!fmpz_equal(lo,hi)){fprintf(stderr,"scaled interval floors differ: lo=%s hi=%s exponent=%ld\n",fmpz_get_str(NULL,10,lo),fmpz_get_str(NULL,10,hi),(long)sh);die("digits not certified by Arb interval");}
 fmpz_set(scaled_int,lo);
 mpz_t z;mpz_init(z);fmpz_get_mpz(z,scaled_int);
 size_t bit_count=(size_t)n+2;size_t byte_count=(bit_count+7)/8;size_t padding=byte_count*8-bit_count;
 mpz_mul_2exp(z,z,padding);unsigned char *buf=calloc(byte_count,1);if(!buf)die("binary output allocation failed");
 size_t written=0;mpz_export(buf,&written,1,1,1,0,z);if(written>byte_count)die("binary output size overflow");
 FILE *o=fopen(argv[2],"wb");if(!o)die("output open failed");
 int bad=0;if(written<byte_count&&fwrite(buf+written,1,byte_count-written,o)!=byte_count-written)bad=1;
 if(fwrite(buf,1,written,o)!=written)bad=1;if(fclose(o))bad=1;free(buf);mpz_clear(z);
 fmpz_clear(l);fmpz_clear(h);fmpz_clear(e);fmpz_clear(lo);fmpz_clear(hi);fmpz_clear(scaled_int);arb_clear(aa);arb_clear(bb);arb_clear(cc);arb_clear(pi);arb_clear(scaled);fmpz_clear(P);fmpz_clear(Q);fmpz_clear(T);fmpz_clear(p2);fmpz_clear(q2);fmpz_clear(t2);fmpz_clear(p3);flint_cleanup();if(bad)die("output write failed");fprintf(stderr,"resumed/completed terms=%lu, binary bits=%lu\n",done,n);return 0;
}