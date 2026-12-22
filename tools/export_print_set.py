"""Export validated Dual prints, protecting hand-edited and slicer files."""
from pathlib import Path
import csv,hashlib,shutil,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[1]
if ROOT.name=='Twin80-Dual': ROOT=ROOT.parents[1]
SRC=ROOT/'mechanical'/'Twin80-Dual'
DEST=ROOT/'STL_Total'
PACK=ROOT/'mechanical'/'Twin80-整机打印件.zip'
def export():
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        temp=Path(tmp);out=temp/'prints';out.mkdir()
        for name in ['20mm','30mm']:
            target=out/name;target.mkdir()
            source=SRC/name
            rows=list(csv.reader((source/'打印清单.csv').open(encoding='utf-8-sig')))[1:]
            assert len(rows)==23 and not any(r[1].startswith(("08_","09_")) for r in rows)
            for r in rows:
                assert Path(r[1]).name==r[1]
                p=source/'STL'/r[1]
                assert hashlib.sha256(p.read_bytes()).hexdigest()==r[-1],p
                shutil.copy2(p,target/p.name)
            for p in [source/'打印清单.csv',source/'打印说明.txt',*source.glob('*.svg')]:
                shutil.copy2(p,target/p.name)
            assert len(list(target.iterdir()))==27
        (out/'00_先看打印说明.txt').write_text('从已完成 02 下壳补强的上一版升级，只需更换并重新切片打印所选厚度的 01 上壳。若尚未更新下壳补强，另换同版 02。\n01 抽屉口后缘的负压腔定位台从原底棱分段加 45° 斜面。绕 X 轴旋转 −90°，Y63.40 顶框贴床。旧 3MF 中的 01 需替换，检查其他悬垂和磁孔。\n02 以内腔朝上试排（绕 X 轴旋转 +90°，−Y 朝床），按原内底和倒角支撑。定位台留 0.35 mm 小边，注意侧口下磁孔上弧、折脚腔和其余悬垂。清理后先试装磁铁，再贴侧口 EVA，试合壳和抽拉。\n若从仅左壁接顶版或后窗斜角刚移到 03 的版本升级，需重印同版 01、02。\n01 左右四根合壳柱、左壁筋台均接到自身固定顶板，右侧保留抽屉口。绕 X 轴旋转 −90°，Y63.40 顶框贴床。检查其余悬垂、磁座和孔槽，勿直接复用旧 3MF。\n从后窗斜角仍在 01 上的 COB 直贴版升级，除 02 外还要重印对应厚度的 01 上壳和共用 03 磁吸顶盖，两件配套更换。旧 01 会顶住新盖，新 01 配旧盖会缺两角。\n从带 08、09 的走线槽版升级，另换对应厚度的 05 进风口，取消 08、09。\n按含活性炭层的带框成品总厚度选 20mm 或 30mm 文件夹。01、02、05、06、10 和侧口 EVA 必须同版。\n两版侧口 EVA 上下边宽均为 3.30 mm。旧 3MF 请勿直接打印。每台选一个后板。15 蜂窝，16–19 后出，20–23 上出，24–27 右出。外排请配 204.80 mm 宽 A10。从更早的侧口闭合 0.85 mm、A10 槽深 0.80 mm 版本升级时，除 01、02、03、05 外，两种厚度都需重印相应的 10 滤芯抽屉。外排版另重印所选罩（16–27 选一），桌面版沿用 15 蜂窝板。侧口硬止挡不变。上一版未用过且尺寸、厚度合格的密封件可沿用，202.60 mm 旧窄垫须换新。侧口间隙 0.75 mm，外排槽深 0.70 mm。T20 标厚 3 mm 海绵需试贴试抽拉。详见各版打印说明。\n')
        package=temp/PACK.name
        with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(out.rglob('*')):
                if p.is_file():z.write(p,p.relative_to(out))
        with zipfile.ZipFile(package) as z:
            assert len(z.namelist())==55 and all(z.read(f)==(out/f).read_bytes() for f in z.namelist())
        DEST.mkdir(exist_ok=True)
        for p in out.rglob('*'):
            dst=DEST/p.relative_to(out)
            if p.is_dir():dst.mkdir(exist_ok=True)
            elif p.is_file():shutil.copy2(p,dst)
        # Retire only unmodified copies of the two superseded production STLs.
        retired={'08_灯带走线槽_1件.stl':'4a00886b5dc8231697672ff77d4be2eb1216e4b790d20585da981365b0d7a334',
                 '09_灯带扩散罩（透光）_1件.stl':'e5ca767a2ca103f8c2918cd49eba3868ffbf8286303c52e46f265becd9631894'}
        for t in ('20mm','30mm'):
            for name,expected in retired.items():
                old=DEST/t/name
                if old.is_file() and not old.is_symlink() and hashlib.sha256(old.read_bytes()).hexdigest()==expected:
                    old.unlink()
        package.replace(PACK)
    print('Validated 23 STL and 2 SVG per thickness',DEST)
if __name__=='__main__':export()
