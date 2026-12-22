"""Adapt only the disposable, versioned Flex viewer and readers to Dual's design IDs."""
def adapt(wd):
    src=wd/'build.py'
    s=src.read_text().replace('def ids(label):','def flex_ids(label):').replace(
        'def byid(label):','def ids(label):\n    return [i for i in flex_ids(label) if i not in (1,2)]\ndef byid(label):')
    s=s.replace('[0,1,7,100,147]','[0,7,100,147]').replace('len(cache)==141','len(cache)==139')
    s=s.replace("[(1,'灯槽'),(2,'扩散罩'),(24,'COB 100 mm')]","[(24,'COB 100 mm')]")
    s=s.replace("(1,'D6A654'),(2,'CCDCE3')","(24,'FFD232')")
    # True common X section through strip, roof and housing. The wire is out of plane.
    s=s.replace(",(155,'136BB6')","").replace("49 if idx>=150 else 56.6,65,33,61.4,81,125","46,49,33,61.4,94,125")
    s=s.replace("focus==='cobWide'&&p.i===0?12:","")
    s=''.join(line for line in s.splitlines(True) if 'if(finish==12 &&' not in line)
    # Include the right rear boss up through the fixed roof in both details.
    for crop in ('86,111,-56,19,-32,-22','84,111,-55,19,-34,-10'):
        assert s.count(crop)==1
        s=s.replace(crop,crop.replace(',19,',',45,'))
    src.write_text(s)
    v=wd/'validate.py'
    s=v.read_text().replace('revisions={0,1,3','revisions={0,24,3')
    s=s[:s.index('            elif (i,j)==(0,1):')]+s[s.index('            else:\n                value=inter(solids[i],solids[j],.003 if'):]
    s=s.replace('.003 if (i,j)==(0,1) else .001','.001').replace('(0,1),(1,2),','')
    s=s[:s.index('源基线 0/1')]+s[s.index('合并后所有'):]
    s=s.replace("('Desktop',1,Path(STLS[1])),","").replace("135 节点","133 节点").replace("136 节点","134 节点")
    v.write_text(s)
