/* Recorded poses, timing, input and weapon state. Reconstruct missing
   projection depth terms with a test projection. Do not feed recorded decisions to the test. */
#include <stdlib.h>
#include "measure.h"
#include "fixture.h"
#include "restore.h"
static double yaw(const Affine*a){return atan2(a->a[2][0],a->a[2][2]);}
int main(int argc,char**argv){
    assert(argc==5);
    int mode=atoi(argv[1]),gun=atoi(argv[2]),fault=atoi(argv[3]),stop=atoi(argv[4]);
    Trial s={.freq=10000000,.opt=mode!=0};
    World prev={0};
    int idx=0;
    double r[64];
    while(fread(r,sizeof r,1,stdin)){
        World e={.thread=r[1],.camMask=1,.gunMask=0x7fff,.reader=r[6],.mouseOK=1,.fix=r[5],
          .left=r[3],.right=r[4],.priorP=r[2],.latch=r[7],.mx=r[8],.my=r[9]};
        e.t=llround(r[0]*10000.);
        e.c[0]=(Pose){{r[10],r[11],r[12]},{r[13],r[14],r[15]},{r[16],r[17],r[18]}};
        for(int k=0;k<15;k++)e.w[k]=(Timer){r[34+2*k],r[35+2*k]};
        View original=restore(r,e.c[0]),local=original;
        if(mode==3)e.w[gun].b=0;
        if(mode==4)local.worldToClip.a[0][0]+=2;
        if(mode==5 && idx>=fault)e.mx+=2048;
        if(idx==fault){
            if(mode==6)e.right=0;
            if(mode==7)e.t+=300000;
            if(mode==8)e.w[gun].a=e.w[gun].b=.46666667f;
            if(mode==9)local.zoom=.25f;
            if(mode==10)local.viewToWorld.a[2][1]=NAN;
            if(mode==11)e.priorP++;
            if(mode==12)e.thread++;
            if(mode==13)e.fix=0;
            if(mode==14)e.gunMask^=(1u<<gun);
            if(mode==15)e.w[gun].b+=1.f/30;
        }
        if(mode==16 && e.w[gun].b>.46)e.w[gun].a=12.f/30;
        if(mode==17)e.w[(gun+1)%15]=e.w[gun];
        inspectView(&local,&e.view);
        if(mode<3)assert(e.view.consistent);
        int apply=compareView(&s,prev.t?&prev:NULL,&e,15,&local);
        assert(apply==e.applied);
        if(apply){
            assert(e.stage<s.steps && e.phase>0 && e.calibrated);
            verifyLocal(&local,&original);
            assert(fabs(yaw(&local.viewToWorld)-yaw(&original.viewToWorld))<1e-8);
            assert(mode==1||mode==2||(mode>=5 && mode<=15 && idx!=fault));
        } else if(mode<3)assert(!memcmp(&local,&original,sizeof original));
        double out[]={e.pan,e.calibrated,e.state,e.stage,e.applied,e.sentPitch,e.sentY,
                      e.completed,e.startSteps,degPitch(&original.viewToWorld),e.refire,e.handoff,e.recentTap,e.downAgeMs,
                      apply?local.viewToWorld.a[3][0]:original.viewToWorld.a[3][0],
                      apply?local.viewToWorld.a[3][2]:original.viewToWorld.a[3][2],
                      e.startAim,e.kick,e.aimError,e.heightError};
        assert(fwrite(out,sizeof out,1,stdout)==1);
        prev=e;
        if(++idx==stop)break;
    }
    assert(idx==stop);
    return 0;
}
