/* Integration test using original render timings, views and timer observations.
   The platform shim stands in for Windows, including the clock and buttons. */
#define TEST
#include "mock.h"
#include "fixture.h"
#include "restore.h"
#include "under_test.h"
static void Sleep(int n){clockMs+=n;}
static View raw;
static int sent;
static void draw(void*r,const void*v,void*a,void*b,const void*z){
    (void)r;(void)a;(void)b;(void)z;
    const View*view=v;
    if(v!=&raw){verifyLocal(view,&raw);sent++;}
    const Affine*c=&view->viewToWorld;
    double values[]={v!=&raw,degPitch(c),c->a[3][0],c->a[3][1],c->a[3][2]};
    assert(fwrite(values,sizeof values,1,stdout)==1);
}
static void flip(void*r,HWND h,const RECT*s,const RECT*d){
    (void)r;(void)h;(void)s;(void)d;flips++;
}
static void* GetProcAddress(HMODULE m,const char*name){
    assert(m==game);
    if(!strcmp(name,WORLD_SYM))return draw;
    assert(!strcmp(name,PRESENT_SYM));return flip;
}
static void put(Byte*p,U v){memcpy(p,&v,sizeof v);}
int main(void){
    pid=35;refs.base=(U)game;refs.mouse=(U)mouseData;
    originalDraw=draw;originalFlip=flip;
    Byte*cam=heap;
    put(cam,refs.base+CAM_A);put(cam+80,refs.base+CAM_B);
    for(int i=0;i<15;i++){
        Byte*g=heap+(i+1)*128;
        put(g,refs.base+GUN_A);put(g+8,refs.base+GUN_B);
    }
    assert(discover(NULL,10000000,0,NULL)&&refs.nc==1&&refs.nw==15);
    put(game+WORLD_RVA,(U)draw);put(game+PRESENT_RVA,(U)flip);
    assert(change(NULL,1));
    playMode=active=1;trial=(Trial){.freq=10000000,.opt=1};
    double r[64];
    while(fread(r,sizeof r,1,stdin)){
        clockMs=llround(r[0]*10000.);
        assert(npresent==(int)r[2]);
        mockLeft=r[3];heldRMB=r[4];
        mouseData[0x390c1]=r[5];mouseData[0x3b350]=r[6];
        put(mouseData+0x390d0,(U)r[7]);put(mouseData+0x390f0,(U)r[8]);put(mouseData+0x390f8,(U)r[9]);
        Pose c={{r[10],r[11],r[12]},{r[13],r[14],r[15]},{r[16],r[17],r[18]}};
        memcpy(cam+0x2c,&c,sizeof c);
        for(int i=0;i<15;i++){
            float x=r[34+i*2],y=r[35+i*2];
            memcpy((Byte*)refs.gun[i]+0x24,&x,4);memcpy((Byte*)refs.gun[i]+0x34,&y,4);
        }
        raw=restore(r,c);
        View before=raw;
        ((Draw)word(game+WORLD_RVA))(heap,&raw,NULL,NULL,NULL);
        assert(!memcmp(&before,&raw,sizeof raw));
        ((Flip)word(game+PRESENT_RVA))(heap,game,NULL,NULL);
    }
    drain();assert(change(NULL,0));
    assert(!mixed && !writers && flips==5252 && sent==1289 && playChanges==1289);
    assert(playShots==16 && playHandoffs==1 && trackedGun==15);
    assert(cached() && playReferencesValid());
    put((Byte*)refs.gun[1],0);
    assert(!cached() && playReferencesValid());
    put((Byte*)refs.gun[14],0);
    assert(!playReferencesValid());
    return 0;
}
