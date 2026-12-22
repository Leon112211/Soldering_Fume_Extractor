from candidate import *
from validate import static,legs,paired,rotate,inter
data=byid('Desktop-A.glb')
s={i:cad(n) for i,n in data.items() if i not in range(30,57)}
for label in outlets:
    file=label+'-A.glb'
    a=stock(file);b=byid(file)
    assert set(a)-set(b)=={1,2}
    delta=[i for i in b if not same(a[i],b[i])]
    assert (set(delta)-({144,145,147} if label!="Desktop" else set()))=={19,20,213,67,68,69,70,91,92,93,94,95,96,97,98,212,7,8,13,18,24,0,3,4,61,99,62,63,64,65},delta
    assert np.allclose(bounds(list(a.values()))+[0,-.5,0,0,0,0],bounds(list(b.values())),atol=.0001)
    assert all(np.array_equal(a[213][k],b[213][k]) for k in (3,4))
    print('Envelope',label, np.round(bounds(list(b.values())),5),np.round(np.diff(bounds(list(b.values())).reshape(2,3),axis=0),5))
    assert ({144,145,147} & set(delta))==({144,145,147} if label!="Desktop" else set())
    print('Modified IDs',delta)
print('Side EVA',s[65].volume()/.75)
for dx,bank in [(.1,[19,20,63,64]),(-.1,[21,22,61,62])]:
    support=sum(abs((s[i]^s[65].translate((dx,0,0))).volume())/.1 for i in bank)
    annulus=2*(48*math.sin(math.pi/48)*(2.85**2+2.85*2.75+2.75**2)/3)-s[19].volume()
    loss=s[65].volume()/.75-support-annulus
    print('Face support, less two magnet annuli',dx,support,loss)
    assert abs(loss)<.05
tray=stl_check(P/'DRW-001J.stl')[0]
for i in (0,7):
    m=s[i]; print('Air',i,'clearance', m.min_gap(tray,1))
    assert abs(m.min_gap(tray,1)-.25)<.0001
    for dz in np.linspace(.01,4.,41):
        q=m.slice((56.75+dz) if i==0 else (32.25-dz))
        assert (q^quad(-86,-38,86,39)).area()<.001
pin=s[26];ring=s[25]
for angle in range(91):
    m=rotate(ring,[108.5,15,0],(0,0,angle))
    for k in [61,62,63,64,65,26,19,20]:inter(m,s[k])
tool=cyl(108.5,15,1.25,-42,72)
print('pin tool',tool.min_gap(tray,1),tool.min_gap(ring,1))
assert tool.min_gap(tray,1)>.487
sweep=(pin+pin.translate((0,0,50))).hull()
inter(sweep,ring)
assert abs(((sweep^tray)-cyl(108.5,15,1.752,33.699,36.04)).volume())<.001
assert pin.translate((0,0,50)).bounding_box()[2]>tray.bounding_box()[5]
for n in [63,64,65]:
    print('Bounds',n,s[n].bounding_box())
print('Static')
static()
paired(data,s)
print('Withdrawal')
moving=[tray,rotate(ring,[108.5,15,0],(0,0,90))]+[s[i] for i in (3,4,213,19,20,26)]
worst=0
for x in [0,.05,.1,.15,.25,.5,*range(1,227)]:
    gasket=s[65].translate((-105.25,0,0)).scale((min(1,.75+x)/.75,1,1)).translate((105.25,0,0))
    for a in moving:
        for j in [gasket,*[s[i] for i in (0,7,21,22,61,62)]]:
            worst=max(worst,inter(a.translate((x,0,0)),j))
print('232 positions 0..226 peak overlap',worst)
legs(data,s)
print('PASS')
