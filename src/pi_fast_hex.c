#include <arb.h>
#include <flint/flint.h>
#include <flint/fmpz.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#include <unistd.h>
static void die(const char *s){fprintf(stderr,"%s\n",s);exit(2);}
static void scale_floor(fmpz_t r,const fmpz_t x,const fmpz_t e){
 if(!fmpz_fits_si(e))die("scaling exponent overflow");
 slong k=fmpz_get_si(e);
 if(k>=0)fmpz_mul_2exp(r,x,(ulong)k);else fmpz_fdiv_q_2exp(r,x,(ulong)(-k));
}
int main(int argc,char **argv){
 if(argc!=3){fprintf(stderr,"usage: %s HEX_DIGITS OUTPUT\n",argv[0]);return 2;}
 char *end=NULL;errno=0;unsigned long n=strtoul(argv[1],&end,10);
 if(errno||!end||*end||n<1||n>(unsigned long)((LONG_MAX-128)/4))die("invalid hexadecimal digit count");
 long cpus=sysconf(_SC_NPROCESSORS_ONLN);slong threads=cpus>0?(slong)cpus:1;
 flint_set_num_threads(threads);fprintf(stderr,"FLINT threads: %ld; CPUs: %ld\n",(long)threads,cpus);
 slong prec=(slong)(4*n)+128;arb_t pi;arb_init(pi);arb_const_pi(pi,prec);
 fmpz_t a,b,e,shift,lo,hi;fmpz_init(a);fmpz_init(b);fmpz_init(e);fmpz_init(shift);fmpz_init(lo);fmpz_init(hi);
 arb_get_interval_fmpz_2exp(a,b,e,pi);fmpz_add_si(shift,e,(slong)(4*n));
 scale_floor(lo,a,shift);scale_floor(hi,b,shift);
 if(!fmpz_equal(lo,hi))die("requested hexadecimal digits are not certified by the Arb interval");
 char *s=fmpz_get_str(NULL,16,lo);
 if(!s||strlen(s)!=(size_t)n+1||s[0]!='3')die("unexpected hexadecimal output length");
 FILE *f=fopen(argv[2],"w");if(!f)die("cannot open output file");
 int bad=fprintf(f,"3.%s\n",s+1)<0;if(fclose(f)!=0)bad=1;
 flint_free(s);fmpz_clear(a);fmpz_clear(b);fmpz_clear(e);fmpz_clear(shift);fmpz_clear(lo);fmpz_clear(hi);arb_clear(pi);flint_cleanup();
 if(bad)die("failed writing output");return 0;
}