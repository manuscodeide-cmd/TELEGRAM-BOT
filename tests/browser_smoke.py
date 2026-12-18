"""Optional real Edge/Chromium smoke test; entirely isolated data and Telegram stub.

Run: python tests/browser_smoke.py (Windows Edge), or set EDGE_BINARY.
Uses the browser's DevTools protocol for test assertions, not a production bypass.
"""
import asyncio
import base64
import json
import os
import pathlib
import subprocess
import tempfile

import aiohttp
from test_e2e import bot, webapp, StubBot, init_data, ad_form, _fresh_bot


async def main():
    _fresh_bot()
    bot.init_db()
    stub = StubBot()
    port = 18791
    base = f'http://127.0.0.1:{port}'
    runner = await webapp.start(bot, stub, port)
    seller, buyer = 91001, 91002
    for uid in (seller, buyer):
        bot.q('INSERT INTO users(user_id,access,rules_accepted,first_seen,last_seen) VALUES(?,1,1,0,0)', (uid,))
    edge = os.getenv('EDGE_BINARY', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
    profile = tempfile.TemporaryDirectory(prefix='kp-browser-')
    process = None
    try:
        async with aiohttp.ClientSession() as session:
            async def post(path, uid, **kwargs):
                async with session.post(base+path, headers={'X-Init-Data':init_data(uid)}, **kwargs) as resp:
                    result = await resp.json()
                    assert resp.status == 200, (path,resp.status,result)
                    return result
            await post('/api/profile',seller,json={'name':'Browser Test','game_nick':'Browser_Player','game_id':'33-44-55'})
            ad = await post('/api/ads',seller,data=ad_form(title='Browser smoke item'))
            ok,msg = await bot.approve_ad(stub,bot.get_ad(ad['id']),111)
            assert ok,msg
            await post('/api/offer',buyer,json={'id':ad['id'],'amount':900000})
            oid=bot.q('SELECT id FROM offers WHERE ad_id=?',(ad['id'],),'one')['id']
            await post('/api/offer/act',seller,json={'id':oid,'action':'accept'})
            process = subprocess.Popen([edge,'--headless=new','--disable-gpu','--no-first-run','--disable-extensions',
                '--remote-debugging-port=0','--user-data-dir='+profile.name,'about:blank'],
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            fp=pathlib.Path(profile.name,'DevToolsActivePort')
            for _ in range(100):
                if fp.exists(): break
                await asyncio.sleep(.1)
            assert fp.exists(),'Edge DevTools did not start'
            debug_port=fp.read_text().splitlines()[0]
            async with session.get(f'http://127.0.0.1:{debug_port}/json/list') as resp:
                targets=await resp.json(content_type=None)
            target=next(t for t in targets if t['type']=='page')
            async with session.ws_connect(target['webSocketDebuggerUrl']) as ws:
                seq=0
                async def cdp(method,**params):
                    nonlocal seq
                    seq+=1; await ws.send_json({'id':seq,'method':method,'params':params})
                    while True:
                        msg=await ws.receive_json(timeout=30)
                        if msg.get('id')==seq:
                            assert 'error' not in msg,msg
                            return msg.get('result',{})
                async def evaluate(expression):
                    result=await cdp('Runtime.evaluate',expression=expression,returnByValue=True,awaitPromise=True)
                    assert 'exceptionDetails' not in result,result
                    return result['result'].get('value')
                async def until(expression, timeout=15):
                    for _ in range(timeout*10):
                        if await evaluate(expression): return
                        await asyncio.sleep(.1)
                    raise AssertionError((expression,await evaluate("[window.__errors,document.querySelector('.toast')?.innerText,document.querySelector('.draft-note')?.innerText]")))
                await cdp('Page.enable')
                await cdp('Network.enable')
                await cdp('Network.setBlockedURLs',urls=['https://telegram.org/*','https://fonts.googleapis.com/*','https://fonts.gstatic.com/*'])
                init=json.dumps(init_data(seller))
                await cdp('Page.addScriptToEvaluateOnNewDocument',source='''window.__errors=[];
                 addEventListener('error',e=>{if(e.message)window.__errors.push(e.message)});
                 addEventListener('unhandledrejection',e=>window.__errors.push(String(e.reason)));
                 window.Telegram={WebApp:{initData:'''+init+''',initDataUnsafe:{user:{username:'tester'}},ready(){},expand(){},BackButton:{show(){},hide(){},onClick(){}},showConfirm(m,cb){cb(true)}}};''')
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                blocked=['https://telegram.org/*','https://fonts.googleapis.com/*','https://fonts.gstatic.com/*']
                await cdp('Network.setBlockedURLs',urls=blocked+['*/api/me'])
                await cdp('Page.navigate',url=base)
                await until("document.querySelector('#splash.failed') && !document.getElementById('spRetry').hidden")
                await cdp('Network.setBlockedURLs',urls=blocked)
                await evaluate("document.getElementById('spRetry').click()")
                await until("typeof S!=='undefined' && S.loaded && !document.getElementById('splash')")
                assert await evaluate("document.querySelectorAll('.tile').length>=1")
                screenshot_dir=os.getenv('KP_SCREENSHOT_DIR')
                async def screenshot(name):
                    if screenshot_dir:
                        path=pathlib.Path(screenshot_dir,name)
                        path.write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                # Exercise the actual plate renderer and JPEG export in Chromium.
                # These are virtual/game registration numbers, not external service calls.
                plates = await evaluate("""(async()=>{
                  const samples=[['rus','А777АА199'],['bel','1234 AB-7'],['ukr','АА 1234 ВС'],['kaz','123 ABC 01']];
                  const image=document.createElement('canvas');image.width=1670;image.height=4*400;
                  const cx=image.getContext('2d');cx.fillStyle='#e7e8eb';cx.fillRect(0,0,image.width,image.height);
                  for(let i=0;i<samples.length;i++){
                    const [key,text]=samples[i];if(!plateValid(key,text))throw Error('format '+key);
                    const c=await plateCanvas(key,text);cx.drawImage(c,0,i*400);
                    const blob=await renderPlate(text,key);if(blob.type!=='image/jpeg'||blob.size<10000)throw Error('JPEG '+key);
                  }
                  const first=await plateCanvas('rus','А123ВС77'),second=await plateCanvas('rus','А123ВС199');
                  const pixels=(c,x,w)=>JSON.stringify([...c.getContext('2d').getImageData(x,30,w,220).data]);
                  if(pixels(first,0,1240)!==pixels(second,0,1240)||pixels(first,1290,345)===pixels(second,1290,345))throw Error('Region overlay');
                  return image.toDataURL('image/png').split(',')[1];
                })()""")
                if screenshot_dir:
                    pathlib.Path(screenshot_dir,'plates.png').write_bytes(base64.b64decode(plates))
                print('Four country templates, region replacement and JPEG export OK')
                # The product form uses the same renderer: change the input,
                # inspect the live canvas and then check the original photo mode.
                await evaluate("openForm()")
                await evaluate("Array.from(document.querySelectorAll('.sheet .catpick button')).find(b=>b.textContent.trim()==='Номера').click()")
                await evaluate("Array.from(document.querySelectorAll('.sheet button')).find(b=>b.textContent.trim()==='Россия').click()")
                await evaluate("{const i=document.querySelector('.sheet input[placeholder=\"Введите номер, который продаёте\"]');i.value='A123BC199';i.dispatchEvent(new Event('input',{bubbles:true}));}")
                await until("document.querySelector('.plate-prev canvas')?.getAttribute('aria-label')?.endsWith('199')")
                await evaluate("document.querySelector('.plate-prev').scrollIntoView({block:'center'})")
                await screenshot('plate_form.png')
                await asyncio.sleep(.5)
                await evaluate("document.querySelector('.listing-form .top button').click()")
                await asyncio.sleep(.35)
                await evaluate("openForm()")
                await until("document.querySelector('.draft-note')?.textContent.includes('восстановлен')")
                await until("document.querySelector('.plate-prev canvas')?.getAttribute('aria-label')?.endsWith('199')")
                await evaluate("Array.from(document.querySelectorAll('.sheet button')).find(b=>b.textContent.trim()==='Своя фотография').click()")
                assert await evaluate("document.querySelector('.sheet input[placeholder=\"Введите номер, который продаёте\"]').getBoundingClientRect().height>0")
                await evaluate("document.querySelector('.sheet .top button').click()")
                await asyncio.sleep(.35)
                # Save a rendered plate through the normal multipart API and
                # inspect the moderation-approved card on the real feed.
                plate_ad=await evaluate("""(async()=>{
                  const f=new FormData();
                  const fields={title:'Номер А123ВС199',description:'Номер: А 123 ВС 199 · Россия\\n\\nИгровой номер для продажи.',
                    category:'Номера',subcategory:'Россия',kind:'sell',price:'900000',nick:'Browser_Player',phone:'@tester',duration:'604800',tg:'0'};
                  Object.entries(fields).forEach(([k,v])=>f.append(k,v));
                  f.append('f',await renderPlate('А123ВС199','rus'),'plate.jpg');
                  return await api('/api/ads',{method:'POST',body:f});
                })()""")
                ok,msg=await bot.approve_ad(stub,bot.get_ad(plate_ad['id']),111)
                assert ok,msg
                await evaluate("load()")
                await until(f"S.ads.some(a=>a.id==={plate_ad['id']})")
                await evaluate("S.cat='Номера';S.sub='';render()")
                await until("document.querySelector('.plates-grid .plate-tile .pic img')?.complete")
                assert await evaluate("document.querySelector('.plate-tile .pic img').naturalWidth>0 && getComputedStyle(document.querySelector('.plate-tile .pic img')).objectFit==='contain'")
                await screenshot('plate_card.png')
                print('Plate form, actual JPEG upload and wide card OK')
                await evaluate("S.cat='';render()")
                await evaluate("document.querySelector('.catalog-open').click()")
                await evaluate("Array.from(document.querySelectorAll('.catalog-options button')).find(b=>b.textContent==='Номера').click()")
                await until("S.cat==='Номера' && !document.querySelector('.sheet')")
                await evaluate("document.querySelector('.filter-clear').click()")
                await until("!S.cat && !document.querySelector('.plate-tile')?.closest('.plates-grid')")
                await asyncio.sleep(.65)
                await screenshot('feed.png')
                await evaluate("document.querySelector('.theme-btn').click()")
                await until("document.querySelectorAll('.theme-choice').length===6")
                filters=set()
                for i,name in enumerate(('light','dark','minimal','premium','mint','violet')):
                    await evaluate(f"document.querySelectorAll('.theme-choice')[{i}].click()")
                    await until(f"document.documentElement.dataset.theme==='{name}' && !document.querySelector('.theme-choice').disabled")
                    assert bot.q('SELECT theme FROM users WHERE user_id=?',(seller,),'one')['theme']==name
                    await asyncio.sleep(.3)
                    filters.add(await evaluate("getComputedStyle(document.querySelector('.logo-img')).filter"))
                assert len(filters)==6,filters
                await evaluate("document.querySelectorAll('.theme-choice')[3].click()")
                await until("document.documentElement.dataset.theme==='premium' && !document.querySelector('.theme-choice').disabled")
                assert bot.q('SELECT theme FROM users WHERE user_id=?',(seller,),'one')['theme']=='premium'
                await asyncio.sleep(.35)
                await screenshot('themes.png')
                # The full smoke flow intentionally bursts through many API calls.
                # Let the server's short rate-limit window expire before reloading.
                await asyncio.sleep(11)
                await cdp('Page.navigate',url=base)
                await until("typeof S!=='undefined' && S.loaded && document.documentElement.dataset.theme==='premium'")
                await until("!document.getElementById('splash')")
                await evaluate("Array.from(document.querySelectorAll('.nav button')).find(b=>b.textContent==='Сделки').click()")
                await until("document.querySelectorAll('.deal-card').length===1")
                await evaluate("document.querySelector('.sheet .top button').click()")
                await asyncio.sleep(.35)
                await evaluate("go('mine')")
                await until("Array.from(document.querySelectorAll('.pf-link')).some(b=>b.textContent.includes('Мои сделки'))")
                await evaluate("Array.from(document.querySelectorAll('.pf-link')).find(b=>b.textContent.includes('Мои сделки')).click()")
                await until("document.querySelectorAll('.deal-card').length===1")
                await asyncio.sleep(.35)
                await screenshot('deals.png')
                for w,h in [(320,568),(375,667),(390,844),(430,932),(844,390),(768,1024),(1440,900)]:
                    await cdp('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<768)
                    await asyncio.sleep(.15)
                    layout=await evaluate("""({width:innerWidth,doc:document.documentElement.scrollWidth,sheet:document.querySelector('.sheet').scrollWidth,client:document.querySelector('.sheet').clientWidth})""")
                    assert layout['doc']<=layout['width']+1 and layout['sheet']<=layout['client']+1,layout
                    assert await evaluate("""(()=>{const s=document.querySelector('.deal-sheet');s.scrollTop=s.scrollHeight;const r=s.getBoundingClientRect();return Math.abs(r.height-visualViewport.height)<2&&Math.abs(r.top-visualViewport.offsetTop)<2&&[...s.querySelectorAll('.deal-actions button')].every(b=>{const x=b.getBoundingClientRect();return x.left>=r.left-1&&x.right<=r.right+1&&x.bottom<=r.bottom+1&&x.top>=r.top})})()"""),layout
                    print(f'{w}x{h}: layout OK')
                await evaluate("document.querySelector('.deal-actions .btn').click()")
                await until("document.querySelector('.deal-status').textContent.includes('Передача')")
                assert bot.q('SELECT status FROM deals WHERE ad_id=?',(ad['id'],),'one')['status']=='handed_over'
                await evaluate("document.querySelector('.deal-sheet .top button').click()")
                await asyncio.sleep(.4)
                await evaluate(f"openAd(S.ads.find(a=>a.id==={plate_ad['id']}))")
                await until("!!document.querySelector('.seller')")
                assert await evaluate("!document.body.innerText.includes('Запросить сделку')")
                await evaluate("""window.Telegram.WebApp.openTelegramLink=u=>window.lastLink=u;
                    Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.lastCopy=t},configurable:true});
                    document.querySelector('.reveal-contact').click()""")
                await until("!!document.querySelector('.telegram-write')")
                await evaluate("document.querySelector('.telegram-write').click();document.querySelector('.telegram-contact .ib').click()")
                assert await evaluate("new URL(window.lastLink).origin==='https://t.me' && new URL(window.lastLink).pathname==='/tester' && window.lastCopy==='@tester'")
                await evaluate("""document.querySelector('.seller').replaceWith(profileMini({id:99999,game_nick:'Очень_длинное_имя_продавца_123456789',rating:5,verified:true,privilege:'streamer',badge:'Проверенный продавец'}))""")
                for w,h in [(320,568),(390,844),(844,390),(1440,900)]:
                    await cdp('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<768)
                    await asyncio.sleep(.35)
                    assert await evaluate("""(()=>{const el=document.querySelector('.seller'),sheet=el.closest('.sheet');el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();return sheet.scrollWidth<=sheet.clientWidth+1&&[...el.querySelectorAll('.badge,.seller-name,.seller-fav,.rate')].every(c=>{const x=c.getBoundingClientRect();return x.left>=r.left-1&&x.right<=r.right+1&&c.scrollWidth<=c.clientWidth+1})})()"""),(w,h)
                    if w==320: await screenshot('seller_320.png')
                await evaluate("document.querySelector('.market-link').click()")
                await until("document.querySelectorAll('.market-week').length===4")
                assert await evaluate("document.querySelector('.market-summary strong').textContent==='Пока нет сделок'")
                await evaluate("document.querySelectorAll('.sheet').forEach(closeSheet)")
                await asyncio.sleep(.5)
                await evaluate("go('feed');openForm()")
                await until("document.querySelector('.draft-note')?.textContent.includes('восстановлен')")
                await evaluate("""(()=>{const form=document.querySelector('.listing-form');
                  const put=(q,v)=>{const el=form.querySelector(q);el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))};
                  [...form.querySelectorAll('button')].find(b=>b.textContent==='Шаблон номера').click();
                  put('input[maxlength="80"]','Номер для проверки');
                  put('input[placeholder="Например: 5.200.000"]','780000');
                  put('textarea','Номер автомобиля в игре для проверки');
                  form.querySelector('.dock button').click()})()""")
                await until("!!document.querySelector('.listing-preview canvas')")
                await evaluate("document.querySelector('.listing-form .chk input').click();document.querySelector('.listing-form .cf-acts button:last-child').click()")
                await until("document.querySelector('.listing-form .top h2')?.textContent==='Готово'")
                assert await evaluate("draftStore('14:'+S.me.id,'get').then(d=>!d)")
                errors=await evaluate('window.__errors')
                assert not errors,errors
                print('Browser: theme, feed, real HTTP deal action, responsive layout and JS errors OK')
    finally:
        if process:
            process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill()
        await runner.cleanup()
        try: profile.cleanup()
        except OSError: pass


if __name__=='__main__':
    asyncio.run(main())
