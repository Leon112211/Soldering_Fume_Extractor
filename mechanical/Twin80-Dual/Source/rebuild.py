"""Run against the sibling Flex baseline. Rebuild only in a new work directory."""
import sys, subprocess, os, shutil, tempfile, hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
seed=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[1]/'Twin80-Astra-Flex'
assert (seed/'GLB/Desktop-A.glb').exists(),seed
stage=Path(tempfile.mkdtemp(prefix='Twin80-dual-'))
print('Staging:',stage,flush=True)
def run(cwd,script,*args):
    tag=Path(script).stem
    if tag in ('candidate','verify30','elbows','build') or tag.startswith('check_') and cwd!=stage:
        log=cwd/'Checks'/('assembly.txt' if tag=='verify30' else tag+'.txt')
    else:
        log=stage/(tag+'.txt')
    with log.open('w') as out:
        result=subprocess.run([sys.executable,'-B',str(script),*args],cwd=cwd,
                              env=dict(os.environ,BASE20=str(seed)),stdout=out,stderr=subprocess.STDOUT)
    print(log.read_text(),flush=True)
    result.check_returncode()
for t,target in [('20mm','twenty'),('30mm','test')]:
    wd=stage/target
    shutil.copytree(seed,wd,ignore=shutil.ignore_patterns('*.zip','*.png','__pycache__','*.html','.DS_Store'))
    shutil.copy2(seed/"viewer.template.html",wd/"viewer.template.html")
    for f in ['lower.py','roof.py','rear_corners.py','check_beam.py','check_large_pad.py','check_short_pad.py','short_pad.py','flush_rear.py','elbows.py','wide_seal.py','filter_frame.py','smooth_wall.py','lamp_fit.py','cob.py','check_cob.py','check_inlet.py','fan_mount.py','check_fan_mount.py','check_hex.py','screw_mount.py','check_screws.py']:shutil.copy2(here/f,wd/f)
    for source in (here/t).glob('*.py'):shutil.copyfile(source,wd/source.name)
    from direct import adapt
    adapt(wd)
    src=wd/'build.py'
    src.write_text(src.read_text().replace('5,24,22,66','5,24,17,72').replace('54,54,23,66','54,54,17,72').replace('17.5,53,66','17.5,53,72').replace('17.5,23,36','17.5,17,36'))
    # Flex includes a planar eight-piece template. Use the current R3 corners.
    sheet=wd/'Parts/Cut-1to1.svg'
    sheet.write_text(sheet.read_text().replace('2.85','3.00').replace('1.50 mm incl. adhesive','2.00 mm incl. adhesive, liner excluded'))
    shutil.copyfile(here.parent/'PAD-003.dxf',wd/'Parts/PAD-003.dxf')
    shutil.copyfile(here.parent/'PAD-002.dxf',wd/'Parts/PAD-002.dxf')
    # Only the temporary Flex copy is patched. Keep the desktop flange unchanged.
    rear=wd/'magnetic.py'
    s=rear.read_text()
    for before,after in [('RECESS,K-.8,','RECESS,K-.7,'),('cavity(-1,.80)','cavity(-1,.70)'),('K-2.90,K-.90','K-2.80,K-.80')]:
        assert s.count(before)==1
        s=s.replace(before,after)
    rear.write_text(s)
    v=wd/'validate.py'
    v.write_text(v.read_text().replace('slab(magnetic.A10,-51.8,-51)','slab(__import__("wide_seal").A10,-51.7,-51)').replace("47.5 if driver=='long' else 28.7", "48.0 if driver=='long' else 29.2")
                 .replace('40.4,1.5,9.4','40.4,2.0,9.4').replace('+63.7','+64.2')
                 .replace('离桌 8.700','离桌 9.200').replace('s[i-4].volume()/1.5','s[i-4].volume()/2.0')
                 .replace('7/13、7/18 和 61/212 为自攻牙在底孔内的预期咬入。','7/13、7/18 和 61/212 为名义等径，未验证锁紧力。'))
    for f in ['candidate','elbows','check_inlet','verify30','check_large_pad','check_short_pad','check_foam','check_magnets','check_lower_locate','check_fan_mount','check_screws','check_snap','check_cob','check_beam','check_hex']:
        run(wd,f+'.py')
    run(wd,'build.py','--preview')
    paths={'01':'Parts/Rear/01-upper.stl','03':'Parts/Control/Lid-Print.stl','02':'Parts/Rear/01-lower.stl','05':'Inlet/Inlet-D.stl','06':'Parts/Drawer/Chamber-U.stl','10':'Parts/Drawer/DRW-001J.stl'}
    for k,d in enumerate([75,80,100,125],16):paths[str(k)]=f'Parts/Rear/03-duct-{d}.stl'
    assert (wd/'Parts/Rear/A10.svg').read_bytes()==(here.parent/t/'外排罩EVA_1比1.svg').read_bytes()
    for number,rel in paths.items():
        assert (wd/rel).read_bytes()==next((here.parent/t/'STL').glob(number+'_*.stl')).read_bytes(),rel
    assert (wd/'Parts/Drawer/Port-Full-EVA.svg').read_bytes()==next((here.parent/t).glob('T*_*.svg')).read_bytes()
    for j,mode in enumerate(['Up','Right']):
        for n,d in enumerate([75,80,100,125],20+4*j):
            assert (wd/f'Parts/Rear/{mode}{d}.stl').read_bytes()==next((here.parent/t/'STL').glob(str(n)+'_*.stl')).read_bytes()
            target=Path('GLB')/mode/f'Duct-{d}-A.glb'
            assert (wd/target).read_bytes()==(here.parent/t/target).read_bytes()
    for a in (here.parent/t/'GLB').glob('*.glb'):
        assert (wd/'GLB'/a.name).read_bytes()==a.read_bytes(),a
run(stage,here/'check_border.py',str(here.parent))
run(stage,here/'dual.py')
run(stage,here/'make_a10.py')
run(stage,here/'viewcheck.py')
run(stage,here/'check_pad_colors.py')
run(stage,here/'check_finishes.py')

# Additional outlet checks
run(stage,here/'checkviews.py')
run(stage,here/'check_a10.py',str(here.parent))
for filename in ['upcheck.py','rightcheck.py','air83.py']:
    shutil.copy2(here/filename,stage/'twenty'/filename)
    run(stage/'twenty',filename)

shutil.copy2(here/'check_seats.py',stage/'twenty'/'check_seats.py')
run(stage/'twenty','check_seats.py',str(here.parent))
print('PASS. Use the candidate outputs in the temporary directory. Do not mix inherited samples with the new version.')
