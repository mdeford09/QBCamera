"""Regression tests on the original 0.7.1 take, both 0.7.2 takes, the 0.7.3 shotgun and the 0.8.0 through 0.8.2 pistol takes and the 0.8.3 mixed capture.
Usage: python -B source/replay.py path/to/logs output_directory
"""
import csv,sys,subprocess,tempfile,struct,os,math,io,contextlib
from pathlib import Path
import analyze
root=Path(sys.argv[1]); out=Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=True)
cases=[
 ('071_pistol','QBCamera071_*164309*0001.log',5794,0,14,[(1360,1448),(1725,1814),(2072,2162)]),
 ('072_pistol','QBCamera072_*165707*0001.log',5728,13,14,[(336,426),(556,645),(750,839),(1041,1131)]),
 ('072_shotgun','QBCamera072_*165905*0002.log',5891,13,11,[(236,306),(522,593),(808,879),(1056,1125)]),
 ('073_shotgun','QBCamera073_*171545*0001.log',5544,14,11,[(243,304),(533,596),(753,815),(968,1030),(1260,1320)])]
def read(fn,n):
    rows={};weapons={}
    with open(fn,encoding='ascii') as f:
        for r in csv.reader(f):
            if not r or r[0] not in ('W','R','D','C','V','X','B'):continue
            i=int(r[1])
            if r[0]=='W':
                weapons[int(r[2])]=r[3:]
            else:
                rows.setdefault(i,{})[r[0]]=r
            if r[0]=='D':
                assert r[2:4]==['1','1']
                rows[i]['weapons']=[v for k in range(15) for v in weapons[k]]
    assert len(rows)==n
    buf=[]
    for i in range(n):
        frame=rows[i];r=frame['R']
        assert int(r[14],16)==1 and int(r[15],16)==0x7fff
        fields=([r[k] for k in (2,3,4,7,8,9,10,11,12,13)]+frame['C'][3:]+frame['D'][8:17]
                +frame['V'][3:]+frame['X'][3:]+frame['weapons'])
        buf.append(list(map(float,fields)))
    return buf,rows
def run(data,mode,gun,cut):
    raw=b''.join(struct.pack('=64d',*fields) for fields in data)
    b=subprocess.run([binary,str(mode),str(gun),str(cut),str(len(data))],input=raw,
        stdout=subprocess.PIPE,check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}).stdout
    return list(struct.iter_unpack('=20d',b))
def jump(a):return max(abs(x-y) for x,y in zip(a,a[1:]))
def test(name,pattern,n,gun,length,windows):
    fn,=root.glob(pattern)
    data,rows=read(fn,n)
    with contextlib.redirect_stdout(io.StringIO()):
        result=analyze.run(fn)
    assert len(result)==len(windows) and all(a[1] for a in result)
    cut=windows[1][0]+10
    r=run(data,1,gun,cut)
    expected={i for x,y in windows for i in range(x+1,y)}
    assert {i for i,a in enumerate(r) if a[4]}==expected
    assert {i for i,a in enumerate(r) if a[7]}=={y for x,y in windows}
    assert {i for i,a in enumerate(r) if a[8]}=={x for x,y in windows}
    with open(out/(name+'.csv'),'w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['shot','ms','original_pitch','preview_pitch','applied','step'])
        for j,(x,y) in enumerate(windows):
            assert r[x][8]==length and r[y][3]==length and r[y][7]==2
            assert abs(data[y][34+2*gun])<1.e-6
            assert abs(data[y][35+2*gun]-(14-length)/30)<1.e-6
            original=[a[9] for a in r[x:y+1]];sent=[a[5] for a in r[x:y+1]]
            assert sent[0]==original[0] and sent[-1]==original[-1]
            assert jump(sent)<.36
            if name in ('072_pistol','073_shotgun') and j:
                old=[rows[i]['B'] for i in range(x,y+1)]
                assert max(abs(float(z[8])-r[x+l][5]) for l,z in enumerate(old))<.005
                assert max(abs(float(z[9])-r[x+l][6]) for l,z in enumerate(old))<.0004
            for i in range(x,y+1):
                w.writerow([j+1,round(data[i][0]-data[x][0],5),round(r[i][9],9),round(r[i][5],9),int(r[i][4]),int(r[i][3])])
            print('%s shot %d, %.2f ms, %d adjusted, largest pitch change %.5f deg before and %.5f deg after'%(
                name,j+1,data[y][0]-data[x][0],sum(a[4] for a in r[x:y+1]),jump(original),jump(sent)))
    for mode in [0,3,4,16,17]:
        trial=run(data,mode,gun,cut)
        assert not any(a[4] or a[7]==2 for a in trial)
    if name=='071_pistol':
        trial=run(data[1200:],2,gun,cut)
        assert not any(a[0] for a in trial)
        assert sum(a[4] for a in trial)==len(expected)
    for mode in range(5,16):
        trial=run(data[:windows[2][1]+1],mode,gun,cut)
        assert sum(a[4] for a in trial[windows[1][0]:cut])==9
        assert not any(a[4] for a in trial[cut:windows[2][0]+1])
        assert trial[-1][7]==2 and sum(a[7]==2 for a in trial)==2
    return data[:windows[1][1]+8]
def test_fast():
    fn,=root.glob('QBCamera080_*173216*0003.log')
    data,rows=read(fn,5155)
    windows=[(127,176),(176,241),(241,306),(306,381),
             (914,1000),(1044,1130),(1225,1285),(1285,1361)]
    starts={x for x,y in windows}
    rests={y for x,y in windows}-starts
    changes={i for x,y in windows for i in range(x+1,y)}
    overlaps=starts & {y for x,y in windows}
    with contextlib.redirect_stdout(io.StringIO()) as text:
        result=analyze.run(fn)
    assert len(result)==8 and 'followed by another shot 4, reached rest 4' in text.getvalue()
    old={i for i,z in rows.items() if int(z['B'][7])}
    assert old=={i for x,y in (windows[0],windows[4],windows[5]) for i in range(x+1,y)}
    r=run(data,1,14,0)
    assert {i for i,a in enumerate(r) if a[4]}==changes
    assert {i for i,a in enumerate(r) if a[7]==2}==rests
    assert {i for i,a in enumerate(r) if a[8]}==starts
    assert {i for i,a in enumerate(r) if a[10]}==overlaps
    assert {i for i,a in enumerate(r) if a[11]}==overlaps
    assert all(r[i][5]==r[i][9] for i in starts|rests)
    assert all(abs(float(rows[i]['B'][8])-r[i][5])<.0001 for i in old)
    assert all(abs(float(rows[i]['B'][9])-r[i][6])<.0001 for i in old)
    print('080 moving pistol, %d calls. Logged copies %d, replay copies %d. All 8 kicks and 4 rest views unchanged.'%(len(r),len(old),len(changes)))
    with open(out/'080_fast.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['shot','elapsed_ms','original_pitch','live_080','replay_083','original_recoil_model','replay_recoil_model'])
        for num,(x,y) in enumerate(windows,1):
            last=y-int(y in starts)
            original=[];updated=[]
            for i in range(x,last+1):
                fx,fy,fz=data[i][13:16]
                pitch=math.atan2(fy,math.hypot(fx,fz))
                recoil=math.degrees(math.asin(.32*data[i][62]*math.cos(pitch)))
                original.append(recoil)
                updated.append(recoil+r[i][5]-r[i][9])
                w.writerow([num,round(data[i][0]-data[x][0],5),r[i][9],float(rows[i]['B'][8]),r[i][5],recoil,updated[-1]])
            assert jump(original)>.55 and jump(updated)<.16
            print('080 shot %d, %.2f ms to %s, %d adjusted, largest modeled recoil step %.5f -> %.5f deg'%(
                num,data[y][0]-data[x][0],'next kick' if y in starts else 'rest',y-x-1,jump(original),jump(updated)))
    plain=run(data,0,14,0)
    assert all(not a[4] and not a[11] for a in plain)
    assert {i for i,a in enumerate(plain) if a[10]}==overlaps
    assert {i for i,a in enumerate(plain) if a[7]==1}==rests
    # Lose the first shot, then recover at the following valid nonzero reset.
    missing=[row.copy() for row in data[:382]]
    for i in range(118,128):missing[i][3]=0
    retry=run(missing,1,14,0)
    assert not any(a[4] for a in retry[:177])
    assert retry[176][10:12] == (1,0) and retry[381][7]==2
    # At a valid refire, simulate a missing click, zoom change, one clock,
    # wrong profile, a second candidate, or the wrong weapon slot.
    for fault in range(6):
        alt=[row.copy() for row in data[:241]]
        z=alt[176]
        if fault==0:
            for i in range(171,177):alt[i][3]=0
        if fault==1:z[21]=.25
        if fault==2:z[63]=alt[175][63]
        if fault==3:z[62]=11/30
        if fault==4:z[60:62]=z[62:64]
        if fault==5:z[60:62]=z[62:64];z[62:64]=alt[175][62:64]
        bad=run(alt,1,14,0)
        assert bad[175][4] and bad[176][2]<0 and not any(a[4] or a[11] for a in bad[176:])
    print('080 plain capture, restart after a missed shot and six invalid refire cases passed.')
    # Rotate player and renderer in lockstep, preserving all other data.
    # A sudden turn must still fall back even when X input is present.
    for degrees in (12,180):
        alt=[row.copy() for row in data[:176]]
        z=alt[150]
        c=math.cos(math.radians(degrees));s=math.sin(math.radians(degrees))
        for col in (10,13,22,25,28):
            x,_,v=z[col:col+3]
            z[col]=c*x+s*v
            z[col+2]=c*v-s*x
        z[8]+=150
        bad=run(alt,1,14,0)
        assert bad[149][4] and bad[150][2]==-9 and not any(a[4] for a in bad[150:])
    print('Excessive rotation and a 180 degree camera cut passed through unchanged.')
def test_taps():
    fn,=root.glob('QBCamera081_*174627*0002.log')
    data,rows=read(fn,5144)
    windows=[(213,291),(302,369),(369,441),(441,520),
             (936,998),(998,1054),(1054,1104),(1104,1183),
             (1597,1659),(1659,1708),(1708,1758),(1758,1833),
             (2220,2287),(2287,2336),(2336,2380),(2380,2457),
             (2839,2888),(2888,2949),(2949,3008),(3008,3085)]
    starts={x for x,y in windows}
    rests={y for x,y in windows}-starts
    handoffs={y for x,y in windows}&starts
    changes={i for x,y in windows for i in range(x+1,y)}
    missed={1597,2839}
    extra={i for x,y in windows if x in missed for i in range(x+1,y)}
    old={i for i,z in rows.items() if int(z['B'][7])}
    assert old==changes-extra and len(old)==1133
    with contextlib.redirect_stdout(io.StringIO()) as log:
        windows_found=analyze.run(fn)
    assert len(windows_found)==20 and 'Left button down transitions 50 ' in log.getvalue()
    assert 'Windows with any correction 18/20, adjusted views 1133' in log.getvalue()
    r=run(data,1,13,0)
    assert {i for i,z in enumerate(r) if z[4]}==changes
    assert {i for i,z in enumerate(r) if z[7]==2}==rests
    assert {i for i,z in enumerate(r) if z[8]}==starts
    assert {i for i,z in enumerate(r) if z[11]}==handoffs
    assert {i for i,z in enumerate(r) if z[12]}==missed
    assert all(r[i][5]==r[i][9] for i in starts|rests)
    assert max(abs(float(rows[i]['B'][8])-r[i][5]) for i in old)<1e-6
    height_delta=max(abs(float(rows[i]['B'][9])-r[i][6]) for i in old)
    assert height_delta<.0001
    print('081 live, 50 left button presses, 20 discharges, 18 adjusted, %d views.'%len(old))
    print('083 replay, %d adjusted shots, %d handoffs, %d returns, %d views. All kick and rest views unchanged.'%(
        len(starts),len(handoffs),len(rests),len(changes)))
    for num,(x,y) in enumerate(windows,1):
        if x not in missed:continue
        last=max(i for i in range(x) if data[i][3]==1)
        assert abs(data[x][0]-data[last][0]-r[x][13])<.001
        before=[float(rows[i]['B'][8]) for i in range(x,y)]
        after=[r[i][5] for i in range(x,y)]
        orig=[];smoothed=[]
        for i in range(x,y):
            fx,fy,fz=data[i][13:16]
            pitch=math.atan2(fy,math.hypot(fx,fz))
            recoil=math.degrees(math.asin(.32*data[i][60]*math.cos(pitch)))
            orig.append(recoil)
            smoothed.append(recoil+r[i][5]-r[i][9])
        assert jump(smoothed)<.13 and jump(after)<jump(before)*.5
        print('Shot %d, down age %.3f ms, +%d views, max pitch step %.4f -> %.4f deg, modeled recoil step %.4f -> %.4f deg'%(
            num,r[x][13],y-x-1,jump(before),jump(after),jump(orig),jump(smoothed)))
    plain=run(data,0,13,0)
    assert not any(a[4] or a[11] for a in plain)
    assert {i for i,a in enumerate(plain) if a[12]}==missed
    # Replay from a quiet stretch of the original take. A button sample
    # just inside the cutoff qualifies. One outside must expire.
    for last,accept in [(1571,False),(1572,True),(1580,True),(1581,True),(1583,True),(None,False)]:
        alt=[row.copy() for row in data[:1659]]
        for i in range(1569,1584):alt[i][3]=float(last is not None and i<=last)
        test=run(alt,1,13,0)
        assert bool(test[1597][12])==accept
        assert sum(a[4] for a in test[1597:])==61*accept
        if not accept:assert test[1597][2]==-11
    # Releasing aim, losing focus/device evidence, a gap or a bad clock
    # before or at the kick must invalidate the stored press.
    for fault in range(6):
        alt=[row.copy() for row in data[:1659]]
        if fault==0:alt[1585][4]=0
        if fault==1:alt[1585][5]=0
        if fault==2:alt[1585][2]+=1
        if fault==3:alt[1597][61]=0
        if fault==4:alt[1597][60]=12/30
        if fault==5:alt[1597][10:19]=alt[1596][10:19];alt[1597][22:34]=alt[1596][22:34]
        bad=run(alt,1,13,0)
        assert not any(z[4] or z[12] for z in bad[1597:])
    clicks=[row.copy() for row in data]
    for z in clicks:z[60]=z[61]=0
    assert not any(z[4] or z[8] for z in run(clicks,1,13,0))
    print('Prior pitch preserved for 1133 original adjustments, maximum height difference %.8f. No correction outside the 20 windows.'%height_delta)
    print('Plain capture, expired/missing clicks, aim loss, disabled mouse fix, presentation gap, broken clocks, missing kick and 50 clicks without resets passed.')
def test_steep():
    fn,=root.glob('QBCamera082_*181146*0007.log')
    data,rows=read(fn,5406)
    windows=[(90,171),(201,285),(285,367),(373,458),
        (943,1033),(1052,1139),(1139,1218),(1224,1307),
        (1759,1834),(1850,1925),(1941,2018),(2024,2101),
        (2554,2641),(2653,2732),(2732,2810),(2821,2900),
        (3310,3383),(3383,3455),(3455,3534),(3534,3611),
        (4050,4133),(4133,4222),(4222,4312),(4318,4407)]
    starts={x for x,y in windows}
    rests={y for x,y in windows}-starts
    overlaps={y for x,y in windows}&starts
    changes={i for x,y in windows for i in range(x+1,y)}
    live={i for i,z in rows.items() if int(z['B'][7])}
    assert live=={i for n,(x,y) in enumerate(windows,1) if n in (1,10,11,12) for i in range(x+1,y)}
    assert all(int(rows[i]['B'][4])==-6 for x,y in windows[-8:] for i in range(x,y+1))
    with contextlib.redirect_stdout(io.StringIO()) as text:
        result=analyze.run(fn)
    assert len(result)==24 and 'Left button down transitions 38 ' in text.getvalue()
    assert 'Windows with any correction 4/24, adjusted views 306' in text.getvalue()
    r=run(data,1,1,0)
    assert len(changes)==1926 and {i for i,z in enumerate(r) if z[4]}==changes
    assert {i for i,z in enumerate(r) if z[8]}==starts
    assert {i for i,z in enumerate(r) if z[11]}==overlaps
    assert {i for i,z in enumerate(r) if z[7]==2}==rests
    assert {i for i,z in enumerate(r) if z[12]}=={1759,3310}
    assert abs(r[1759][13]-125.1)<.001 and abs(r[3310][13]-30.892)<.001
    assert all(r[i][5]==r[i][9] and (r[i][14],r[i][6],r[i][15])==tuple(data[i][31:34]) for i in starts|rests)
    assert max(abs(float(rows[i]['B'][8])-r[i][5]) for i in live)<1.e-6
    assert max(abs(r[i][19]) for i in starts)<.001
    print('082 T0007, 5406 calls, 38 presses, 24 heavy pistol shots. Live 4/24, 306 views. Replay 24/24, 1926 views, 8 handoffs, 16 returns.')
    print('Original kick and rest views unchanged. No adjustments outside recovery. All 306 prior pitch corrections retained.')
    print('Shot, time_ms, aim_deg, kick_deg, down_age_ms, adjusted, max_recoil_step_deg_in/out, max_position_step_in/out')
    def maxmove(v):
        return max(math.dist(a,b) for a,b in zip(v,v[1:]))
    with open(out/'082_steep.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['shot','elapsed_ms','original_pitch_deg','live_082_deg','replay_083_deg',
            'modeled_recoil_deg','smoothed_recoil_deg','original_x','original_y','original_z',
            'replay_x','replay_y','replay_z'])
        for n,(x,y) in enumerate(windows,1):
            raw=[];model=[];old=[];new=[]
            last=y-int(y in starts)
            for i in range(x,last+1):
                fx,fy,fz=data[i][13:16]
                p=math.atan2(fy,math.hypot(fx,fz))
                raw.append(math.degrees(math.asin(.32*data[i][36]*math.cos(p))))
                model.append(raw[-1]+r[i][5]-r[i][9])
                old.append(data[i][31:34])
                new.append([r[i][14],r[i][6],r[i][15]])
                w.writerow([n,round(data[i][0]-data[x][0],5),r[i][9],float(rows[i]['B'][8]),r[i][5],
                           raw[-1],model[-1],*old[-1],*new[-1]])
            assert jump(model)<jump(raw)*.5
            if n>=17:
                assert jump(model)<.075
                assert jump([z[5] for z in r[x:last+1]]) < jump([z[9] for z in r[x:last+1]])
            if 17<=n<=19:
                assert maxmove(old)==0 and maxmove(new)==0
            if n>=21:
                assert maxmove(old)>.011 and maxmove(new)<.0035
            print('%02d, %.3f, %.4f, %.4f, %.3f, %d, %.5f/%.5f, %.6f/%.6f'%(
                n,data[x][0],r[x][16],r[x][17],r[x][13],y-x-1,
                jump(raw),jump(model),maxmove(old),maxmove(new)))
    for mode in (0,3,4,16,17):
        assert not any(z[4] for z in run(data,mode,1,0))
    for col in ('no timers','no clicks'):
        alt=[row.copy() for row in data]
        for row in alt:
            if col=='no clicks':row[3]=0
            else:row[36:38]=[0.,0.]
        assert not any(z[4] for z in run(alt,1,1,0))
    for start in (3310,4050):
        for fault in ('no kick','height','lost aim','expired'):
            alt=[row.copy() for row in data[start-50:start+50]]
            a=alt[50]
            if fault=='no kick':
                a[10:19]=alt[49][10:19];a[22:34]=alt[49][22:34]
            if fault=='height':a[17]+=.10;a[32]+=.10
            if fault=='lost aim':alt[49][4]=0
            if fault=='expired':
                for z in alt[20:51]:z[3]=0
            trial=run(alt,1,1,0)
            assert not any(z[4] for z in trial)
            assert trial[50][2]=={'height':-12,'no kick':(-13 if start==4050 else -5),'lost aim':-3,'expired':-11}[fault],(start,fault,trial[50])
    # A released tap may be used only once. A refire must still satisfy 100 ms.
    for last in (None,116,117):
        alt=[row.copy() for row in data[3250:3455]]
        for j in range(61,134):
            alt[j][3]=int(last==j)
        if last is not None:
            assert (alt[133][0]-alt[last][0]<=100)==(last==117)
        trial=run(alt,1,1,0)
        assert trial[60][12] and trial[132][4]
        assert bool(trial[133][11])==(last==117)
        assert bool(trial[134][4])==(last==117)
    print('Steep aim negative tests passed. Both limits require a matching kick, height, aim and input. Missing clocks or presses gave zero corrections.')
    print('Unused tap expiry, consumed tap and shorter 100 ms refire window verified.')
def test_mixed():
    fn,=root.glob('QBCamera083_*183119*0002.log')
    data,rows=read(fn,5252)
    windows=[(96,172),(205,282),(315,395),(420,507),
             (949,1030),(1064,1144),(1173,1253),(1282,1366),
             (1820,1901),(1907,1988),(2000,2089),(2089,2178),
             (2880,2943),(3060,3120),(3352,3421),(3539,3608),(3810,3870)]
    starts={a for a,b in windows}
    rests={b for a,b in windows}-starts
    changes={i for a,b in windows for i in range(a+1,b)}
    live={i for i,row in rows.items() if int(row['B'][7])}
    assert changes==live and len(changes)==1289
    with contextlib.redirect_stdout(io.StringIO()) as text:
        result=analyze.run(fn)
    assert len(result)==17 and 'All intermediate views adjusted in 17/17 windows' in text.getvalue()
    assert 'Left button down transitions 21 ' in text.getvalue()
    # Send the original inputs through the production two-slot renderer callbacks.
    # The harness returns its decisions before seeing any expected outputs.
    payload=b''.join(struct.pack('=64d',*row) for row in data)
    emitted=subprocess.run([callback],input=payload,stdout=subprocess.PIPE,check=True,
        env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}).stdout
    play=list(struct.iter_unpack('=5d',emitted))
    assert len(play)==len(data)
    assert {i for i,z in enumerate(play) if z[0]}==live
    assert max(abs(v[k]-float(rows[i]['B'][j])) for i,v in enumerate(play)
               for k,j in ((1,8),(2,10),(3,9),(4,11)))<1.e-6
    print('Production two-slot playback matched all 5252 live decisions, pitch and XYZ within 0.000001.')
    r=run(data,1,14,0)
    assert {i for i,z in enumerate(r) if z[4]}==changes
    assert {i for i,z in enumerate(r) if z[8]}==starts
    assert {i for i,z in enumerate(r) if z[11]}=={2089}
    assert {i for i,z in enumerate(r) if z[7]==2}==rests
    assert all(r[i][5]==r[i][9] and (r[i][14],r[i][6],r[i][15])==tuple(data[i][31:34]) for i in starts|rests)
    assert all(z[2]==int(rows[i]['B'][4]) for i,z in enumerate(r))
    for j,subset in enumerate((windows[:12],windows[12:])):
        assert {r[i][8] for i,_ in subset}=={(14,11)[j]}
        a=[r[i][16] for i,_ in subset]
        assert min(a)<-59.99 and max(a)>59.99
    dp=max(abs(float(rows[i]['B'][8])-v[5]) for i,v in enumerate(r))
    dx=max(abs(float(rows[i]['B'][col])-v[k]) for i,v in enumerate(r) for col,k in ((9,6),(10,14),(11,15)))
    print('083 mixed T0002, 5252 calls, 12 pistol + 5 shotgun at both limits. 1289 identical correction decisions, 16 returns and 1 handoff.')
    print('All 5252 statuses match the live trace. Max pitch difference %.10g deg, max position component difference %.10g world units.'%(dp,dx))
    assert dp<1.e-6 and dx<1.e-6
    for mode in (0,3,4,16,17):
        assert not any(z[4] for z in run(data,mode,14,0))
    for col in ['buttons','timers','aim','fix']:
        alt=[row.copy() for row in data]
        for row in alt:
            if col=='timers':row[62:64]=[0.,0.]
            else:row[{'buttons':3,'aim':4,'fix':5}[col]]=0.
        assert not any(z[4] for z in run(alt,1,14,0))
    print('Mixed recording controls passed. No adjustments with no clicks, no timers, aim released, mouse fix off or baseline mode.')
with tempfile.TemporaryDirectory() as tmp:
    binary=str(Path(tmp)/'replay')
    callback=str(Path(tmp)/'callbacks')
    from harness import worker_source
    (Path(tmp)/'under_test.h').write_text(worker_source())
    subprocess.run(['gcc','-std=gnu11','-O2','-I','source','-I',tmp,'-fsanitize=address,undefined',
        '-fno-sanitize-recover=all','-no-pie','source/callbacks.c','-lm','-o',callback],check=True)
    subprocess.run(['gcc','-std=gnu11','-O2','-I','source','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','source/replay.c','-lm','-o',binary],check=True)
    _,pistol,shotgun,_=[test(*c) for c in cases]
    test_fast()
    test_taps()
    test_steep()
    test_mixed()
    for left,right in [(pistol,shotgun),(shotgun,pistol)]:
        # Both observed takes use the same weapon slot. Join in both orders.
        pair=[row.copy() for row in left+right]
        for i,row in enumerate(pair[len(left):],len(left)):
            row[0]+=left[-1][0]+5-right[0][0];row[2]=i
        combined=run(pair,1,13,0)
        assert [a[7] for a in combined if a[7]]==[2,2,2,2]
    print('Passed both profile changes, plain F6, no pan, mismatched clocks, invalid matrices, motion, aim release, timing gap, timer reset, zoom, NaN, presentation gap, thread change, mouse fix off, lost weapon, unsupported and duplicate timer pairs.')
