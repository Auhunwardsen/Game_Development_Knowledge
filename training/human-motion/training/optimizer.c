#include <stdint.h>
#include <math.h>
/* One online SGD step = one sample's full readout gradient update.
   Frozen hidden projection; normalized update and anchor penalty. */
uint64_t update(float *w,const float *anchor,const float *h,const float *y,
                int n,int d,int k,int steps,int offset,float lr,float reg,uint64_t seed){
  float err[128];
  for(int s=0;s<steps;s++){
    seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
    int i=seed%n;const float *x=h+i*d,*t=y+i*k;
    float norm=0.001f;
    for(int j=0;j<d;j++)norm+=x[j]*x[j];
    for(int q=0;q<k;q++)err[q]=-t[q];
    for(int j=0;j<d;j++)for(int q=0;q<k;q++)err[q]+=x[j]*w[j*k+q];
    float a=lr/(norm*(1.0f+(offset+s)/200000.0f));
    for(int j=0;j<d;j++)for(int q=0;q<k;q++){
      int z=j*k+q;w[z]-=a*(x[j]*err[q]+reg*(w[z]-anchor[z]));
    }
  }return seed;
}
