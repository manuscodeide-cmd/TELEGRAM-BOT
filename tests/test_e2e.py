"""E2E-тест: полный путь объявления через WebApp + модерация + отзывы.
Запуск: python tests/test_e2e.py
"""
import hashlib
import asyncio
import hmac
import json
import os
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from urllib.parse import urlencode

_TMP = tempfile.mkdtemp(prefix="doska-e2e-")
os.environ["DATA_DIR"] = _TMP
os.environ["DB_PATH"] = os.path.join(_TMP, "data.db")
os.environ["BOT_TOKEN"] = "999999:TEST_TOKEN_E2E"
os.environ["OWNER_ID"] = "111"
os.environ["CHANNEL_ID"] = ""
os.environ["MODERATION_CHAT_ID"] = "-100111"
os.environ["LOG_CHANNEL_ID"] = ""
os.environ["DOSKA_SKIP_DATA_MIGRATION"] = "1"
os.environ["AD_INTERVAL"] = "0"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import importlib  # noqa: E402
import bot  # noqa: E402
# env этого файла выставлен выше — перезагружаем модуль, чтобы его
# конфиг победил, даже если bot уже импортировал другой тест
bot = importlib.reload(bot)

_ENV = {
    "DATA_DIR": _TMP, "DB_PATH": os.path.join(_TMP, "data.db"),
    "BOT_TOKEN": "999999:TEST_TOKEN_E2E", "OWNER_ID": "111",
    "CHANNEL_ID": "", "MODERATION_CHAT_ID": "-100111", "LOG_CHANNEL_ID": "",
    "DOSKA_SKIP_DATA_MIGRATION": "1", "AD_INTERVAL": "0",
}

def _fresh_bot():
    """См. test_core._fresh_bot — env применяем заново перед каждым классом."""
    for k, v in _ENV.items():
        os.environ[k] = v
    global bot
    bot = importlib.reload(bot)

import webapp  # noqa: E402
from aiohttp import ClientSession, FormData  # noqa: E402

TOKEN = os.environ["BOT_TOKEN"]
PORT = 18777
BASE = f"http://127.0.0.1:{PORT}"


class StubBot:
    async def get_chat(self, uid):
        return SimpleNamespace(id=uid,username=getattr(self,'contact_name','tester'))

    def __init__(self):
        self.sent = []

    async def send_message(self, *a, **k):
        self.sent.append((a, k))
        return SimpleNamespace(message_id=1, chat=SimpleNamespace(id=-100111))

    async def send_photo(self, *a, **k):
        self.sent.append((a, k))
        return SimpleNamespace(message_id=1, chat=SimpleNamespace(id=-100111))

    async def send_media_group(self, *a, **k):
        return []

    async def delete_message(self, *a, **k):
        return True

    async def edit_message_text(self, *a, **k):
        return SimpleNamespace(message_id=1)


def init_data(uid, username="tester", name="Tester"):
    user = json.dumps({"id": uid, "username": username, "first_name": name},
                      separators=(",", ":"))
    pairs = {"auth_date": str(int(time.time())), "query_id": "e2e", "user": user}
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    pairs["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(pairs)


def _jpeg():
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (200, 30, 30)).save(buf, "JPEG")
    return buf.getvalue()


PHOTO = _jpeg()


def track_wav():
    import io, wave
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b'\0\0' * 32000)
    return b.getvalue()


def ad_form(photos=1, **kw):
    f = FormData()
    f._is_multipart = True  # Browser FormData remains multipart even without files.
    base = dict(kind="sell", category="Скины", subcategory="Обычные",
                title="Тестовое объявление", price="1000000",
                description="Очень хорошее состояние, всё работает",
                nick="Test_Player", tg="1")
    for k, v in {**base, **kw}.items():
        f.add_field(k, str(v))
    # без файлового поля aiohttp шлёт form как urlencoded — сервер ждёт multipart
    for i in range(photos):
        f.add_field("f", PHOTO, filename=f"p{i}.jpg", content_type="image/jpeg")
    return f


class TestE2E(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        _fresh_bot()
        bot.init_db()
        cls.stub = StubBot()

    async def asyncSetUp(self):
        if not hasattr(self, "sess"):
            self.runner = await webapp.start(bot, self.stub, PORT)
            self.sess = ClientSession()

    async def asyncTearDown(self):
        await self.sess.close()
        await self.runner.cleanup()

    def hdr(self, uid, username="tester"):
        return {"X-Init-Data": init_data(uid, username=username)}

    async def api(self, method, path, uid=5000, **kw):
        # Тестовые пользователи проходят ключевой доступ — гейт проверяется отдельно.
        bot.q("""INSERT INTO users(user_id,access,rules_accepted,first_seen,last_seen) VALUES(?,1,1,0,0)
                 ON CONFLICT(user_id) DO UPDATE SET access=1,rules_accepted=1""", (uid,))
        kw.setdefault("headers", self.hdr(uid))
        async with getattr(self.sess, method)(BASE + path, **kw) as r:
            try:
                data = await r.json()
            except Exception:
                data = None
            return r.status, data

    async def post_ad(self, uid=5000, expect=200, **kw):
        status, data = await self.api("post", "/api/ads", uid=uid, data=ad_form(**kw))
        self.assertEqual(status, expect, f"{kw}: {data}")
        return data

    async def approve(self, ad_id, actor=111):
        ok, msg = await bot.approve_ad(self.stub, bot.get_ad(ad_id), actor)
        self.assertTrue(ok, msg)

    async def test_car_market_fields(self):
        specs = dict(year="2020", mileage="90000", engine="2.0 бензин", transmission="АКПП",
                     body="Седан", power="250", condition="Хорошее", defects="Без недостатков", equipment="Климат")
        params = dict(category="Транспорт", subcategory="Премиум", vehicle="BMW M5", tuning="Обвес", wear="12")
        result = await self.post_ad(uid=57601, title="BMW M5 тест", car_specs=json.dumps(specs), **params)
        aid = result["id"]
        self.assertEqual(bot.car_specs(bot.get_ad(aid)), specs)
        await self.approve(aid)
        status, data = await self.api("get", f"/api/ad/{aid}", uid=57602)
        self.assertEqual(status, 200)
        self.assertEqual(data["ad"]["car_specs"], specs)
        self.assertTrue(data["ad"]["photos"])
        modified = dict(specs, mileage="95000", condition="После ТО")
        code, result = await self.api("post", "/api/ad/update", uid=57601, json=dict(
            id=aid, kind="sell", title="BMW M5 обновлённый", price="1100000",
            description="Описание после обслуживания", contact="@tester", nick="Test_Player",
            car_specs=modified, **params))
        self.assertEqual(code, 200, result)
        self.assertEqual(bot.car_specs(bot.get_ad(aid)), modified)
        self.assertEqual(bot.get_ad(aid)["status"], "pending")
        self.assertTrue(json.loads(bot.get_ad(aid)["photos"]))
        await self.approve(aid)
        request = await self.post_ad(uid=57603, kind="buy", title="Ищу BMW M5", car_specs=json.dumps(specs), **params)
        old = bot.get_ad(request["id"])
        self.assertEqual(bot.car_specs(old), {})
        self.assertEqual(old["wear"], "")
        self.assertEqual(old["tuning"], "")
        await self.post_ad(uid=57604, expect=400, title="BMW неверный год", car_specs='{"year":"abc"}', **params)

    async def test_category_description_api(self):
        payload = dict(category='Бизнесы', subcategory='АЗС', kind='sell', item='АЗС №12', price=500000,
                       facts=dict(location='Батырево', income='100000', expenses='25000', reason='Смена бизнеса',
                                  advantages='Удобная локация', included='Игровое имущество', tuning='Чужие данные'))
        code, result = await self.api('post', '/api/listing/description', uid=57901, json=payload)
        self.assertEqual(code, 200, result)
        self.assertEqual(result['engine'], 'template')
        for value in ('Продам бизнес', 'АЗС №12', 'Батырево', '100000', '25000', 'Смена бизнеса', 'Удобная локация', 'Игровое имущество'):
            self.assertIn(value, result['description'])
        self.assertNotIn('Чужие данные', result['description'])
        code, result = await self.api('post', '/api/listing/description', uid=57901, json=dict(payload, category='Аксессуары', subcategory='Очки', kind='buy', item='Очки'))
        self.assertEqual(code, 200, result)
        self.assertTrue(result['description'].startswith('Куплю Очки'))
        self.assertNotIn('Батырево', result['description'])
        code, _ = await self.api('post', '/api/listing/description', uid=57901, json=dict(payload, category='Аксессуары', subcategory='Дома'))
        self.assertEqual(code, 400)
        async with self.sess.post(BASE+'/api/listing/description', json=payload) as response:
            self.assertEqual(response.status, 401)

    async def test_edit_listing_without_optional_photo(self):
        uid = 57910
        ad = await self.post_ad(uid=uid, photos=0, kind='buy', category='Аксессуары', subcategory='Очки')
        aid = ad['id']
        data = FormData()
        for key, value in dict(id=aid, kind='buy', category='Аксессуары', subcategory='Очки',
                               title='Куплю игровые очки', price='500000', description='Ищу игровые очки в хорошем состоянии',
                               contact='@tester', nick='Test_Player', photos='[]').items():
            data.add_field(key, str(value))
        # Force the same multipart format used by the browser editor.
        data._is_multipart = True
        code, result = await self.api('post', '/api/ad/update', uid=uid, data=data)
        self.assertEqual(code, 200, result)
        self.assertEqual(json.loads(bot.get_ad(aid)['photos']), [])

    async def test_verified_contact(self):
        await self.post_ad(phone='@someoneelse',expect=400)
        aid=(await self.post_ad(phone='@tester',game_phone='222288'))['id']
        await self.approve(aid)
        code,_=await self.api('post','/api/ad/update',json=dict(id=aid,contact='@someoneelse'))
        self.assertEqual(code,400)
        self.stub.contact_name='changed'
        code,_=await self.api('post','/api/tear',uid=81002,json={'id':aid})
        self.assertEqual(code,404)
        self.assertEqual(bot.get_ad(aid)['tears'],0)
        self.stub.contact_name='tester'
        code,d=await self.api('post','/api/tear',uid=81002,json={'id':aid})
        self.assertEqual(code,200,d)
        self.assertEqual(d,dict(username='tester',author_id=5000,nick='Test_Player'))
        self.assertEqual((await self.api('get','/api/admin/errors',uid=81002))[0],403)
        self.assertEqual((await self.api('get','/api/admin/errors',uid=111))[0],200)
        self.assertEqual((await self.api('post','/api/offer',uid=81002,json=dict(id=aid,at_price=True)))[0],400)

    async def test_server14(self):
        import sqlite3
        await self.post_ad(server_id=15,expect=400)
        await self.post_ad(title='Продам вирты',expect=400)
        await self.post_ad(title='Куплю скин сервер №12',expect=400)
        ad=await self.post_ad(title='Скин сервер 14')
        self.assertEqual(bot.get_ad(ad['id'])['server_id'],14)
        with self.assertRaises(sqlite3.IntegrityError):
            bot.q('UPDATE ads SET server_id=12 WHERE id=?',(ad['id'],))
        bot._db().rollback()
        self.assertEqual((await self.api('get','/api/ads?server=2'))[0],400)
        self.assertEqual((await self.api('post','/api/ad/update',json={'id':ad['id'],'server':1}))[0],400)
        await self.approve(ad['id'])
        code,data=await self.api('get',f"/api/prices/{ad['id']}")
        self.assertEqual(code,200,data)
        self.assertIsNone(data['median'])

    async def test_deals_lifecycle_and_permissions(self):
        seller, buyer, other = 71001, 71002, 71003
        ad = await self.post_ad(uid=seller, title='Скин для сделки')
        aid = ad['id']
        await self.approve(aid)
        for uid in (buyer, other):
            code, data = await self.api('post','/api/offer',uid=uid,json={'id':aid,'amount':900000})
            self.assertEqual(code,200,data)
        oid = bot.q('SELECT id FROM offers WHERE ad_id=? AND buyer_id=?',(aid,buyer),'one')['id']
        other_oid = bot.q('SELECT id FROM offers WHERE ad_id=? AND buyer_id=?',(aid,other),'one')['id']
        attempts = await asyncio.gather(*(self.api('post','/api/offer/act',uid=seller,json={'id':oid,'action':'accept'}) for _ in range(2)))
        self.assertEqual([code for code,_ in attempts],[200,200]); did=attempts[0][1]['deal_id']
        self.assertEqual(attempts[1][1]['deal_id'],did)
        code, _ = await self.api('post','/api/offer/act',uid=seller,json={'id':other_oid,'action':'accept'})
        self.assertEqual(code,409)
        code, data = await self.api('get','/api/deals',uid=other)
        self.assertEqual(data['items'],[])
        code, _ = await self.api('get','/api/admin/deals',uid=buyer)
        self.assertEqual(code,403)
        code, data = await self.api('get','/api/admin/deals',uid=111)
        self.assertEqual(code,200); self.assertIn(did,[d['id'] for d in data['items']])
        async def change(uid, action, expected):
            code, data = await self.api('post','/api/deals/action',uid=uid,json={'id':did,'action':action})
            self.assertEqual(code,expected,data)
            return data
        await change(other,'handover',404)
        await change(buyer,'confirm',409)
        await change(buyer,'handover',409)
        code, _ = await self.api('post','/api/sold',uid=seller,json={'id':aid})
        self.assertEqual(code,409)
        await change(seller,'handover',200)
        await change(seller,'handover',200)
        await change(buyer,'cancel',409)
        result = await change(buyer,'confirm',200)
        await change(buyer,'confirm',200)
        self.assertEqual([x['status'] for x in result['deal']['history']],['agreed','handed_over','completed'])
        self.assertEqual(result['deal']['title'],'Скин для сделки')
        self.assertEqual(bot.get_ad(aid)['buyer_id'],buyer)
        self.assertEqual(bot.get_ad(aid)['status'],'sold')
        code,prices=await self.api('get',f'/api/prices/{aid}',uid=other)
        self.assertEqual(code,200,prices)
        self.assertEqual((prices['count'],prices['median'],prices['weeks'][-1]['median']),(1,900000,900000))
        # A fresh server over the same temporary DB restores the actual history.
        await self.runner.cleanup(); self.runner = await webapp.start(bot,self.stub,PORT)
        code,data = await self.api('get','/api/deals',uid=buyer)
        self.assertEqual(code,200); self.assertEqual(data['items'][0]['status'],'completed')

    async def test_cancel_and_paginated_feed(self):
        seller,buyer=71101,71102
        ad=await self.post_ad(uid=seller,title='Скин отмена сделки')
        aid=ad['id']; await self.approve(aid)
        for _ in range(2):
            code,data=await self.api('post','/api/offer',uid=buyer,json={'id':aid,'amount':900000})
            self.assertEqual(code,200,data)
            oid=bot.q("SELECT id FROM offers WHERE ad_id=? AND status='new'",(aid,),'one')['id']
            code,data=await self.api('post','/api/offer/act',uid=seller,json={'id':oid,'action':'accept'})
            self.assertEqual(code,200,data); did=data['deal_id']
            for attempt in range(2):
                code,data=await self.api('post','/api/deals/action',uid=buyer,json={'id':did,'action':'cancel'})
                self.assertEqual(code,200,data)
                self.assertEqual(len(data['deal']['history']),2)
        self.assertEqual(bot.get_ad(aid)['status'],'active')
        await self.approve((await self.post_ad(uid=71103,title='Второй скин страницы'))['id'])
        code,p1=await self.api('get','/api/ads?limit=1',uid=buyer)
        self.assertEqual(code,200); self.assertIsNotNone(p1['next'])
        code,p2=await self.api('get',f"/api/ads?limit=1&before={p1['next']}",uid=buyer)
        self.assertEqual(code,200); self.assertNotEqual(p1['items'][0]['id'],p2['items'][0]['id'])

    async def test_access_key_and_rules_gate(self):
        uid=73001; other=73002; key='KPTESTONLY123456'
        bot.q('INSERT INTO access_keys(key) VALUES(?)',(webapp.access_key_hash(bot,key),))
        async def req(method,path,user,**kwargs):
            async with self.sess.request(method,BASE+path,headers=self.hdr(user),**kwargs) as r:
                return r.status,await r.json()
        code,_=await req('GET','/api/ads',uid); self.assertEqual(code,403)
        code,data=await req('POST','/api/key',uid,json={'key':key}); self.assertEqual(code,200); self.assertTrue(data['need_rules'])
        code,_=await req('POST','/api/key',uid,json={'key':key,'accept_rules':True}); self.assertEqual(code,200)
        code,_=await req('GET','/api/ads',uid); self.assertEqual(code,200)
        code,_=await req('POST','/api/key',other,json={'key':key,'accept_rules':True}); self.assertEqual(code,400)
        bot.q('UPDATE users SET access=1,rules_accepted=0 WHERE user_id=?',(other,))
        code,_=await req('POST','/api/theme',other,json={'theme':'dark'}); self.assertEqual(code,403)
        code,_=await req('POST','/api/rules',other,json={}); self.assertEqual(code,200)
        code,_=await req('POST','/api/theme',other,json={'theme':'dark'}); self.assertEqual(code,200)

    async def test_theme_and_malformed_requests(self):
        uid=72001
        for theme in ('system','graphite','paper','slate','custom','light','dark','minimal','premium','mint','violet'):
            code, data = await self.api('post','/api/theme',uid=uid,json={'theme':theme})
            self.assertEqual(code,200,data)
            code, data = await self.api('get','/api/me',uid=uid)
            self.assertEqual(data['theme'],theme)
        code,_ = await self.api('post','/api/theme',uid=uid,json={'theme':'invalid'})
        self.assertEqual(code,400)
        code,_ = await self.api('post','/api/theme',uid=uid,json=['dark'])
        self.assertEqual(code,400)
        async with self.sess.get(BASE+'/api/me',headers={'X-Init-Data':init_data(uid)+'&auth_date=0'}) as r:
            self.assertEqual(r.status,401)
        async with self.sess.get(BASE+'/api/me') as r:
            self.assertEqual(r.status,401)

    async def test_full_flow_and_reviews(self):
        async with self.sess.get(BASE + "/") as r:
            self.assertEqual(r.status, 200)
        async with self.sess.get(BASE + "/health") as r:
            self.assertEqual(r.status, 404)

        # продавец подаёт объявление -> модерация -> активно
        d = await self.post_ad(uid=5000, title="Скин для теста отзывов")
        ad_id = d["id"]
        self.assertEqual(bot.get_ad(ad_id)["status"], "pending")
        await self.approve(ad_id)
        self.assertEqual(bot.get_ad(ad_id)["status"], "active")

        # лента
        status, feed = await self.api("get", "/api/ads", uid=5000)
        self.assertEqual(status, 200)
        self.assertIn(ad_id, {a["id"] for a in feed["items"]})

        # покупатель открывает контакты и проводит сделку до конца -> может оставить отзыв
        status, _ = await self.api("post", "/api/tear", uid=6000, json={"id": ad_id})
        self.assertEqual(status, 200)
        status, rv = await self.api("get", f"/api/reviews?ad_id={ad_id}", uid=6000)
        self.assertEqual(status, 200, rv)
        self.assertFalse(rv["can"], "до завершения сделки отзыв недоступен")
        status, offer = await self.api("post", "/api/offer", uid=6000,
                                       json={"id": ad_id, "amount": 1000000})
        self.assertEqual(status, 200, offer)
        oid = bot.q("SELECT id FROM offers WHERE ad_id=? AND buyer_id=?", (ad_id, 6000), "one")["id"]
        status, act = await self.api("post", "/api/offer/act", uid=5000,
                                     json={"id": oid, "action": "accept"})
        self.assertEqual(status, 200, act)
        did = act["deal_id"]
        status, _ = await self.api("post", "/api/deals/action", uid=5000,
                                   json={"id": did, "action": "handover"})
        self.assertEqual(status, 200)
        status, _ = await self.api("post", "/api/deals/action", uid=6000,
                                   json={"id": did, "action": "confirm"})
        self.assertEqual(status, 200)
        status, rv = await self.api("get", f"/api/reviews?ad_id={ad_id}", uid=6000)
        self.assertEqual(status, 200, rv)
        self.assertTrue(rv["can"], rv.get("reason"))

        # оставляет отзыв
        status, data = await self.api("post", "/api/review", uid=6000,
                                      json={"id": ad_id, "rating": 5,
                                            "text": "Всё отлично, быстро", "tips": "Отвечает сразу"})
        self.assertEqual(status, 200, data)
        # отзыв ушёл на модерацию: публично его ещё нет, повторно оставить нельзя
        status, rv = await self.api("get", f"/api/reviews?ad_id={ad_id}", uid=6000)
        self.assertEqual(rv["count"], 0)
        self.assertFalse(rv["can"])
        self.assertIn("проверке", rv["reason"])
        rid = bot.q("SELECT id FROM reviews WHERE ad_id=? AND user_id=?", (ad_id, 6000), "one")["id"]
        # модератор одобряет
        bot.q("UPDATE reviews SET status='active' WHERE id=?", (rid,))
        status, rv = await self.api("get", f"/api/reviews?ad_id={ad_id}", uid=6000)
        self.assertEqual(rv["count"], 1)
        self.assertEqual(rv["items"][0]["rating"], 5)
        self.assertEqual(rv["items"][0]["text"], "Всё отлично, быстро")

        # второй отзыв тому же — 409
        status, data = await self.api("post", "/api/review", uid=6000,
                                      json={"id": ad_id, "rating": 1, "text": "дубль"})
        self.assertEqual(status, 409)

        # продавец не может оценить своё
        status, data = await self.api("post", "/api/review", uid=5000,
                                      json={"id": ad_id, "rating": 5, "text": "сам себе"})
        self.assertEqual(status, 400)

        # без открытия контактов — нельзя
        status, data = await self.api("post", "/api/review", uid=7000,
                                      json={"id": ad_id, "rating": 5, "text": "не покупал"})
        self.assertEqual(status, 400)

        # жалоба на отзыв
        rid = rv["items"][0]["id"]
        status, data = await self.api("post", "/api/review/report", uid=7000,
                                      json={"id": rid, "reason": "фейк"})
        self.assertEqual(status, 200, data)
        # повторная жалоба на тот же отзыв в течение суток — 429
        status, data = await self.api("post", "/api/review/report", uid=7000,
                                      json={"id": rid, "reason": "снова"})
        self.assertEqual(status, 429)

        # «полезный отзыв»: отметка и счётчик
        status, data = await self.api("post", "/api/review/helpful", uid=8000, json={"id": rid})
        self.assertEqual(status, 200, data)
        self.assertTrue(data["on"])
        self.assertEqual(data["helpful"], 1)
        status, rv3 = await self.api("get", f"/api/reviews?ad_id={ad_id}", uid=8000)
        it = next(x for x in rv3["items"] if x["id"] == rid)
        self.assertTrue(it["helped"])
        self.assertEqual(it["helpful"], 1)
        # повторное нажатие снимает отметку
        status, data = await self.api("post", "/api/review/helpful", uid=8000, json={"id": rid})
        self.assertFalse(data["on"])
        self.assertEqual(data["helpful"], 0)

        # отзывы уровня продавца: новое объявление того же продавца показывает старые отзывы
        d2 = await self.post_ad(uid=5000, title="Второй лот продавца")
        await self.approve(d2["id"])
        status, rv2 = await self.api("get", f"/api/reviews?ad_id={d2['id']}", uid=8000)
        self.assertEqual(status, 200, rv2)
        self.assertEqual(rv2["count"], 1)
        self.assertEqual(rv2["items"][0]["ad"], "Скин для теста отзывов")
        # на новом объявлении отзыв оставить нельзя без открытия контактов
        self.assertFalse(rv2["can"])

    async def test_edit_renew_sold_fav_view(self):
        d = await self.post_ad(uid=5000, title="Объявление на редактирование")
        ad_id = d["id"]
        await self.approve(ad_id)

        status, data = await self.api("post", "/api/ad/update", uid=5000,
                                      json={"id": ad_id, "kind": "sell", "category": "Скины",
                                            "subcategory": "Обычные", "title": "Скин обновлённый",
                                            "price": "1500000", "description": "Описание после правки объявления",
                                            "contact": "@tester", "nick": "Test_Player"})
        self.assertEqual(status, 200, data)
        self.assertEqual(bot.get_ad(ad_id)["status"], "pending")
        await self.approve(ad_id)
        self.assertEqual(bot.get_ad(ad_id)["title"], "Скин обновлённый")

        # «продлить»: имитируем истёкшее
        bot.q("UPDATE ads SET status='expired', expires_at=? WHERE id=?",
              (int(time.time()) - 10, ad_id))
        status, me = await self.api("get", "/api/me", uid=5000)
        item = next(a for a in me["mine"] if a["id"] == ad_id)
        self.assertEqual(item["status"], "expired")
        webapp.EDIT_LAST.clear()   # в тесте имитируем повторную подачу без паузы EDIT_GAP
        status, data = await self.api("post", "/api/ad/update", uid=5000,
                                      json={"id": ad_id, "kind": "sell", "category": "Скины",
                                            "subcategory": "Обычные", "title": "Скин обновлённый",
                                            "price": "1500000", "description": "Описание после правки объявления",
                                            "contact": "@tester", "nick": "Test_Player"})
        self.assertEqual(status, 200, data)
        await self.approve(ad_id)
        ad = bot.get_ad(ad_id)
        self.assertEqual(ad["status"], "active")
        self.assertGreater(ad["expires_at"], int(time.time()))

        status, _ = await self.api("post", "/api/view", uid=6000, json={"id": ad_id})
        self.assertEqual(status, 200)
        # профиль «поклонника» — в пуше должно быть имя из профиля, а не @username
        await self.api("post", "/api/profile", uid=6000,
                       json={"name": "Fan One", "bio": "", "game_nick": "Fan_Nick",
                             "game_id": "11-22-33", "tg_link": True})
        status, _ = await self.api("post", "/api/fav", uid=6000, json={"id": ad_id})
        self.assertEqual(status, 200)
        # автор получил пуш о первом лайке с именем и номером из профиля; без дублей
        fav_msgs = [s for s in self.stub.sent if s[0] and s[0][0] == 5000 and "избранном" in str(s)]
        self.assertTrue(fav_msgs, "нет уведомления автору о лайке")
        # в пуше — игровой ник и номер, реальное имя не светится
        self.assertTrue(any("Fan_Nick" in str(s) and "112233" in str(s) for s in fav_msgs),
                        "в пуше нет игрового ника/номера поклонника")
        self.assertFalse(any("Fan One" in str(s) for s in fav_msgs),
                         "в пуше засветилось реальное имя")
        self.assertEqual(bot.q("SELECT COUNT(*) AS n FROM fav_notified WHERE ad_id=? AND user_id=?",
                               (ad_id, 6000), "one")["n"], 1)
        status, _ = await self.api("post", "/api/fav", uid=6000, json={"id": ad_id})  # снять
        status, _ = await self.api("post", "/api/fav", uid=6000, json={"id": ad_id})  # снова
        self.assertEqual(bot.q("SELECT COUNT(*) AS n FROM fav_notified WHERE ad_id=? AND user_id=?",
                               (ad_id, 6000), "one")["n"], 1)
        status, feed = await self.api("get", "/api/ads", uid=6000)
        it = next(a for a in feed["items"] if a["id"] == ad_id)
        self.assertGreaterEqual(it["views"], 1)
        self.assertGreaterEqual(it["likes"], 1)

        status, data = await self.api("post", "/api/sold", uid=5000, json={"id": ad_id})
        self.assertEqual(status, 200, data)
        self.assertEqual(bot.get_ad(ad_id)["status"], "sold")

    async def test_validation_and_limits(self):
        for kw in (dict(nick="Nick_123"), dict(description="коротко"), dict(title="x" * 90)):
            status, data = await self.api("post", "/api/ads", uid=6100, data=ad_form(**kw))
            self.assertEqual(status, 400, f"{kw}: {data}")

        ids = []
        for i in range(4):
            d = await self.post_ad(uid=6100, title=f"Лимит тест {i}", price=str(100000 + i))
            ids.append(d["id"])
        # лимиты на количество объявлений сняты — 4-я подача тоже проходит
        for i in ids:
            await self.approve(i)
        # дубликат активного объявления -> 409
        status, data = await self.api("post", "/api/ads", uid=6100,
                                      data=ad_form(title="Лимит тест 0", price="100000"))
        self.assertEqual(status, 409)

    async def test_profile_music(self):
        uid, other = 8121, 8122
        def form(title, audio=None, cover=False):
            f = FormData()
            f.add_field('title', title, content_type='text/plain')
            if audio is not None:
                f.add_field('audio', audio, filename='test.wav', content_type='audio/wav')
            if cover:
                f.add_field('cover', PHOTO, filename='cover.jpg', content_type='image/jpeg')
            return f
        status, data = await self.api('post', '/api/profile/track', uid=uid, data=form('Test track', track_wav(), True))
        self.assertEqual(status, 200, data)
        old = data['track']
        self.assertEqual(old['title'], 'Test track')
        self.assertTrue(old['cover'].startswith('/u/'))
        status, me = await self.api('get', '/api/me', uid=uid)
        self.assertEqual(me['profile']['track'], old)
        status, user = await self.api('get', f'/api/users/{uid}', uid=other)
        self.assertEqual(user['track'], old)
        async with self.sess.get(BASE + old['url'], headers={'Range':'bytes=0-43'}) as r:
            self.assertEqual(r.status, 206)
            self.assertEqual(r.headers['Content-Type'], 'audio/wav')
            self.assertEqual(await r.read(), track_wav()[:44])
        status, _ = await self.api('post', '/api/profile/track', uid=uid, data=form('Bad replacement', b'<html>not an audio file</html>'))
        self.assertEqual(status, 400)
        from unittest.mock import patch
        with patch('shutil.disk_usage', return_value=SimpleNamespace(free=100_000_000)):
            status, _ = await self.api('post', '/api/profile/track', uid=uid, data=form('No space', track_wav()))
            self.assertEqual(status, 507)
        status, renamed = await self.api('post', '/api/profile/track', uid=uid, data=form('Renamed'))
        self.assertEqual(status, 200, renamed)
        self.assertEqual(renamed['track']['url'], old['url'])
        self.assertEqual(renamed['track']['cover'], old['cover'])
        status, _ = await self.api('delete', '/api/profile/track', uid=other)
        self.assertEqual(status, 200)
        status, replacement = await self.api('post', '/api/profile/track', uid=uid, data=form('New track', track_wav()))
        self.assertEqual(status, 200, replacement)
        self.assertNotEqual(replacement['track']['url'], old['url'])
        self.assertFalse(os.path.exists(os.path.join(bot.UPLOADS_DIR, old['url'].split('/')[-1])))
        async with self.sess.get(BASE + old['url']) as r:
            self.assertEqual(r.status, 404)
        status, removed = await self.api('delete', '/api/profile/track', uid=uid)
        self.assertEqual(status, 200, removed)
        self.assertIsNone(removed['track'])
        self.assertFalse(os.path.exists(os.path.join(bot.UPLOADS_DIR, replacement['track']['url'].split('/')[-1])))
        self.assertFalse(os.path.exists(os.path.join(bot.UPLOADS_DIR, old['cover'].split('/')[-1])))

    async def test_profile_uniqueness(self):
        status, data = await self.api("post", "/api/profile", uid=5000,
                                      json={"name": "Tester One", "bio": "Привет",
                                            "game_nick": "Unique_Nick", "game_id": "22-22-88",
                                            "tg_link": True})
        self.assertEqual(status, 200, data)
        status, data = await self.api("post", "/api/profile", uid=7999,
                                      json={"name": "Other", "bio": "", "game_nick": "unique_nick",
                                            "game_id": "", "tg_link": True})
        self.assertEqual(status, 400)
        self.assertIn("ник", data["error"].lower())
        status, data = await self.api("post", "/api/profile", uid=5000,
                                      json={"name": "Tester One", "bio": "Привет2",
                                            "game_nick": "Unique_Nick", "game_id": "22-22-88",
                                            "tg_link": True})
        self.assertEqual(status, 200, data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
