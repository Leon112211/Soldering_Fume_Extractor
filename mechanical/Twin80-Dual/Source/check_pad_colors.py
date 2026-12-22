"""Offline regression check for the five color slots. Run in the viewer directory."""
from pathlib import Path
from playwright.sync_api import sync_playwright

PADS = set(range(67, 71)) | set(range(91, 99))
COLORS = {'padIvory': 'DED5C7', 'padGray': '86878B', 'padBlack': '141318'}
OLD = dict(upper='30105', lower='30106', trim='30301', knob='black')
KEY = 'twin80.colors.v1'


def load(page, view):
    page.goto((Path.cwd() / (view+'.html')).as_uri())
    page.wait_for_function('window.twin?.list.length>0')


def check(page, code, visible=PADS):
    # Read both material assignments and the final colors passed to the renderer.
    page.evaluate('() => new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
    parts, drawn = page.evaluate("""() => {
      const hex=c=>c.map(x=>Math.round(255*x).toString(16).padStart(2,'0')).join('').toUpperCase();
      return [twin.parts.map(p=>[p.i,p.t,hex(p.rgb)]),twin.list.map(([p,,c])=>[p.i,p.t,hex(c)])]
    }""")
    for rows, expected in [(parts,PADS),(drawn,visible)]:
        assert sorted(i for i,t,c in rows if i in PADS)==sorted(expected)
        assert all(c==COLORS[code] for i,t,c in rows if i in PADS)
    return [[row for row in rows if row[0] not in PADS] for rows in (parts,drawn)]


def palette(page, tap=False):
    click = page.tap if tap else page.click
    click('#more')
    click('[data-slot=pad]')
    assert page.locator('#padPalette [data-option=pad]').all_text_contents()==['乳白色','灰色','黑色']


def desktop(p):
    load(p,'Preview')
    print('Offline renderer',p.evaluate('twin.renderer'))
    check(p,'padBlack')
    p.evaluate('([k,obj])=>localStorage.setItem(k,JSON.stringify(obj))',[KEY,OLD])
    p.reload()
    p.wait_for_function('window.twin?.list.length>0')
    for key,val in OLD.items():
        assert p.input_value('#'+key)==val
    check(p,'padBlack')
    for view in ('Preview','Pads'):
        if view=='Pads':
            load(p,view)
            assert p.evaluate("twin.focus==='pads'")
        for depth in (20,30):
            p.click(f'[data-depth="{depth}"]')
            p.wait_for_function(f'twin.thick==={depth}')
            palette(p)
            p.click('[data-value=padBlack]')
            baseline=check(p,'padBlack')
            images=set()
            for code in COLORS:
                btn=f'[data-value={code}]'
                p.hover(btn)
                assert check(p,code)==baseline
                assert p.input_value('#pad')=='padBlack'
                images.add(p.evaluate("document.querySelector('#quickImage').toDataURL()"))
                p.hover('#quickImage')
                assert check(p,'padBlack')==baseline
            assert len(images)==3
            for code in ('padIvory','padBlack','padGray'):
                p.click(f'[data-value={code}]')
                assert check(p,code)==baseline
                assert p.input_value('#pad')==code
            p.hover('[data-value=padIvory]')
            check(p,'padIvory')
            p.evaluate("document.querySelector('#saveColors').click()")
            check(p,'padGray')
            saved=p.evaluate('k=>JSON.parse(localStorage.getItem(k))',KEY)
            if view=='Preview':
                assert saved==dict(OLD,pad='padGray')
            p.click('#close')
            if view=='Pads':
                for angle in (0,-105,105):
                    p.click(f'[data-leg="{angle}"]')
                    p.wait_for_function(f'twin.leg==={angle}')
                    check(p,'padGray')
                    assert 'R3.00' in p.inner_text('#gasketNote')
            else:
                p.click('[data-rim="12"]')
                p.click('#more')
                p.click('#quickDir [data-dir=Right]')
                p.click('#close')
                p.wait_for_function("twin.turn==='Right'&&twin.outlet&&twin.rim===12")
                check(p,'padGray')
                p.click('#more')
                p.click('[data-scene=leg]')
                for angle in (-105,0,105):
                    p.click(f'[data-leg="{angle}"]')
                    p.wait_for_function(f'twin.leg==={angle}')
                    check(p,'padGray')
                p.click('#explode')
                check(p,'padGray')
                p.select_option('#group','base')
                check(p,'padGray',{67,91,95})
                p.click('#home')
                p.click(f'[data-depth="{50-depth}"]')
                check(p,'padGray')
            print(view,depth,'three colors and 12 pads isolated, hover, commit and poses PASS')
        p.reload()
        p.wait_for_function('window.twin?.list.length>0')
        check(p,'padGray')
        p.click('#more')
        p.click('#restoreColors')
        check(p,'padBlack')
        assert p.evaluate('k=>localStorage.getItem(k)',KEY) is None
        assert [p.input_value('#'+key) for key in OLD]==['30106','30108','30105','red']
    for view in ('Filter','ThreeSides','SideEVA','Exhaust'):
        load(p,view)
        palette(p)
        p.click('[data-value=padIvory]')
        assert p.input_value('#pad')=='padIvory'
        p.click('#close')
        p.click('[data-depth="30"]')
        p.wait_for_function('twin.thick===30')
        assert p.evaluate('twin.parts.filter(o=>o.i>=67&&o.i<=70||o.i>=91&&o.i<=98).every(o=>Math.round(o.rgb[0]*255)===222)')
    load(p,'A10')
    assert p.evaluate('twin.stageA===1')
    print('Legacy settings, saved colors, restore, related viewers PASS')


def touch(p,w,h):
    for view in ('Preview','Pads'):
        load(p,view)
        palette(p,True)
        assert p.evaluate("""() => {
          const panel=document.getElementById('panel');
          return panel.scrollWidth<=panel.clientWidth && document.documentElement.scrollWidth<=innerWidth &&
          [...document.querySelectorAll('.slots button,#padPalette button')].every(b=>{
            const r=b.getBoundingClientRect();
            return r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight && b.scrollWidth<=b.clientWidth+1
          })
        }""")
        for code in COLORS:
            p.tap(f'[data-value={code}]')
            check(p,code)
        p.tap('[data-value=padIvory]')
        p.tap('#close')
        p.tap('[data-depth="30"]')
        check(p,'padIvory')
    print('Touch',w,h,'layout and tap PASS')


if __name__=='__main__':
    errors=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                             args=['--disable-background-networking','--enable-unsafe-swiftshader'])
        for w,h,mobile in [(1120,710,False),(320,568,True),(390,844,True),(844,390,True)]:
            p=b.new_page(offline=True,viewport=dict(width=w,height=h),is_mobile=mobile,has_touch=mobile)
            p.on('pageerror',lambda error:errors.append(str(error)))
            p.set_default_timeout(9000)
            if mobile:
                touch(p,w,h)
            else:
                desktop(p)
            p.close()
        b.close()
    assert not errors,errors
    print('PASS')
