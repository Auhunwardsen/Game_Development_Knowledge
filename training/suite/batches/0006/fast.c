// Adam trainer for a NI-h-h-2 ReLU network that corrects straight-line prediction. Same loss as batch 0003 train.py.
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define B 256
#ifndef NI
#define NI 14
#endif
static inline uint64_t rn(uint64_t*s){uint64_t x=*s;x^=x<<13;x^=x>>7;x^=x<<17;return *s=x;}
static void mm(const float*restrict a,const float*restrict w,const float*restrict b,float*restrict y,int n,int m){ // B x n times n x m + bias
 for(int r=0;r<B;r++){float*restrict q=y+r*m;memcpy(q,b,m*4);for(int i=0;i<n;i++){float v=a[r*n+i];const float*restrict k=w+i*m;for(int j=0;j<m;j++)q[j]+=v*k[j];}}}
static void back(const float*restrict a,const float*restrict g,float*restrict gw,float*restrict gb,int n,int m){
 memset(gw,0,n*m*4);memset(gb,0,m*4);for(int r=0;r<B;r++){const float*restrict q=g+r*m;for(int j=0;j<m;j++)gb[j]+=q[j];for(int i=0;i<n;i++){float v=a[r*n+i];float*restrict k=gw+i*m;for(int j=0;j<m;j++)k[j]+=v*q[j];}}}
static void up(const float*restrict g,const float*restrict w,float*restrict o,const float*restrict act,int n,int m){ // g(Bxm) * w^T(m x n)
 for(int r=0;r<B;r++)for(int i=0;i<n;i++){float s=0;const float*restrict k=w+i*m;const float*restrict q=g+r*m;for(int j=0;j<m;j++)s+=q[j]*k[j];o[r*n+i]=act[r*n+i]>0?s:0;}}
void train(float*W,int h,const float*X,const float*Y,const float*M,int n,long steps,double lr,double anchor,uint64_t seed){
 int P=NI*h+h+h*h+h+h*2+2;float*w[6],*g[6];int len[6]={NI*h,h,h*h,h,h*2,2};
 float*G=malloc(P*4),*m=calloc(P,4),*s=calloc(P,4),*W0=malloc(P*4);memcpy(W0,W,P*4);float*p=W,*q=G;for(int i=0;i<6;i++){w[i]=p;g[i]=q;p+=len[i];q+=len[i];}
 float*x=malloc(B*NI*4),*a1=malloc(B*h*4),*a2=malloc(B*h*4),*g1=malloc(B*h*4),*g2=malloc(B*h*4),o[B*2],d[B*2];int id[B];seed|=1;for(int i=0;i<9;i++)rn(&seed);double b1=1,b2=1;
 for(long t=1;t<=steps;t++){
  for(int r=0;r<B;r++){id[r]=rn(&seed)%n;memcpy(x+r*NI,X+(long)id[r]*NI,NI*4);}
  mm(x,w[0],w[1],a1,NI,h);for(int i=0;i<B*h;i++)a1[i]=a1[i]>0?a1[i]:0;mm(a1,w[2],w[3],a2,h,h);for(int i=0;i<B*h;i++)a2[i]=a2[i]>0?a2[i]:0;mm(a2,w[4],w[5],o,h,2);
  for(int r=0;r<B;r++){const float*e=M+(long)id[r]*3,*y=Y+(long)id[r]*2;float k=e[2]*6,u=e[0]*e[2]+o[r*2]*k-y[0],v=e[1]*e[2]+o[r*2+1]*k-y[1],l=sqrtf(u*u+v*v);l=(l>.1f?l:.1f);k/=l*B;d[r*2]=u*k;d[r*2+1]=v*k;}
  back(a2,d,g[4],g[5],h,2);up(d,w[4],g2,a2,h,2);back(a1,g2,g[2],g[3],h,h);up(g2,w[2],g1,a1,h,h);back(x,g1,g[0],g[1],NI,h);
  b1*=.9;b2*=.999;float R=lr*.5*(1+cos(M_PI*t/steps))/(1-b1),C=1/sqrt(1-b2),A=anchor;
  for(int i=0;i<P;i++){float z=G[i]+A*(W[i]-W0[i]);m[i]=.9f*m[i]+.1f*z;s[i]=.999f*s[i]+.001f*z*z;W[i]-=R*m[i]/(sqrtf(s[i])*C+1e-8f);}
 }
 free(G);free(m);free(s);free(W0);free(x);free(a1);free(a2);free(g1);free(g2);}
