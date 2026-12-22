"""Offline material card, in the supplied order."""
from pathlib import Path
from html import escape
def write_palette(rows,defaults,grips):
    labels=dict(upper='上壳',lower='下壳',trim='饰板',knob='旋钮')
    content=[]
    for code,name,rgb in rows:
        part=next((labels[k] for k,v in defaults.items() if v==code),'')
        note=f'<b>{part}</b>' if part else ''
        content.append(f'<article><div style="background:#{rgb}">{note}</div><strong>{escape(name)}</strong><span>{code}</span><small>#{rgb}</small></article>')
    hardware=[]
    for code,name,rgb,h in grips:
        note='<b>初始</b>' if code==defaults['knob'] else ''
        hardware.append(f'<article><div style="background:#{rgb}">{note}</div><strong>{escape(name)}</strong><small>Ø15 × {h} mm</small></article>')
    Path('Palette.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Twin80 · 17 色机壳与六款旋钮</title>
<style>*{box-sizing:border-box}body{background:#f6f8f9;color:#172e34;font:15px/1.6 system-ui,sans-serif;margin:0 auto;max-width:1050px;padding:clamp(16px,4vw,40px)}header{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}h1{font-size:clamp(20px,3vw,28px);margin:0}p,small{color:#51656d}a{color:#096257;text-underline-offset:4px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(140px,44%),1fr));gap:14px}article{background:white;border:1px solid #dee6e9;border-radius:12px;padding:10px}div{display:flex;align-items:flex-end;justify-content:flex-end;height:clamp(68px,9vw,104px);border-radius:7px;padding:6px;margin-bottom:8px}b{background:white;color:#172e34;border-radius:5px;font:12px/1.8 system-ui;padding:0 7px}span{float:right}small{display:block}small,span{font-variant-numeric:tabular-nums}@media print{*{print-color-adjust:exact}a{display:none}}</style>
<header><h1>Twin80　材料色卡</h1><nav><a href="Preview.html">整机试色</a>　<a href="Palette.csv" download>下载色号表</a></nav></header><p>按原图顺序排列，角标标出初始用色。上壳、下壳与饰板下单请用五位色号。HEX 从截图估算，实物请核对供应商色板。</p><main>'''+''.join(content)+'</main><h2>调速旋钮</h2><p>外购铝合金滚花旋钮，梅花轴，带指示。按颜色与规格选用。</p><main>'+''.join(hardware)+'</main></html>')
