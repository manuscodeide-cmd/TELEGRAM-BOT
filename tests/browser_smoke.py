"""Optional real Edge/Chromium smoke test; entirely isolated data and Telegram stub.

Run: python tests/browser_smoke.py (Windows Edge), or set EDGE_BINARY.
Uses the browser's DevTools protocol for test assertions, not a production bypass.
"""
import asyncio
import base64
import json
import inspect
import os
import pathlib
import subprocess
import tempfile

import aiohttp
from test_e2e import bot, webapp, StubBot, init_data, ad_form, _fresh_bot, track_wav, PHOTO


async def main():
    _fresh_bot()
    bot.init_db()
    stub = StubBot()
    port = int(os.getenv('KP_BROWSER_PORT','18791'))
    base = f'http://127.0.0.1:{port}'
    runner = await webapp.start(bot, stub, port)
    # Each synthetic scenario represents a separate user session; reset only
    # the isolated in-process server counters, never production protection.
    ip_guard = next(m for m in runner.app.middlewares if m.__name__ == "ip_guard")
    ip_hits = inspect.getclosurevars(ip_guard).nonlocals["IP_HITS"]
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
                    raise AssertionError((expression,await evaluate("[window.__errors,document.querySelector('.toast')?.innerText,document.querySelector('.draft-note')?.innerText,document.querySelector('.deal-sheet')?.innerText,document.querySelectorAll('.deal-card').length]")))
                async def click(selector):
                    point = await evaluate(f"(()=>{{const el=document.querySelector({json.dumps(selector)});el.scrollIntoView({{block:'center'}});const r=el.getBoundingClientRect();return {{x:r.left+r.width/2,y:r.top+r.height/2}}}})()")
                    await cdp('Input.dispatchMouseEvent',type='mousePressed',button='left',clickCount=1,**point)
                    await cdp('Input.dispatchMouseEvent',type='mouseReleased',button='left',clickCount=1,**point)
                await cdp('Page.enable')
                await cdp('Network.enable')
                legacy=os.getenv('KP_LEGACY_WEBVIEW')=='1'
                if legacy:
                    # Mimic missing WebView APIs; this is not a real old Safari engine.
                    await cdp('Emulation.setTouchEmulationEnabled',enabled=True,maxTouchPoints=2)
                    await cdp('Page.addScriptToEvaluateOnNewDocument',source="""Object.fromEntries=undefined;Array.prototype.flat=undefined;
                    Element.prototype.replaceChildren=undefined;DocumentFragment.prototype.replaceChildren=undefined;
                    Element.prototype.append=undefined;DocumentFragment.prototype.append=undefined;
                    window.IntersectionObserver=undefined;window.AbortController=undefined;window.PointerEvent=undefined;
                    Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new Error('Storage disabled')}});""")
                await cdp('Network.setBlockedURLs',urls=['https://telegram.org/*','https://fonts.googleapis.com/*','https://fonts.gstatic.com/*'])
                init=json.dumps(init_data(seller))
                await cdp('Page.addScriptToEvaluateOnNewDocument',source='''window.__errors=[];
                 addEventListener('error',e=>{if(e.message)window.__errors.push(e.message)});
                 addEventListener('unhandledrejection',e=>window.__errors.push(String(e.reason)));
                 window.Telegram={WebApp:{initData:'''+init+''',initDataUnsafe:{user:{username:'tester'}},ready(){},expand(){},colorScheme:'light',themeParams:{bg_color:'#ffffff'},onEvent(n,f){window.__tgEvents=window.__tgEvents||{};window.__tgEvents[n]=f},isVersionAtLeast(){return true},setHeaderColor(c){window.__nativeHeader=c},setBackgroundColor(c){window.__nativeBg=c},setBottomBarColor(c){window.__nativeBottom=c},BackButton:{show(){window.__backVisible=true},hide(){window.__backVisible=false},onClick(fn){window.__back=fn}},showConfirm(m,cb){cb(true)}}};''')
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                blocked=['https://telegram.org/*','https://fonts.googleapis.com/*','https://fonts.gstatic.com/*']
                await cdp('Network.setBlockedURLs',urls=blocked+['*/api/me'])
                await cdp('Page.addScriptToEvaluateOnNewDocument',source="""new MutationObserver((_,observer)=>{const logo=document.querySelector('#splash .sp-logo'),catalogue=document.querySelector('script[src^="/car_db.js"]');if(logo&&catalogue){window.__earlySplash={src:logo.getAttribute('src'),theme:document.documentElement.dataset.theme};observer.disconnect()}}).observe(document,{childList:true,subtree:true});""")
                await cdp('Page.navigate',url=base)
                await until("document.querySelector('#splash.failed') && !document.getElementById('spRetry').hidden")
                assert await evaluate("window.__earlySplash.src.includes('/logo/'+window.__earlySplash.theme+'.svg')")
                for name in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{name}',false)")
                    await until(f"document.querySelector('.sp-logo').src.includes('/logo/{name}.svg')&&document.querySelector('.sp-logo').complete&&document.querySelector('.sp-logo').naturalWidth>0")
                await evaluate("setTheme('system',false)")
                if os.getenv('KP_SPLASH_ONLY')=='1':
                    print('Startup splash: early theme logo and all four theme images OK')
                    return
                await cdp('Network.setBlockedURLs',urls=blocked)
                await evaluate("document.getElementById('spRetry').click()")
                await until("typeof S!=='undefined' && S.loaded && !document.getElementById('splash')")
                if os.getenv('KP_DESKTOP_AUDIT')=='1':
                    await until("!!document.querySelector('.tile')&&!!document.querySelector('.market-category-grid')")
                    await evaluate("""window.auditAds=S.ads;window.baseAd=S.ads[0];S.ads=Array.from({length:500},(_,i)=>{const c=CATS[i%CATS.length],sub=c.subs[0]||'',photo=marketCategoryImage(c.v);return {...baseAd,id:900000+i,category:c.v,subcategory:sub,kind:i%2?'buy':'sell',title:c.v+' · тест '+(i+1),price:(100000+i*1000).toLocaleString('ru-RU')+' ₽',price_num:100000+i*1000,photos:photo?[photo]:[],thumbs:photo?[photo]:[],likes:i%9,views:i,vehicle:''}});S.dataV++;goHome()""")
                    assert await evaluate("filtered().length===500 && document.querySelectorAll('.tile').length>=20 && document.querySelectorAll('.tile').length<500")
                    for w,h in [(1920,1080),(1600,900),(1440,900),(1366,768),(1280,720),(768,1024),(390,844),(320,568)]:
                        await cdp('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<650)
                        await asyncio.sleep(.2)
                        for theme in ('graphite','paper','slate','custom'):
                            await evaluate(f"setTheme('{theme}',false)")
                            ok=await evaluate("""(()=>{const root=document.querySelector('#root'),nav=document.querySelector('.nav'),grid=document.querySelector('.grid'),tile=grid.querySelector('.tile'),t=tile.getBoundingClientRect(),r=root.getBoundingClientRect(),n=nav.getBoundingClientRect();return {ok:document.documentElement.scrollWidth<=innerWidth+1&&root.scrollWidth<=root.clientWidth+1&&tile.scrollWidth<=tile.clientWidth+1&&t.left>=r.left-1&&t.right<=r.right+1&&(innerWidth<1000||n.right<=r.left+1),w:innerWidth,root:r.width,nav:n.width,columns:getComputedStyle(grid).gridTemplateColumns}})()""")
                            assert ok['ok'],(w,h,theme,ok)
                        if os.getenv('KP_SCREENSHOT_DIR') and w in (1440,390):
                            pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],f'market_{w}.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                        print(f'{w}x{h}: four palettes, feed and navigation OK')
                    await cdp('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
                    await evaluate("selectMarketCategory('Аксессуары')")
                    assert await evaluate("filtered().every(a=>a.category==='Аксессуары') && !!document.querySelector('.desktop-categories button.on')")
                    await evaluate("go('favs')")
                    assert await evaluate("document.querySelector('#root').scrollWidth<=document.querySelector('#root').clientWidth+1")
                    await evaluate("go('mine')")
                    await until("!!document.querySelector('.pf-menu')")
                    assert await evaluate("document.querySelector('#root').scrollWidth<=document.querySelector('#root').clientWidth+1")
                    await click('.nav .add')
                    await until("!!document.querySelector('.listing-form')")
                    await evaluate("Array.from(document.querySelectorAll('.listing-form .catpick button')).find(b=>b.textContent==='Бизнесы').click()")
                    assert await evaluate("document.querySelector('.listing-form').scrollWidth<=document.querySelector('.listing-form').clientWidth+1")
                    if os.getenv('KP_SCREENSHOT_DIR'):
                        await asyncio.sleep(.4)
                        pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],'market_form_1440.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                    await evaluate("document.querySelector('.listing-form .top button').click()")
                    await until("!document.querySelector('.listing-form')")
                    await evaluate("S.ads=auditAds;S.dataV++;goHome();openAd(S.ads[0])")
                    await until("!!document.querySelector('.ad-detail')")
                    assert await evaluate("document.querySelector('.ad-detail').scrollWidth<=document.querySelector('.ad-detail').clientWidth+1")
                    assert await evaluate('window.__errors')==[],await evaluate('window.__errors')
                    print('Desktop audit: 500 in-memory listings, 32 viewport/palette combinations, category, favorites, profile, creation and detail OK')
                    return
                if os.getenv('KP_LISTING_ONLY')=='1':
                    ui_cats=await evaluate("CAT_SUBS")
                    assert set(ui_cats)==set(bot.CATEGORIES)
                    # The backend also accepts explicitly documented legacy categories
                    # for old listings; the creation UI must not offer them as new choices.
                    legacy={'Аксессуары':{'Сумки и рюкзаки','Часы и украшения','Автомобильные','Прочие'},'Прочее':{'Кейсы'}}
                    assert all(set(ui_cats[c])==set(bot.CAT_SUBS.get(c,[]))-legacy.get(c,set()) for c in ui_cats)
                    assert await evaluate("CAT_SUBS['Транспорт'].every(s=>vehiclesForSub(s).length>0)")
                    await click('.nav .add')
                    await until("!!document.querySelector('.listing-form')")
                    await asyncio.sleep(.5)
                    await evaluate("""window.form=()=>document.querySelector('.listing-form');
                    window.clickText=(selector,t)=>[...form().querySelectorAll(selector)].find(b=>b.textContent===t).click();
                    window.chooseCat=c=>clickText('.catpick button',c);
                    window.chooseSub=c=>clickText('.chips button',c);
                    window.description=()=>form().querySelector('textarea').value;""")
                    for kind, prefix in [('Продам','Продам'),('Куплю','Куплю')]:
                        await evaluate(f"clickText('.kindpick button',{json.dumps(kind)})")
                        result=await evaluate("""(()=>{let n=0;for(const c of CATS){chooseCat(c.l);for(const sub of c.subs.length?c.subs:['']){if(sub)chooseSub(sub);if(!description().startsWith('"""+prefix+""" ')||(sub&&!description().includes(sub)))return [c.v,sub,description()];n++}}return n})()""")
                        assert result==sum(max(1,len(subs)) for subs in ui_cats.values()),result
                        await evaluate("chooseCat('Аксессуары')")
                        mapped=await evaluate("""(()=>{let total=0;for(const sub of CAT_SUBS['Аксессуары']){chooseSub(sub);const pool=ACC_LIST.filter(x=>(SUB2ACC[sub]||[]).includes(x.c));const cards=[...form().querySelectorAll('.accessory-preview-card')];if(!pool.length||cards.length!==Math.min(4,pool.length)||!cards.every((b,i)=>b.dataset.accImage===pool[i].img&&SUB2ACC[sub].includes(b.dataset.accGroup)))return [sub,pool.length,cards.length];total+=pool.length;}return total})()""")
                        assert mapped==332,mapped
                    # The normal user path: open hats -> inspect a non-first item -> explicitly attach its photo.
                    await evaluate("chooseSub('Шапки и головные уборы')")
                    await until("form().querySelectorAll('.accessory-preview-card').length===4")
                    await evaluate("window.hatImage=form().querySelectorAll('.accessory-preview-card')[1].dataset.accImage;window.hatName=form().querySelectorAll('.accessory-preview-card')[1].innerText")
                    await click('.accessory-preview-card:nth-child(2)')
                    await until("!!document.querySelector('.accessory-use-photo') && document.querySelector('.accessory-detail-photo img').naturalWidth>0")
                    assert await evaluate("document.querySelector('.accessory-detail-photo img').getAttribute('src')===hatImage && document.querySelector('.accessory-detail-copy h3').textContent===hatName.trim()")
                    for w,height in [(320,568),(390,844),(768,1024),(1440,900)]:
                        await cdp('Emulation.setDeviceMetricsOverride',width=w,height=height,deviceScaleFactor=1,mobile=w<650)
                        await asyncio.sleep(.2)
                        assert await evaluate("""(()=>{const s=document.querySelector('.accessory-catalog-sheet'),b=s.querySelector('.accessory-use-photo');return s.scrollWidth<=s.clientWidth+1&&b.scrollWidth<=b.clientWidth+1&&b.getBoundingClientRect().width>0})()"""),(w,height)
                        if w==1440:
                            assert await evaluate("document.elementFromPoint(10,100).classList.contains('accessory-scrim') && document.querySelector('.accessory-catalog-sheet').getBoundingClientRect().width<=780")
                        if os.getenv('KP_SCREENSHOT_DIR') and w==1440:
                            pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],'accessory_item_desktop.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                    await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                    await asyncio.sleep(.35)
                    if os.getenv('KP_SCREENSHOT_DIR'):
                        pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],'accessory_item.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                    await click('.accessory-catalog-sheet .catalog-back')
                    await until("document.querySelectorAll('.accessory-catalog-sheet .acc-card:not(.acc-cat)').length===ACC_BY_C.hats.length")
                    await evaluate("(()=>{const q=document.querySelector('.accessory-catalog-sheet input[type=search]');q.value='несуществующий предмет 000000';q.dispatchEvent(new Event('input',{bubbles:true}))})()")
                    await until("!!document.querySelector('.accessory-catalog-sheet .catalog-empty')")
                    await click('.accessory-catalog-sheet .search-x')
                    await until("document.querySelectorAll('.accessory-catalog-sheet .acc-card:not(.acc-cat)').length===ACC_BY_C.hats.length")
                    await evaluate("(()=>{const q=document.querySelector('.accessory-catalog-sheet input[type=search]');q.value=hatName.trim();q.dispatchEvent(new Event('input',{bubbles:true}))})()")
                    await until("document.querySelectorAll('.accessory-catalog-sheet .acc-card:not(.acc-cat)').length===1")
                    assert await evaluate("document.querySelector('.accessory-catalog-sheet .acc-card').dataset.accImage===hatImage")
                    await click('.accessory-catalog-sheet .acc-card')
                    await until("!!document.querySelector('.accessory-use-photo')")
                    await click('.accessory-use-photo')
                    await until("!!form().querySelector('.ph img')&&form().querySelector('.accessory-attach').disabled")
                    assert await evaluate("description().includes(hatName.trim())&&form().querySelector('.accessory-selected-photo img').getAttribute('src')===hatImage")
                    await evaluate("form().querySelector('.ph button.x').click()")
                    assert await evaluate("!form().querySelector('.ph img')&&!form().querySelector('.accessory-attach').disabled")
                    await click('.accessory-attach')
                    await until("form().querySelectorAll('.ph img').length===1")
                    await evaluate("clickText('.kindpick button','Продам')")
                    assert await evaluate("description().startsWith('Продам ')&&description().includes(hatName.trim())&&form().querySelectorAll('.ph img').length===1")
                    await evaluate("clickText('.kindpick button','Куплю')")
                    await evaluate("chooseSub('Маски')")
                    assert await evaluate("!form().querySelector('.ph img')&&form().querySelector('.accessory-preview-card').dataset.accGroup==='masks'")
                    await click('.accessory-preview-card')
                    await until("!!document.querySelector('.accessory-no-photo')")
                    await click('.accessory-no-photo')
                    await until("!!form().querySelector('.accessory-selected')")
                    assert await evaluate("!form().querySelector('.ph img')&&!form().querySelector('.accessory-attach').disabled")
                    await evaluate("chooseCat('Аксессуары');chooseSub('Украшения');form().querySelector('.accessory-open').click()")
                    await until("!!document.querySelector('.acc-card:not(.acc-cat) img')")
                    if os.getenv('KP_SCREENSHOT_DIR'):
                        await until("document.querySelector('.acc-card:not(.acc-cat) img').naturalWidth>0")
                        await asyncio.sleep(.5)
                        pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],'listing_accessories.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                    await evaluate("window.accName=document.querySelector('.acc-card:not(.acc-cat) b').textContent;document.querySelector('.acc-card:not(.acc-cat)').click()")
                    await until("!!document.querySelector('.accessory-use-photo')")
                    await evaluate("document.querySelector('.accessory-use-photo').click()")
                    await until("form().querySelector('.ph img') && description().includes(accName)")
                    assert await evaluate("description().startsWith('Куплю ')")
                    await evaluate("chooseCat('Бизнесы');clickText('.kindpick button','Продам')")
                    assert await evaluate("!description().includes(accName) && description().includes('бизнес') && !form().querySelector('.ph img')")
                    await evaluate("""(()=>{const inpt=form().querySelector('input[placeholder="Начни вводить бизнес"]');inpt.value=BIZ_LIST[0];inpt.dispatchEvent(new Event('input'));form().querySelector('.veh-item').dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));const loc=form().querySelector('[aria-label="Местоположение"]');loc.value='Батырево';loc.dispatchEvent(new Event('input'));const income=form().querySelector('[aria-label="Доход"]');income.value='100000';income.dispatchEvent(new Event('input'));})()""")
                    assert await evaluate("description().includes('Доход: 100000')&&description().includes('Местоположение: Батырево')&&!description().includes(accName)")
                    await evaluate("""(()=>{for(const [label,value] of [['Расходы','25000'],['Причина продажи','Смена бизнеса'],['Преимущества','Удобная локация'],['Что входит в продажу','Игровое имущество']]){const field=form().querySelector('[aria-label="'+label+'"]');field.value=value;field.dispatchEvent(new Event('input',{bubbles:true}))}})()""")
                    assert await evaluate("['Расходы: 25000','Причина продажи: Смена бизнеса','Преимущества: Удобная локация','Что входит в продажу: Игровое имущество'].every(s=>description().includes(s))&&description().length<=400")
                    await evaluate("form().querySelector('.description-template').click()")
                    await until("!form().querySelector('.description-template').disabled")
                    assert await evaluate("description().startsWith('Продам бизнес')&&description().includes('Батырево')&&description().includes('25000')&&!description().includes(accName)")
                    if os.getenv('KP_SCREENSHOT_DIR'):
                        await evaluate("form().querySelector('.biz-detail-grid').scrollIntoView({block:'center'})")
                        pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],'listing_business.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                    for width in (320,390,768):
                        await cdp('Emulation.setDeviceMetricsOverride',width=width,height=844,deviceScaleFactor=1,mobile=True)
                        assert await evaluate("form().scrollWidth<=form().clientWidth+1")
                    await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                    # Publish through the real multipart API (isolated test account/database).
                    await evaluate("""window.previewListing=()=>{const p=form().querySelector('input[placeholder="Например: 5.200.000"]');p.value='500000';p.dispatchEvent(new Event('input',{bubbles:true}));form().querySelector('.dock button').click()};previewListing()""")
                    await until("!!form().querySelector('.listing-preview')")
                    await evaluate("form().querySelector('.chk input').click();form().querySelector('.cf-acts button:last-child').click()")
                    await until("form().querySelector('.top h2').textContent==='Готово'")
                    ad_row=bot.q('SELECT category,subcategory,kind FROM ads WHERE user_id=? ORDER BY id DESC LIMIT 1',(seller,),'one')
                    assert ad_row['category']=='Бизнесы' and ad_row['kind']=='sell',ad_row
                    await evaluate("form().querySelector('.top button').click()")
                    await until("!document.querySelector('.listing-form')")
                    await evaluate("document.querySelector('.nav .add').click()")
                    await until("!!form()")
                    await asyncio.sleep(.3)
                    await evaluate("chooseCat('Аксессуары');chooseSub('Украшения');clickText('.kindpick button','Куплю');form().querySelector('.accessory-open').click()")
                    await until("!!document.querySelector('.acc-card:not(.acc-cat) img')")
                    await evaluate("document.querySelector('.acc-card:not(.acc-cat)').click()")
                    await until("!!document.querySelector('.accessory-use-photo')")
                    await evaluate("document.querySelector('.accessory-use-photo').click()")
                    await until("!!form().querySelector('.ph img')")
                    await evaluate("previewListing()")
                    await until("!!form().querySelector('.listing-preview img')")
                    await evaluate("form().querySelector('.chk input').click();form().querySelector('.cf-acts button:last-child').click()")
                    await until("form().querySelector('.top h2').textContent==='Готово'")
                    ad_row=bot.q('SELECT category,subcategory,kind FROM ads WHERE user_id=? ORDER BY id DESC LIMIT 1',(seller,),'one')
                    assert ad_row['category']=='Аксессуары' and ad_row['subcategory']=='Украшения' and ad_row['kind']=='buy',ad_row
                    await evaluate("form().querySelector('.top button').click()")
                    await until("!document.querySelector('.listing-form')")
                    await evaluate("document.querySelector('.nav .add').click()")
                    await until("!!form()")
                    await asyncio.sleep(.3)
                    await evaluate("chooseCat('Аксессуары');chooseSub('Маски');clickText('.kindpick button','Продам');form().querySelector('.accessory-open').click()")
                    await until("!!document.querySelector('.acc-card:not(.acc-cat) img')")
                    await evaluate("document.querySelector('.acc-card:not(.acc-cat)').click()")
                    await until("!!document.querySelector('.accessory-use-photo')")
                    await evaluate("document.querySelector('.accessory-use-photo').click()")
                    await until("!!form().querySelector('.ph img')")
                    await evaluate("previewListing()")
                    await until("!!form().querySelector('.listing-preview img')")
                    await evaluate("form().querySelector('.chk input').click();form().querySelector('.cf-acts button:last-child').click()")
                    await until("form().querySelector('.top h2').textContent==='Готово'")
                    ad_row=bot.q('SELECT id,category,subcategory,kind FROM ads WHERE user_id=? ORDER BY id DESC LIMIT 1',(seller,),'one')
                    assert ad_row['category']=='Аксессуары' and ad_row['subcategory']=='Маски' and ad_row['kind']=='sell',ad_row
                    aid=ad_row['id']
                    await evaluate("form().querySelector('.top button').click()")
                    await until("!document.querySelector('.listing-form')")
                    ok,msg=await bot.approve_ad(stub,bot.get_ad(aid),111)
                    assert ok,msg
                    await evaluate("load()")
                    await until(f"S.ads.some(a=>a.id==={aid})")
                    await evaluate("goHome()")
                    search_title=bot.get_ad(aid)['title']
                    await evaluate(f"(()=>{{const e=document.querySelector('.search input');e.value={json.dumps(search_title)};e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
                    await until(f"filtered().some(a=>a.id==={aid})&&filtered().every(a=>a.title.toLowerCase().includes({json.dumps(search_title.lower())}))")
                    await evaluate("goHome();go('mine')")
                    await until(f"S.me.mine.some(a=>a.id==={aid})")
                    await evaluate(f"[...document.querySelectorAll('#root>.line')].find(e=>e.querySelector('.ttl').textContent==={json.dumps(search_title)}).querySelector('.tools button').click()")
                    await until("[...document.querySelectorAll('.sheet .top h2')].some(h=>h.textContent.startsWith('Редактировать #'))")
                    await evaluate("""(()=>{const s=[...document.querySelectorAll('.sheet')].find(s=>s.querySelector('.top h2')?.textContent.startsWith('Редактировать #'));const p=s.querySelector('input[maxlength="80"]');p.value='Маска — проверка редактора';p.dispatchEvent(new Event('input',{bubbles:true}));[...s.querySelectorAll('button')].find(b=>b.textContent==='Сохранить и отправить на проверку').click()})()""")
                    await until("!([...document.querySelectorAll('.sheet .top h2')].some(h=>h.textContent.startsWith('Редактировать #')))")
                    assert bot.get_ad(aid)['title']=='Маска — проверка редактора'
                    await until("[...document.querySelectorAll('#root>.line .ttl')].some(e=>e.textContent==='Маска — проверка редактора')")
                    # The preceding test submits multiple forms and reloads in a few
                    # seconds; wait out the real short-window limit before a new action.
                    await asyncio.sleep(11)
                    await evaluate("[...document.querySelectorAll('#root>.line')].find(e=>e.querySelector('.ttl').textContent==='Маска — проверка редактора').querySelector('.tools .danger').click()")
                    await until(f"S.me.mine.some(a=>a.id==={aid}&&a.status==='removed')")
                    assert bot.get_ad(aid)['status']=='removed'
                    await evaluate("go('mine')")
                    await until("Array.from(document.querySelectorAll('.pf-link')).some(b=>b.textContent.includes('Мои сделки'))")
                    await evaluate("Array.from(document.querySelectorAll('.pf-link')).find(b=>b.textContent.includes('Мои сделки')).click()")
                    # Several actions are deliberately compressed into seconds; if the
                    # live limiter protects the route, exercise the visible retry.
                    await until("document.querySelectorAll('.deal-card').length===1||document.querySelector('.deal-sheet .deal-list')?.textContent.includes('Слишком')")
                    if not await evaluate("document.querySelectorAll('.deal-card').length===1"):
                        await asyncio.sleep(11)
                        await evaluate("[...document.querySelectorAll('.deal-sheet button')].find(b=>b.textContent==='Повторить').click()")
                    await until("document.querySelectorAll('.deal-card').length===1")
                    assert await evaluate('window.__errors')==[],await evaluate('window.__errors')
                    print('Listing category/subcategory, buy/sell publication, accessory image, business context, responsive checks OK')
                    return
                assert await evaluate("document.querySelectorAll('.tile').length>=1")
                if legacy:
                    assert await evaluate("typeof Object.fromEntries==='function' && typeof [].flat==='function' && typeof document.body.replaceChildren==='function' && typeof AbortController==='undefined' && typeof IntersectionObserver==='undefined'")
                    assert await evaluate("(async()=>{const t=Telegram.WebApp,data=t.initData;history.replaceState(null,'','#tgWebAppData='+encodeURIComponent(data));t.initData='';try{return (await api('/api/me')).id===S.me.id}finally{t.initData=data;history.replaceState(null,'',location.pathname)}})()")
                    await evaluate("window.__legacyAds=S.ads;S.ads=Array.from({length:45},(_,i)=>({...S.ads[0],id:990000+i}));S.shown=20;S.dataV++;render()")
                    await until("document.querySelectorAll('.tile').length>=20")
                    await evaluate("scrollTo(0,document.documentElement.scrollHeight)")
                    await until("document.querySelectorAll('.tile').length>=40")
                    await evaluate("S.ads=window.__legacyAds;S.dataV++;goHome()")
                assert await evaluate("document.querySelector('.nav .add').textContent.trim()==='' && !!document.querySelector('.nav .add svg')")
                # The product animation must never interfere with a tap, and the
                # favourite state/count must stay in sync with the real API.
                await evaluate("document.querySelector('.tile .like').click()")
                await until("document.querySelector('.tile .like').getAttribute('aria-pressed')==='true'")
                assert await evaluate("document.querySelector('.tile .tile-likes').textContent.trim()==='1'")
                await evaluate("document.querySelector('.tile .like').click()")
                await until("document.querySelector('.tile .like').getAttribute('aria-pressed')==='false'")
                assert await evaluate("document.querySelector('.tile .tile-likes').textContent.trim()==='0'")
                await cdp('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
                assert await evaluate("getComputedStyle(document.querySelector('.tile')).animationName==='none' && getComputedStyle(document.querySelector('.tile .like')).transitionDuration==='0s'")
                await cdp('Emulation.setEmulatedMedia',features=[])
                await evaluate("window.__catBeforeFilter=S.cat;Array.from(document.querySelectorAll('.kinds button')).find(b=>b.textContent==='Покупают').click()")
                assert await evaluate("S.kind==='buy' && S.cat===window.__catBeforeFilter && !document.querySelector('.listing-form') && filtered().every(a=>a.kind==='buy')")
                await evaluate("Array.from(document.querySelectorAll('.kinds button')).find(b=>b.textContent==='Продают').click();document.querySelector('.catalog-open').click()")
                await evaluate("Array.from(document.querySelectorAll('.catalog-options button')).find(b=>b.textContent==='Транспорт').click()")
                await until("S.kind==='sell' && S.cat==='Транспорт' && filtered().every(a=>a.kind==='sell' && a.category==='Транспорт')")
                await evaluate("document.querySelector('.catalog-vehicle-filter').click()")
                await until("!!document.querySelector('.catalog-brand[data-make=BMW]')")
                # Every curated make has a real, decodable local emblem.
                assert await evaluate("""(async()=>{const checks=await Promise.all([...new Set(Object.values(MAKE_IMG_DB))].map(url=>new Promise(resolve=>{const im=new Image();im.onload=()=>resolve(im.naturalWidth>0);im.onerror=()=>resolve(false);im.src=url})));return checks.every(Boolean)})()""")
                assert await evaluate("[...document.querySelectorAll('.catalog-brand .mke-fallback')].every(e=>e.textContent.trim()===''&&e.querySelector('svg'))")
                for key in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{key}',false)")
                    await cdp('Emulation.setDeviceMetricsOverride',width=320,height=568,deviceScaleFactor=1,mobile=True)
                    assert await evaluate("[...document.querySelectorAll('.catalog-brand')].every(b=>b.scrollWidth<=b.clientWidth+1&&b.querySelector('.catalog-emblem').getBoundingClientRect().width>=30)")
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                await evaluate("setTheme('system',false)")
                assert await evaluate("""(async()=>{const makes=[...new Set(Object.values(CAR_INDEX).map(e=>carMake(e.n)))];const checks=await Promise.all(makes.map(make=>new Promise(resolve=>{const url=mkSrc(make);if(!url){resolve(false);return}const im=new Image();im.onload=()=>resolve(im.naturalWidth>0&&im.naturalHeight>0);im.onerror=()=>resolve(false);im.src=url})));return checks.length===64&&checks.every(Boolean)})()""")
                for query,make in [('BMW','BMW'),('\u0431\u043c\u0432','BMW'),('\u043c\u0435\u0440\u0441\u0435\u0434\u0435\u0441','Mercedes-Benz'),('\u043f\u043e\u0440\u0448\u0435','Porsche'),('\u0442\u043e\u0439\u043e\u0442\u0430','Toyota')]:
                    await evaluate(f"(()=>{{const q=document.querySelector('.catalog-search input');q.value={json.dumps(query)};q.dispatchEvent(new Event('input'))}})()")
                    await until(f"!!document.querySelector('.catalog-matched-brands [data-make={json.dumps(make)}] img')&&[...document.querySelectorAll('.catalog-model')].length>0&&[...document.querySelectorAll('.catalog-model')].every(b=>carMake(b.dataset.model)==={json.dumps(make)})")
                await evaluate("(()=>{const q=document.querySelector('.catalog-search input');q.value='\u0431\u043c\u0432 M5';q.dispatchEvent(new Event('input'))})()")
                await until("[...document.querySelectorAll('.catalog-model')].length>0&&[...document.querySelectorAll('.catalog-model')].every(b=>carMake(b.dataset.model)==='BMW'&&b.dataset.model.includes('M5'))")
                await evaluate("(()=>{const q=document.querySelector('.catalog-search input');q.value='BMW';q.dispatchEvent(new Event('input'))})()")
                await until("!!document.querySelector('.catalog-matched-brands [data-make=BMW] img')")

                await evaluate("document.querySelector('.catalog-brand[data-make=BMW] img').click()")
                await until("!!document.querySelector('.catalog-model img')")
                await evaluate("(()=>{const q=document.querySelector('.catalog-search input');q.value='Porsche';q.dispatchEvent(new Event('input'))})()")
                await until("document.querySelectorAll('.catalog-model').length>0&&[...document.querySelectorAll('.catalog-model')].every(b=>b.dataset.model.includes('Porsche'))")
                for key in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{key}',false)")
                    await cdp('Emulation.setDeviceMetricsOverride',width=320,height=568,deviceScaleFactor=1,mobile=True)
                    assert await evaluate("[...document.querySelectorAll('.catalog-model')].every(b=>b.scrollWidth<=b.clientWidth+1&&b.querySelector('b').scrollWidth<=b.querySelector('b').clientWidth+1)")
                if os.getenv('KP_SCREENSHOT_DIR'):
                    pathlib.Path(os.environ['KP_SCREENSHOT_DIR'],'catalog_models.png').write_bytes(base64.b64decode((await cdp('Page.captureScreenshot',format='png'))['data']))
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                await evaluate("window.__chosenModel=document.querySelector('.catalog-model').dataset.model;document.querySelector('.catalog-model').click()")
                await until("S.q===window.__chosenModel&&!document.querySelector('.listing-form')")
                await evaluate("setTheme('system',false)")
                await evaluate("openForm(true)")
                await until("!!document.querySelector('.listing-form')")
                await evaluate("Array.from(document.querySelectorAll('.listing-form .catpick button')).find(b=>b.textContent==='Транспорт').click();Array.from(document.querySelectorAll('.listing-form .chip')).find(b=>b.textContent==='Эконом').click()")
                assert await evaluate("document.querySelector('.listing-form input[aria-label=\"Пробег, км\"]').getBoundingClientRect().width>0 && !Array.from(document.querySelectorAll('.listing-form .kindpick button')).some(b=>b.textContent==='Куплю')")
                await until("typeof window.__back==='function' && window.__backVisible")
                await evaluate("window.__back()")
                await until("!document.querySelector('.listing-form')")
                await evaluate("goHome()")
                # Stress the visual edge cases: multiple photo badges, long strings,
                # huge counters, small phones and every palette.
                await evaluate("""window.__auditTile=tile({...S.ads[0],id:987654,kind:'rent',vip:true,verified:true,price:'1 250 000 000 ₽',title:'Mercedes-Benz AMG GT 63 S E Performance 4MATIC+ Edition',vehicle:'Mercedes-Benz AMG GT',nick:'Very_Long_Seller_Username_With_No_Spaces_12345',likes:123456,views:999999,reviews_n:75,rating:5,photos:['/carimg/d8860c99bade.jpg','/carimg/d8b0edeec4dc.jpg'],thumbs:[]});document.querySelector('.grid').prepend(window.__auditTile)""")
                signatures=set()
                for key in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{key}',false)")
                    await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                    signature=await evaluate("""(()=>{const e=window.__auditTile,g=e.closest('.grid'),get=(n,k)=>getComputedStyle(n)[k];return [get(e,'backgroundColor'),get(e,'borderColor'),get(e.querySelector('.price'),'color'),getComputedStyle(document.documentElement).getPropertyValue('--accent')]})()""")
                    signatures.add(json.dumps(signature))
                    assert await evaluate("window.__auditTile.isConnected && document.querySelector('.nav .plus').textContent.trim()==='' && getComputedStyle(window.__auditTile.querySelector('img')).objectFit==='contain'")
                    for w,h in [(320,568),(390,844),(430,932)]:
                        await cdp('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=True)
                        await asyncio.sleep(.2)
                        assert await evaluate("""(()=>{const el=window.__auditTile,pic=el.querySelector('.pic'),r=pic.getBoundingClientRect(),labels=[...pic.querySelectorAll('.tag,.like,.n')].map(e=>e.getBoundingClientRect()),overlap=(a,b)=>a.left<b.right-1&&a.right>b.left+1&&a.top<b.bottom-1&&a.bottom>b.top+1;return labels.length===4&&labels.every(a=>a.left>=r.left-1&&a.right<=r.right+1&&a.top>=r.top-1&&a.bottom<=r.bottom+1)&&labels.every((a,i)=>labels.slice(i+1).every(b=>!overlap(a,b)))&&el.scrollWidth<=el.clientWidth+1&&el.querySelector('.sub').scrollWidth<=el.querySelector('.sub').clientWidth+1})()"""),(key,w,h)
                assert len(signatures)==4,signatures
                await evaluate("""(()=>{const make=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.fillStyle='#b55442';x.fillRect(0,0,w,h);x.fillStyle='#135788';x.fillRect(0,0,w/3,h/3);return c.toDataURL('image/jpeg')};window.__ratioTile=tile({...S.ads[0],id:987655,photos:[make(960,540),make(420,800),make(650,650),make(1200,300)],thumbs:[]});document.querySelector('.grid').prepend(window.__ratioTile)})()""")
                await until("window.__ratioTile.querySelector('.ps-i img').naturalWidth===960")
                await evaluate("window.__ratioTile.querySelectorAll('.ps-i img').forEach(i=>i.loading='eager')")
                await until("[...window.__ratioTile.querySelectorAll('.ps-i img')].every(i=>i.naturalWidth>0)")
                assert await evaluate("[...window.__ratioTile.querySelectorAll('.ps-i')].every((f,i)=>getComputedStyle(f.querySelector('img')).objectFit==='contain'&&f.classList.contains('has-photo-backdrop')===(i!==0))")
                await evaluate("window.__ratioTile.remove()")
                await evaluate("window.__auditTile.remove();setTheme('system',false)")
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                await evaluate("toast('Layout audit notification')")
                await asyncio.sleep(.3)
                assert await evaluate("(()=>{const t=document.querySelector('.toast').getBoundingClientRect(),nav=document.querySelector('.nav').getBoundingClientRect(),head=document.querySelector('.head').getBoundingClientRect();return t.bottom<=nav.top&&t.top>=head.bottom})()")
                await evaluate("document.querySelector('.toast').remove();viewer(['/carimg/d8860c99bade.jpg','/carimg/d8b0edeec4dc.jpg'],1)")
                await until("document.querySelector('.view .strip-t img').complete&&document.querySelector('.view .vbar').textContent.includes('2 / 2')")
                for w,h in [(320,568),(844,390),(390,844)]:
                    await cdp('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<768)
                    await asyncio.sleep(.4)
                    assert await evaluate("""(()=>{const view=document.querySelector('.view'),strip=view.querySelector('.strip'),bar=view.querySelector('.vbar'),track=strip.querySelector('.strip-t'),r=strip.getBoundingClientRect(),v=view.getBoundingClientRect(),b=bar.getBoundingClientRect(),m=new DOMMatrix(getComputedStyle(track).transform);return r.left>=v.left-1&&r.right<=v.right+1&&r.top>=v.top-1&&r.bottom<=b.top+1&&Math.abs(m.m41+strip.clientWidth)<3})()"""),(w,h)
                await evaluate("closeView(document.querySelector('.view'))")
                await until("!document.querySelector('.view')")
                await evaluate("S.favTab='sellers';go('favs')")
                assert await evaluate("document.querySelector('.bar').hidden")
                await evaluate("S.favTab='ads';goHome()")
                print('Design audit: four palettes, badge collisions, toast clearance, viewer rotation and favourites OK')
                # Hundreds of catalogue image requests are synthetic test traffic.
                ip_hits.clear()
                webapp.api_limiter.requests.clear()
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
                await evaluate("document.querySelector('.nav .add').click()")
                await evaluate("Array.from(document.querySelectorAll('.sheet .catpick button')).find(b=>b.textContent.trim()==='Номера').click()")
                await evaluate("Array.from(document.querySelectorAll('.sheet button')).find(b=>b.textContent.trim()==='Россия').click()")
                await evaluate("{const i=document.querySelector('.sheet input[placeholder=\"Введите номер, который продаёте\"]');i.value='A123BC199';i.dispatchEvent(new Event('input',{bubbles:true}));}")
                await until("document.querySelector('.plate-prev canvas')?.getAttribute('aria-label')?.endsWith('199')")
                await evaluate("document.querySelector('.plate-prev').scrollIntoView({block:'center'})")
                await screenshot('plate_form.png')
                await asyncio.sleep(.5)
                await evaluate("document.querySelector('.listing-form .top button').click()")
                await asyncio.sleep(.35)
                await evaluate("document.querySelector('.nav .add').click()")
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
                if screenshot_dir:
                    await evaluate(r"""window.__oldAds=S.ads;S.ads=[['BMW M5 F90','/carimg/d8b0edeec4dc.jpg','9 800 000 ₽'],['Porsche 911 992','/carimg/f3bd1b191e9a.jpg','12 500 000 ₽'],['Mercedes E63S AMG','/carimg/5b84a923e287.jpg','8 500 000 ₽'],['Audi RS6 C8','/carimg/d8860c99bade.jpg','10 700 000 ₽']].map(([title,photo,price],i)=>({id:900000+i,category:'Транспорт',subcategory:'Премиум',kind:'sell',title,vehicle:title,price,price_num:Number(price.replace(/\D/g,'')),photos:[photo],thumbs:[photo],status:'active',likes:3+i,views:52+i,ts:Math.floor(Date.now()/1000),nick:'Market_Player',car_specs:{year:'2021',mileage:'45000'}}));S.cat='Транспорт';S.kind='sell';S.sub='';render()""")
                    for key in ('graphite','paper','slate','custom'):
                        await evaluate(f"setTheme('{key}',false)")
                        await until("document.querySelector('.tile img')?.complete")
                        await asyncio.sleep(.65)
                        await screenshot('cars_'+key+'.png')
                        await evaluate("go('mine');mountBell()")
                        await asyncio.sleep(.65)
                        await screenshot('profile_'+key+'.png')
                        await evaluate("go('feed')")
                    await evaluate("S.ads=window.__oldAds;goHome();setTheme('system',false)")
                # Same listing DOM and data, independently styled detail views.
                await evaluate("""window.__detailSample={...S.ads[0],title:'Audi RS6 C8',price:'9 800 000 ₽',category:'Транспорт',subcategory:'Премиум',description:'Автомобиль в хорошем состоянии.',vehicle:'Audi RS6 C8',photos:['/carimg/d8860c99bade.jpg'],thumbs:[],car_specs:{mileage:'45000',owners:'2'}};openAd(window.__detailSample,true)""")
                await until("document.querySelector('.ad-detail .car img')?.naturalWidth>0")
                detail_signatures=set()
                for key in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{key}',false)")
                    await asyncio.sleep(.3)
                    signature=await evaluate("""(()=>{const h=document.querySelector('.ad-heading'),p=h.querySelector('.d-price'),s=document.querySelector('.ad-specs');return [getComputedStyle(h).backgroundColor,getComputedStyle(p).color,getComputedStyle(s).borderColor,getComputedStyle(document.documentElement).getPropertyValue('--accent')]})()""")
                    detail_signatures.add(json.dumps(signature))
                    assert await evaluate("""(()=>{const s=document.querySelector('.ad-detail');return s.scrollWidth<=s.clientWidth+1&&s.querySelector('.d-ttl').textContent==='Audi RS6 C8'&&s.querySelector('.d-price').textContent==='9 800 000 ₽'&&getComputedStyle(s.querySelector('.car img')).objectFit==='contain'&&s.querySelector('.ad-specs').textContent.includes('45000')})()""")
                    await screenshot('detail_'+key+'.png')
                assert len(detail_signatures)==4,detail_signatures
                await evaluate("document.querySelector('.ad-detail .top button').click();setTheme('system',false)")
                await until("!document.querySelector('.ad-detail')")
                print('Four distinct palettes with common card/detail layout; unchanged listing data OK')
                await evaluate("document.querySelector('.theme-btn').click()")
                await until("document.querySelectorAll('.theme-choice').length===5")
                logo_sources=set()
                for i,name in enumerate(('graphite','paper','slate','custom')):
                    await evaluate(f"document.querySelectorAll('.theme-choice')[{i}].click()")
                    await until(f"document.documentElement.dataset.theme==='{name}' && !document.querySelector('.theme-choice').disabled")
                    assert bot.q('SELECT theme FROM users WHERE user_id=?',(seller,),'one')['theme']==name
                    await asyncio.sleep(.3)
                    await until("document.querySelector('.logo-img').complete && document.querySelector('.logo-img').naturalWidth>0")
                    assert await evaluate("(()=>{const l=document.querySelector('.logo-img'),r=l.getBoundingClientRect();return getComputedStyle(l).filter==='none'&&getComputedStyle(l).opacity==='1'&&r.width>0&&r.height>0})()")
                    logo_sources.add(await evaluate("document.querySelector('.logo-img').src"))
                    assert await evaluate("""(()=>{const c=getComputedStyle(document.documentElement),value=n=>c.getPropertyValue(n).trim(),lum=h=>{const x=h.replace('#','');return [0,2,4].map(i=>parseInt(x.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0)},ratio=(a,b)=>{const x=lum(value(a)),y=lum(value(b));return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};return [['--text','--surface'],['--muted','--surface'],['--muted','--bg'],['--accent','--accent-soft'],['--accent','--accent-ink']].every(([a,b])=>ratio(a,b)>=4.5)&&window.__nativeHeader===value('--surface')&&window.__nativeBg===value('--bg')&&window.__nativeBottom===value('--surface')})()""")
                    await screenshot('theme_'+name+'.png')
                assert len(logo_sources)==4 and all(any(src.split("?",1)[0].endswith(f"/logo/{theme}.svg") for src in logo_sources) for theme in ("graphite","paper","slate","custom")),logo_sources
                # Manual preference must ignore a Telegram colour scheme change.
                await evaluate("Telegram.WebApp.colorScheme='dark';window.__tgEvents.themeChanged()")
                assert await evaluate("curTheme()==='custom' && curThemePreference()==='custom'")
                await evaluate("document.querySelector('[data-preference=system]').click()")
                await until("curThemePreference()==='system' && curTheme()==='graphite' && !document.querySelector('.theme-choice').disabled")
                assert bot.q('SELECT theme FROM users WHERE user_id=?',(seller,),'one')['theme']=='system'
                await evaluate("Telegram.WebApp.colorScheme='light';window.__tgEvents.themeChanged()")
                assert await evaluate("curTheme()==='custom' && curThemePreference()==='system' && appStorage.getItem('rps_theme')==='system' && document.querySelector('[data-preference=system]').getAttribute('aria-pressed')==='true'")
                await evaluate("Telegram.WebApp.colorScheme='dark';window.__tgEvents.themeChanged()")
                assert await evaluate("curTheme()==='graphite' && curThemePreference()==='system'")
                assert bot.q('SELECT theme FROM users WHERE user_id=?',(seller,),'one')['theme']=='system'

                await evaluate("document.querySelectorAll('.theme-choice')[0].click()")
                await until("document.documentElement.dataset.theme==='graphite' && !document.querySelector('.theme-choice').disabled")
                assert bot.q('SELECT theme FROM users WHERE user_id=?',(seller,),'one')['theme']=='graphite'
                await asyncio.sleep(.35)
                await screenshot('themes.png')
                # The full smoke flow intentionally bursts through many API calls.
                # Reset only the isolated test server limiter before reloading.
                ip_hits.clear()
                webapp.api_limiter.requests.clear()  # isolated synthetic test traffic only
                await cdp('Page.navigate',url=base)
                await until("typeof S!=='undefined' && S.loaded && document.documentElement.dataset.theme==='graphite'")
                await until("!document.getElementById('splash')")
                await evaluate("Array.from(document.querySelectorAll('.nav button')).find(b=>b.textContent==='Сделки').click()")
                await until("document.querySelectorAll('.deal-card').length===1")
                await evaluate("document.querySelector('.sheet .top button').click()")
                await asyncio.sleep(.35)
                await evaluate("go('mine')")
                await until("Array.from(document.querySelectorAll('.pf-link')).some(b=>b.textContent.includes('Мои сделки'))")
                # Upload through the actual profile editor, play on demand, then remove.
                await evaluate("document.querySelector('.track-add').click()")
                await until("!!document.querySelector('.track-editor')")
                wav=base64.b64encode(track_wav()).decode('ascii')
                cover=base64.b64encode(PHOTO).decode('ascii')
                await evaluate(f"""(()=>{{const put=(q,b,name,type)=>{{const el=document.querySelector(q),dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],name,{{type}}));el.files=dt.files;el.dispatchEvent(new Event('change',{{bubbles:true}}))}};put('.track-editor input[accept*=".mp3"]','{wav}','Browser Track.wav','audio/wav');put('.track-editor input[accept*="image/jpeg"]','{cover}','cover.jpg','image/jpeg');document.querySelector('.track-editor .track-actions .btn').click()}})()""")
                await until("S.me.profile.track?.title==='Browser Track'&&!document.querySelector('.track-editor')")
                assert await evaluate("document.querySelector('.profile-track audio').paused&&document.querySelector('.profile-track .track-cover img').src.includes('/u/')")
                await evaluate("document.querySelector('.profile-track').scrollIntoView({block:'center'})")
                await asyncio.sleep(.2)
                await screenshot('profile_track.png')
                for key in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{key}',false)")
                    await cdp('Emulation.setDeviceMetricsOverride',width=320,height=568,deviceScaleFactor=1,mobile=True)
                    assert await evaluate("(()=>{const p=document.querySelector('.profile-track'),b=p.querySelector('.track-play');return p.scrollWidth<=p.clientWidth+1&&b.getBoundingClientRect().width>=40})()")
                    await evaluate("document.querySelector('.profile-track').scrollIntoView({block:'center'});document.querySelectorAll('.toast').forEach(t=>t.remove())")
                    await asyncio.sleep(.2)
                    await screenshot('player_'+key+'.png')
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                await evaluate("setTheme('graphite',false)")
                # Playback requires a genuine user gesture, including in Telegram.
                await cdp('Runtime.evaluate',expression="document.querySelector('.track-play').click()",userGesture=True)
                await until("document.querySelector('.track-play').getAttribute('aria-pressed')==='true'")
                await until("document.querySelector('.profile-track audio').duration>0")
                await evaluate("document.querySelector('.track-play').click();openProfile(S.me.id)")
                await until("!!document.querySelector('.sheet .profile-track .track-play')")
                await evaluate("document.querySelector('.sheet .top button').click()")
                await until("!document.querySelector('.sheet')")
                await evaluate("document.querySelector('.track-edit').click();document.querySelector('.track-editor .track-actions .danger').click()")
                await until("!S.me.profile.track&&!!document.querySelector('.track-add')")
                print('Profile music: upload, cover, title, playback and delete OK')
                assert await evaluate("!document.querySelector('.pf-id .v-badge') && !!document.querySelector('.pf-priv')")
                await evaluate("S.me.profile.verified=true;S.me.profile.privilege='streamer';S.me.profile.name='Очень длинное имя подтверждённого пользователя';mineView()")
                await cdp('Emulation.setDeviceMetricsOverride',width=320,height=568,deviceScaleFactor=1,mobile=True)
                assert await evaluate("(()=>{const n=document.querySelector('.profile-name'),v=n.querySelector('.v-badge'),t=n.firstElementChild,r=n.getBoundingClientRect();return v.getBoundingClientRect().right<=r.right+1&&t.getBoundingClientRect().right<=v.getBoundingClientRect().left&&document.querySelector('.pf-priv').textContent.includes('Стример')})()")
                for key in ('graphite','paper','slate','custom'):
                    await evaluate(f"setTheme('{key}',false)")
                    assert await evaluate(f"""(()=>{{const n=document.querySelector('.profile-name'),v=n.querySelector('.v-badge'),t=n.firstElementChild,r=n.getBoundingClientRect(),p=document.querySelector('.pf-priv');return v.getBoundingClientRect().right<=r.right+1&&t.getBoundingClientRect().right<=v.getBoundingClientRect().left&&v.querySelector('svg').dataset.iconDesign==='{key}'&&p.querySelector('.role-with-icon svg').dataset.iconDesign==='{key}'&&p.scrollWidth<=p.clientWidth+1}})()""")
                await evaluate("setTheme('graphite',false)")
                await evaluate("S.me.profile.verified=false;S.me.profile.privilege='';S.me.profile.name='Browser Test';mineView();mountBell()")
                await cdp('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
                # The profile/theme/music stress cycle is another independent synthetic scenario.
                webapp.api_limiter.requests.clear()
                await evaluate("Array.from(document.querySelectorAll('.pf-link')).find(b=>b.textContent.includes('Мои сделки')).click()")
                await until("document.querySelectorAll('.deal-card').length===1")
                await asyncio.sleep(.35)
                await screenshot('deals.png')
                for w,h in [(320,568),(375,667),(390,844),(430,932),(844,390),(768,1024),(1440,900)]:
                    await cdp('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<768)
                    await asyncio.sleep(.15)
                    layout=await evaluate("""({width:innerWidth,doc:document.documentElement.scrollWidth,sheet:document.querySelector('.sheet').scrollWidth,client:document.querySelector('.sheet').clientWidth})""")
                    assert layout['doc']<=layout['width']+1 and layout['sheet']<=layout['client']+1,layout
                    assert await evaluate("""(()=>{const s=document.querySelector('.deal-sheet');s.scrollTop=s.scrollHeight;const r=s.getBoundingClientRect(),v=visualViewport;const fits=innerWidth>=900?r.top>=v.offsetTop-1&&r.bottom<=v.offsetTop+v.height+1&&r.left>=0&&r.right<=innerWidth:Math.abs(r.height-v.height)<2&&Math.abs(r.top-v.offsetTop)<2;return fits&&[...s.querySelectorAll('.deal-actions button')].every(b=>{const x=b.getBoundingClientRect();return x.left>=r.left-1&&x.right<=r.right+1&&x.bottom<=r.bottom+1&&x.top>=r.top})})()"""),layout
                    print(f'{w}x{h}: layout OK')
                await evaluate("document.querySelector('.deal-actions .btn').click()")
                await until("document.querySelector('.deal-status').textContent.includes('Передача')")
                assert bot.q('SELECT status FROM deals WHERE ad_id=?',(ad['id'],),'one')['status']=='handed_over'
                await evaluate("document.querySelector('.deal-sheet .top button').click()")
                await asyncio.sleep(.4)
                ip_hits.clear()
                webapp.api_limiter.requests.clear()  # separate synthetic contact flow
                await evaluate(f"openAd(S.ads.find(a=>a.id==={plate_ad['id']}))")
                await until("!!document.querySelector('.seller')")
                assert await evaluate("!document.body.innerText.includes('Запросить сделку')")
                await evaluate("""window.Telegram.WebApp.openTelegramLink=u=>window.lastLink=u;
                    Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.lastCopy=t},configurable:true});
                    document.querySelector('.reveal-contact').click()""")
                await until("!!document.querySelector('.telegram-write') || document.querySelector('.reveal-contact')?.textContent==='Повторить'")
                assert await evaluate("!!document.querySelector('.telegram-write')"), await evaluate("document.querySelector('.toast')?.textContent")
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
