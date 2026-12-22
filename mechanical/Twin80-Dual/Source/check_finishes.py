"""Run on local file URLs in a disposable offline Chrome profile."""
from playwright.sync_api import sync_playwright
from check_pad_colors import KEY, check, load

KEYS = ['upper','lower','trim','knob','pad']
FINISHES = [
    ('原厂瓷白',['30106','30108','30105','red','padBlack']),
    ('石墨黑',['30105','30107','30105','silver','padBlack']),
    ('雾海蓝',['30108','30603','30106','blue','padGray']),
    ('松石绿',['30503','30503','30403','gold','padIvory']),
    ('暖沙橙',['30403','30800','30301','gunmetal','padIvory']),
]


def selection(page):
    return page.evaluate('ids=>ids.map(id=>document.getElementById(id).value)',KEYS)


def pose(page):
    return page.evaluate('''()=>[twin.thick,twin.rim,twin.turn,twin.outlet,twin.mode,twin.scope,
        twin.focus,twin.progress,twin.leg,twin.ax,twin.ay,twin.zoom,twin.panX,twin.panY]''')


def verify(page, values):
    check(page,values[-1])
    assert page.evaluate(r"""values=>{
        const ids=[61,62,0,134,68];
        const rgb=col=>col.map(v=>Math.round(v*255)).join(',');
        const shown=ids.map(i=>rgb(twin.parts.find(o=>o.i===i).rgb));
        const samples=values.map(v=>document.querySelector('[data-value="'+v+'"] i').style.backgroundColor.match(/\d+/g).join(','));
        return shown.every((c,i)=>c===samples[i]);
    }""",values)


def run(p,w,h,mobile):
    click=p.tap if mobile else p.click
    load(p,'Preview')
    legacy=dict(upper='30106',lower='30106',trim='30107',knob='black')
    p.evaluate('([key,vals])=>localStorage.setItem(key,JSON.stringify(vals))',[KEY,legacy])
    p.reload()
    p.wait_for_function('window.twin?.list.length>0')
    assert selection(p)==[*legacy.values(),'padBlack']
    click('[data-depth="30"]')
    click('[data-rim="12"]')
    click('#more')
    click('#quickDir [data-dir=Up]')
    click('#close')
    click('#in')
    click('#more')
    p.wait_for_function("twin.thick===30&&twin.rim===12&&twin.turn==='Up'&&twin.outlet===80")
    original=pose(p)
    assert p.locator('[data-preset]').all_text_contents()==[name for name,_ in FINISHES]
    assert p.locator('#padPalette [data-option=pad]').all_text_contents()==['乳白色','灰色','黑色']
    assert p.evaluate("""()=>[...document.querySelectorAll('[data-preset],#padPalette button')].every(b=>{
        const r=b.getBoundingClientRect(),panel=document.getElementById('panel');
        return b.scrollWidth<=b.clientWidth+1&&r.bottom<=panel.getBoundingClientRect().bottom&&r.left>0&&r.right<innerWidth
            &&b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
    })""")
    assert p.locator('[data-preset][aria-pressed=true]').count()==0
    assert [p.locator('#'+group+' [data-option]').count() for group in ('bodyPalette','gripPalette','padPalette')]==[17,6,3]
    thumbs=set()
    for i,(name,values) in enumerate(FINISHES):
        card=f'[data-preset="{i}"]'
        if not mobile:
            before=selection(p)
            p.hover(card)
            verify(p,values)
            assert selection(p)==before and pose(p)==original
            p.hover('#quickImage')
            verify(p,before)
            assert pose(p)==original
        click(card)
        verify(p,values)
        assert pose(p)==original and selection(p)==values
        assert p.locator('[data-preset][aria-pressed=true]').all_text_contents()==[name]
        thumbs.add(p.evaluate("document.getElementById('quickImage').toDataURL()"))
    assert len(thumbs)==5
    assert p.evaluate('k=>JSON.parse(localStorage.getItem(k))',KEY)==legacy
    # Edit just one component. Changing it back should recognize the scheme.
    click('[data-value=padGray]')
    assert selection(p)==FINISHES[-1][1][:-1]+['padGray']
    assert p.locator('#finishName').inner_text()=='自定义'
    click('[data-value=padIvory]')
    assert p.locator('[data-preset][aria-pressed=true]').inner_text()=='暖沙橙'
    click('[data-slot=knob]')
    click('[data-value=black]')
    click('[data-slot=lower]')
    click('[data-value="30107"]')
    chosen=['30403','30107','30301','black','padIvory']
    assert selection(p)==chosen
    if not mobile:
        p.hover('[data-preset="0"]')
        p.evaluate("document.getElementById('saveColors').click()")
    else:
        click('#saveColors')
    assert p.evaluate('k=>JSON.parse(localStorage.getItem(k))',KEY)==dict(zip(KEYS,chosen))
    p.reload()
    p.wait_for_function('window.twin?.list.length>0')
    verify(p,chosen)
    click('#more')
    click('[data-preset="2"]')
    click('#saveColors')
    p.reload()
    p.wait_for_function('window.twin?.list.length>0')
    verify(p,FINISHES[2][1])
    click('#more')
    assert p.locator('[data-preset][aria-pressed=true]').inner_text()=='雾海蓝'
    click('#restoreColors')
    verify(p,FINISHES[0][1])
    assert p.evaluate('k=>localStorage.getItem(k)',KEY) is None
    print(w,h,'touch' if mobile else 'mouse','5 presets, 5 materials, old defaults, edits, persistence, pose and dimensions PASS')


if __name__=='__main__':
    errors=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                             args=['--disable-background-networking','--enable-unsafe-swiftshader'])
        for w,h,mobile in [(912,1297,False),(320,568,True),(390,844,True),(844,390,True)]:
            page=b.new_page(offline=True,viewport=dict(width=w,height=h),is_mobile=mobile,has_touch=mobile)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.set_default_timeout(9000)
            run(page,w,h,mobile)
            page.close()
        b.close()
    assert not errors,errors
    print('PASS')
