#pragma once
static View restore(const double*r,Pose c){
    View t=buildPose(c);
    t.projection.a[0][0]=r[19];t.projection.a[1][1]=r[20];t.zoom=r[21];
    t.invProjection.a[0][0]=1/r[19];t.invProjection.a[1][1]=1/r[20];
    memcpy(&t.viewToWorld,r+22,sizeof(Affine));
    for(int i=0;i<3;i++){
        for(int j=0;j<3;j++)t.worldToView.a[i][j]=t.viewToWorld.a[j][i];
        t.worldToView.a[3][i]=-dp(t.viewToWorld.a[i],t.viewToWorld.a[3]);
    }
    Matrix w=full(&t.worldToView),b=full(&t.viewToWorld);
    t.worldToClip=product(&w,&t.projection);t.clipToWorld=product(&t.invProjection,&b);
    return t;
}
