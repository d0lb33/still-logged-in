// Cloth and shade for things/walkers.py. Built by it into build/things/walkers/. No libraries.
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef float f32;
static inline f32 dot(const f32*a,const f32*b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}

// One frame of cloth. Small steps, one sweep of the constraints in each.
// caps: 8 floats each (ax ay az bx by bz ra rb), at the start and end of the frame. mask: which capsules each point meets.
// inner: capsules that push a point toward the body's own axis instead of away (an arm hanging against a coat).
void frame(int nv,f32*x,f32*v,const f32*w,int nc,const int*c,const f32*rest,const f32*alpha,
           int nk,const f32*k0,const f32*k1,const unsigned*mask,const unsigned*inner,const f32*axis0,const f32*axis1,
           const f32*p0,const f32*p1,const f32*pw,const f32*nrm,const f32*wind,f32 drag,f32 damp,f32 mu,f32 gravity,
           int np,const int*pairs,f32 thick,f32 dt,int sub){
  f32 h=dt/sub; f32*q=malloc(sizeof(f32)*3*nv); f32*k=malloc(sizeof(f32)*8*(nk+1)),*d=malloc(sizeof(f32)*8*(nk+1));
  for(int i=0;i<8*nk;i++) d[i]=(k1[i]-k0[i])/sub;
  f32 keep=1.f-damp*h;
  for(int s=0;s<sub;s++){
    f32 t=(s+1.f)/sub;
    for(int i=0;i<8*nk;i++) k[i]=k0[i]+(k1[i]-k0[i])*t;
    f32 ax[6]; for(int i=0;i<6;i++) ax[i]=axis0[i]+(axis1[i]-axis0[i])*t;
    for(int i=0;i<nv;i++){
      f32*X=x+3*i,*V=v+3*i,*Q=q+3*i; Q[0]=X[0];Q[1]=X[1];Q[2]=X[2];
      if(w[i]==0){for(int a=0;a<3;a++)X[a]=p0[3*i+a]+(p1[3*i+a]-p0[3*i+a])*t;continue;}
      const f32*n=nrm+3*i; f32 r=(wind[0]-V[0])*n[0]+(wind[1]-V[1])*n[1]+(wind[2]-V[2])*n[2];
      f32 g=r*drag*h; if(g>2)g=2; if(g<-2)g=-2;
      for(int a=0;a<3;a++)V[a]=(V[a]+g*n[a])*keep;
      V[2]-=gravity*h;
      f32 sp=sqrtf(dot(V,V)); if(sp>9.f){f32 m=9.f/sp;V[0]*=m;V[1]*=m;V[2]*=m;}
      for(int a=0;a<3;a++)X[a]+=V[a]*h;
      if(pw[i]>0) for(int a=0;a<3;a++){f32 T=p0[3*i+a]+(p1[3*i+a]-p0[3*i+a])*t; X[a]+=(T-X[a])*pw[i];}
    }
    for(int e=0;e<nc;e++){
      int i=c[2*e],j=c[2*e+1]; f32 wi=w[i],wj=w[j]; if(wi+wj==0)continue;
      f32*A=x+3*i,*B=x+3*j; f32 u[3]={B[0]-A[0],B[1]-A[1],B[2]-A[2]}; f32 l=sqrtf(dot(u,u))+1e-9f;
      f32 m=(l-rest[e])/(l*(wi+wj+alpha[e]));
      for(int a=0;a<3;a++){A[a]+=wi*m*u[a];B[a]-=wj*m*u[a];}
    }
    for(int e=0;e<np;e++){
      int i=pairs[2*e],j=pairs[2*e+1]; f32*A=x+3*i,*B=x+3*j; f32 u[3]={B[0]-A[0],B[1]-A[1],B[2]-A[2]}; f32 l=dot(u,u);
      if(l>=thick*thick||l<1e-12f)continue; l=sqrtf(l); f32 wi=w[i],wj=w[j]; if(wi+wj==0)continue;
      f32 m=.5f*(thick-l)/(l*(wi+wj)); for(int a=0;a<3;a++){A[a]-=wi*m*u[a];B[a]+=wj*m*u[a];}
    }
    for(int i=0;i<nv;i++){
      if(w[i]==0)continue; f32*X=x+3*i; unsigned M=mask[i],I=inner[i];
      for(int c_=0;c_<nk;c_++){
        unsigned bit=1u<<c_; if(!((M|I)&bit))continue;
        const f32*K=k+8*c_; f32 u[3]={K[3]-K[0],K[4]-K[1],K[5]-K[2]},p[3]={X[0]-K[0],X[1]-K[1],X[2]-K[2]};
        f32 L=dot(u,u),s_=L>1e-10f?dot(u,p)/L:0; s_=s_<0?0:s_>1?1:s_;
        f32 r=K[6]+(K[7]-K[6])*s_; f32 n[3]={p[0]-u[0]*s_,p[1]-u[1]*s_,p[2]-u[2]*s_}; f32 D=dot(n,n);
        if(D>=r*r)continue; D=sqrtf(D)+1e-9f; f32 pen=r-D;
        if(I&bit){
          f32 g=(X[2]-ax[2])/(ax[5]-ax[2]+1e-6f); g=g<-1?-1:g>1?1:g;
          f32 o[2]={X[0]-(ax[0]+(ax[3]-ax[0])*g),X[1]-(ax[1]+(ax[4]-ax[1])*g)}; f32 m=sqrtf(o[0]*o[0]+o[1]*o[1])+1e-6f;
          if((n[0]*o[0]+n[1]*o[1])>0){X[0]-=o[0]/m*pen*.35f;X[1]-=o[1]/m*pen*.35f;continue;}
        }
        for(int a=0;a<3;a++){n[a]/=D;X[a]+=n[a]*pen;}
        const f32*DD=d+8*c_; f32 m[3]; for(int a=0;a<3;a++) m[a]=X[a]-q[3*i+a]-(DD[a]+(DD[3+a]-DD[a])*s_);
        f32 mn=dot(m,n); for(int a=0;a<3;a++)m[a]-=mn*n[a]; f32 l=sqrtf(dot(m,m))+1e-9f; f32 f=mu*pen/l; if(f>1)f=1;
        for(int a=0;a<3;a++)X[a]-=m[a]*f;
      }
    }
    for(int i=0;i<3*nv;i++) v[i]=(x[i]-q[i])/h;
  }
  free(q);free(k);free(d);
}

// Points near each other now that are not neighbours in the cloth.
int nearby(int nv,const f32*x,const f32*r0,f32 reach,f32 own,int cap,int*out){
  int H=1<<16,n=0; int*head=malloc(sizeof(int)*H),*next=malloc(sizeof(int)*nv); memset(head,255,sizeof(int)*H);
  #define KEY(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(H-1))
  for(int i=0;i<nv;i++){int a=floorf(x[3*i]/reach),b=floorf(x[3*i+1]/reach),c=floorf(x[3*i+2]/reach);
    for(int p=-1;p<2;p++)for(int q=-1;q<2;q++)for(int r=-1;r<2;r++)
      for(int j=head[KEY(a+p,b+q,c+r)];j>=0;j=next[j]){
        f32 u[3]={x[3*i]-x[3*j],x[3*i+1]-x[3*j+1],x[3*i+2]-x[3*j+2]}; if(dot(u,u)>reach*reach)continue;
        f32 w[3]={r0[3*i]-r0[3*j],r0[3*i+1]-r0[3*j+1],r0[3*i+2]-r0[3*j+2]}; if(dot(w,w)<own*own)continue;
        if(n<cap){out[2*n]=i;out[2*n+1]=j;n++;}
      }
    unsigned k=KEY(a,b,c); next[i]=head[k]; head[k]=i;}
  free(head);free(next); return n;
}

// How open each point is to the sky and street.
typedef struct{f32 lo[3],hi[3];int a,b;}Node;
static Node*N;static int nn;static const f32*TV;static int*ID;static f32*CEN;static int ax_;
static int cmp(const void*a,const void*b){f32 p=CEN[3**(int*)a+ax_],q=CEN[3**(int*)b+ax_];return p<q?-1:p>q;}
static int build(int s,int e){int me=nn++;Node*o=N+me;for(int a=0;a<3;a++){o->lo[a]=1e9;o->hi[a]=-1e9;}
  for(int i=s;i<e;i++)for(int c=0;c<3;c++)for(int a=0;a<3;a++){f32 v=TV[9*ID[i]+3*c+a];if(v<o->lo[a])o->lo[a]=v;if(v>o->hi[a])o->hi[a]=v;}
  if(e-s<=4){o->a=-s-1;o->b=e;return me;}
  int a=0;f32 b=0;for(int i=0;i<3;i++)if(o->hi[i]-o->lo[i]>b){b=o->hi[i]-o->lo[i];a=i;}
  ax_=a;qsort(ID+s,e-s,sizeof(int),cmp);int m=(s+e)/2;int l=build(s,m),r=build(m,e);N[me].a=l;N[me].b=r;return me;}
static f32 hit(const f32*o,const f32*d,f32 far){int st[64],n=0;st[n++]=0;f32 best=far;f32 iv[3]={1/(d[0]+1e-12f),1/(d[1]+1e-12f),1/(d[2]+1e-12f)};
  while(n){Node*q=N+st[--n];f32 t0=0,t1=best;for(int a=0;a<3;a++){f32 p=(q->lo[a]-o[a])*iv[a],r=(q->hi[a]-o[a])*iv[a];if(p>r){f32 z=p;p=r;r=z;}if(p>t0)t0=p;if(r<t1)t1=r;}
    if(t0>t1)continue;if(q->a>=0){st[n++]=q->a;st[n++]=q->b;continue;}
    for(int i=-q->a-1;i<q->b;i++){const f32*T=TV+9*ID[i];f32 e1[3],e2[3],p[3],s[3],r[3];for(int a=0;a<3;a++){e1[a]=T[3+a]-T[a];e2[a]=T[6+a]-T[a];s[a]=o[a]-T[a];}
      p[0]=d[1]*e2[2]-d[2]*e2[1];p[1]=d[2]*e2[0]-d[0]*e2[2];p[2]=d[0]*e2[1]-d[1]*e2[0];f32 D=dot(e1,p);if(fabsf(D)<1e-12f)continue;D=1/D;
      f32 u=dot(s,p)*D;if(u<0||u>1)continue;r[0]=s[1]*e1[2]-s[2]*e1[1];r[1]=s[2]*e1[0]-s[0]*e1[2];r[2]=s[0]*e1[1]-s[1]*e1[0];
      f32 v=dot(d,r)*D;if(v<0||u+v>1)continue;f32 t=dot(e2,r)*D;if(t>1e-4f&&t<best)best=t;}}
  return best;}
void shade(int nv,const f32*p,const f32*n,int nt,const f32*tv,int nd,const f32*dirs,f32 far,f32*out){
  TV=tv;ID=malloc(sizeof(int)*nt);CEN=malloc(sizeof(f32)*3*nt);N=malloc(sizeof(Node)*(2*nt+4));nn=0;
  for(int i=0;i<nt;i++){ID[i]=i;for(int a=0;a<3;a++)CEN[3*i+a]=(tv[9*i+a]+tv[9*i+3+a]+tv[9*i+6+a])/3;}
  build(0,nt);
  for(int i=0;i<nv;i++){const f32*m=n+3*i;f32 a[3]={fabsf(m[0])>.8f?0.f:1.f,fabsf(m[0])>.8f?1.f:0.f,0},t[3],b[3];
    t[0]=a[1]*m[2]-a[2]*m[1];t[1]=a[2]*m[0]-a[0]*m[2];t[2]=a[0]*m[1]-a[1]*m[0];f32 l=1/(sqrtf(dot(t,t))+1e-9f);for(int k=0;k<3;k++)t[k]*=l;
    b[0]=m[1]*t[2]-m[2]*t[1];b[1]=m[2]*t[0]-m[0]*t[2];b[2]=m[0]*t[1]-m[1]*t[0];
    f32 o[3];for(int k=0;k<3;k++)o[k]=p[3*i+k]+m[k]*.004f;f32 sum=0;
    for(int k=0;k<nd;k++){const f32*q=dirs+3*k;f32 d[3];for(int c=0;c<3;c++)d[c]=t[c]*q[0]+b[c]*q[1]+m[c]*q[2];
      f32 g=far;if(d[2]<-1e-3f)g=o[2]/-d[2];f32 h=hit(o,d,far);
      if(h<far&&h<g){f32 u=h/far;sum+=u*u*.8f;}else if(g<far)sum+=.45f+.55f*(g/far);else sum+=1;}
    out[i]=sum/nd;}
  free(ID);free(CEN);free(N);
}
