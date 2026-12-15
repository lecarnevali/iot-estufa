import glob, os, shutil, time
from playwright.sync_api import sync_playwright
CUR="""(()=>{const d=document.createElement('div');d.style.cssText='position:fixed;z-index:99999;width:22px;height:22px;border-radius:50%;background:rgba(255,200,0,.55);border:2px solid #c80;pointer-events:none;left:-50px;top:-50px;transform:translate(-50%,-50%)';
document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(d));
addEventListener('mousemove',e=>{d.style.left=e.clientX+'px';d.style.top=e.clientY+'px'},true);})()"""
F,T=1797347040000,1797349260000
MIN=60000
shutil.rmtree("vid",ignore_errors=True)
log=[]
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    ctx=b.new_context(viewport={"width":854,"height":480},record_video_dir="vid",record_video_size={"width":854,"height":480})
    ctx.add_init_script(CUR)
    pg=ctx.new_page(); T0=time.time()
    def L(m,shot=True):
        t=round(time.time()-T0,1); log.append((t,m)); print(t,m,flush=True)
        if shot: pg.screenshot(path="s-%02d.png"%len(log))
    def wheel(dy):
        n=max(1,abs(int(dy/14)))
        for i in range(n): pg.mouse.wheel(0,dy/n); pg.wait_for_timeout(14)
        pg.wait_for_timeout(500)
    def over(pid):
        return pg.locator(f"[data-panelid='{pid}'] .u-over").first.bounding_box()
    def xt(bb,t,f,to): return bb["x"]+(t-f)/(to-f)*bb["width"]
    pg.goto(f"http://localhost:3000/d/mini-estufa/mini-estufa-pel220?kiosk&from={F}&to={T}")
    pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(2500)
    pg.mouse.move(690,400); pg.wait_for_timeout(200)
    L("inicio"); pg.wait_for_timeout(2200)
    wheel(160); L("graficos"); pg.wait_for_timeout(1200)
    bb=over(6); print("over6",bb)
    # passeio pela curva do gemeo: do aquecimento ate o pico da previsao
    pg.mouse.move(xt(bb,F+3*MIN,F,T),bb["y"]+bb["height"]*0.52,steps=25); pg.wait_for_timeout(700); L("cursor aquecimento")
    pg.mouse.move(xt(bb,F+20*MIN,F,T),bb["y"]+bb["height"]*0.37,steps=45); pg.wait_for_timeout(600)
    pg.mouse.move(xt(bb,F+33.9*MIN,F,T),bb["y"]+bb["height"]*0.08,steps=40); pg.wait_for_timeout(1300); L("cursor pico previsao")
    pg.mouse.move(xt(bb,F+33.9*MIN,F,T),bb["y"]+bb["height"]*0.26,steps=14); pg.wait_for_timeout(1300); L("cursor medida no pico")
    # zoom na falha: arrasta de 12:30 a 12:40:30
    y=bb["y"]+bb["height"]*0.55
    pg.mouse.move(xt(bb,F+26*MIN,F,T),y,steps=20); pg.wait_for_timeout(300)
    pg.mouse.down(); pg.mouse.move(xt(bb,F+36.5*MIN,F,T),y,steps=40); pg.wait_for_timeout(400); L("arrastando"); pg.mouse.up()
    pg.wait_for_timeout(2500); L("zoom feito"); print("url",pg.url)
    # residuo em tela cheia
    b7=over(7)
    pg.mouse.move(b7["x"]+b7["width"]*0.6,b7["y"]+b7["height"]*0.5,steps=30); pg.wait_for_timeout(700)
    pg.keyboard.press("v"); pg.wait_for_timeout(2200); L("residuo tela cheia"); print("url",pg.url)
    b7=over(7); print("over7 full",b7)
    import re
    m=re.search(r"from=(\d+)&to=(\d+)",pg.url); f2,t2=int(m.group(1)),int(m.group(2)); print("faixa",f2,t2)
    tmin=F+34*MIN  # 12:38:00, minimo do residuo
    pg.mouse.move(xt(b7,tmin-3*MIN,f2,t2),b7["y"]+b7["height"]*0.5,steps=25); pg.wait_for_timeout(300)
    pg.mouse.move(xt(b7,tmin,f2,t2),b7["y"]+b7["height"]*0.93,steps=30); pg.wait_for_timeout(1800); L("cursor minimo residuo")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(1800); L("volta")
    pg.mouse.move(430,300,steps=15)
    wheel(342); L("peltier e ventoinhas"); pg.wait_for_timeout(600)
    b8=over(8)
    pg.mouse.move(xt(b8,F+31.5*MIN,f2,t2),b8["y"]+b8["height"]*0.10,steps=30); pg.wait_for_timeout(1700); L("cursor peltier")
    b9=over(9)
    pg.mouse.move(xt(b9,F+32*MIN,f2,t2),b9["y"]+b9["height"]*0.9,steps=30); pg.wait_for_timeout(1500); L("cursor ventoinhas")
    pg.mouse.move(430,300,steps=15)
    wheel(304); L("umidades"); pg.wait_for_timeout(1800)
    wheel(-646); L("fim"); pg.wait_for_timeout(2200)
    pg.close(); ctx.close(); b.close()
f=glob.glob("vid/*.webm")[0]; os.rename(f,"vid/raw.webm")
open("log.txt","w").write("\n".join(f"{t} {m}" for t,m in log)); print("ok")
