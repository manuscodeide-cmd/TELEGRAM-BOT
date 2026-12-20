"""Mini App: API + раздача index.html. Вход через Telegram, регистрация не нужна."""
import asyncio
import hashlib
import hmac
import json
import logging
import os
import random
import re
import time
from statistics import median
from collections import deque
import uuid
from urllib.parse import parse_qsl

from aiohttp import web
import deals
import listing_description

HERE = os.path.dirname(os.path.abspath(__file__))
NAME_RE = re.compile(r"^[0-9a-f]{32}(_t)?\.jpg$")
THUMB_PX = 800
MAX_SIDE = 2048   # 2560→2048: ~35% меньше места на диске при том же качестве для маркетплейса
# Dev-вход без Telegram удалён: авторизация только через initData бота.
CAR_DB_PATH = os.path.join(HERE, "car_db.js")
BIZ_DB_PATH = os.path.join(HERE, "biz_db.js")
BIZ_FULL_PATH = os.path.join(HERE, "biz_full.js")
ACC_DB_PATH = os.path.join(HERE, "acc_db.js")
ACC_DIR = os.path.join(HERE, "accessories")
CAR_IMG_PATH = os.path.join(HERE, "car_img.js")
MAKE_IMG_PATH = os.path.join(HERE, "make_img.js")
CARIMG_DIR = os.path.join(HERE, "carimg")

# --- Метрики нагрузки для health-монитора (bot.py health_monitor_loop) ---
MON = {"req": deque(), "blocked": deque(), "err": deque()}
MON_WINDOW = 600  # окно статистики — 10 минут

def monitor_snapshot():
    """Счётчики за последние 10 минут: запросы, блокировки анти-DDoS, 500-е."""
    now = time.time()
    out = {}
    for k in MON:
        dq = MON[k]
        while dq and now - dq[0] > MON_WINDOW:
            dq.popleft()
        out[k + "_10m"] = len(dq)
    return out

JUNK_TXT = ("null", "none", "undefined")

# ============ RATE LIMITER ============
class SimpleRateLimiter:
    """Простой лимитер для защиты API от спама.
    Пропускает до `calls` запросов за период `period` секунд на каждого пользователя."""
    def __init__(self, calls: int = 30, period: int = 60):
        self.calls = calls
        self.period = period
        self.requests = {}
    
    def check(self, user_id: int) -> bool:
        now = time.time()
        # Чистим записи пользователей, у которых всё протухло — иначе словарь растёт вечно
        if len(self.requests) > 5000:
            for k in [k for k, v in self.requests.items()
                      if not v or now - v[-1] >= self.period]:
                self.requests.pop(k, None)
        if user_id not in self.requests:
            self.requests[user_id] = []
        
        # Удаляем старые запросы старше периода
        self.requests[user_id] = [ts for ts in self.requests[user_id] 
                                   if now - ts < self.period]
        
        # Если уже достаточно запросов — отказываем
        if len(self.requests[user_id]) >= self.calls:
            return False
        
        # Добавляем текущий запрос
        self.requests[user_id].append(now)
        return True

api_limiter = SimpleRateLimiter(calls=50, period=60)  # 50 запросов в минуту

# Ключи доступа к Mini App (100 шт., нормализованный вид без дефисов).
# В приложении вводится формат KP-XXXX-XXXX-XXXX — дефисы игнорируются.
ACCESS_KEYS = tuple(dict.fromkeys(
    key for raw in os.getenv("ACCESS_KEYS", "").split(",")
    if len(key := re.sub(r"[^A-Za-z0-9]", "", raw).upper()) >= 12
))


def access_key_hash(B, key):
    norm = re.sub(r'[^A-Za-z0-9]', '', key).upper()
    return 'h:' + hmac.new(B.KEY, norm.encode(), hashlib.sha256).hexdigest()


def pubtxt(s):
    """Публичное текстовое поле: отсекает мусор вида 'null'/'none', попавший в базу."""
    s = (s or "").strip()
    return "" if s.lower() in JUNK_TXT else s


def author_username(user):
    name = str(user.get('username') or '')
    return name if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{3,30}[A-Za-z0-9]',name) else ''


def listing_violation(fields):
    text = " ".join(str(fields.get(k, "")) for k in ("category","subcategory","title","description","vehicle","tuning","stage"))
    if re.search(r"(?i)\b(?:вирт(?:ы|а|ов|ами|у|ам|ах)?|виртуальн\w*\s+валют\w*|(?:игров\w*|внутриигров\w*)\s+(?:валют\w*|деньг\w*|денег)|(?:куплю|продам|обменяю|продаю)\s+(?:\d+\s*)?(?:валют\w*|деньги|кк+|kk+))\b",text):
        return "Торговля игровой валютой запрещена"
    if re.search(r"(?i)\b(?:сервер(?:а|е)?|server|серв)\s*[-№#:]?\s*(?!14\b)\d+\b|\b(?!14\b)\d+\s+(?:сервер(?:а|е)?|серв)\b",text):
        return "Разрешены объявления только для сервера №14"


def validate_car_specs(B, raw):
    """Validate structured seller fields while keeping the description independent."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "{}")
        except (ValueError, TypeError):
            raise ValueError("Некорректные характеристики автомобиля")
    if not isinstance(raw, dict):
        raise ValueError("Некорректные характеристики автомобиля")
    result = {}
    for key, value in raw.items():
        if key not in B.CAR_SPEC_FIELDS or not isinstance(value, str):
            raise ValueError("Некорректные характеристики автомобиля")
        label, limit = B.CAR_SPEC_FIELDS[key]
        value = B.clean(value)
        if not value:
            continue
        if len(value) > limit or B.has_junk(value) or B.URL_RE.search(value):
            raise ValueError(f"Проверьте поле «{label}»")
        if key == "year" and not re.fullmatch(r"[0-9]{4}", value):
            raise ValueError(f"{label}: укажите четыре цифры")
        if key in ("mileage", "power") and not re.fullmatch(r"[0-9]+(?:[ .][0-9]+)*", value):
            raise ValueError(f"{label}: укажите число")
        if key == "mileage" and int(re.sub(r"\D", "", value) or "0") > 1000000:
            raise ValueError(f"{label}: максимум 1 000 000 км")
        if key == "owners":
            if not re.fullmatch(r"[0-9]{1,3}", value) or not 1 <= int(value) <= 200:
                raise ValueError(f"{label}: укажите число от 1 до 200")
        result[key] = value
    violation = listing_violation({"description": " ".join(result.values())})
    if violation:
        raise ValueError(violation)
    return json.dumps(result, ensure_ascii=False)


def parse_price(text):
    """«5кк», «5 200 000 $», «1.5кк», «300к» -> число (для сортировки). Нет числа -> None."""
    t = (text or "").lower().replace("\u00a0", " ")
    m = re.search(r"(\d+(?:[ .,]\d+)*)\s*(млрд|ккк|kkk|млн|кк|kk|к|k|м|m)?(?![a-zа-я])", t)
    if not m:
        return None
    num, suf = m.group(1), m.group(2)
    mult = {"млрд": 1e9, "ккк": 1e9, "kkk": 1e9, "млн": 1e6, "кк": 1e6, "kk": 1e6, "м": 1e6, "m": 1e6, "к": 1e3, "k": 1e3}.get(suf, 1)
    try:
        if not suf:
            return int(re.sub(r"[ .,]", "", num))
        v = float(num.replace(" ", "").replace(",", "."))
    except ValueError:
        return None
    return int(v * mult)


def make_thumb(src, dst):
    """Создаёт оптимизированную миниатюру с обработкой ошибок.
    Пропускает повреждённые изображения без краша."""
    if os.path.exists(dst):
        return
    try:
        from PIL import Image, ImageOps
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((THUMB_PX, THUMB_PX), Image.LANCZOS)
            # уникальный tmp: миниатюру могут запросить одновременно несколько человек
            tmp = dst + "." + uuid.uuid4().hex + ".tmp"
            try:
                im.save(tmp, "JPEG", quality=90, optimize=True, progressive=True)
                os.replace(tmp, dst)
                try:
                    with open(dst + ".px", "w") as f:
                        f.write(str(THUMB_PX))
                except OSError:
                    pass
            except Exception as e:
                logging.warning("Не удалось сохранить миниатюру %s: %s", tmp, e)
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
    except Exception as e:
        logging.warning("Не удалось создать миниатюру из %s: %s", src, type(e).__name__)
        # Если фото повреждено, просто пропускаем миниатюру
        pass


def save_photo(blob, dst, max_side=MAX_SIDE):
    """Проверяет JPEG и пересохраняет в безопасном размере. True/False."""
    try:
        from PIL import Image, ImageOps
        import io
        Image.MAX_IMAGE_PIXELS = 30_000_000
        with Image.open(io.BytesIO(blob)) as im:
            if im.format not in ('JPEG', 'PNG', 'WEBP') or im.width * im.height > 30_000_000:
                return False
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((max_side, max_side), Image.LANCZOS)
            tmp = dst + "." + uuid.uuid4().hex + ".tmp"
            try:
                im.save(tmp, "JPEG", quality=92, optimize=True, progressive=True)
            except Exception:
                if os.path.exists(tmp):
                    os.remove(tmp)
                raise
        os.replace(tmp, dst)
        return True
    except Exception as e:
        logging.warning("Фото не сохранено (%s): %s: %s", dst, type(e).__name__, e)
        if os.path.exists(dst):
            try:
                os.remove(dst)
            except OSError:
                pass
        return False


async def read_part(part, limit):
    """Bound multipart memory consumption, even for chunked HTTP requests."""
    result = bytearray()
    while True:
        chunk = await part.read_chunk(size=65536)
        if not chunk:
            return bytes(result)
        if len(result) + len(chunk) > limit:
            raise web.HTTPRequestEntityTooLarge(max_size=limit, actual_size=len(result) + len(chunk))
        result.extend(chunk)


HITS = {}
BUG_LAST = {}
EDIT_LAST = {}
EDIT_GAP = 120   # секунд между повторными отправками объявления на проверку


def verify(init_data: str, token: str, max_age=86400):
    if not token or not init_data or len(init_data) > 16384:
        return None
    try:
        fields = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True, max_num_fields=40)
    except ValueError:
        return None
    pairs = dict(fields)
    if len(pairs) != len(fields):
        return None
    got = pairs.pop("hash", "")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not got or not hmac.compare_digest(calc, got):
        return None
    try:
        age = time.time() - int(pairs.get("auth_date", "0"))
        if not -60 <= age <= max_age:
            return None
        user = json.loads(pairs["user"])
        if not isinstance(user, dict) or type(user.get("id")) is not int or not 0 < user["id"] < 2**53:
            return None
        if any(not isinstance(user.get(k, ""), str) for k in ("username", "first_name", "last_name")):
            return None
        return user
    except (ValueError, KeyError, TypeError):
        return None


async def start(B, bot, port):
    """B — модуль bot.py (q, get_ad, enc, send_ad, ...)."""
    UPLOADS = B.UPLOADS_DIR
    bot_un = {"u": ""}   # username бота для share-ссылок t.me/<bot>?startapp=ad_ID
    async def _bot_uname():
        try:
            me = await bot.get_me()
            bot_un["u"] = getattr(me, "username", "") or ""
        except Exception:
            pass
    asyncio.create_task(_bot_uname())
    try:
        os.makedirs(UPLOADS, exist_ok=True)
    except OSError:
        logging.warning("Не удалось создать папку фото %s", UPLOADS)
    B.q("CREATE TABLE IF NOT EXISTS favs (user_id INTEGER, ad_id INTEGER, PRIMARY KEY (user_id, ad_id))")
    # One optional music track per profile. No changes to existing profile/ad rows.
    B.q("""CREATE TABLE IF NOT EXISTS profile_tracks (
        user_id INTEGER PRIMARY KEY, audio TEXT NOT NULL, mime TEXT NOT NULL,
        title TEXT NOT NULL, cover TEXT NOT NULL DEFAULT '', updated_at INTEGER NOT NULL
    )""")
    B.q("CREATE UNIQUE INDEX IF NOT EXISTS profile_tracks_audio ON profile_tracks(audio)")
    B.q("CREATE TABLE IF NOT EXISTS views (user_id INTEGER, ad_id INTEGER, PRIMARY KEY (user_id, ad_id))")
    B.q("""CREATE TABLE IF NOT EXISTS review_helpful (
        review_id INTEGER NOT NULL, user_id INTEGER NOT NULL, ts INTEGER NOT NULL,
        PRIMARY KEY (review_id, user_id)
    )""")
    B.q("""CREATE TABLE IF NOT EXISTS fav_notified (
        ad_id INTEGER NOT NULL, user_id INTEGER NOT NULL, ts INTEGER NOT NULL,
        PRIMARY KEY (ad_id, user_id)
    )""")
    B.q("""CREATE TABLE IF NOT EXISTS contact_unlocks (
        ad_id INTEGER NOT NULL, user_id INTEGER NOT NULL, ts INTEGER NOT NULL,
        PRIMARY KEY (ad_id, user_id)
    )""")
    B.q("""CREATE TABLE IF NOT EXISTS deal_intents (
        ad_id INTEGER NOT NULL, seller_id INTEGER NOT NULL, buyer_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'buyer_confirmed', created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
        PRIMARY KEY (ad_id, buyer_id)
    )""")
    B.q("CREATE INDEX IF NOT EXISTS deal_intents_seller ON deal_intents(seller_id, status)")
    B.q("""CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ad_id INTEGER NOT NULL,
        seller_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
        text TEXT DEFAULT '',
        ts INTEGER NOT NULL,
        UNIQUE (ad_id, user_id)
    )""")
    B.q("""CREATE TABLE IF NOT EXISTS fav_sellers (
        user_id INTEGER NOT NULL, seller_id INTEGER NOT NULL,
        notify INTEGER DEFAULT 1, ts INTEGER NOT NULL,
        PRIMARY KEY (user_id, seller_id)
    )""")
    B.q("CREATE INDEX IF NOT EXISTS idx_reviews_seller ON reviews(seller_id)")
    for col in ("vip_until INTEGER DEFAULT 0", "tears INTEGER DEFAULT 0",
                "qty INTEGER DEFAULT 1", "unit_price INTEGER DEFAULT 0",
                "exp_notified INTEGER DEFAULT 0"):
        try:
            B.q(f"ALTER TABLE ads ADD COLUMN {col}")
        except Exception:
            pass
    for col in ("game_nick TEXT DEFAULT ''", "game_id TEXT DEFAULT ''", "tg_link INTEGER DEFAULT 1",
                "game_nick_h TEXT DEFAULT ''", "game_id_h TEXT DEFAULT ''", "theme TEXT DEFAULT ''",
                "access INTEGER DEFAULT 0", "rules_accepted INTEGER DEFAULT 0",
                "coins INTEGER DEFAULT 0", "last_bonus INTEGER DEFAULT 0",
                "streak_days INTEGER DEFAULT 0", "streak_last INTEGER DEFAULT 0"):
        try:
            B.q(f"ALTER TABLE users ADD COLUMN {col}")
        except Exception:
            pass
    B.sync_game_hashes()
    try:
        B.q("ALTER TABLE reviews ADD COLUMN tips TEXT DEFAULT ''")
    except Exception:
        pass
    try:
        B.q("ALTER TABLE reviews ADD COLUMN status TEXT DEFAULT 'active'")
    except Exception:
        pass
    B.q("UPDATE reviews SET status='active' WHERE status IS NULL OR status=''")
    # Система варнов для штаба
    B.q("""CREATE TABLE IF NOT EXISTS user_warns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        moderator_id INTEGER NOT NULL,
        reason TEXT DEFAULT '',
        ts INTEGER NOT NULL
    )""")
    B.q("CREATE INDEX IF NOT EXISTS idx_warns_user ON user_warns(user_id)")
    B.q("CREATE INDEX IF NOT EXISTS idx_warns_ts ON user_warns(ts)")
    # Стримы ютуберов/стримеров и внутриигровые уведомления (колокольчик)
    B.q("""CREATE TABLE IF NOT EXISTS stream_links (
        user_id INTEGER PRIMARY KEY,
        url TEXT DEFAULT '',
        live INTEGER DEFAULT 0,
        live_ts INTEGER DEFAULT 0,
        updated_at INTEGER DEFAULT 0
    )""")
    B.q("""CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        kind TEXT DEFAULT 'stream',
        title TEXT DEFAULT '',
        text TEXT DEFAULT '',
        link TEXT DEFAULT '',
        ts INTEGER NOT NULL,
        read INTEGER DEFAULT 0
    )""")
    B.q("CREATE INDEX IF NOT EXISTS idx_notif_user ON notifications(user_id, read, ts)")
    # Подписки на поиск: user_id + нормализованный запрос -> пуш при новом лоте
    B.q("""CREATE TABLE IF NOT EXISTS search_subs (
        user_id INTEGER NOT NULL,
        q TEXT NOT NULL,
        ts INTEGER NOT NULL,
        PRIMARY KEY (user_id, q)
    )""")
    # Лента сделок: кто выставил/отметил проданным — витрина живого рынка
    B.q("""CREATE TABLE IF NOT EXISTS activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind TEXT NOT NULL,
        ad_id INTEGER DEFAULT 0,
        actor INTEGER DEFAULT 0,
        title TEXT DEFAULT '',
        price TEXT DEFAULT '',
        ts INTEGER NOT NULL
    )""")
    B.q("CREATE INDEX IF NOT EXISTS idx_activity_ts ON activity(ts)")
    # Подписка на конкретный лот: пуш, когда цена снизилась после модерации
    B.q("""CREATE TABLE IF NOT EXISTS ad_watches (
        user_id INTEGER NOT NULL, ad_id INTEGER NOT NULL, ts INTEGER NOT NULL,
        PRIMARY KEY (user_id, ad_id)
    )""")
    # Торг: предложения покупателей по объявлению
    B.q("""CREATE TABLE IF NOT EXISTS offers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ad_id INTEGER NOT NULL, buyer_id INTEGER NOT NULL,
        amount INTEGER NOT NULL, status TEXT DEFAULT 'new',
        ts INTEGER NOT NULL, decided_ts INTEGER DEFAULT 0
    )""")
    B.q("CREATE INDEX IF NOT EXISTS idx_offers_ad ON offers(ad_id, status)")
    deals.migrate(B)
    B.q("CREATE INDEX IF NOT EXISTS idx_deals_market ON deals(status,updated_at,ad_id)")
    for col in ("verified INTEGER DEFAULT 0", "prev_price TEXT DEFAULT ''"):
        try:
            B.q(f"ALTER TABLE ads ADD COLUMN {col}")
        except Exception:
            pass
    B.q("""CREATE TABLE IF NOT EXISTS sys_ping (
        user_id INTEGER PRIMARY KEY,
        kind TEXT NOT NULL,
        day INTEGER NOT NULL,
        ts INTEGER NOT NULL
    )""")
    # Ключи доступа к приложению: одноразовые, привязываются к user_id
    B.q("""CREATE TABLE IF NOT EXISTS access_keys (
        key TEXT PRIMARY KEY,
        user_id INTEGER DEFAULT 0,
        used_at INTEGER DEFAULT 0
    )""")
    with deals.transaction(B) as conn:
        for row in conn.execute("SELECT key FROM access_keys WHERE key NOT LIKE 'h:%'").fetchall():
            conn.execute('UPDATE OR IGNORE access_keys SET key=? WHERE key=?',(access_key_hash(B,row['key']),row['key']))
        for k in ACCESS_KEYS:
            conn.execute('INSERT OR IGNORE INTO access_keys(key) VALUES(?)',(access_key_hash(B,k),))
        if os.getenv('ROTATE_UNUSED_ACCESS_KEYS') == '1' and ACCESS_KEYS:
            active = [access_key_hash(B,k) for k in ACCESS_KEYS]
            conn.execute('DELETE FROM access_keys WHERE COALESCE(user_id,0)=0 AND key NOT IN ('+','.join('?' for _ in active)+')',active)
    # Разовый грант: все, кто уже пользовался ботом до введения ключей, сохраняют доступ
    if not (B.q("SELECT value FROM meta WHERE key='access_migrated'", fetch="one") or {}).get("value"):
        B.q("UPDATE users SET access=1 WHERE access=0")
        B.q("INSERT OR REPLACE INTO meta(key,value) VALUES('access_migrated','1')")

    async def sys_notice(uid, kind, title, text):
        """Системное уведомление в колокольчик приложения — не чаще раза в сутки на вид."""
        day = int(time.time()) // 86400
        try:
            row = B.q("SELECT kind, day FROM sys_ping WHERE user_id=?", (uid,), "one")
            if row and row["kind"] == kind and row["day"] == day:
                return
            B.q("""INSERT INTO sys_ping (user_id, kind, day, ts) VALUES (?,?,?,?)
                   ON CONFLICT(user_id) DO UPDATE SET kind=excluded.kind,
                       day=excluded.day, ts=excluded.ts""", (uid, kind, day, int(time.time())))
            B.q("""INSERT INTO notifications (user_id, kind, title, text, link, ts, read)
                   VALUES (?,?,?,?,?,?)""", (uid, kind, title, text, "", int(time.time()), 0))
        except Exception:
            pass

    # --- Анти-DDoS: глобальный лимит запросов с одного IP ---
    # Сервер стоит за прокси (Railway), поэтому реальный IP берём из
    # X-Forwarded-For, а не из request.remote — иначе все юзеры сидят на IP балансировщика.
    IP_HITS = {}
    IP_LIMIT = 300          # запросов в минуту с одного IP на все пути
    IP_WINDOW = 60
    GLOBAL_HITS = deque()   # глобальный счётчик: защита от распределённого флуда (много IP сразу)
    GLOBAL_LIMIT = 2000     # запросов
    GLOBAL_WINDOW = 10      # за 10 секунд на весь сервис

    incidents = deque(maxlen=50)

    # Алерт админу при серии блокировок анти-DDoS — не чаще раза в 5 минут,
    # чтобы флуд не завалил Telegram спамом.
    alert_state = {"ts": 0.0, "blocked": 0}

    def attack_alert(kind):
        now = time.time()
        alert_state["blocked"] += 1
        if now - alert_state["ts"] < 300:
            return
        alert_state["ts"] = now
        n = alert_state["blocked"]
        alert_state["blocked"] = 0
        async def send():
            text = (f"{B.BRAND}\n🛡 Анти-DDoS: за 5 минут заблокировано {n} запросов ({kind}). "
                    "Если это атака — сервер защищён лимитами, просто следи за /api/admin/errors.")
            for aid in list(B.OWNER_IDS | B.ADMIN_IDS)[:5]:
                try:
                    await bot.send_message(aid, text)
                except Exception:
                    pass
        asyncio.create_task(send())

    async def errors_list(request):
        if not B.is_admin(request['user']['id']):
            return err('Нет доступа',403)
        return web.json_response({'items':list(incidents)})

    @web.middleware
    async def ip_guard(request, handler):
        fwd = request.headers.get("X-Forwarded-For", "")
        # Берём ПОСЛЕДНИЙ адрес в цепочке: клиент может подделать начало XFF
        # левыми IP, а реальный адрес дописывает наш прокси в конец.
        ip = fwd.split(",")[-1].strip() if fwd and os.getenv("TRUST_PROXY") == "1" else (request.remote or "?")
        now = time.time()
        MON["req"].append(now)
        while GLOBAL_HITS and now - GLOBAL_HITS[0] > GLOBAL_WINDOW:
            GLOBAL_HITS.popleft()
        if len(GLOBAL_HITS) >= GLOBAL_LIMIT:
            MON["blocked"].append(now)
            attack_alert("глобальный лимит")
            return web.Response(status=503, text="Service busy")
        GLOBAL_HITS.append(now)
        hits = [t for t in IP_HITS.get(ip, ()) if now - t < IP_WINDOW]
        if len(hits) >= IP_LIMIT:
            MON["blocked"].append(now)
            attack_alert("лимит по IP")
            return web.Response(status=429, text="Too many requests")
        hits.append(now)
        IP_HITS[ip] = hits
        if len(IP_HITS) > 20000:
            for k in [k for k, v in IP_HITS.items() if not v or now - v[-1] > IP_WINDOW]:
                IP_HITS.pop(k, None)
        return await handler(request)

    @web.middleware
    async def guard(request, handler):
        resp = None
        if request.path.startswith("/api/"):
            user = verify(request.headers.get("X-Init-Data", ""), B.BOT_TOKEN)
            if not user:
                return web.json_response({"error": "Открой доску через бота в Telegram"}, status=401)
            uid = user["id"]
            if any(value != "14" for key,value in request.query.items() if key in ("server","server_id")):
                return web.json_response({"error":"Доступен только сервер №14"},status=400)
            if not B.user_slot_free(uid):
                return web.json_response({"error": "Лимит пользователей доски достигнут — попробуй позже"}, status=403)
            uid = B.touch_user(user)
            B.grant_by_username(user)
            now = time.time()
            recent = [t for t in HITS.get(uid, []) if now - t < 10]
            if len(recent) >= 25:
                return web.json_response({"error": "Слишком часто, подожди пару секунд"}, status=429)
            HITS[uid] = recent + [now]
            if not api_limiter.check(uid):
                return web.json_response({"error": "Слишком много запросов, подожди минуту"}, status=429)
            if len(HITS) > 5000:
                # Не clear(): полный сброс обнулял бы лимиты всех разом.
                # Выкидываем только записи, у которых все метки протухли.
                cutoff = now - 10
                for k in [k for k, v in HITS.items() if not v or v[-1] < cutoff]:
                    HITS.pop(k, None)
            role = B.role_name(uid)   # один запрос на роль — is_mod/проверки ниже переиспользуют
            if role not in ("owner", "creator", "admin", "dev", "mod") and B.is_banned(uid):
                return web.json_response({"error": "Доступ закрыт"}, status=403)
            # Доступ по ключу: без ключа открыты только /api/me и /api/key.
            # Staff (любая роль кроме user) ключ не требует.
            # Одно объявление по прямой ссылке ad_ID доступно всем — так работает «Поделиться».
            pub_ad = request.method == "GET" and re.fullmatch(r"/api/ad/\d+", request.path)
            if request.path not in ("/api/me", "/api/key", "/api/rules", "/api/version") and not pub_ad:
                acc = B.q("SELECT access,rules_accepted FROM users WHERE user_id=?", (uid,), "one") or {}
                if role == "user" and not acc.get("access"):
                    return web.json_response({"error": "Нужен ключ доступа — введите его на экране входа"}, status=403)
                if role == 'user' and not acc.get('rules_accepted'):
                    return web.json_response({'error':'Сначала примите правила сервера'},status=403)
            request["user"] = user
        try:
            resp = await handler(request)
        except web.HTTPException as exc:
            if not request.path.startswith('/api/'):
                raise
            resp = web.json_response({'error': 'Запрос не выполнен'}, status=exc.status)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            if not request.path.startswith('/api/'):
                raise
            resp = web.json_response({'error': 'Некорректные данные запроса'}, status=400)
        except Exception as exc:
            incidents.appendleft(dict(ts=int(time.time()),method=request.method,
                route=request.match_info.route.resource.canonical if request.match_info.route.resource else 'unknown',
                error=type(exc).__name__))
            MON["err"].append(time.time())
            logging.exception('API request failed: %s %s', request.method, request.path)
            resp = web.json_response({'error': 'Ошибка сервера. Попробуйте позже'}, status=500)
        if request.method == 'POST' and 200 <= resp.status < 300 and request.path.startswith(('/api/ad','/api/staff/act','/api/sold','/api/deals/action','/api/promote','/api/fav','/api/view')):
            ads_cache['payload'] = None
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline' https://telegram.org; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob: https://t.me https://*.t.me; media-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors https://web.telegram.org https://*.telegram.org https://telegram.org")
        resp.headers["Referrer-Policy"] = "no-referrer"
        if "Cache-Control" not in resp.headers:
            resp.headers["Cache-Control"] = "no-store"
        return resp

    AD_SQL = ("SELECT ads.*, (SELECT COUNT(*) FROM favs WHERE ad_id=ads.id) AS likes, "
              "(SELECT COUNT(*) FROM views WHERE ad_id=ads.id) AS views_n, "
              "(SELECT ROUND(AVG(rating), 1) FROM reviews WHERE seller_id=ads.user_id AND status='active') AS rating, "
              "(SELECT COUNT(*) FROM reviews WHERE seller_id=ads.user_id AND status='active') AS reviews_n, "
              "(SELECT display_name FROM users WHERE user_id=ads.user_id) AS seller_name, "
              "(SELECT game_nick FROM users WHERE user_id=ads.user_id) AS seller_gnick FROM ads ")

    def card(ad, now):
        photos = [p.split("/")[-1] for p in json.loads(ad["photos"] or "[]") if str(p).startswith("f:")]
        exp = ad.get("expires_at") or 0
        status = ad["status"]
        if status == "active" and exp and exp <= now:
            status = "expired"
        return {
            "id": ad["id"], "server_id": B.SERVER_ID, "category": ad["category"], "subcategory": ad.get("subcategory") or "",
            "kind": ad.get("kind") or "sell",
            "title": ad["title"], "price": B.price_label(ad["price"]) or "Цена не указана",
            "price_num": parse_price(ad["price"]),
            "description": ad["description"], "photos": ["/u/" + p for p in photos],
            "thumbs": ["/u/" + p[:-4] + "_t.jpg?v=3" for p in photos],
            "vip": (ad.get("vip_until") or 0) > now, "vip_until": ad.get("vip_until") or 0,
            "verified": bool(ad.get("verified")),
            "tears": ad.get("tears") or 0, "ts": ad["created_at"],
            "status": status, "expires_at": exp, "likes": ad.get("likes") or 0, "views": ad.get("views_n") or 0,
            "rating": ad.get("rating"), "reviews_n": ad.get("reviews_n") or 0,
            "nick": ad.get("nick") or "", "seller_id": ad["user_id"],
            "seller_name": pubtxt(B.dec(ad.get("seller_gnick") or "")) or pubtxt(ad.get("seller_name")) or f"Игрок {ad['user_id']}",
            "reject_reason": ad.get("reject_reason") or "",
            "tuning": ad.get("tuning") or "", "stage": ad.get("stage") or "", "wear": ad.get("wear") or "",
            "vehicle": ad.get("vehicle") or "",
            "car_specs": B.car_specs(ad) if ad.get("kind") != "buy" else {},
            "qty": ad.get("qty") or 1, "unit_price": ad.get("unit_price") or 0,
            "share": f"https://t.me/{bot_un['u']}?start=ad_{ad['id']}" if bot_un["u"] else "",
        }

    async def index(request):
        resp = web.FileResponse(os.path.join(HERE, "index.html"))
        resp.headers["Cache-Control"] = "no-store"   # WebView не должен держать старую вёрстку вообще
        return resp

    async def market_design(request):
        return web.FileResponse(os.path.join(HERE, "market-design.css"), headers={"Cache-Control": "no-cache", "Content-Type": "text/css; charset=utf-8"})

    async def car_db(request):
        resp = web.FileResponse(CAR_DB_PATH)
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    async def biz_db(request):
        resp = web.FileResponse(BIZ_DB_PATH)
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    async def biz_full(request):
        resp = web.FileResponse(BIZ_FULL_PATH)
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    async def acc_db(request):
        resp = web.FileResponse(ACC_DB_PATH)
        resp.headers["Cache-Control"] = "no-store"   # пути к фото меняются при перекатегоризации — кэш опасен
        return resp

    async def catalog(request):
        resp = web.FileResponse(os.path.join(HERE, "catalog.html"))
        resp.headers["Cache-Control"] = "no-store"
        return resp

    async def accimg_file(request):
        cat = request.match_info["cat"]
        name = request.match_info["name"]
        if cat not in ("glasses", "masks", "hats", "hairstyles", "jewelry", "watches", "backpacks", "bags", "belts", "scarves", "back", "hands", "cases", "bp", "events", "wings", "other"):
            return web.Response(status=404)
        if not re.fullmatch(r"[\wа-яА-ЯёЁ.-]+\.(?:png|jpg|jpeg|webp)", name):
            return web.Response(status=404)
        path = os.path.join(ACC_DIR, cat, name)
        if not os.path.isfile(path):
            return web.Response(status=404)
        resp = web.FileResponse(path)
        resp.headers["Cache-Control"] = "public, max-age=604800, immutable"
        return resp

    async def car_img(request):
        resp = web.FileResponse(CAR_IMG_PATH)
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    async def make_img(request):
        resp = web.FileResponse(MAKE_IMG_PATH)
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    async def mkimg_file(request):
        name = request.match_info["name"]
        if not re.fullmatch(r"[a-z0-9]+\.(?:svg|png)", name):
            return web.Response(status=404)
        path = os.path.join(HERE, "mkimg", name)
        if not os.path.isfile(path):
            return web.Response(status=404)
        resp = web.FileResponse(path)
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    async def plate_file(request):
        name = request.match_info["name"]
        if not re.fullmatch(r"[a-z0-9_]+\.(?:svg|png|json|js)", name):
            return web.Response(status=404)
        path = os.path.join(HERE, "plates", name)
        if not os.path.isfile(path):
            return web.Response(status=404)
        resp = web.FileResponse(path)
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    async def carimg_file(request):
        name = request.match_info["name"]
        if not re.fullmatch(r"(?:[0-9a-z]{12}|case_[a-z0-9]+|bz_[a-z0-9_]+|biz_ph|bf[0-9]+)\.(?:jpg|png|webp)", name):
            return web.Response(status=404)
        path = os.path.join(CARIMG_DIR, name)
        if not os.path.isfile(path):
            return web.Response(status=404)
        resp = web.FileResponse(path)
        resp.headers["Cache-Control"] = "public, max-age=604800, immutable"
        return resp

    async def carimg_biz_file(request):
        name = request.match_info["name"]
        if not re.fullmatch(r"[A-Za-z0-9_]+\.(?:png|jpg|webp)", name):
            return web.Response(status=404)
        path = os.path.join(CARIMG_DIR, "biz", name)
        if not os.path.isfile(path):
            return web.Response(status=404)
        resp = web.FileResponse(path)
        resp.headers["Cache-Control"] = "public, max-age=604800, immutable"
        return resp

    async def logo_png(request):
        resp = web.FileResponse(os.path.join(HERE, "logo.png"))
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    async def logo_svg(request):
        resp = web.FileResponse(os.path.join(HERE, "logo.svg"))
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    async def theme_logo(request):
        theme = request.match_info["theme"]
        if theme not in ("graphite", "paper", "slate", "custom"):
            raise web.HTTPNotFound()
        resp = web.FileResponse(os.path.join(HERE, f"logo-{theme}.svg"), headers={"Content-Type": "image/svg+xml"})
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    async def health(request):
        # Только локальный монитор (bot.py стучится на 127.0.0.1):
        # снаружи /health не отвечает, чтобы его не спамили.
        if request.remote not in ("127.0.0.1", "::1"):
            raise web.HTTPNotFound()
        return web.json_response({"ok": True, "service": "doska"})

    async def app_version(request):
        # Версия = хэш index.html: меняется при каждом деплое — клиент ловит обновления
        try:
            digest = hashlib.sha1()
            for name in ("index.html", "market-design.css", "catalog.html", "car_db.js", "biz_db.js", "acc_db.js", "car_img.js"):
                with open(os.path.join(HERE, name), "rb") as f:
                    digest.update(f.read())
            v = digest.hexdigest()[:12]
        except OSError:
            v = "0"
        resp = web.json_response({"v": v})
        resp.headers["Cache-Control"] = "no-store"
        return resp

    async def photo(request):
        name = request.match_info["name"]
        if not NAME_RE.match(name):
            raise web.HTTPNotFound()
        path = os.path.join(UPLOADS, name)
        if name.endswith("_t.jpg"):
            src = os.path.join(UPLOADS, name.replace("_t.jpg", ".jpg"))
            if not os.path.exists(src):
                src = os.path.join(HERE, "uploads", name.replace("_t.jpg", ".jpg"))   # старые фото
            if not os.path.exists(src):
                raise web.HTTPNotFound()
            outdated = False
            if os.path.exists(path):
                try:
                    with open(path + ".px") as f:
                        outdated = f.read().strip() != str(THUMB_PX)
                except OSError:
                    outdated = True
            if not os.path.exists(path) or outdated:
                if outdated:
                    try:
                        os.remove(path)
                    except OSError:
                        pass
                # миниатюра создаётся при первом запросе и дальше берётся с диска
                try:
                    await asyncio.get_running_loop().run_in_executor(None, make_thumb, src, path)
                except Exception:
                    path = src
        elif not os.path.exists(path):
            path = os.path.join(HERE, "uploads", name)   # старые фото
        if not os.path.exists(path):
            raise web.HTTPNotFound()
        resp = web.FileResponse(path)
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return resp

    # Лента одинакова для всех и меняется редко — кэшируем собранный ответ,
    # чтобы не расшифровывать сотни объявлений на каждый запрос (это блокирует event loop)
    ads_cache = {"ts": 0.0, "payload": None}

    async def ads_list(request):
        now = int(time.time())
        try:
            before = int(request.query.get('before', 2**63-1))
            limit = int(request.query.get('limit', 500))
            if not 0 < before < 2**63 or not 1 <= limit <= 500:
                raise ValueError()
        except ValueError:
            return err('Некорректная страница',400)
        first = before == 2**63-1 and limit == 500
        if first and ads_cache["payload"] is not None and now - ads_cache["ts"] < 15:
            return web.json_response(ads_cache["payload"])
        rows = [B.unpack(r) for r in B.q(
            AD_SQL + "WHERE ads.server_id=14 AND status='active' AND (expires_at=0 OR expires_at>?) "
                     "AND ads.id<? AND NOT EXISTS (SELECT 1 FROM categories WHERE name=ads.category AND active=0) "
                     "ORDER BY id DESC LIMIT ?", (now,before,limit+1), "all")]
        items = [card(a, now) for a in rows[:limit]]
        # ТОП: выше тот, кто поднял позже (vip_until позже); админский ТОП на дни тоже учитывается
        items.sort(key=lambda a: (not a["vip"], -(a["vip_until"] if a["vip"] else 0), -a["id"]))
        hidden = [r["name"] for r in B.q("SELECT name FROM categories WHERE active=0", fetch="all")]
        payload = {"items":items,"hidden":hidden,"categories":B.category_list(),"next":rows[limit-1]['id'] if len(rows)>limit else None}
        if first:
            ads_cache.update(ts=now,payload=payload)
        return web.json_response(payload)

    async def price_history(request):
        try:
            aid = int(request.match_info["id"])
            if not 0 < aid < 2**63:
                raise ValueError()
        except ValueError:
            return err("Некорректный номер объявления")
        ad = B.get_ad(aid)
        if not ad or ad['status'] not in ('active','sold','expired') or ad['server_id'] != 14:
            return err("Объявление недоступно",404)
        now = int(time.time())
        week = 7 * 86400
        start = now - 4 * week
        model = ad.get('vehicle') or ''
        rows = B.q("""SELECT d.updated_at,d.amount,d.title FROM deals d JOIN ads a ON a.id=d.ad_id
            WHERE d.status='completed' AND d.updated_at BETWEEN ? AND ? AND a.server_id=14
            AND a.category=? AND COALESCE(a.subcategory,'')=? AND COALESCE(a.vehicle,'')=?
            AND COALESCE(a.qty,1)=? AND a.kind='sell' AND a.status='sold'
            ORDER BY d.updated_at DESC,d.id DESC LIMIT 501""",
            (start,now,ad['category'],ad.get('subcategory') or '',model,ad.get('qty') or 1),'all')
        buckets = [[] for _ in range(4)]
        for row in rows[:500]:
            if not model and (B.dec(row['title']) or '').strip().casefold() != ad['title'].strip().casefold():
                continue
            buckets[min(3,(row['updated_at']-start)//week)].append(row['amount'])
        prices = sum(buckets,[])
        # Game currency is integer based. statistics.median returns a float for
        # an even sample, so round once at the API boundary for clean display.
        def market_median(values):
            return int(round(median(values))) if values else None

        offers = B.q("""SELECT id,title,price FROM ads WHERE server_id=14 AND status='active'
            AND kind='sell' AND (expires_at=0 OR expires_at>?) AND category=? AND COALESCE(subcategory,'')=?
            AND COALESCE(vehicle,'')=? AND COALESCE(qty,1)=?
            AND NOT EXISTS (SELECT 1 FROM categories WHERE name=ads.category AND active=0)
            ORDER BY id DESC LIMIT 501""",(now,ad['category'],ad.get('subcategory') or '',model,ad.get('qty') or 1),'all')
        matches=[]
        for item in offers[:500]:
            title=B.dec(item['title']) or ''
            if not model and title.strip().casefold()!=ad['title'].strip().casefold():
                continue
            price=parse_price(B.dec(item['price']))
            if price:
                matches.append(dict(id=item['id'],title=title,price=price))
        matches.sort(key=lambda i:i['price'])
        return web.json_response(dict(server_id=14,updated=now,match=model or ad['title'],limited=len(rows)>500 or len(offers)>500,
            minimum=min(prices,default=None),maximum=max(prices,default=None),
            average=int(round(sum(prices)/len(prices))) if prices else None,
            offers=len(matches),similar=[m for m in matches if m['id']!=aid][:5],
            count=len(prices),median=market_median(prices),
            weeks=[dict(start=start+i*week,count=len(p),median=market_median(p)) for i,p in enumerate(buckets)]))

    async def ad_one(request):
        """Одно объявление по id — для deep-link ?startapp=ad_ID."""
        now = int(time.time())
        try:
            ad_id = int(request.match_info["id"])
        except (ValueError, TypeError):
            return err("Не найдено", 404)
        ad = B.get_ad(ad_id)
        if not ad or ad["status"] not in ("active", "sold", "expired") or ad["category"] not in B.category_list():
            return err("Объявление недоступно", 404)
        out = {"ad": card(ad, now)}
        uid = request["user"]["id"]
        reservation = B.q("SELECT id,seller_id,buyer_id FROM deals WHERE ad_id=? AND status IN ('agreed','handed_over')", (ad_id,), 'one')
        out['reserved'] = bool(reservation)
        out['my_deal'] = bool(reservation and uid in (reservation['seller_id'],reservation['buyer_id']))
        out["watching"] = bool(B.q("SELECT 1 FROM ad_watches WHERE user_id=? AND ad_id=?",
                                   (uid, ad_id), "one"))
        mo = B.q("SELECT amount, status, ts FROM offers WHERE ad_id=? AND buyer_id=? ORDER BY id DESC LIMIT 1",
                 (ad_id, uid), "one")
        out["my_offer"] = {"amount": mo["amount"], "status": mo["status"], "ts": mo["ts"]} if mo else None
        if ad["user_id"] == uid:
            rows = B.q("""SELECT o.id, o.amount, o.status, o.ts, o.buyer_id,
                                u.display_name, u.game_nick
                         FROM offers o LEFT JOIN users u ON u.user_id=o.buyer_id
                         WHERE o.ad_id=? ORDER BY CASE WHEN o.status='new' THEN 0 ELSE 1 END, o.ts DESC LIMIT 30""",
                       (ad_id,), "all")
            out["offers"] = [{"id": r["id"], "amount": r["amount"], "status": r["status"], "ts": r["ts"],
                              "buyer": pubtxt(B.dec(r.get("game_nick") or "")) or pubtxt(r.get("display_name"))
                                      or f"Игрок {r['buyer_id']}",
                              "mine": r["buyer_id"] == uid} for r in rows]
        return web.json_response(out)

    TRACK_RE = re.compile(r"^[0-9a-f]{32}\.(mp3|m4a|wav)$")
    TRACK_LIMIT = 12_000_000
    # Optional music must not fill the existing 1 GB marketplace volume.
    TRACK_TOTAL_LIMIT = 180_000_000
    TRACK_DISK_RESERVE = 100_000_000

    def profile_track(uid):
        row = B.q("SELECT audio,mime,title,cover FROM profile_tracks WHERE user_id=?", (uid,), "one")
        if not row:
            return None
        return {"title": row["title"], "url": "/track/" + row["audio"],
                "mime": row["mime"], "cover": "/u/" + row["cover"] if row["cover"] else ""}

    def audio_format(blob):
        # Inspect actual media signatures, not the user-supplied filename/MIME.
        if len(blob) < 44:
            return None
        if blob[:4] == b"RIFF" and blob[8:12] == b"WAVE":
            try:
                import io, wave
                with wave.open(io.BytesIO(blob), "rb") as wav:
                    if wav.getnframes() > 0 and wav.getframerate() > 0 and wav.readframes(1):
                        return "wav", "audio/wav"
            except (wave.Error, EOFError, ValueError):
                return None
        if blob[4:8] == b"ftyp" and b"soun" in blob and blob[8:12] in (b"M4A ", b"mp42", b"mp41", b"isom", b"iso2"):
            return "m4a", "audio/mp4"
        start = 0
        if blob[:3] == b"ID3" and all(c < 128 for c in blob[6:10]):
            start = 10 + sum(c << (7 * (3 - i)) for i, c in enumerate(blob[6:10]))
        # An MPEG Layer III frame header has sync, legal version/layer/bitrate and sample rate.
        for i in range(start, min(start + 4096, len(blob) - 4)):
            if (blob[i] == 255 and blob[i+1] & 224 == 224 and blob[i+1] & 24 != 8
                    and blob[i+1] & 6 == 2 and blob[i+2] & 240 not in (0, 240)
                    and blob[i+2] & 12 != 12):
                return "mp3", "audio/mpeg"
        return None

    def remove_track_file(name):
        if name and (TRACK_RE.fullmatch(name) or NAME_RE.fullmatch(name)):
            try:
                os.remove(os.path.join(UPLOADS, name))
            except OSError:
                pass

    def track_file_size(name):
        if not name or not (TRACK_RE.fullmatch(name) or NAME_RE.fullmatch(name)):
            return 0
        try:
            return os.path.getsize(os.path.join(UPLOADS, name))
        except OSError:
            return 0

    async def track_file(request):
        name = request.match_info["name"]
        if not TRACK_RE.fullmatch(name):
            raise web.HTTPNotFound()
        row = B.q("SELECT mime FROM profile_tracks WHERE audio=?", (name,), "one")
        path = os.path.join(UPLOADS, name)
        if not row or not os.path.isfile(path):
            raise web.HTTPNotFound()
        # FileResponse supports range requests (seeking on iOS/Android).
        return web.FileResponse(path, headers={"Content-Type": row["mime"], "Cache-Control": "private, no-store"})

    async def track_update(request):
        uid = request["user"]["id"]
        old = B.q("SELECT * FROM profile_tracks WHERE user_id=?", (uid,), "one") or {}
        reader = await request.multipart()
        values = {}
        limits = {"title": 512, "audio": TRACK_LIMIT, "cover": 5_000_000, "remove_cover": 8}
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.name not in limits or part.name in values:
                return err("Некорректные поля трека")
            try:
                values[part.name] = await read_part(part, limits[part.name])
            except web.HTTPRequestEntityTooLarge:
                return err("Трек до 12 МБ, обложка до 5 МБ", 413)
        title = B.clean(values.get("title", b"").decode("utf-8", errors="replace")).strip()[:80]
        if not title or B.URL_RE.search(title) or B.has_junk(title):
            return err("Укажи название трека без ссылок (до 80 символов)")
        audio, mime, cover = old.get("audio", ""), old.get("mime", ""), old.get("cover", "")
        new_audio = new_cover = ""
        if "audio" in values:
            media = audio_format(values["audio"])
            if not media:
                return err("Нужен корректный файл MP3, M4A или WAV")
            ext, mime = media
            new_audio = uuid.uuid4().hex + "." + ext
            audio = new_audio
        if not audio:
            return err("Выбери аудиофайл")
        if values.get("remove_cover") == b"1":
            cover = ""
        if new_audio or "cover" in values:
            import shutil
            extra = (len(values["audio"]) if new_audio else 0) + len(values.get("cover", b""))
            used = sum(track_file_size(r["audio"]) + track_file_size(r["cover"])
                       for r in B.q("SELECT audio,cover FROM profile_tracks", fetch="all"))
            replaced = (track_file_size(old.get("audio")) if new_audio else 0)
            if "cover" in values or values.get("remove_cover") == b"1":
                replaced += track_file_size(old.get("cover"))
            if used - replaced + extra > TRACK_TOTAL_LIMIT or shutil.disk_usage(UPLOADS).free - extra < TRACK_DISK_RESERVE:
                return err("Хранилище музыки заполнено. Попробуй файл меньшего размера или позже", 507)
        try:
            if "cover" in values:
                new_cover = uuid.uuid4().hex + ".jpg"
                if not save_photo(values["cover"], os.path.join(UPLOADS, new_cover), 512):
                    return err("Обложка должна быть JPG, PNG или WebP")
                cover = new_cover
            if new_audio:
                with open(os.path.join(UPLOADS, new_audio), "xb") as f:
                    f.write(values["audio"])
            B.q("""INSERT INTO profile_tracks(user_id,audio,mime,title,cover,updated_at) VALUES(?,?,?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET audio=excluded.audio,mime=excluded.mime,title=excluded.title,
                cover=excluded.cover,updated_at=excluded.updated_at""", (uid,audio,mime,title,cover,int(time.time())))
        except Exception:
            remove_track_file(new_audio)
            remove_track_file(new_cover)
            raise
        if old.get("audio") != audio:
            remove_track_file(old.get("audio"))
        if old.get("cover") != cover:
            remove_track_file(old.get("cover"))
        return web.json_response({"ok": True, "track": profile_track(uid)})

    async def track_delete(request):
        uid = request["user"]["id"]
        old = B.q("SELECT audio,cover FROM profile_tracks WHERE user_id=?", (uid,), "one") or {}
        B.q("DELETE FROM profile_tracks WHERE user_id=?", (uid,))
        remove_track_file(old.get("audio"))
        remove_track_file(old.get("cover"))
        return web.json_response({"ok": True, "track": None})

    async def me(request):
        user = request["user"]
        uid = user["id"]
        now = int(time.time())
        role = B.role_name(uid)
        theme_row = B.q("SELECT theme, access, rules_accepted FROM users WHERE user_id=?", (uid,), "one") or {}
        has_acc = bool(theme_row.get("access")) or role != "user"
        if not has_acc:
            # Без ключа — минимум данных: лента/избранное/профиль не отдаём.
            return web.json_response({"id": uid, "role": role, "mine": [], "favs": [],
                                      "fav_sellers": [], "profile": {}, "pending": 0,
                                      "promo_left": 0, "server": getattr(B, "SERVER_NAME", ""),
                                      "theme": theme_row.get("theme") or "", "access": False,
                                      "rules_accepted": bool(theme_row.get("rules_accepted")),
                                      "search_subs": []})
        mine = []
        for r in B.q(AD_SQL + "WHERE user_id=? ORDER BY id DESC LIMIT 50", (uid,), "all"):
            a = B.unpack(r)
            c = card(a, now)
            c["contact"] = a.get("contact") or ""
            c["game_phone"] = a.get("game_phone") or ""
            mine.append(c)
        profile = B.public_profile(uid) or {}
        profile["track"] = profile_track(uid)
        profile["username"] = user.get("username") or ""
        pending = B.q("SELECT COUNT(*) AS n FROM ads WHERE status='pending'", fetch="one")["n"] if role in ("admin", "owner") else 0
        return web.json_response({"id": uid, "role": role, "mine": mine, "favs": favs_of(uid),
                                  "fav_sellers": fav_sellers_of(uid), "profile": profile,
                                  "pending": pending, "promo_left": B.promote_wait(uid),
                                  "server": getattr(B, "SERVER_NAME", ""),
                                  "theme": theme_row.get("theme") or "",
                                  "access": True,
                                  "rules_accepted": bool(theme_row.get("rules_accepted")) or role != "user",
                                  "search_subs": [r["q"] for r in B.q(
                                      "SELECT q FROM search_subs WHERE user_id=? ORDER BY ts DESC LIMIT 20",
                                      (uid,), "all")]})

    async def profile_update(request):
        user = request["user"]
        uid = user["id"]
        try:
            d = await request.json()
        except Exception:
            return err("Ошибка")
        name = B.clean(d.get("name", ""))[:40] if "name" in d else None
        bio = B.clean(d.get("bio", ""))[:300] if "bio" in d else None
        if d.get("avatar") == "tg":
            url = str(user.get("photo_url") or "").strip()
            if not url.startswith("https://"):
                return err("В профиле Telegram нет фото")
            B.q("UPDATE users SET avatar_url=? WHERE user_id=?", (url, uid))
        if B.has_junk(name or "") or B.has_junk(bio or ""):
            return err("Убери мусорные символы и эмодзи")
        if name is not None and name and B.URL_RE.search(name):
            return err("Ссылки в имени запрещены")
        if bio is not None and bio and B.URL_RE.search(bio):
            return err("Ссылки в описании запрещены")
        if name is not None:
            if name and name.lower() in ("null", "none", "undefined"):
                name = ""
            if name:
                B.q("UPDATE users SET display_name=?, name_custom=1 WHERE user_id=?", (name, uid))
            else:
                B.q("UPDATE users SET name_custom=0 WHERE user_id=?", (uid,))
        if bio is not None and bio.lower() in JUNK_TXT:
            bio = ""
        if bio is not None:
            B.q("UPDATE users SET bio=? WHERE user_id=?", (B.enc(bio) if bio else "", uid))
        # Игровой профиль: ник Name_Username и номер/SIM-код 6–7 цифр. Пустое значение очищает поле.
        # Ник и номер уникальны — иначе можно создать копию чужого персонажа.
        # Свой текущий ник/номер можно оставить даже если он совпал с чужим раньше —
        # иначе профиль станет невозможно отредактировать вообще.
        me_row = B.q("SELECT game_nick, game_id FROM users WHERE user_id=?", (uid,), "one") or {}
        own_gn = re.sub(r"\s+", "_", (B.dec(me_row.get("game_nick")) or "").strip()).lower()
        own_gid = re.sub(r"\D", "", B.dec(me_row.get("game_id")) or "")
        if "game_nick" in d:
            gn = B.clean(str(d.get("game_nick") or ""))[:33].strip()
            gn = gn.replace(" ", "_")
            if gn.lower() in JUNK_TXT:
                gn = ""   # «null»/«none» — не ник, а мусор из старых версий
            if gn and (not B.NICK_RE.match(gn) or any(ch.isdigit() for ch in gn)):
                return err("Игровой ник: латиница и подчёркивание, например Name_Surname")
            if gn and B.has_junk(gn):
                return err("Игровой ник: недопустимые символы")
            if gn and gn.lower() != own_gn and B.game_nick_taken(B.uhash(gn.lower()), uid):
                return err("Этот ник уже занят другим игроком — придумай другой")
            B.q("UPDATE users SET game_nick=?, game_nick_h=? WHERE user_id=?",
                (B.enc(gn) if gn else "", B.uhash(gn.lower()) if gn else "", uid))
        if "game_id" in d:
            gid = re.sub(r"[\s\-]", "", B.clean(str(d.get("game_id") or "")))[:10]
            if gid and not B.GAME_ID_RE.match(gid):
                return err("Игровой номер: 6–7 цифр, например 222-223 или 222-2223")
            gid_h = B.uhash(gid) if gid else ""
            if gid and gid != own_gid and B.game_id_taken(gid_h, uid):
                return err("Этот номер уже занят другим игроком — укажи свой")
            B.q("UPDATE users SET game_id=?, game_id_h=? WHERE user_id=?",
                (B.enc(gid) if gid else "", gid_h, uid))
        if "tg_link" in d:
            B.q("UPDATE users SET tg_link=? WHERE user_id=?", (1 if d.get("tg_link") else 0, uid))
        if "badge" in d:
            badge = str(d.get("badge") or "").strip()
            if badge not in USER_BADGES:
                badge = ""
            B.q("UPDATE users SET badge=? WHERE user_id=?", (badge, uid))
        B.touch_user(user)
        prof = B.public_profile(uid) or {}
        prof["track"] = profile_track(uid)
        prof["username"] = user.get("username") or ""
        return web.json_response({"ok": True, "profile": prof})

    THEMES = ("", "system", "graphite", "paper", "slate", "custom", "light", "minimal", "premium", "dark", "mint", "violet")
    USER_BADGES = ('', 'Перекуп', 'Крутой перекуп', 'Дилер', 'Проверенный продавец')

    async def theme_update(request):
        """Сохранение выбранной темы оформления (per-user, в БД)."""
        user = request["user"]
        uid = user["id"]
        try:
            d = await request.json()
        except Exception:
            return err("Ошибка")
        t = str(d.get("theme") or "")
        if t not in THEMES:
            return err("Неизвестная тема")
        now = int(time.time())
        B.q("""INSERT INTO users(user_id, theme, first_seen, last_seen)
              VALUES(?,?,?,?)
              ON CONFLICT(user_id) DO UPDATE SET theme=excluded.theme""",
            (uid, t, now, now))
        return web.json_response({"ok": True, "theme": t})

    async def key_check(request):
        """Вход по ключу доступа: ключ одноразовый, привязывается к user_id."""
        user = request["user"]
        uid = user["id"]
        try:
            d = await request.json()
        except Exception:
            return err("Ошибка")
        norm = re.sub(r"[^A-Za-z0-9]", "", str(d.get("key") or "")).upper()
        if len(norm) < 8:
            return err("Введите ключ доступа")
        digest = access_key_hash(B,norm)
        row = B.q("SELECT key, user_id FROM access_keys WHERE key=?", (digest,), "one")
        if not row:
            return err("Ключ не найден — проверьте написание")
        if row["user_id"] and row["user_id"] != uid:
            return err("Этот ключ уже использован другим игроком")
        me_row = B.q("SELECT access, rules_accepted FROM users WHERE user_id=?", (uid,), "one") or {}
        if me_row.get("access"):
            return err("На этом аккаунте ключ уже активирован — повторный ввод не нужен")
        if not d.get("accept_rules"):
            return web.json_response({"ok": True, "need_rules": True})
        now = int(time.time())
        if B.q("UPDATE access_keys SET user_id=?, used_at=? WHERE key=? AND (COALESCE(user_id,0)=0 OR user_id=?)", (uid, now, digest,uid), 'rows') != 1:
            return err('Ключ уже использован другим игроком',409)
        B.q("""INSERT INTO users(user_id, access, rules_accepted, first_seen, last_seen)
              VALUES(?,1,1,?,?)
              ON CONFLICT(user_id) DO UPDATE SET access=1, rules_accepted=1""",
            (uid, now, now))
        return web.json_response({"ok": True})

    async def rules_accept(request):
        """Подтверждение правил сервера — для тех, у кого уже есть доступ."""
        uid = request["user"]["id"]
        now = int(time.time())
        B.q("""INSERT INTO users(user_id, rules_accepted, first_seen, last_seen)
              VALUES(?,1,?,?)
              ON CONFLICT(user_id) DO UPDATE SET rules_accepted=1""",
            (uid, now, now))
        return web.json_response({"ok": True})

    async def user_profile(request):
        try:
            uid = int(request.match_info["uid"])
        except (ValueError, KeyError):
            return err("Пользователь не найден", 404)
        prof = B.public_profile(uid)
        if not prof:
            return err("Пользователь не найден", 404)
        prof["track"] = profile_track(uid)
        return web.json_response(prof)

    def need(request, admin=False, owner=False, support=False):
        """admin — только админы/владелец; support — модераторы и поддержка;
        по умолчанию — весь staff (модераторы+)."""
        uid = request["user"]["id"]
        ok = ((B.is_owner(uid) or B.is_creator(uid)) if owner
              else B.is_admin(uid) if admin
              else B.is_mod(uid) or (support and B.is_support(uid)))
        if not ok:
            raise web.HTTPForbidden(text=json.dumps({"error": "Нет доступа"}), content_type="application/json")
        return uid

    def err(msg, code=400):
        return web.json_response({"error": msg}, status=code)

    async def notify_mod(text, keep=False):
        """Send reports and support events through the shared log queue."""
        B.log_event(text, keep=keep)


    def favs_of(uid):
        return [r["ad_id"] for r in B.q("SELECT ad_id FROM favs WHERE user_id=?", (uid,), "all")]

    def fav_sellers_of(uid):
        return [{"id": r["seller_id"], "notify": bool(r["notify"])}
                for r in B.q("SELECT seller_id, notify FROM fav_sellers WHERE user_id=?", (uid,), "all")]

    async def seller_fav(request):
        """Подписка/отписка на продавца. {id, on?, notify?} -> {favs, notify}."""
        uid = request["user"]["id"]
        try:
            d = await request.json()
            sid = int(d["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if sid == uid:
            return err("Нельзя подписаться на себя")
        if not B.q("SELECT 1 FROM users WHERE user_id=?", (sid,), "one"):
            return err("Продавец не найден", 404)
        if "notify" in d and "on" not in d:
            B.q("UPDATE fav_sellers SET notify=? WHERE user_id=? AND seller_id=?",
                (1 if d.get("notify") else 0, uid, sid))
        elif d.get("on", True):
            notify = 1 if "notify" not in d else (1 if d.get("notify") else 0)
            B.q("""INSERT INTO fav_sellers (user_id, seller_id, notify, ts) VALUES (?,?,?,?)
                   ON CONFLICT(user_id,seller_id) DO UPDATE SET notify=excluded.notify""",
                (uid, sid, notify, int(time.time())))
        else:
            B.q("DELETE FROM fav_sellers WHERE user_id=? AND seller_id=?", (uid, sid))
        cur = B.q("SELECT notify FROM fav_sellers WHERE user_id=? AND seller_id=?", (uid, sid), "one")
        return web.json_response({"ok": True, "fav_sellers": fav_sellers_of(uid),
                                  "notify": bool(cur["notify"]) if cur else False})

    STREAM_HOSTS = ("twitch.tv", "youtube.com", "youtu.be")

    def stream_row(uid):
        return B.q("SELECT url, live, live_ts FROM stream_links WHERE user_id=?", (uid,), "one")

    async def stream_get(request):
        """Состояние своей трансляции + сколько подписчиков получат пуш."""
        uid = request["user"]["id"]
        row = stream_row(uid) or {}
        subs = B.q("SELECT COUNT(*) AS n FROM fav_sellers WHERE seller_id=? AND notify=1", (uid,), "one")["n"]
        return web.json_response({"url": row.get("url") or "", "live": bool(row.get("live")),
                                  "live_ts": row.get("live_ts") or 0, "subs": subs or 0})

    async def stream_save(request):
        """Ютубер/стример сохраняет ссылку и переключает «в эфире».
        Включение live рассылает уведомление подписчикам (колокольчик в приложении)."""
        uid = request["user"]["id"]
        u = B.q("SELECT privilege FROM users WHERE user_id=?", (uid,), "one") or {}
        if (u.get("privilege") or "") not in ("youtuber", "streamer"):
            return err("Трансляции доступны ютуберам и стримерам — попроси привилегию у администрации")
        try:
            d = await request.json()
        except Exception:
            return err("Ошибка")
        now = int(time.time())
        row = stream_row(uid) or {}
        url = (row.get("url") or "")
        if "url" in d:
            url = B.clean(str(d.get("url") or ""))[:300].strip()
            if url:
                from urllib.parse import urlparse
                host = (urlparse(url).hostname or "").lower()
                if urlparse(url).scheme != "https" or not any(
                        host == h or host.endswith("." + h) for h in STREAM_HOSTS):
                    return err("Нужна https-ссылка на Twitch или YouTube (twitch.tv, youtube.com, youtu.be)")
        live = bool(d.get("live")) if "live" in d else bool(row.get("live"))
        if live and not url:
            return err("Сначала укажи ссылку на трансляцию")
        was_live = bool(row.get("live"))
        B.q("""INSERT INTO stream_links (user_id, url, live, live_ts, updated_at) VALUES (?,?,?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET url=excluded.url, live=excluded.live,
                 live_ts=excluded.live_ts, updated_at=excluded.updated_at""",
            (uid, url, 1 if live else 0, now if live else 0, now))
        notified = 0
        if live and not was_live:
            try:
                me = B.q("SELECT display_name, game_nick FROM users WHERE user_id=?", (uid,), "one") or {}
                who = pubtxt(B.dec(me.get("game_nick"))) or pubtxt(me.get("display_name")) or f"Игрок {uid}"
                kind = "Стример" if u.get("privilege") == "streamer" else "Ютубер"
                fans = B.q("SELECT user_id FROM fav_sellers WHERE seller_id=? AND notify=1 AND user_id<>?",
                           (uid, uid), "all")
                # Колокольчик — всем игрокам доски: каждый узнает, что начался эфир.
                # Личку в Telegram шлём только подписчикам — не спамим всем подряд.
                allu = B.q("SELECT user_id FROM users WHERE user_id<>? LIMIT 5000", (uid,), "all")
                title = f"{kind} в эфире"
                text = f"{who} начал прямой эфир — заходи смотреть"
                # Пачками по 100: старые сборки SQLite режут запрос на >999 переменных
                for i in range(0, len(allu), 100):
                    chunk = allu[i:i + 100]
                    vals = ",".join(["(?,?,?,?,?,?,0)"] * len(chunk))
                    B.q("INSERT INTO notifications (user_id, kind, title, text, link, ts, read) VALUES " + vals,
                        tuple(v for u2 in chunk for v in (u2["user_id"], "stream", title, text, url, now)))
                notified = len(allu)
                # То же самое в Telegram — с кнопкой, которая сразу открывает эфир
                if url and fans:
                    kb = B.InlineKeyboardMarkup(inline_keyboard=[[
                        B.InlineKeyboardButton(text="Смотреть эфир", url=url)]])
                    for f in fans:
                        try:
                            await bot.send_message(
                                f["user_id"],
                                f"{B.BRAND}\n{B.DIV}\n\n// <b>в эфире</b>\n\n{B.esc(who)} запустил прямой эфир — заходи смотреть.",
                                reply_markup=kb)
                            await asyncio.sleep(0.05)   # не упираемся в flood-лимиты
                        except Exception:
                            pass   # юзер не запускал бота/заблокировал — пропускаем
                # не раздуваем таблицу: старше 90 дней чистим
                B.q("DELETE FROM notifications WHERE ts<?", (now - 90 * 86400,))
            except Exception:
                logging.exception("stream_save: рассылка «в эфире» не удалась")
        subs = B.q("SELECT COUNT(*) AS n FROM fav_sellers WHERE seller_id=? AND notify=1", (uid,), "one")["n"]
        return web.json_response({"ok": True, "url": url, "live": live, "subs": subs or 0,
                                  "notified": notified})

    _notify_clean_ts = [0.0]

    async def notify_list(request):
        uid = request["user"]["id"]
        # Автоочистка: уведомления старше 2 дней удаляются навсегда.
        # Глобальный свип раз в 10 минут вместо DELETE на каждый поллинг.
        now = int(time.time())
        if now - _notify_clean_ts[0] > 600:
            _notify_clean_ts[0] = now
            B.q("DELETE FROM notifications WHERE ts<?", (now - 172800,))
        rows = B.q("""SELECT id, kind, title, text, link, ts, read FROM notifications
                      WHERE user_id=? ORDER BY ts DESC LIMIT 50""", (uid,), "all")
        unread = B.q("SELECT COUNT(*) AS n FROM notifications WHERE user_id=? AND read=0",
                     (uid,), "one")["n"] or 0
        return web.json_response({"items": [{"id": r["id"], "kind": r["kind"], "title": r["title"],
                                             "text": r["text"], "link": r["link"], "ts": r["ts"],
                                             "read": bool(r["read"])} for r in rows],
                                  "unread": unread})

    async def notify_read(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
        except Exception:
            d = {}
        if d.get("all"):
            B.q("UPDATE notifications SET read=1 WHERE user_id=? AND read=0", (uid,))
        elif d.get("del"):
            try:
                B.q("DELETE FROM notifications WHERE id=? AND user_id=?",
                    (int(d.get("id", 0)), uid))
            except (ValueError, TypeError):
                pass
        else:
            try:
                B.q("UPDATE notifications SET read=1 WHERE id=? AND user_id=?",
                    (int(d.get("id", 0)), uid))
            except (ValueError, TypeError):
                pass
        unread = B.q("SELECT COUNT(*) AS n FROM notifications WHERE user_id=? AND read=0",
                     (uid,), "one")["n"] or 0
        return web.json_response({"ok": True, "unread": unread})

    async def leaderboard(request):
        """kind=users — по XP и активности; kind=sellers — по продажам и отзывам."""
        kind = request.query.get("kind", "users")
        items = []
        if kind == "sellers":
            rows = B.q("""SELECT u.user_id, u.display_name, u.avatar_url, u.game_nick, u.game_id, u.xp, u.level,
                           (SELECT COUNT(*) FROM ads a WHERE a.user_id=u.user_id AND a.status='sold') AS sold,
                           (SELECT ROUND(AVG(r.rating),1) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active') AS rating,
                           (SELECT COUNT(*) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active') AS reviews,
                           (SELECT COUNT(*) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active' AND r.rating>=4) AS pos
                         FROM users u
                         WHERE (SELECT COUNT(*) FROM ads a WHERE a.user_id=u.user_id AND a.status='sold')>0
                            OR (SELECT COUNT(*) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active')>0
                         ORDER BY sold DESC, rating DESC, reviews DESC, u.xp DESC LIMIT 100""", fetch="all")
            for i, r in enumerate(rows, 1):
                gn = pubtxt(B.dec(r["game_nick"]))
                items.append({"place": i, "id": r["user_id"],
                              "name": gn or pubtxt(r["display_name"]) or f"Игрок {r['user_id']}",
                              "avatar": r["avatar_url"] or "", "game_nick": gn,
                              "game_id": pubtxt(B.dec(r["game_id"])) or "",
                              "sold": r["sold"] or 0, "rating": r["rating"], "reviews": r["reviews"] or 0,
                              "pos": r["pos"] or 0, "xp": r["xp"] or 0,
                              "level": B.level_info(r["xp"] or 0)["level"]})
        else:
            rows = B.q("""SELECT u.user_id, u.display_name, u.avatar_url, u.game_nick, u.game_id, u.xp, u.level,
                           (SELECT COUNT(*) FROM ads a WHERE a.user_id=u.user_id AND a.status='sold') AS sold,
                           (SELECT ROUND(AVG(r.rating),1) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active') AS rating,
                           (SELECT COUNT(*) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active') AS reviews
                         FROM users u WHERE u.xp>0 OR u.level>1
                         ORDER BY u.xp DESC, sold DESC, u.last_seen DESC LIMIT 100""", fetch="all")
            for i, r in enumerate(rows, 1):
                gn = pubtxt(B.dec(r["game_nick"]))
                items.append({"place": i, "id": r["user_id"],
                              "name": gn or pubtxt(r["display_name"]) or f"Игрок {r['user_id']}",
                              "avatar": r["avatar_url"] or "", "game_nick": gn,
                              "game_id": pubtxt(B.dec(r["game_id"])) or "",
                              "sold": r["sold"] or 0, "rating": r["rating"], "reviews": r["reviews"] or 0,
                              "xp": r["xp"] or 0, "level": B.level_info(r["xp"] or 0)["level"]})
        me_row = next((x for x in items if x["id"] == request["user"]["id"]), None)
        return web.json_response({"items": items, "me": me_row["place"] if me_row else 0})

    def _ad_key(title, vehicle):
        """Нормализованный ключ предмета для группировки: без глагола и лишних слов."""
        t = (B.dec(title) or "").lower()
        t = re.sub(r"^(продам|продаю|куплю|сдаю|ищу|сниму|отдам|меняю)\s+", "", t)
        t = re.sub(r"[^0-9a-zа-яё#]+", " ", t).strip()
        return (vehicle or t) if vehicle else t

    async def analytics(request):
        """Аналитика рынка: динамика цен, топ предметов/авто, выгодные лоты."""
        now = int(time.time())
        d30 = now - 30 * 86400
        out = {"updated": now}
        # --- итоги ---
        row = B.q("""SELECT
            (SELECT COUNT(*) FROM ads WHERE server_id=14 AND status='active' AND kind='sell') AS active,
            (SELECT COUNT(*) FROM ads WHERE server_id=14 AND status='sold') AS sold,
            (SELECT COUNT(*) FROM deals d JOIN ads a ON a.id=d.ad_id WHERE d.status='completed' AND d.updated_at>? AND a.server_id=14) AS deals30,
            (SELECT COALESCE(SUM(d.amount),0) FROM deals d JOIN ads a ON a.id=d.ad_id WHERE d.status='completed' AND d.updated_at>? AND a.server_id=14) AS vol30""",
            (d30, d30), "one")
        out["totals"] = {"active": row["active"], "sold": row["sold"],
                         "deals30": row["deals30"], "volume30": row["vol30"]}
        # --- динамика медианной цены по неделям (реальные сделки, 8 недель) ---
        start = now - 8 * 7 * 86400
        rows = B.q("""SELECT d.updated_at, d.amount, a.category FROM deals d
            JOIN ads a ON a.id=d.ad_id
            WHERE d.status='completed' AND d.updated_at BETWEEN ? AND ? AND a.server_id=14
            ORDER BY d.updated_at DESC LIMIT 5000""", (start, now), "all")
        buckets = [[] for _ in range(8)]
        catb = {}
        for r in rows:
            i = min(7, (r["updated_at"] - start) // (7 * 86400))
            buckets[i].append(r["amount"])
            catb.setdefault(r["category"], [[] for _ in range(8)])[i].append(r["amount"])
        def med(v):
            return int(round(median(v))) if v else None
        out["weeks"] = [{"start": start + i * 7 * 86400, "count": len(b), "median": med(b)}
                        for i, b in enumerate(buckets)]
        # --- топ категорий по числу активных объявлений ---
        cats = B.q("""SELECT category, COUNT(*) n,
                SUM(CASE WHEN status='sold' THEN 1 ELSE 0 END) sold
            FROM ads WHERE server_id=14 AND kind='sell' AND status IN ('active','sold')
            GROUP BY category ORDER BY n DESC LIMIT 12""", fetch="all")
        out["cats"] = [{"name": c["category"], "count": c["n"], "sold": c["sold"] or 0} for c in cats]
        # --- топ предметов и авто по объявлениям ---
        ads = B.q("""SELECT id, category, title, price, vehicle, status FROM ads
            WHERE server_id=14 AND kind='sell' AND status IN ('active','sold')
            ORDER BY id DESC LIMIT 4000""", fetch="all")
        groups = {}
        for a in ads:
            key = _ad_key(a["title"], a.get("vehicle") or "")
            if not key:
                continue
            g = groups.setdefault((a["category"], key), {"cat": a["category"], "key": key,
                                                         "count": 0, "sold": 0, "prices": []})
            g["count"] += 1
            if a["status"] == "sold":
                g["sold"] += 1
            p = parse_price(B.dec(a["price"]))
            if p:
                g["prices"].append(p)
        items = sorted(groups.values(), key=lambda g: (-g["count"], -g["sold"]))[:15]
        out["items"] = [{"cat": g["cat"], "title": g["key"], "count": g["count"],
                         "sold": g["sold"], "median": med(g["prices"])} for g in items]
        # --- самые продаваемые авто ---
        cars = B.q("""SELECT COALESCE(vehicle,'') v, COUNT(*) n,
                SUM(CASE WHEN status='sold' THEN 1 ELSE 0 END) sold
            FROM ads WHERE server_id=14 AND kind='sell' AND status IN ('active','sold')
              AND category='Транспорт' AND vehicle!='' GROUP BY vehicle
            ORDER BY n DESC LIMIT 10""", fetch="all")
        out["cars"] = [{"name": c["v"], "count": c["n"], "sold": c["sold"] or 0} for c in cars if c["v"]]
        # --- количество предложений (торгов) по топ-предметам ---
        off = B.q("""SELECT a.category, a.title, COUNT(*) n FROM offers o
            JOIN ads a ON a.id=o.ad_id WHERE a.server_id=14
            GROUP BY a.id ORDER BY n DESC LIMIT 400""", fetch="all")
        oc = {}
        for r in off:
            k = _ad_key(r["title"], "")
            oc[k] = oc.get(k, 0) + r["n"]
        for it in out["items"]:
            it["offers"] = oc.get(it["title"], 0)
        # --- выгодные предложения: цена ниже 70% медианы группы ---
        good = []
        for a in ads:
            if a["status"] != "active":
                continue
            key = _ad_key(a["title"], a.get("vehicle") or "")
            g = groups.get((a["category"], key))
            if not g or len(g["prices"]) < 3:
                continue
            m = med(g["prices"])
            p = parse_price(B.dec(a["price"]))
            if m and p and p < m * 0.7:
                good.append({"id": a["id"], "title": (B.dec(a["title"]) or "")[:60],
                             "cat": a["category"], "price": p, "median": m,
                             "off": round((1 - p / m) * 100)})
        good.sort(key=lambda x: -x["off"])
        out["good"] = good[:10]
        return web.json_response(out)

    async def fav(request):
        user = request["user"]
        uid = user["id"]
        try:
            i = int((await request.json())["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        ad_row = B.q("SELECT user_id FROM ads WHERE id=?", (i,), "one")
        if not ad_row:
            return err("Объявление не найдено", 404)
        added = False
        if B.q("DELETE FROM favs WHERE user_id=? AND ad_id=?", (uid, i), "rows") == 0:
            added = B.q("INSERT OR IGNORE INTO favs (user_id, ad_id) VALUES (?,?)", (uid, i), "rows") > 0
        n = B.q("SELECT COUNT(*) AS n FROM favs WHERE ad_id=?", (i,), "one")["n"]
        # Пуш автору при первом лайке от этого пользователя — fav_notified защищает от спама
        # при повторных «лайк-снять-лайк». Показываем имя из профиля, игровой ник и номер —
        # это публичные данные доски, плюс фото и текст самого объявления.
        if added and ad_row["user_id"] != uid and B.q(
                "INSERT OR IGNORE INTO fav_notified (ad_id, user_id, ts) VALUES (?,?,?)",
                (i, uid, int(time.time())), "rows") > 0:
            ad = B.get_ad(i)
            fan = B.q("SELECT display_name, game_nick, game_id FROM users WHERE user_id=?",
                      (uid,), "one") or {}
            fname = pubtxt(fan.get("display_name"))
            fnick = pubtxt(B.dec(fan.get("game_nick") or ""))
            fgid = pubtxt(B.dec(fan.get("game_id") or ""))
            # публично — только игровой ник; имя профиля — запасной вариант
            who = fnick or fname or f"Игрок {uid}"
            bits = [who]
            if fgid:
                bits.append("№ " + fgid)
            head = (f"{B.BRAND}\n{B.DIV}\n\n// <b>твоё объявление в избранном</b>\n\n"
                    f"«{B.esc(ad['title'])}» — {B.esc(B.price_label(ad['price']) or 'без цены')}\n"
                    f"Сохранил: <b>{B.esc(' · '.join(bits))}</b>")
            try:
                photos, _missing = B.ad_photo_files(ad)
                if photos:
                    await bot.send_photo(ad_row["user_id"], photos[0], caption=head)
                    await bot.send_message(ad_row["user_id"], B.ad_text(ad))
                else:
                    await bot.send_message(ad_row["user_id"], head + "\n\n" + B.ad_text(ad))
            except Exception:
                pass
        return web.json_response({"favs": favs_of(uid), "likes": n})

    async def view(request):
        try:
            i = int((await request.json())["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if not B.q("SELECT 1 FROM ads WHERE id=? AND status='active' AND (expires_at=0 OR expires_at>?)",
                    (i, int(time.time())), "one"):
            return err("Объявление не найдено", 404)
        uid = request["user"]["id"]
        seen = B.q("SELECT 1 FROM views WHERE user_id=? AND ad_id=?", (uid, i), "one")
        if not seen:
            B.q("INSERT INTO views (user_id, ad_id) VALUES (?,?)", (uid, i))
        return web.json_response({"ok": True, "new": 0 if seen else 1})

    async def report(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
            ad = B.get_ad(int(d["id"]))
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        reason = B.clean(d.get("reason", ""))[:200]
        if B.has_junk(reason):
            return err("Убери мусорные символы")
        if reason and B.URL_RE.search(reason):
            return err("Ссылки в жалобе запрещены")
        if not ad or ad["status"] != "active":
            return err("Объявление уже снято", 404)
        if ad["user_id"] == uid:
            return err("На своё объявление жаловаться нельзя")
        # Антиспам: не больше 5 открытых жалоб и не чаще раза в сутки на одно объявление
        open_n = B.q("SELECT COUNT(*) AS n FROM reports WHERE user_id=? AND status='open'",
                     (uid,), "one")["n"]
        if open_n >= 5:
            return err("Слишком много жалоб — дождись, пока штаб разберёт текущие", 429)
        prev = B.q("SELECT created_at FROM reports WHERE ad_id=? AND user_id=?", (ad["id"], uid), "one")
        if prev and int(time.time()) - int(prev["created_at"]) < 86400:
            return err("Ты уже жаловался на это объявление — подожди сутки", 429)
        B.q("""INSERT INTO reports (ad_id, user_id, reason, status, created_at) VALUES (?,?,?,'open',?)
               ON CONFLICT(ad_id,user_id) DO UPDATE SET reason=excluded.reason,status='open',created_at=excluded.created_at""",
            (ad["id"], uid, reason, int(time.time())))
        n = B.q("SELECT COUNT(*) AS n FROM reports WHERE ad_id=? AND status='open'", (ad["id"],), "one")["n"]
        await notify_mod(
            "// <b>жалоба</b>\n━━━━━━━━━━━━━━━\n\n"
            f"<b>объявление #{ad['id']}</b>\n"
            f"{B.esc(ad['title'])}\n"
            f"{B.esc(ad['category'])} · {B.esc(B.price_label(ad['price']) or 'без цены')}\n\n"
            f"автор: id {ad['user_id']}\n"
            f"пожаловался: id {uid}\n"
            f"причина: {B.esc(reason) or '—'}\n"
            f"открытых жалоб: {n}", keep=True)
        if n >= 3 and B.q("UPDATE ads SET status='pending', channel_msg_ids='[]', moderation_msg_ids='[]', moderated_by=0, moderated_at=0 WHERE id=? AND status='active' AND (expires_at=0 OR expires_at>?)",
                          (ad["id"], int(time.time())), "rows"):
            await B.remove_from_channel(bot, ad)
            fresh = B.get_ad(ad["id"])
            who = f"@{fresh['username']}" if fresh.get("username") else "без @username"
            try:
                await B.deliver_to_moderation(bot, fresh, who)
            except Exception as e:
                logging.warning("Не удалось отправить объявление #%s в модерацию после жалоб: %s", ad["id"], e)
            B.log_moderation(ad["id"], 0, "auto_pending_reports", f"жалоб: {n}", 0)
        return web.json_response({"ok": True})

    async def bug_report(request):
        uid = request["user"]["id"]
        try:
            text = B.clean((await request.json()).get("text", ""))[:1000]
        except Exception:
            return err("Ошибка")
        if len(text) < 3:
            return err("Опиши баг чуть подробнее")
        if B.has_junk(text):
            return err("Убери мусорные символы")
        if B.URL_RE.search(text):
            return err("Ссылки в репорте запрещены")
        now = time.time()
        if now - BUG_LAST.get(uid, 0) < 60:
            return err("Подожди минуту перед следующим репортом", 429)
        BUG_LAST[uid] = now
        await notify_mod(
            "// <b>репорт о баге</b>\n━━━━━━━━━━━━━━━\n\n"
            f"от: id {uid}\n"
            f"{B.esc(text)}", keep=True)
        return web.json_response({"ok": True})

    async def queue(request):
        need(request, True)   # Штаб — только для админов; модераторы решают в группе
        now = int(time.time())
        items = []
        for r in B.q(AD_SQL + "WHERE status='pending' ORDER BY id LIMIT 50", fetch="all"):
            a = B.unpack(r)
            c = card(a, now)
            c["author"] = f"{'@' + a['username'] if a['username'] else 'без ника'} (id {a['user_id']})"
            c["phone"] = a["contact"]
            c["game_phone"] = a.get("game_phone") or ""
            items.append(c)
        reviews = []
        for r in B.q("""SELECT rv.id, rv.ad_id, rv.rating, rv.text, rv.tips, rv.ts, rv.user_id,
                        rv.seller_id, u.display_name, u.game_nick, a.title AS ad_title
                      FROM reviews rv
                      LEFT JOIN users u ON u.user_id=rv.user_id
                      LEFT JOIN ads a ON a.id=rv.ad_id
                      WHERE rv.status='pending' ORDER BY rv.ts LIMIT 50""", fetch="all"):
            reviews.append({"id": r["id"], "ad_id": r["ad_id"], "ad": B.dec(r["ad_title"] or ""),
                            "rating": r["rating"], "text": B.dec(r["text"] or ""),
                            "tips": B.dec(r["tips"] or ""), "ts": r["ts"],
                            "user_id": r["user_id"], "seller_id": r["seller_id"],
                            "author": pubtxt(B.dec(r["game_nick"] or "")) or pubtxt(r["display_name"]) or f"id {r['user_id']}"})
        return web.json_response({"items": items, "reviews": reviews, "readonly": True})

    async def staff_act(request):
        """Решения по объявлениям из штаба: одобрить / отклонить / бан автора."""
        uid = need(request)
        try:
            d = await request.json()
            ad = B.get_ad(int(d.get("id", 0)))
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        action = d.get("action")
        reason = B.clean(d.get("reason", ""))[:200]

        if action == "ok":
            if not ad:
                return err("Объявление не найдено", 404)
            if ad["status"] != "pending":
                return err("Уже обработано другим модератором", 409)
            ok, msg = await B.approve_ad(bot, ad, uid)
            if not ok:
                return err(msg or "Не удалось одобрить", 409)
            return web.json_response({"ok": True, "action": "approved"})

        if action == "no":
            if not ad:
                return err("Объявление не найдено", 404)
            if ad["status"] != "pending":
                return err("Уже обработано другим модератором", 409)
            ok, msg = await B.reject_ad(bot, ad, uid, reason or "Отклонено из штаба")
            if not ok:
                return err(msg or "Не удалось отклонить", 409)
            return web.json_response({"ok": True, "action": "rejected", "reason": reason})

        if action == "ban":
            if not B.is_admin(uid):
                return err("Банить может только админ", 403)
            if not ad:
                return err("Объявление не найдено", 404)
            if B.role_name(ad["user_id"]) != "user":
                return err("Нельзя банить сотрудника")
            removed = await B.do_ban(bot, ad["user_id"], 0, "бан из панели", uid)
            B.log_moderation(ad["id"], uid, "ban_author", "бан из панели", 0)
            return web.json_response({"ok": True, "removed": removed})

        return err("Неизвестное действие")

    async def staff_review_act(request):
        """Модерация отзывов из панели штаба — то же, что кнопки в группе."""
        uid = need(request)
        try:
            d = await request.json()
            rid, action = int(d.get("id", 0)), d.get("action")
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        rev = B.q("SELECT * FROM reviews WHERE id=?", (rid,), "one")
        if not rev or rev["status"] != "pending":
            return err("Уже обработано другим модератором", 409)
        ad = B.get_ad(rev["ad_id"])
        title = ad["title"] if ad else "объявление"
        who = await B.actor_name(bot, uid)
        if action == "ok":
            B.q("UPDATE reviews SET status='active' WHERE id=? AND status='pending'", (rid,))
            B.award_xp(rev["seller_id"], f"review_seller:{rid}", 5, title)
            B.award_xp(rev["user_id"], f"review_given:{rid}", 2, title)
            note = (f"{B.BRAND}\n{B.DIV}\n\n// <b>новый отзыв</b>\n\n"
                    f"По объявлению #{rev['ad_id']} — оценка {rev['rating']} из 5")
            rt = B.dec(rev["text"] or "")
            tips = B.dec(rev["tips"] or "")
            if rt:
                note += "\n«" + B.esc(rt) + "»"
            if tips:
                note += "\n\nСовет покупателям: " + B.esc(tips)
            try:
                await bot.send_message(rev["seller_id"], note)
            except Exception:
                pass
            B.log_moderation(rev["ad_id"], uid, "review_ok", "", 0)
            await B.mod_log(bot, B.log_block("Отзыв одобрен из панели",
                                             ("отзыв", f"#{rid}"), ("объявление", f"#{rev['ad_id']}"),
                                             ("кем", B.esc(who)), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True, "action": "approved"})
        if action == "no":
            B.q("DELETE FROM reviews WHERE id=? AND status='pending'", (rid,))
            try:
                await bot.send_message(rev["user_id"],
                                       f"{B.BRAND}\n{B.DIV}\n\n// <b>отзыв отклонён</b>\n\n"
                                       f"Твой отзыв к объявлению #{rev['ad_id']} не прошёл проверку и не опубликован.")
            except Exception:
                pass
            B.log_moderation(rev["ad_id"], uid, "review_no", "", 0)
            await B.mod_log(bot, B.log_block("Отзыв отклонён из панели",
                                             ("отзыв", f"#{rid}"), ("объявление", f"#{rev['ad_id']}"),
                                             ("кем", B.esc(who)), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True, "action": "rejected"})
        return err("Неизвестное действие")

    async def admin_mod(request):
        need(request, True)
        try:
            d = await request.json()
            i = int(d["id"])
        except (ValueError, KeyError, TypeError):
            return err("Укажи числовой ID")
        if i <= 0:
            return err("Укажи числовой ID")
        if d.get("on"):
            B.q("INSERT OR IGNORE INTO mods (user_id) VALUES (?)", (i,))
        else:
            B.q("DELETE FROM mods WHERE user_id=?", (i,))
        await B.mod_log(bot, B.log_block("Модератор " + ("выдан" if d.get("on") else "снят"),
                                         ("игрок", f"id {i}"),
                                         ("кем", f"id {request['user']['id']}"),
                                         ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    async def admin_privilege(request):
        need(request, True)
        try:
            d = await request.json()
            who = str(d["who"]).strip()
        except (ValueError, KeyError, TypeError):
            return err("Укажи @username или ID")
        priv = B.PRIV_ALIASES.get(str(d.get("priv", "")).strip().lower(), None)
        if priv is None:
            return err("Привилегия: ютубер, стример, галочка или «нет»")
        uid = B.resolve_uid(who)
        has_user = bool(uid and B.q("SELECT 1 FROM users WHERE user_id=?", (uid,), "one"))
        # Галочка «за помощь проекту» — ТОЛЬКО владелец (OWNER_ID из env).
        # Проверяем права НАЖАВШЕГО (request.user.id), а не получателя.
        if priv in ("verified", "verified0"):
            actor = request["user"]["id"]
            if not B.is_owner(actor):
                return err("Галочку «за помощь проекту» выдаёт только владелец проекта")
            val = "1" if priv == "verified" else "0"
            label = "выдана" if val == "1" else "снята"
            if has_user:
                B.q("UPDATE users SET verified=? WHERE user_id=?", (int(val), uid))
            else:
                name = who.lstrip("@").lower()
                if not re.match(r"^[A-Za-z0-9_]{5,32}$", name):
                    return err("Пользователь не найден — проверь @username")
                B.queue_grant(B.uhash(name), "verified", val, request["user"]["id"])
            await B.mod_log(bot, B.log_block("Галочка проекта",
                                             ("игрок", who), ("статус", label),
                                             ("кем", f"id {request['user']['id']}"),
                                             ("когда", B.fmt_msk())))
            return web.json_response({"ok": True, "pending": not has_user})
        if not has_user:
            name = who.lstrip("@").lower()
            if re.match(r"^[A-Za-z0-9_]{5,32}$", name):
                B.queue_grant(B.uhash(name), "priv", priv, request["user"]["id"])
                await B.mod_log(bot, B.log_block("Привилегия поставлена в очередь",
                                                 ("игрок", f"@{name}"),
                                                 ("привилегия", priv or "снята"),
                                                 ("применится", "при первом входе игрока"),
                                                 ("кем", f"id {request['user']['id']}"),
                                                 ("когда", B.fmt_msk())))
                return web.json_response({"ok": True, "pending": True})
            return err("Пользователь не найден — проверь @username")
        B.q("UPDATE users SET privilege=? WHERE user_id=?", (priv, uid))
        await B.mod_log(bot, B.log_block("Привилегия изменена",
                                         ("игрок", f"id {uid}"), ("привилегия", priv or "снята"),
                                         ("кем", f"id {request['user']['id']}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    async def admin_role(request):
        uid = need(request, True)
        try:
            d = await request.json()
            who = str(d["who"]).strip()
        except (ValueError, KeyError, TypeError):
            return err("Укажи @username или ID")
        role = str(d.get("role", "")).strip().lower()
        if role not in ("admin", "mod", "support", "dev", "creator", "user"):
            return err("Роль: admin, mod, support, dev, creator или user")
        if not B.is_admin(uid):
            return err("Ролями управляют только админы")
        target = B.resolve_uid(who)
        if target and target == uid:
            return err("Нельзя выдать роль себе")
        has_user = bool(target and B.q("SELECT 1 FROM users WHERE user_id=?", (target,), "one"))
        if not has_user and not str(who).lstrip("-").isdigit():
            name = str(who).lstrip("@").lower()
            if re.match(r"^[A-Za-z0-9_]{5,32}$", name):
                allowed = ((role == "admin" or role == "creator") and B.is_owner(uid)) or \
                          (role in ("mod", "support", "dev") and B.is_admin(uid))
                if not allowed:
                    return err("Недостаточно прав для этой роли")
                label = {"admin": "админ", "creator": "создатель", "dev": "кодер",
                         "mod": "модератор", "support": "поддержка"}.get(role, role)
                B.queue_grant(B.uhash(name), role, "", uid)
                await B.mod_log(bot, B.log_block("Роль поставлена в очередь",
                                                 ("игрок", f"@{name}"), ("роль", label),
                                                 ("применится", "при первом входе игрока"),
                                                 ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
                return web.json_response({"ok": True, "pending": True})
            return err("Пользователь не найден — проверь @username")
        if not has_user:
            return err("Пользователь не найден — у него ещё нет профиля на доске")
        if role == "admin":
            if not B.is_owner(uid):
                return err("Админку выдаёт только владелец")
            res = B.set_admin(who, True, uid)
            return err(res) if res != "ok" else web.json_response({"ok": True})
        if role == "creator":
            if not B.is_owner(uid):
                return err("Создателя выдаёт только владелец")
            if B.is_owner(target):
                return err("Владельца понизить нельзя")
            B.q("INSERT OR IGNORE INTO creators (user_id, added_by, ts) VALUES (?,?,?)",
                (target, uid, int(time.time())))
            await B.mod_log(bot, B.log_block("Выдана роль: создатель",
                                             ("игрок", f"id {target}"), ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True})
        if role == "dev":
            if B.is_owner(target) or B.is_creator(target):
                return err("Старшему составу роль кодера не нужна")
            B.q("INSERT OR IGNORE INTO devs (user_id, added_by, ts) VALUES (?,?,?)",
                (target, uid, int(time.time())))
            await B.mod_log(bot, B.log_block("Выдана роль: кодер",
                                             ("игрок", f"id {target}"), ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True})
        if B.is_owner(target):
            return err("Владельца снять нельзя")
        if role == "mod":
            if not B.is_admin(uid):
                return err("Недостаточно прав")
            B.q("INSERT OR IGNORE INTO mods (user_id) VALUES (?)", (target,))
            await B.mod_log(bot, B.log_block("Выдана роль: модератор",
                                             ("игрок", f"id {target}"), ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True})
        if role == "support":
            if not B.is_admin(uid):
                return err("Недостаточно прав")
            if B.is_mod(target):
                return err("У сотрудника выше по роли поддержка не нужна")
            B.q("INSERT OR IGNORE INTO supporters (user_id) VALUES (?)", (target,))
            await B.mod_log(bot, B.log_block("Выдана роль: поддержка",
                                             ("игрок", f"id {target}"), ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True})
        if B.is_admin(target) and not B.is_owner(uid):
            return err("Админа снимает только владелец")
        if B.is_creator(target):
            if not B.is_owner(uid):
                return err("Создателя снимает только владелец")
            B.q("DELETE FROM creators WHERE user_id=?", (target,))
        B.q("DELETE FROM devs WHERE user_id=?", (target,))
        B.q("DELETE FROM mods WHERE user_id=?", (target,))
        B.q("DELETE FROM supporters WHERE user_id=?", (target,))
        if B.is_admin(target):
            B.q("DELETE FROM admins WHERE user_id=?", (target,))
        await B.mod_log(bot, B.log_block("Роль снята",
                                         ("игрок", f"id {target}"), ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    async def owner_admin(request):
        uid = need(request, owner=True)
        try:
            d = await request.json()
            target = str(d["who"]).strip()
        except (ValueError, KeyError, TypeError):
            return err("Укажи @username или ID")
        res = B.set_admin(target, bool(d.get("on")), uid)
        if res != "ok":
            return err(res)
        return web.json_response({"ok": True})

    async def admin_vip(request):
        uid = need(request, True)
        try:
            d = await request.json()
            i, days = int(d["id"]), max(0, int(d.get("days") or 0))
        except (ValueError, KeyError, TypeError):
            return err("Укажи номер объявления и дни")
        until = int(time.time()) + days * 86400 if days > 0 else 0
        if not B.q("UPDATE ads SET vip_until=? WHERE id=? AND status='active' AND (expires_at=0 OR expires_at>?)",
                   (until, i, int(time.time())), "rows"):
            return err("Активное объявление не найдено", 404)
        await B.mod_log(bot, B.log_block("ТОП выдан админом",
                                         ("объявление", f"#{i}"), ("срок", f"{days} дн"),
                                         ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    async def admin_overview(request):
        need(request, True)
        ads = {r["status"]: r["n"] for r in B.q("SELECT status, COUNT(*) AS n FROM ads GROUP BY status", fetch="all")}
        users = B.q("SELECT COUNT(*) AS total, SUM(banned=1) AS banned FROM users", fetch="one") or {}
        reports = B.q("SELECT COUNT(*) AS n FROM reports WHERE status='open'", fetch="one")["n"]
        review_reports = B.q("SELECT COUNT(*) AS n FROM review_reports WHERE status='open'", fetch="one")["n"]
        rows = B.q("SELECT * FROM moderation_log ORDER BY id DESC LIMIT 20", fetch="all")
        log = [_modlog_row(r) for r in rows]
        modchat_ok, modchat_lines = await B.moderation_diagnostic(bot)
        return web.json_response({
            "ads": ads, "users": {"total": users.get("total") or 0, "banned": users.get("banned") or 0},
            "reports": reports, "review_reports": review_reports,
            "moderation_chat": modchat_ok, "moderation_info": modchat_lines[-1] if modchat_lines else "",
            "modlog": log,
        })

    async def admin_users(request):
        need(request, True)
        needle = (request.query.get("q") or "").strip().lstrip("@")
        where, args = "1=1", []
        if needle:
            by_name = B.resolve_uid(needle) if not needle.lstrip("-").isdigit() else 0
            if needle.lstrip("-").isdigit():
                where, args = "u.user_id=?", [int(needle)]
            elif by_name:
                where, args = "(u.user_id=? OR u.display_name LIKE ?)", [by_name, f"%{needle[:40]}%"]
            else:
                where, args = "u.display_name LIKE ?", [f"%{needle[:40]}%"]
        rows = B.q(f"""SELECT u.user_id, u.display_name, u.xp, u.level, u.banned, u.ban_until, u.first_seen, u.privilege,
                       (SELECT COUNT(*) FROM ads a WHERE a.user_id=u.user_id) AS ads_total,
                       (SELECT COUNT(*) FROM ads a WHERE a.user_id=u.user_id AND a.status='active') AS ads_active,
                       (SELECT COUNT(*) FROM ads a WHERE a.user_id=u.user_id AND a.status='sold') AS ads_sold,
                       (SELECT COUNT(*) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active') AS reviews,
                       (SELECT ROUND(AVG(r.rating),1) FROM reviews r WHERE r.seller_id=u.user_id AND r.status='active') AS rating
                     FROM users u WHERE {where} ORDER BY u.last_seen DESC LIMIT 50""", args, "all")
        now = int(time.time())
        for r in rows:
            r["banned"] = bool(r["banned"] and (not r["ban_until"] or r["ban_until"] > now))
            r["role"] = B.role_name(r["user_id"])
        return web.json_response({"items": rows})

    async def admin_staff_online(request):
        need(request, True)
        now = int(time.time())
        ids = sorted(B.staff_ids())
        if not ids:
            return web.json_response({"items": [], "now": now})
        marks = ",".join("?" * len(ids))
        rows = B.q(f"""SELECT user_id, display_name, avatar_url, last_active, privilege
                      FROM users WHERE user_id IN ({marks})""", tuple(ids), "all")
        by_id = {r["user_id"]: r for r in rows}
        online_cut = now - 300   # активность за последние 5 минут = «в сети»
        items = []
        for uid in ids:
            r = by_id.get(uid) or {}
            role = B.role_name(uid)
            last = r.get("last_active") or 0
            items.append({"id": uid, "name": r.get("display_name") or f"Игрок {uid}",
                          "avatar": r.get("avatar_url") or "", "role": role,
                          "privilege": r.get("privilege") or "",
                          "active": last, "online": last >= online_cut})
        items.sort(key=lambda x: (not x["online"], -x["active"]))
        return web.json_response({"items": items, "now": now})

    async def admin_team(request):
        """Команда (staff) + обладатели привилегий и галочки — для раздела «Команда» в штабе."""
        need(request, True)
        now = int(time.time())
        ids = set(B.staff_ids())
        meta = {}   # uid -> {role, privilege, verified}
        for tbl, label in (("creators", "creator"), ("admins", "admin"), ("devs", "dev"),
                           ("mods", "mod"), ("supporters", "support")):
            for r in B.q(f"SELECT user_id FROM {tbl}", fetch="all"):
                meta[r["user_id"]] = {"role": label}
        for uid in B.OWNER_IDS:
            ids.add(uid)
            meta[uid] = {"role": "owner"}   # владелец важнее любой роли из таблиц
        for uid in B.ADMIN_IDS - B.OWNER_IDS:
            ids.add(uid)
            meta.setdefault(uid, {"role": "admin"})
        for r in B.q("SELECT user_id, privilege, verified FROM users WHERE privilege<>'' OR verified=1", fetch="all"):
            ids.add(r["user_id"])
            m = meta.setdefault(r["user_id"], {"role": ""})
            m["privilege"] = r["privilege"] or ""
            m["verified"] = bool(r["verified"])
        for m in meta.values():
            m.setdefault("privilege", "")
            m.setdefault("verified", False)
        if not ids:
            return web.json_response({"items": []})
        marks = ",".join("?" * len(ids))
        rows = B.q(f"""SELECT user_id, display_name, avatar_url, last_active
                      FROM users WHERE user_id IN ({marks})""", tuple(ids), "all")
        by_id = {r["user_id"]: r for r in rows}
        online_cut = now - 300
        items = []
        for uid in ids:
            r = by_id.get(uid) or {}
            m = meta.get(uid) or {}
            last = r.get("last_active") or 0
            items.append({"id": uid, "name": r.get("display_name") or f"Игрок {uid}",
                          "avatar": r.get("avatar_url") or "",
                          "role": m.get("role") or (B.role_name(uid) if uid in by_id else ""),
                          "privilege": m.get("privilege") or "", "verified": bool(m.get("verified")),
                          "active": last, "online": last >= online_cut})
        role_rank = {"owner": 0, "creator": 1, "admin": 2, "dev": 3, "mod": 4, "support": 5}
        items.sort(key=lambda x: (role_rank.get(x["role"], 9), not x["online"], -x["active"], x["name"]))
        return web.json_response({"items": items})

    async def admin_bans(request):
        need(request, True)
        now = int(time.time())
        rows = B.q("""SELECT user_id, display_name, ban_until, reason FROM users
                       WHERE banned=1 AND (ban_until=0 OR ban_until>?) ORDER BY last_seen DESC LIMIT 100""",
                  (now,), "all")
        for r in rows:
            r["reason"] = B.dec(r["reason"]) if r["reason"] else ""
        return web.json_response({"items": rows})

    async def admin_user_act(request):
        need(request, True)
        try:
            d = await request.json()
        except (ValueError, KeyError, TypeError):
            return err("Некорректный запрос")
        who = str(d.get("who") or "").strip()
        if who:
            uid = B.resolve_uid(who)
            if not uid:
                return err("Пользователь не найден — проверь @username или ID")
        else:
            try:
                uid = int(d["id"])
            except (ValueError, KeyError, TypeError):
                return err("Укажи ID пользователя")
        action = d.get("action")
        if action == "ban":
            if uid == request["user"]["id"]:
                return err("Нельзя забанить самого себя")
            if B.role_name(uid) != "user":
                return err("Нельзя банить сотрудника — у игрока есть роль")
            try:
                hours = max(0, int(d.get("hours") or 0))
            except (ValueError, TypeError):
                return err("Срок бана: целое число часов")
            reason = B.clean(d.get("reason", ""))[:200]
            removed = await B.do_ban(bot, uid, hours, reason, request["user"]["id"])
            if removed < 0:
                return err("Бан не выполнен: недостаточно прав или сотрудник защищён", 403)
            await B.mod_log(bot, B.log_block("Пользователь забанен",
                                             ("игрок", f"id {uid}"), ("срок", f"{hours or 'навсегда'} ч"),
                                             ("причина", B.esc(reason) or "—"),
                                             ("кем", f"id {request['user']['id']}"), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True, "removed": removed})
        if action == "unban":
            B.q("UPDATE users SET banned=0, ban_until=0 WHERE user_id=?", (uid,))
            if B.CHANNEL_ID:
                try:
                    await bot.unban_chat_member(B.CHANNEL_ID, uid, only_if_banned=True)
                except Exception:
                    pass
            u = B.q("SELECT display_name FROM users WHERE user_id=?", (uid,), "one") or {}
            who = await B.actor_name(bot, request["user"]["id"])
            await notify_mod("// <b>модерация</b>\n━━━━━━━━━━━━━━━\n\n"
                             "// <b>разбан</b>\n\n"
                             f"Игрок: {B.esc(u.get('display_name') or ('id ' + str(uid)))} (id {uid})\n"
                             f"выполнил: {B.esc(who)} · {B.fmt_msk()}", keep=True)
            return web.json_response({"ok": True})
        return err("Неизвестное действие")

    async def admin_reports(request):
        need(request, support=True)   # жалобы — зона поддержки
        ads = []
        for r in B.q("SELECT * FROM reports WHERE status='open' ORDER BY created_at DESC LIMIT 50", fetch="all"):
            ad = B.get_ad(r["ad_id"])
            ads.append({"id": r["id"], "ad_id": r["ad_id"], "title": ad["title"] if ad else "?",
                        "status": ad["status"] if ad else "?", "user_id": r["user_id"],
                        "reason": r["reason"], "ts": r["created_at"]})
        reviews = []
        for r in B.q("""SELECT rr.id, rr.review_id, rr.user_id, rr.reason, rr.created_at,
                        rv.rating, rv.text, rv.ad_id, rv.seller_id
                      FROM review_reports rr JOIN reviews rv ON rv.id=rr.review_id
                      WHERE rr.status='open' ORDER BY rr.created_at DESC LIMIT 50""", fetch="all"):
            reviews.append({"id": r["id"], "review_id": r["review_id"], "ad_id": r["ad_id"],
                            "seller_id": r["seller_id"], "user_id": r["user_id"], "rating": r["rating"],
                            "text": B.dec(r["text"]), "reason": r["reason"], "ts": r["created_at"]})
        return web.json_response({"ads": ads, "reviews": reviews})

    async def admin_report_close(request):
        need(request, support=True)
        try:
            d = await request.json()
            kind, rid = d["kind"], int(d["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        table = "reports" if kind == "ad" else "review_reports" if kind == "review" else None
        if not table:
            return err("Неизвестный тип")
        row = B.q(f"SELECT user_id FROM {table} WHERE id=?", (rid,), "one")
        reply = B.clean(str(d.get("reply") or ""))[:500]
        B.q(f"UPDATE {table} SET status='closed' WHERE id=?", (rid,))
        notified = False
        if row and row["user_id"]:
            try:
                txt = "Твоя жалоба рассмотрена."
                if reply:
                    txt += f"\n\nОтвет штаба: {reply}"
                await bot.send_message(row["user_id"], txt)
                notified = True
            except Exception as e:
                logging.info("Не удалось уведомить жалобщика %s: %s", row["user_id"], e)
        await B.mod_log(bot, B.log_block("Жалоба закрыта",
                                         ("тип", "на объявление" if kind == "ad" else "на отзыв"),
                                         ("id", f"#{rid}"), ("кем", f"id {request['user']['id']}"),
                                         ("когда", B.fmt_msk())))
        return web.json_response({"ok": True, "notified": notified})

    async def admin_ad_remove(request):
        uid = need(request, True)
        try:
            d = await request.json()
            ad = B.get_ad(int(d.get("id", 0)))
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if not ad:
            return err("Объявление не найдено", 404)
        await B.remove_from_channel(bot, ad)
        await B.remove_moderation_message(bot, ad)
        B.q("UPDATE ads SET status='removed', moderated_by=?, moderated_at=? WHERE id=?",
            (uid, int(time.time()), ad["id"]))
        B.log_moderation(ad["id"], uid, "remove", B.clean(d.get("reason", ""))[:200], 0)
        who = await B.actor_name(bot, uid)
        await B.mod_log(bot, B.log_block("Объявление удалено",
                                         ("id", f"#{ad['id']}"), ("название", f"«{B.esc(ad['title'])}»"),
                                         ("тип", "аренда" if (ad.get("kind") or "sell") == "rent" else ("покупка" if (ad.get("kind") or "sell") == "buy" else "продажа")),
                                         ("категория", B.esc(ad["category"]) + (f" · {B.esc(ad['subcategory'])}" if ad.get("subcategory") else "")),
                                         ("цена", B.esc(B.price_label(ad["price"]))),
                                         ("автор", f"{B.esc(B.ad_author(ad))} · id {ad['user_id']}"),
                                         ("причина", B.esc(B.clean(d.get('reason', ''))[:200]) or "—"),
                                         ("выполнил", f"{B.esc(who)} · id {uid}"), ("когда", B.fmt_msk())))
        try:
            await bot.send_message(ad["user_id"], f"Администратор снял твоё объявление «{B.esc(ad['title'])}» с доски.")
        except Exception:
            pass
        return web.json_response({"ok": True})

    async def admin_review_delete(request):
        need(request, True)
        try:
            rid = int((await request.json())["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        B.q("DELETE FROM review_reports WHERE review_id=?", (rid,))
        rev = B.q("SELECT * FROM reviews WHERE id=?", (rid,), "one")
        B.q("DELETE FROM reviews WHERE id=?", (rid,))
        await B.mod_log(bot, B.log_block("Отзыв удалён",
                                         ("id", f"#{rid}"),
                                         ("оценка", rev["rating"] if rev else "—"),
                                         ("текст", B.esc(B.dec(rev["text"]))[:80] if rev else "—"),
                                         ("кем", f"id {request['user']['id']}"),
                                         ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    MOD_ACTIONS = {"approve": "одобрил", "reject": "отклонил", "remove": "удалил",
                   "review_ok": "одобрил отзыв", "review_no": "отклонил отзыв",
                   "approve_recovered": "одобрил (восстановлено)", "ban_author": "забанил автора",
                   "auto_pending_reports": "жалоб стало много — на проверку",
                   "self_remove": "продавец снял сам", "edit": "отредактировал"}

    def _modlog_row(r):
        ad = B.get_ad(r["ad_id"])
        actor = B.q("SELECT display_name FROM users WHERE user_id=?", (r["actor_id"],), "one") or {}
        return {"ad_id": r["ad_id"], "title": ad["title"] if ad else "(объявление удалено)",
                "actor": r["actor_id"], "actor_name": pubtxt(actor.get("display_name")) or f"id {r['actor_id']}",
                "action": r["action"], "action_label": MOD_ACTIONS.get(r["action"], r["action"]),
                "reason": r["reason"], "ts": r["ts"]}

    async def admin_modlog(request):
        need(request, True)
        rows = B.q("SELECT * FROM moderation_log ORDER BY id DESC LIMIT 100", fetch="all")
        return web.json_response({"items": [_modlog_row(r) for r in rows]})

    async def admin_categories(request):
        need(request, True)
        rows = B.q("SELECT * FROM categories ORDER BY sort, name", fetch="all")
        custom = {r["name"]: r for r in rows}
        names = list(dict.fromkeys(B.CATEGORIES + [r["name"] for r in rows]))
        items = []
        for name in names:
            n = B.q("SELECT COUNT(*) AS n FROM ads WHERE category=?", (name,), "one")["n"]
            items.append({"name": name, "ads": n, "custom": name in custom,
                          "active": name in B.CATEGORIES or bool(custom.get(name, {}).get("active"))})
        return web.json_response({"items": items})

    async def admin_category(request):
        uid = need(request, True)
        try:
            d = await request.json()
            name, on = B.clean(d["name"])[:B.MAX_CATEGORY], bool(d.get("on"))
        except (ValueError, KeyError, TypeError):
            return err("Укажи категорию")
        if not 2 <= len(name) <= B.MAX_CATEGORY or B.URL_RE.search(name) or B.ACC_RE.search(name) or B.has_junk(name):
            return err("Категория: 2–40 символов, без ссылок")
        if name in B.CATEGORIES:
            return err("Базовую категорию нельзя выключить")
        ads_cache['payload'] = None
        if on:
            B.q("INSERT INTO categories (name, active, sort, created_by, ts) VALUES (?,1,999,?,?) "
                "ON CONFLICT(name) DO UPDATE SET active=1", (name, uid, int(time.time())))
        else:
            B.q("UPDATE categories SET active=0 WHERE name=?", (name,))
        await B.mod_log(bot, B.log_block("Категория изменена",
                                         ("категория", f"«{B.esc(name)}»"),
                                         ("статус", "включена" if on else "выключена"),
                                         ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    publishing = set()

    async def describe_listing(request):
        if request.content_length is not None and request.content_length > 8192:
            return err('Слишком много данных для описания', 400)
        try:
            raw = await request.content.readexactly(request.content_length) if request.content_length is not None else await request.content.read(8193)
            if len(raw) > 8192 or not request.content.at_eof():
                return err('Слишком много данных для описания', 400)
            data = json.loads(raw)
            context = listing_description.prepare(data, B.category_list(), B.CAT_SUBS)
            # Validate the actual data used by the local category template.
            clean_text = json.dumps(context, ensure_ascii=False)
            if B.URL_RE.search(clean_text) or B.has_junk(clean_text):
                return err('В описании запрещены ссылки и посторонние символы', 400)
        except (ValueError, TypeError, KeyError, asyncio.IncompleteReadError) as exc:
            return err(str(exc) if isinstance(exc, ValueError) else 'Некорректные данные описания', 400)
        return web.json_response(listing_description.generate(context))

    async def create(request):
        uid = request['user']['id']
        if uid in publishing:
            return err('Объявление уже отправляется',409)
        publishing.add(uid)
        try:
            return await create_listing(request)
        finally:
            publishing.discard(uid)

    async def create_listing(request):
        user = request["user"]
        uid = user["id"]
        if request.content_type != 'multipart/form-data':
            return err('Отправьте объявление через форму публикации', 400)
        if B.q("SELECT COUNT(*) AS n FROM ads WHERE user_id=? AND status IN ('pending','publishing')", (uid,), "one")["n"] >= B.MAX_PENDING:
            return web.json_response({"error": "У тебя уже есть объявления на проверке"}, status=400)
        if B.q("SELECT COUNT(*) AS n FROM ads WHERE user_id=? AND created_at>?", (uid, int(time.time()) - 86400), "one")["n"] >= B.MAX_PER_DAY:
            asyncio.create_task(sys_notice(uid, "limit", "Лимит публикаций",
                "На сегодня лимит исчерпан — возвращайся завтра."))
            return web.json_response({"error": "На сегодня лимит исчерпан — возвращайся завтра"}, status=400)
        if B.AD_INTERVAL:
            last_ad = B.q("SELECT MAX(created_at) AS t FROM ads WHERE user_id=?", (uid,), "one")
            wait = B.AD_INTERVAL - (int(time.time()) - int((last_ad or {}).get("t") or 0))
            if wait > 0:
                return web.json_response({"error": f"Следующее объявление можно подать через {wait // 60} мин {wait % 60} сек"}, status=429)
        data, files, skipped = {}, [], 0
        reader = await request.multipart()
        async for part in reader:
            if part.name in ("server","server_id"):
                if await read_part(part,32) != b"14":
                    return web.json_response({"error":"Доступен только сервер №14"},status=400)
                continue
            if part.name == "f":
                if len(files) >= B.MAX_PHOTOS:
                    return web.json_response({'error':'Слишком много фотографий'},status=400)
                blob = await read_part(part, 5_000_000)
                if blob:
                    files.append(blob)
                else:
                    skipped += 1
            elif part.name in ("kind", "category", "subcategory", "tg", "title", "price", "description", "phone", "nick", "game_phone", "duration", "tuning", "stage", "wear", "vehicle", "qty", "unit_price", "car_specs"):
                data[part.name] = B.clean((await read_part(part, 8192)).decode('utf-8')[:(2000 if part.name == "car_specs" else 700)])
        violation = listing_violation(data)
        if violation:
            return web.json_response({"error":violation},status=400)
        cat, title, price, desc, phone = (data.get(k, "") for k in ("category", "title", "price", "description", "phone"))
        kind = data.get("kind") if data.get("kind") in ("buy", "rent") else "sell"
        price = re.sub(r"\D", "", price)[:20]   # цена — только цифры; точки/пробелы-разделители убираем
        nick, gphone = data.get("nick", ""), B.game_phone_digits(data.get("game_phone", ""))
        subcat = data.get("subcategory", "")[:B.MAX_CATEGORY]
        subs = B.CAT_SUBS.get(cat, [])
        tuning, stage, wear = (data.get(k, "")[:200] for k in ("tuning", "stage", "wear"))
        vehicle = data.get("vehicle", "")[:120]
        if cat != "Транспорт":
            tuning = stage = wear = vehicle = ""
        if kind == "buy":
            tuning = stage = wear = ""
        try:
            car_specs = validate_car_specs(B, data.get("car_specs", {})) if cat == "Транспорт" and kind == "sell" else "{}"
        except ValueError as exc:
            return web.json_response({"error": str(exc)}, status=400)
        # Кейсы: цена = количество × цена за штуку — считаем на сервере, клиенту не верим
        qty, unit_price, case_err = 1, 0, None
        if cat == "Кейсы":
            try:
                qty = int(re.sub(r"\D", "", data.get("qty", "")) or 0)
                unit_price = int(re.sub(r"\D", "", data.get("unit_price", "")) or 0)
            except ValueError:
                qty, unit_price = 0, 0
            if not 1 <= qty <= 999 or not 1 <= unit_price <= 1_000_000_000:
                case_err = "Кейс: количество от 1 до 999, цена за штуку — положительное число"
            elif qty * unit_price > 1_000_000_000:
                case_err = "Итого больше 1.000.000.000 — уменьши количество или цену"
            else:
                price = str(qty * unit_price)
        else:
            qty, unit_price = 1, 0
        if wear:
            _wm = re.fullmatch(r"\s*(\d{1,3})\s*%?\s*", wear)
            if _wm:
                wear = f"{int(_wm.group(1))}%"
        name = author_username(user)
        if not name:
            return web.json_response({'error':'Укажите имя пользователя в Telegram'},status=400)
        if phone and phone.casefold() != '@'+name.casefold():
            return web.json_response({'error':'Можно указать только свой Telegram username'},status=400)
        phone = '@'+name if name and (phone or data.get('tg')!='0') else ''
        if not phone or cat not in B.category_list():
            return web.json_response({'error':'Проверьте категорию и согласие на показ Telegram-контакта'},status=400)
        err = None
        if not 2 <= len(cat) <= B.MAX_CATEGORY or B.ACC_RE.search(cat) or B.ACC_RE.search(title):
            err = f"Категория: от 2 до {B.MAX_CATEGORY} символов. Аккаунты продавать нельзя"
        elif subs and subcat not in subs:
            err = "Выбери подкатегорию из списка"
        elif kind == "rent" and not (cat == "Недвижимость" and subcat == "Огороды"):
            err = "Сдача в аренду доступна только для огородов"
        elif cat == "Транспорт" and kind == "sell" and "car_specs" in data and (not vehicle or not files):
            err = "Укажи марку и модель и добавь хотя бы одно фото автомобиля"
        elif case_err:
            err = case_err
        elif not subs and (len(subcat) > B.MAX_CATEGORY or B.URL_RE.search(subcat)):
            err = "Подкатегория указана неверно"
        elif not 3 <= len(title) <= 80:
            err = "Заголовок: от 3 до 80 символов"
        elif not re.fullmatch(r"\d{1,20}", price) or int(price) < 1:
            err = "Цена: только цифры больше нуля, например 5200000"
        elif not 10 <= len(desc) <= 400:
            err = "Описание: от 10 до 400 символов"
        elif phone and not B.CONTACT_RE.match(phone):
            err = "Контакт указан неверно"
        elif not nick or not B.NICK_RE.match(nick) or any(ch.isdigit() for ch in nick):
            err = "Ник в игре обязателен: латиница и подчёркивание, например Name_Surname"
        elif gphone and not B.GAME_PHONE_RE.match(gphone):
            err = "Номер в игре в формате 22-22-88"
        elif not (phone or nick or gphone):
            err = "Укажи ник или номер в игре, либо поставь @username в Telegram"
        elif wear and (not re.fullmatch(r"\d{1,3}%?", wear) or int(wear.rstrip("%")) > 100):
            err = "Износ: число от 0 до 100"
        elif any(B.has_junk(x) for x in (title, desc, vehicle, tuning, stage, wear, subcat)):
            err = "Убери эмодзи, иероглифы и мусорные символы из текста"
        elif skipped:
            err = "Не удалось принять фото: нужен JPEG, PNG или WebP до 5 МБ"
        elif any(B.URL_RE.search(x) for x in (cat, title, price, desc, vehicle)):
            err = "Ссылки в объявлении запрещены"
        if err:
            return web.json_response({"error": err}, status=400)
        # Антидубль: то же название+цена от этого пользователя за сутки не принимаем дважды.
        # title/price в базе зашифрованы — сравниваем после расшифровки по свежим объявлениям.
        tnorm = re.sub(r"\s+", " ", title.strip().lower())
        for r in B.q("""SELECT title, price FROM ads WHERE user_id=?
                        AND status IN ('pending','publishing','active') AND created_at>?""",
                     (uid, int(time.time()) - 86400), "all"):
            rt = B.dec(r["title"]) or r["title"] or ""
            rp = B.dec(r["price"]) or r["price"] or ""
            if (re.sub(r"\s+", " ", rt.strip().lower()) == tnorm and rp == price):
                return web.json_response({"error": "Такое объявление уже подано — отредактируй его в профиле"}, status=409)
        # Антиспам: то же объявление уже висит на проверке — не плодим дубли в очереди
        # модерации. Проверяем ДО сохранения фото, иначе файлы останутся мусором на диске.
        for r in B.q("SELECT title, price FROM ads WHERE user_id=? AND status='pending'", (uid,), "all"):
            if B.dec(r["title"]) == title and B.dec(r["price"]) == price:
                return web.json_response({"error": "Такое объявление уже на проверке — подожди решения модератора"}, status=409)
        paths, saved = [], []
        try:
            for blob in files:
                name = uuid.uuid4().hex + ".jpg"
                if not save_photo(blob, os.path.join(UPLOADS, name)):
                    raise ValueError("bad photo")
                saved.append(name)
                paths.append("f:uploads/" + name)
        except Exception as e:
            logging.warning("Объявление: фото не обработано (файлов: %d): %s: %s", len(files), type(e).__name__, e)
            for name in saved:
                try:
                    os.remove(os.path.join(UPLOADS, name))
                except OSError:
                    pass
            return web.json_response({"error": "Фото не подошло — загрузи JPG или PNG до 5 МБ"}, status=400)
        try:
            dur = int(data.get("duration", "0") or 0)
        except ValueError:
            dur = 0
        ttl = dur if dur in B.AD_TTL else B.DEFAULT_AD_TTL
        created = int(time.time())
        ad_id = B.q(
            """INSERT INTO ads (user_id, username, category, subcategory, title, price, description, photos, contact, game_phone, nick, status, created_at, expires_at, tuning, stage, wear, vehicle, kind, qty, unit_price, car_specs)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (uid, B.enc(user.get("username")), cat, subcat, B.enc(title), B.enc(price), B.enc(desc),
             B.enc(json.dumps(paths)), B.enc(phone), B.enc(B.fmt_game_phone(gphone)), B.enc(nick), "pending", created, created + ttl,
             tuning, stage, wear, vehicle, kind, qty, unit_price, B.enc(car_specs)))
        ad = B.get_ad(ad_id)
        who = f"@{user['username']}" if user.get("username") else "без @username"
        try:
            await B.deliver_to_moderation(bot, ad, who)
        except Exception as e:
            logging.error("Объявление #%s из Mini App не доставлено в модерацию: %s: %s", ad_id, type(e).__name__, e)
        await B.mod_log(bot, B.log_block("Новое объявление",
                                         ("id", f"#{ad_id}"), ("название", f"«{B.esc(title)}»"),
                                         ("категория", B.esc(cat) + (f" · {B.esc(subcat)}" if subcat else "")),
                                         ("тип", "аренда" if kind == "rent" else ("покупка" if kind == "buy" else "продажа")),
                                         ("цена", B.esc(price)), ("автор", f"{who} · id {uid}")))
        return web.json_response({"ok": True, "id": ad_id})

    async def ad_update(request):
        user = request["user"]
        uid = user["id"]
        files, kept_names, photos_set = [], None, False
        if "multipart" in request.headers.get("Content-Type", ""):
            data = {}
            reader = await request.multipart()
            async for part in reader:
                if part.name in ("server","server_id"):
                    if await read_part(part,32) != b"14":
                        return err("Доступен только сервер №14")
                    continue
                if part.name == "f":
                    if len(files) >= B.MAX_PHOTOS:
                        return err('Слишком много фотографий')
                    blob = await read_part(part, 5_000_000)
                    if not blob:
                        return err('Пустая фотография')
                    files.append(blob)
                elif part.name in ("id", "kind", "category", "subcategory", "tg", "title", "price", "description", "phone", "contact", "nick", "game_phone", "duration", "tuning", "stage", "wear", "vehicle", "qty", "unit_price", "photos", "car_specs"):
                    data[part.name] = (await read_part(part, 12000)).decode('utf-8')[:2000]
            d = data
            if "photos" in data:
                photos_set = True
                try:
                    kept_names = json.loads(data["photos"])
                except (ValueError, TypeError):
                    kept_names = None
                if not isinstance(kept_names, list) or not all(isinstance(x, str) for x in kept_names):
                    return err("Фото: некорректный список")
                kept_names = [x for x in kept_names if re.fullmatch(r"[0-9a-z]{8,64}\.jpg", x)]
        else:
            try:
                d = await request.json()
            except (ValueError, KeyError, TypeError):
                return err("Ошибка")
        if not isinstance(d,dict) or any(str(d.get(k,14)) != '14' for k in ('server','server_id')):
            return err("Доступен только сервер №14")
        violation = listing_violation(d)
        if violation:
            return err(violation)
        try:
            ad = B.get_ad(int(d.get("id", 0)))
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if not ad or ad["user_id"] != uid:
            return err("Нет доступа", 403)
        if ad["status"] not in ("pending", "rejected", "active", "expired", "removed"):
            return err("Это объявление нельзя редактировать")
        if B.q("SELECT 1 FROM deals WHERE ad_id=? AND status IN ('agreed','handed_over')", (ad['id'],), 'one'):
            return err("Сначала завершите или отмените сделку", 409)
        cat = B.clean(d.get("category", ""))[:B.MAX_CATEGORY]
        subcat = B.clean(d.get("subcategory", ""))[:B.MAX_CATEGORY]
        kind = d.get("kind") if d.get("kind") in ("buy", "rent") else "sell"
        subs = B.CAT_SUBS.get(cat, [])
        price = re.sub(r"\D", "", B.clean(d.get("price", "")))[:20]
        title = B.clean(d.get("title", ""))[:100]
        desc = B.clean(d.get("description", ""))[:400]
        phone = B.clean(d.get("contact") or d.get("phone") or "")[:100]
        nick = B.clean(d.get("nick", ""))[:33]
        gphone = B.game_phone_digits(d.get("game_phone", ""))
        tuning = B.clean(d.get("tuning", ""))[:200]
        stage = B.clean(d.get("stage", ""))[:200]
        wear = B.clean(d.get("wear", ""))[:200]
        vehicle = B.clean(d.get("vehicle", ""))[:120]
        if cat != "Транспорт":
            tuning = stage = wear = vehicle = ""
        if kind == "buy":
            tuning = stage = wear = ""
        try:
            car_specs = validate_car_specs(B, d.get("car_specs", B.car_specs(ad))) if cat == "Транспорт" and kind == "sell" else "{}"
        except ValueError as exc:
            return web.json_response({"error": str(exc)}, status=400)
        # Кейсы: цена = количество × цена за штуку — считаем на сервере
        qty, unit_price, case_err = 1, 0, None
        if cat == "Кейсы":
            try:
                qty = int(re.sub(r"\D", "", str(d.get("qty", ""))) or 0)
                unit_price = int(re.sub(r"\D", "", str(d.get("unit_price", ""))) or 0)
            except ValueError:
                qty, unit_price = 0, 0
            if not 1 <= qty <= 999 or not 1 <= unit_price <= 1_000_000_000:
                case_err = "Кейс: количество от 1 до 999, цена за штуку — положительное число"
            elif qty * unit_price > 1_000_000_000:
                case_err = "Итого больше 1.000.000.000 — уменьши количество или цену"
            else:
                price = str(qty * unit_price)
        else:
            qty, unit_price = 1, 0
        if wear:
            _wm = re.fullmatch(r"\s*(\d{1,3})\s*%?\s*", wear)
            if _wm:
                wear = f"{int(_wm.group(1))}%"
        name = author_username(user)
        if not name:
            return err('Укажите имя пользователя в Telegram')
        if phone and phone.casefold() != '@'+name.casefold():
            return err('Можно указать только свой Telegram username')
        phone = '@'+name if name and (phone or d.get('tg')!='0') else ''
        if not phone or cat not in B.category_list():
            return err('Проверьте категорию и согласие на показ Telegram-контакта')
        problem = None
        if not 2 <= len(cat) <= B.MAX_CATEGORY or B.ACC_RE.search(cat) or B.ACC_RE.search(title):
            problem = "Категория: от 2 до 40 символов. Аккаунты продавать нельзя"
        elif subs and subcat not in subs:
            problem = "Выбери подкатегорию из списка"
        elif kind == "rent" and not (cat == "Недвижимость" and subcat == "Огороды"):
            problem = "Сдача в аренду доступна только для огородов"
        elif case_err:
            problem = case_err
        elif not subs and (len(subcat) > B.MAX_CATEGORY or B.URL_RE.search(subcat)):
            problem = "Подкатегория указана неверно"
        elif not 3 <= len(title) <= 80:
            problem = "Заголовок: от 3 до 80 символов"
        elif not re.fullmatch(r"\d{1,20}", price) or int(price) < 1:
            problem = "Цена: только цифры больше нуля, например 5200000"
        elif not 10 <= len(desc) <= 400:
            problem = "Описание: от 10 до 400 символов"
        elif phone and not B.CONTACT_RE.match(phone):
            problem = "Контакт указан неверно"
        elif not nick or not B.NICK_RE.match(nick) or any(ch.isdigit() for ch in nick):
            problem = "Ник в игре обязателен: латиница и подчёркивание, например Name_Surname"
        elif gphone and not B.GAME_PHONE_RE.match(gphone):
            problem = "Номер в игре в формате 22-22-88"
        elif not (phone or nick or gphone):
            problem = "Укажи ник или номер в игре, либо контакт в Telegram"
        elif wear and (not re.fullmatch(r"\d{1,3}%?", wear) or int(wear.rstrip("%")) > 100):
            problem = "Износ: число от 0 до 100"
        elif any(B.has_junk(x) for x in (title, desc, vehicle, tuning, stage, wear, subcat)):
            problem = "Убери эмодзи, иероглифы и мусорные символы из текста"
        elif any(B.URL_RE.search(x) for x in (cat, title, price, desc, vehicle)):
            problem = "Ссылки в объявлении запрещены"
        if problem:
            return web.json_response({"error": problem}, status=400)
        # Антиспам: редактирование тоже отправляет объявление на проверку —
        # без паузы модераторов можно завалить карточками, а лимит очереди обойти.
        if ad["status"] != "pending":
            if B.q("SELECT COUNT(*) AS n FROM ads WHERE user_id=? AND status IN ('pending','publishing')", (uid,), "one")["n"] >= B.MAX_PENDING:
                return err("У тебя уже есть объявления на проверке — дождись решения", 429)
        if int(time.time()) - EDIT_LAST.get(uid, 0) < EDIT_GAP:
            return err("Подожди пару минут перед следующей отправкой на проверку", 429)
        # Фото: kept — имена файлов, которые оставляет автор; files — новые загрузки
        new_photos, dropped, saved = None, [], []
        if photos_set:
            try:
                existing = json.loads(ad.get("photos") or "[]")
            except (ValueError, TypeError):
                existing = []
            keep, seen = [], set()
            for p in existing:
                base = str(p).split("/")[-1]
                if base in kept_names and base not in seen and os.path.exists(os.path.join(UPLOADS, base)):
                    keep.append("f:uploads/" + base)
                    seen.add(base)
            paths, saved = list(keep), []
            try:
                for blob in files[:max(0, B.MAX_PHOTOS - len(paths))]:
                    name = uuid.uuid4().hex + ".jpg"
                    if not save_photo(blob, os.path.join(UPLOADS, name)):
                        raise ValueError("bad photo")
                    saved.append(name)
                    paths.append("f:uploads/" + name)
            except Exception:
                for name in saved:
                    try:
                        os.remove(os.path.join(UPLOADS, name))
                    except OSError:
                        pass
                return err("Фото не подошло — загрузи JPG или PNG до 5 МБ", 400)
            if not paths and cat == 'Транспорт' and kind == 'sell':
                return err("Добавь хотя бы одно фото автомобиля", 400)
            new_photos = json.dumps(paths)
            keep_bases = {p.split("/")[-1] for p in keep}
            dropped = [str(p).split("/")[-1] for p in existing
                       if str(p).split("/")[-1] not in keep_bases]
        # Запоминаем старую цену: после модерации notify_price_drop сравнит и разошлёт пуш «цена снизилась».
        prev_price = ad.get("prev_price") or ""
        if ad["status"] != "pending":
            old_digits = re.sub(r"\D", "", ad.get("price") or "")
            if old_digits and old_digits != price:
                prev_price = old_digits
        was_active = ad["status"] == "active"
        channel_ids = "[]" if was_active else (ad.get("channel_msg_ids") or "[]")
        changed = B.q("""UPDATE ads SET username=?, category=?, subcategory=?, title=?, price=?, description=?, contact=?, game_phone=?, nick=?,
               status='pending', moderated_by=0, moderated_at=0, reject_reason='', moderation_msg_ids='[]',
               channel_msg_ids=?, vip_until=0, tuning=?, stage=?, wear=?, vehicle=?, kind=?, qty=?, unit_price=?, car_specs=?, photos=?, verified=0, prev_price=? WHERE id=? AND status=? AND NOT EXISTS (SELECT 1 FROM deals WHERE ad_id=ads.id AND status IN ('agreed','handed_over'))""",
            (B.enc(user.get("username")), cat, subcat, B.enc(title), B.enc(price), B.enc(desc), B.enc(phone),
             B.enc(B.fmt_game_phone(gphone)), B.enc(nick), channel_ids,
             tuning, stage, wear, vehicle, kind, qty, unit_price, B.enc(car_specs),
             B.enc(new_photos if photos_set else (ad.get("photos") or "[]")), prev_price, ad["id"],ad['status']), 'rows')
        if not changed:
            for name in saved:
                try: os.remove(os.path.join(UPLOADS,name))
                except OSError: pass
            return err('Объявление изменилось. Обновите страницу.',409)
        EDIT_LAST[uid] = int(time.time())
        if was_active:
            await B.remove_from_channel(bot, ad)
        await B.remove_moderation_message(bot, ad)
        for name in dropped:
            try:
                os.remove(os.path.join(UPLOADS, name))
            except OSError:
                pass
        EDIT_LAST[uid] = int(time.time())
        fresh = B.get_ad(ad["id"])
        who = f"@{user['username']}" if user.get("username") else f"id {uid}"
        await B.mod_log(bot, B.log_block("Объявление изменено и отправлено на проверку",
                                         ("id", f"#{ad['id']}"), ("название", f"«{B.esc(title)}»"),
                                         ("тип", "аренда" if kind == "rent" else ("покупка" if kind == "buy" else "продажа")),
                                         ("категория", B.esc(cat) + (f" · {B.esc(subcat)}" if subcat else "")),
                                         ("цена", B.esc(price)), ("автор", f"{who} · id {uid}"),
                                         ("когда", B.fmt_msk())))
        sent = True
        try:
            await B.deliver_to_moderation(bot, fresh, who)
        except Exception as e:
            sent = False
            logging.error("Не удалось отправить обновлённое объявление #%s в модерацию: %s", ad["id"], e)
        return web.json_response({"ok": True, "id": ad["id"], "moderation_sent": sent})

    async def tear(request):
        uid = request["user"]["id"]
        try:
            ad = B.get_ad(int((await request.json())["id"]))
        except (ValueError, KeyError, TypeError):
            return web.json_response({"error": "Ошибка"}, status=400)
        if not ad or ad["status"] not in ("active", "sold") or ad['category'] not in B.category_list():
            return web.json_response({"error": "Объявление недоступно"}, status=404)
        if ad['status']=='active' and ad.get('expires_at') and ad['expires_at']<=time.time():
            return err('Срок объявления истёк',404)
        name = author_username(ad)
        if not name or (ad.get('contact') or '').casefold()!='@'+name.casefold():
            return err('Автор не указал доступный контакт Telegram',404)
        try:
            owner = await asyncio.wait_for(bot.get_chat(ad['user_id']),timeout=5)
        except Exception:
            return err('Не удалось проверить Telegram автора. Повторите позже.',503)
        if owner.id!=ad['user_id'] or (owner.username or '').casefold()!=name.casefold():
            return err('Контакт автора изменился или недоступен',404)
        current = B.get_ad(ad['id'])
        if not current or any(current.get(k)!=ad.get(k) for k in ('user_id','status','contact','username','expires_at')):
            return err('Объявление изменилось. Откройте его заново.',409)
        had_unlock = B.q("SELECT 1 FROM contact_unlocks WHERE ad_id=? AND user_id=?", (ad["id"], uid), "one") is not None
        if ad["status"] == "sold" and not had_unlock:
            return web.json_response({"error": "Контакты недоступны — объявление снято с доски"}, status=404)
        opened = 0 if ad["user_id"] == uid else B.q(
            "INSERT OR IGNORE INTO contact_unlocks (ad_id, user_id, ts) VALUES (?,?,?)",
            (ad["id"], uid, int(time.time())), "rows")
        if opened:
            B.q("UPDATE ads SET tears=COALESCE(tears,0)+1 WHERE id=?", (ad["id"],))
            B.award_xp(uid, f"contact:{ad['id']}:{uid}", 2, ad["title"])
        return web.json_response({"username":name,"nick":ad.get("nick") or "", "author_id":ad["user_id"]})

    async def deal_intent(request):
        uid = request["user"]["id"]
        try:
            ad_id = int((await request.json())["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        ad = B.get_ad(ad_id)
        if not ad or ad["status"] not in ("active", "sold"):
            return err("Объявление недоступно", 404)
        if ad["user_id"] == uid:
            return err("Нельзя подтвердить сделку с самим собой", 400)
        if not B.q("SELECT 1 FROM contact_unlocks WHERE ad_id=? AND user_id=?", (ad_id, uid), "one"):
            return err("Сначала открой контакты продавца", 409)
        now = int(time.time())
        B.q("""INSERT INTO deal_intents(ad_id,seller_id,buyer_id,status,created_at,updated_at) VALUES(?,?,?,'buyer_confirmed',?,?)
               ON CONFLICT(ad_id,buyer_id) DO UPDATE SET status='buyer_confirmed',updated_at=excluded.updated_at""",
            (ad_id, ad["user_id"], uid, now, now))
        try:
            B.q("""INSERT INTO notifications(user_id,kind,title,text,link,ts,read) VALUES(?,?,?,?,?,?,0)""",
                (ad["user_id"], "deal", "Покупатель подтвердил намерение",
                 "Покупатель отметил, что вы договорились. Завершите сделку через предложение цены и передачу в игре.", f"ad:{ad_id}", now))
        except Exception:
            pass
        return web.json_response({"ok": True, "intent": True, "review_after": "completed_deal"})

    async def avatar_upload(request):
        """Загрузка своего фото профиля: квадрат 256px JPEG в uploads, avatar_url=/u/..."""
        uid = request["user"]["id"]
        reader = await request.multipart()
        field = await reader.next()
        if field is None or field.name != "f":
            return err("Нет файла")
        data = await read_part(field, 10_000_000)
        if not data or len(data) > 10_000_000:
            return err("Файл слишком большой (до 10 МБ)")
        try:
            import io
            from PIL import Image, ImageOps
            original = Image.open(io.BytesIO(data))
            if original.format not in ('JPEG','PNG','WEBP') or original.width*original.height > 30_000_000:
                return err('Фото слишком большое или не поддерживается')
            im = ImageOps.exif_transpose(original)
            original.close()
            im.thumbnail((1024, 1024))
            w, h = im.size
            s = min(w, h)
            im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((256, 256))
            name = uuid.uuid4().hex + ".jpg"
            im.convert("RGB").save(os.path.join(UPLOADS, name), "JPEG", quality=90)
        except Exception as e:
            logging.warning("Аватар не сохранён (id %s, %d байт): %s: %s", uid, len(data), type(e).__name__, e)
            return err("Не удалось прочитать фото — нужен JPG/PNG/WebP")
        # старый файл аватара больше не нужен — убираем с диска
        old = B.q("SELECT avatar_url FROM users WHERE user_id=?", (uid,), "one")
        old_name = (old or {}).get("avatar_url", "")[3:] if (old or {}).get("avatar_url", "").startswith("/u/") else ""
        B.q("UPDATE users SET avatar_url=? WHERE user_id=?", ("/u/" + name, uid))
        if old_name and old_name != name and NAME_RE.match(old_name):
            stem = old_name[:-4]
            for f in (old_name, stem + "_t.jpg", stem + "_t.jpg.px"):
                try:
                    p = os.path.join(UPLOADS, f)
                    if os.path.exists(p):
                        os.remove(p)
                except OSError:
                    pass
        return web.json_response({"ok": True, "avatar": "/u/" + name})

    async def reviews_for(request):
        try:
            ad_id = int(request.query.get("ad_id", ""))
        except ValueError:
            return err("Укажи номер объявления")
        ad = B.get_ad(ad_id)
        if not ad or ad["status"] not in ("active", "sold"):
            return err("Объявление недоступно", 404)
        uid = request["user"]["id"]
        seller_id = ad["user_id"]
        # Отзывы уровня продавца — как рейтинг в ленте (seller_id), а не только по этому объявлению.
        stat = B.q("SELECT ROUND(AVG(rating), 1) AS av, COUNT(*) AS n FROM reviews WHERE seller_id=? AND status='active'",
                   (seller_id,), "one")
        rows = B.q("""SELECT rv.id, rv.ad_id, rv.rating, rv.text, rv.tips, rv.ts, rv.user_id,
                            u.display_name, u.game_nick, u.xp, u.avatar_url, a.title AS ad_title,
                            (SELECT COUNT(*) FROM review_helpful h WHERE h.review_id=rv.id) AS helpful,
                            (SELECT 1 FROM review_helpful h WHERE h.review_id=rv.id AND h.user_id=?) AS helped
                      FROM reviews rv
                      LEFT JOIN users u ON u.user_id=rv.user_id
                      LEFT JOIN ads a ON a.id=rv.ad_id
                      WHERE rv.seller_id=? AND rv.status='active' ORDER BY rv.ts DESC LIMIT 50""", (uid, seller_id), "all")
        unlocked = B.q("SELECT 1 FROM contact_unlocks WHERE ad_id=? AND user_id=?", (ad_id, uid), "one") is not None
        completed = B.q("SELECT 1 FROM deals WHERE ad_id=? AND seller_id=? AND buyer_id=? AND status='completed' LIMIT 1",
                        (ad_id, seller_id, uid), "one") is not None
        intent = B.q("SELECT 1 FROM deal_intents WHERE ad_id=? AND buyer_id=? AND status='buyer_confirmed'", (ad_id, uid), "one") is not None
        own = seller_id == uid
        prev_rev = B.q("SELECT status FROM reviews WHERE ad_id=? AND user_id=?", (ad_id, uid), "one")
        already = prev_rev is not None
        return web.json_response({
            "rating": stat["av"], "count": stat["n"],
            "can": completed and not own and not already,
            "deal_completed": completed, "deal_intent": intent,
            "reason": ("Это твоё объявление" if own else
                       "Отзыв уже на проверке" if prev_rev and prev_rev["status"] == "pending" else
                       "Ты уже оставил отзыв" if already else
                       "Сделка завершена — можно оставить отзыв" if completed else
                       "Сначала договоритесь о сделке и подтвердите передачу в Radmir RP"),
            "items": [{"id": r["id"], "ad_id": r["ad_id"], "ad": B.dec(r["ad_title"] or ""),
                       "rating": r["rating"], "text": B.dec(r["text"]),
                       "tips": B.dec(r["tips"] or ""), "ts": r["ts"],
                       "author": pubtxt(B.dec(r["game_nick"] or "")) or pubtxt(r["display_name"]) or "Покупатель",
                       "author_id": r["user_id"], "avatar": r["avatar_url"] or "",
                       "level": B.level_info(r["xp"] or 0)["level"], "helpful": r["helpful"] or 0,
                       "helped": bool(r["helped"])} for r in rows],
        })

    async def add_review(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
            ad_id, rating = int(d["id"]), int(d["rating"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if not 1 <= rating <= 5:
            return err("Оценка от 1 до 5")
        text = B.clean(d.get("text", ""))[:300]
        tips = B.clean(d.get("tips", ""))[:300]
        if B.has_junk(text) or B.has_junk(tips):
            return err("Убери мусорные символы")
        if (text and B.URL_RE.search(text)) or (tips and B.URL_RE.search(tips)):
            return err("Ссылки в отзыве запрещены")
        ad = B.get_ad(ad_id)
        if not ad or ad["status"] not in ("active", "sold"):
            return err("Объявление недоступно", 404)
        if ad["user_id"] == uid:
            return err("Своё объявление оценить нельзя")
        if not B.q("SELECT 1 FROM contact_unlocks WHERE ad_id=? AND user_id=?", (ad_id, uid), "one"):
            return err("Сначала открой контакты продавца")
        if not B.q("SELECT 1 FROM deals WHERE ad_id=? AND seller_id=? AND buyer_id=? AND status='completed' LIMIT 1",
                   (ad_id, ad["user_id"], uid), "one"):
            return err("Отзыв доступен только после завершённой сделки в Radmir RP", 409)
        written = B.q("""INSERT OR IGNORE INTO reviews (ad_id, seller_id, user_id, rating, text, tips, ts, status)
                         VALUES (?,?,?,?,?,?,?,'pending')""",
                      (ad_id, ad["user_id"], uid, rating, B.enc(text), B.enc(tips), int(time.time())), "rows")
        if not written:
            prev = B.q("SELECT status FROM reviews WHERE ad_id=? AND user_id=?", (ad_id, uid), "one")
            return err("Отзыв уже на проверке" if prev and prev["status"] == "pending" else "Ты уже оставил отзыв", 409)
        rev = B.q("SELECT id FROM reviews WHERE ad_id=? AND user_id=?", (ad_id, uid), "one")
        rid = rev["id"] if rev else 0
        author = B.q("SELECT display_name, game_nick FROM users WHERE user_id=?", (uid,), "one") or {}
        aname = pubtxt(B.dec(author.get("game_nick") or "")) or pubtxt(B.dec(author.get("display_name") or "")) or f"id {uid}"
        card = (f"{B.BRAND}\n{B.DIV}\n\n// <b>отзыв на проверке</b>\n\n"
                f"#{rid} · объявление #{ad_id} «{B.esc(B.dec(ad['title']))}»\n"
                f"Оценка: {rating} из 5\nАвтор: {B.esc(aname)} (id {uid})")
        if text:
            card += "\n«" + B.esc(text) + "»"
        if tips:
            card += "\n\nСовет покупателям: " + B.esc(tips)
        kb = B.InlineKeyboardMarkup(inline_keyboard=[[
            B.InlineKeyboardButton(text="Одобрить", callback_data=f"modrev:ok:{rid}"),
            B.InlineKeyboardButton(text="Отклонить", callback_data=f"modrev:no:{rid}")]])
        B.log_card(card, kb)
        await B.mod_log(bot, B.log_block("Отзыв на проверке",
                                         ("отзыв", f"#{rid}"), ("объявление", f"#{ad_id}"),
                                         ("оценка", f"{rating}/5"), ("автор отзыва", f"id {uid}"),
                                         ("когда", B.fmt_msk())))
        return web.json_response({"ok": True, "pending": True})

    async def review_report(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
            rid = int(d["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        reason = B.clean(d.get("reason", ""))[:200]
        if B.has_junk(reason):
            return err("Убери мусорные символы")
        if reason and B.URL_RE.search(reason):
            return err("Ссылки в жалобе запрещены")
        rev = B.q("SELECT id, user_id, seller_id, rating, text FROM reviews WHERE id=?", (rid,), "one")
        if not rev:
            return err("Отзыв не найден", 404)
        if rev["user_id"] == uid:
            return err("На свой отзыв жаловаться нельзя")
        # Антиспам: не больше 5 открытых жалоб и не чаще раза в сутки на один отзыв
        open_n = B.q("SELECT COUNT(*) AS n FROM review_reports WHERE user_id=? AND status='open'",
                     (uid,), "one")["n"]
        if open_n >= 5:
            return err("Слишком много жалоб — дождись, пока штаб разберёт текущие", 429)
        prev = B.q("SELECT created_at, status FROM review_reports WHERE review_id=? AND user_id=?",
                   (rid, uid), "one")
        if prev and int(time.time()) - int(prev["created_at"]) < 86400:
            return err("Ты уже жаловался на этот отзыв — подожди сутки", 429)
        B.q("""INSERT INTO review_reports (review_id, user_id, reason, status, created_at) VALUES (?,?,?,'open',?)
               ON CONFLICT(review_id,user_id) DO UPDATE SET reason=excluded.reason,status='open',created_at=excluded.created_at""",
            (rid, uid, reason, int(time.time())))
        await notify_mod(
            "// <b>жалоба</b>\n━━━━━━━━━━━━━━━\n\n"
            f"<b>отзыв #{rid}</b>\n"
            f"Оценка: {rev['rating']}/5\n{B.esc((B.dec(rev['text']) or '')[:120])}\n\n"
            f"автор отзыва: id {rev['user_id']}\n"
            f"продавец: id {rev['seller_id']}\n"
            f"пожаловался: id {uid}\n"
            f"причина: {B.esc(reason) or '—'}", keep=True)
        return web.json_response({"ok": True})

    async def review_helpful(request):
        """«Полезный отзыв» — отметка помогает покупателям, не требует покупки."""
        uid = request["user"]["id"]
        try:
            rid = int((await request.json())["id"])
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        rev = B.q("SELECT id FROM reviews WHERE id=?", (rid,), "one")
        if not rev:
            return err("Отзыв не найден", 404)
        if B.q("DELETE FROM review_helpful WHERE review_id=? AND user_id=?", (rid, uid), "rows") == 0:
            B.q("INSERT OR IGNORE INTO review_helpful (review_id, user_id, ts) VALUES (?,?,?)",
                 (rid, uid, int(time.time())))
            on = True
        else:
            on = False
        n = B.q("SELECT COUNT(*) AS n FROM review_helpful WHERE review_id=?", (rid,), "one")["n"]
        return web.json_response({"ok": True, "helpful": n, "on": on})

    async def promote(request):
        """Поднять своё объявление в ТОП. Кулдаун: 6 ч игрокам, 3 ч ютуберам/стримерам и staff."""
        uid = request["user"]["id"]
        try:
            ad = B.get_ad(int((await request.json())["id"]))
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if not ad or ad["user_id"] != uid:
            return err("Это не твоё объявление", 403)
        if ad["status"] != "active" or (ad.get("expires_at") or 0) <= int(time.time()):
            return err("Объявление не активно")
        wait = B.promote_wait(uid)
        if wait > 0:
            return err(f"Поднять в ТОП можно через {wait // 3600} ч. {wait % 3600 // 60} мин.", 429)
        now = int(time.time())
        # self-продвижение живёт не дольше часа после установки — по нему считаем занятые места ТОП
        self_vip_max = now + B.PROMOTE_VIP_SECS + 300
        slots = B.q("SELECT COUNT(*) AS n FROM ads WHERE status='active' AND vip_until>? AND vip_until<=?",
                    (now, self_vip_max), "one")["n"]
        if slots >= B.PROMO_SLOTS:
            return err("Все места в ТОП заняты — попробуй позже", 429)
        # один ТОП на пользователя: снимаем self-ТОП с его других объявлений (админский не трогаем)
        B.q("UPDATE ads SET vip_until=0 WHERE user_id=? AND id!=? AND vip_until>? AND vip_until<=?",
            (uid, ad["id"], now, self_vip_max))
        B.q("UPDATE ads SET vip_until=? WHERE id=?", (now + B.PROMOTE_VIP_SECS, ad["id"]))
        B.q("UPDATE users SET last_promote=? WHERE user_id=?", (now, uid))
        await B.mod_log(bot, B.log_block("Объявление поднято в ТОП",
                                         ("id", f"#{ad['id']}"), ("название", f"«{B.esc(ad['title'])}»"),
                                         ("игрок", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True, "promo_left": B.promote_wait(uid)})

    async def ad_remove(request):
        """Автор снимает своё объявление с доски. Доступно для любого статуса,
        кроме уже снятых — запись остаётся в «Моих объявлениях» как архив."""
        uid = request["user"]["id"]
        try:
            ad = B.get_ad(int((await request.json()).get("id", 0)))
        except (ValueError, KeyError, TypeError):
            return err("Ошибка")
        if not ad or ad["user_id"] != uid:
            return err("Нет доступа", 403)
        if ad["status"] in ("sold", "removed", "publishing"):
            return err("Объявление уже снято" if ad["status"] != "publishing" else "Объявление обрабатывается — попробуй через минуту", 409)
        if B.q("SELECT 1 FROM deals WHERE ad_id=? AND status IN ('agreed','handed_over')", (ad['id'],), 'one'):
            return err("Сначала завершите или отмените сделку", 409)
        if not B.q("UPDATE ads SET status='removed', moderated_by=?, moderated_at=? WHERE id=? AND status=? AND NOT EXISTS (SELECT 1 FROM deals WHERE ad_id=ads.id AND status IN ('agreed','handed_over'))",
                   (uid, int(time.time()), ad['id'],ad['status']), 'rows'):
            return err('Объявление изменилось. Обновите страницу.',409)
        await B.remove_from_channel(bot, ad)
        await B.remove_moderation_message(bot, ad)
        B.log_moderation(ad["id"], uid, "self_remove", "", 0)
        return web.json_response({"ok": True})

    async def sold(request):
        try:
            ad = B.get_ad(int((await request.json())["id"]))
        except (ValueError, KeyError, TypeError):
            return web.json_response({"error": "Ошибка"}, status=400)
        if not ad or ad["user_id"] != request["user"]["id"]:
            return web.json_response({"error": "Нет доступа"}, status=403)
        ok, msg = await B.mark_sold_ad(bot, ad, request["user"]["id"])
        if not ok:
            return web.json_response({"error": msg or "Не удалось снять"}, status=409)
        B.q("UPDATE users SET coins=COALESCE(coins,0)+20 WHERE user_id=?", (request["user"]["id"],))
        return web.json_response({"ok": True, "coins": 20})

    # ======================= КОЙНЫ И КАЗИНО =======================
    # Монеты живут на сервере (users.coins) — читерить баланс нельзя.
    # Начисления: +10 за одобренное объявление, +20 за «Продано», бонус раз в день.
    # Казино: результат считает сервер, клиент только анимирует.

    _CZ_RED = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}

    def _cz_win(key, n):
        """Выигрышная ли ставка key при выпавшем числе n (0–36)."""
        if key == "n0":
            return n == 0
        if key.startswith("n"):
            return n == int(key[1:])
        if key.startswith("row"):
            return n > 0 and n % 3 == (3 - int(key[3])) % 3
        if key.startswith("d"):
            return 0 < n <= int(key[1]) * 12
        if key == "low":
            return 1 <= n <= 18
        if key == "high":
            return 19 <= n <= 36
        if key == "even":
            return n > 0 and n % 2 == 0
        if key == "odd":
            return n % 2 == 1
        if key == "red":
            return n in _CZ_RED
        if key == "black":
            return n > 0 and n not in _CZ_RED
        return False

    async def coins_get(request):
        r = B.q("""SELECT COALESCE(coins,0) AS c, COALESCE(streak_days,0) AS sd,
                          COALESCE(last_bonus,0) AS lb FROM users WHERE user_id=?""",
                (request["user"]["id"],), "one") or {}
        today = int(time.time() // 86400)
        sd = int(r.get("sd") or 0)
        lb = int(r.get("lb") or 0)
        # серия «жива», если бонус забирали сегодня или вчера
        streak = sd if lb >= today - 1 else 0
        return web.json_response({"coins": r.get("c") or 0, "streak": streak})

    async def coins_bonus(request):
        uid = request["user"]["id"]
        now = int(time.time())
        today = now // 86400
        row = B.q("""SELECT COALESCE(last_bonus,0) AS lb, COALESCE(streak_days,0) AS sd
                     FROM users WHERE user_id=?""", (uid,), "one") or {}
        lb = int(row.get("lb") or 0)
        if lb >= today:
            return err("Бонус уже получен сегодня — возвращайся завтра", 429)
        # стрик: вчерашний бонус -> серия +1, иначе серия сгорает и начинается заново
        streak = int(row.get("sd") or 0) + 1 if lb == today - 1 else 1
        mult = min(streak, 5)  # максимум x5 — дальше расти незачем
        amt = (20 + random.randint(0, 30)) * mult
        rows = B.q("""UPDATE users SET coins=COALESCE(coins,0)+?, last_bonus=?,
                      streak_days=?, streak_last=?
                      WHERE user_id=? AND COALESCE(last_bonus,0)<?""",
                   (amt, today, streak, today, uid, today), "rows")
        if not rows:
            return err("Бонус уже получен сегодня — возвращайся завтра", 429)
        bal = B.q("SELECT COALESCE(coins,0) AS c FROM users WHERE user_id=?", (uid,), "one")
        return web.json_response({"ok": True, "coins": (bal or {}).get("c") or 0,
                                  "got": amt, "streak": streak, "mult": mult})

    async def owner_coins_grant(request):
        actor = need(request, owner=True)
        try:
            d = await request.json()
            who = str(d.get("who") or "").strip()
            amount = int(d.get("amount"))
        except (ValueError, TypeError, KeyError):
            return err("Укажи @username или ID и количество койнов")
        if not 1 <= amount <= 1_000_000_000:
            return err("Количество — от 1 до 1 000 000 000")
        target = B.resolve_uid(who)
        if not target or not B.q("SELECT 1 FROM users WHERE user_id=?", (target,), "one"):
            return err("Пользователь не найден в базе", 404)
        B.q("UPDATE users SET coins=COALESCE(coins,0)+? WHERE user_id=?", (amount, target))
        row = B.q("SELECT COALESCE(coins,0) AS c FROM users WHERE user_id=?", (target,), "one")
        await B.mod_log(bot, B.log_block("Выдача койнов владельцем",
                                         ("получатель", f"id {target}"), ("количество", f"+{amount}"),
                                         ("остаток", row.get("c") if row else 0), ("кто выдал", f"id {actor}"),
                                         ("когда", B.fmt_msk())))
        return web.json_response({"ok": True, "user_id": target, "coins": (row or {}).get("c") or 0})

    # ---------- подписка на поиск ----------
    async def search_sub(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
        except Exception:
            return err("Ошибка")
        q = str(d.get("q") or "").strip().lower()[:60]
        if len(q) < 2:
            return err("Слишком короткий запрос")
        on = bool(d.get("on", True))
        if on:
            n = B.q("SELECT COUNT(*) AS n FROM search_subs WHERE user_id=?", (uid,), "one")["n"]
            exists = B.q("SELECT 1 FROM search_subs WHERE user_id=? AND q=?", (uid, q), "one")
            if not exists and n >= 15:
                return err("Максимум 15 подписок — сними лишние", 429)
            B.q("""INSERT INTO search_subs (user_id, q, ts) VALUES (?,?,?)
                   ON CONFLICT(user_id,q) DO UPDATE SET ts=excluded.ts""",
                (uid, q, int(time.time())))
        else:
            B.q("DELETE FROM search_subs WHERE user_id=? AND q=?", (uid, q))
        subs = [r["q"] for r in B.q("SELECT q FROM search_subs WHERE user_id=? ORDER BY ts DESC LIMIT 20",
                                    (uid,), "all")]
        return web.json_response({"ok": True, "subs": subs})

    # ---------- подписка на лот: пуш при снижении цены ----------
    async def ad_watch(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
            ad_id = int(d.get("id") or 0)
        except Exception:
            return err("Ошибка")
        ad = B.get_ad(ad_id)
        now = int(time.time())
        if not ad or ad["status"] != "active" or ((ad.get("expires_at") or 0) and ad["expires_at"] <= now):
            return err("Объявление недоступно", 404)
        on = bool(d.get("on", True))
        if on:
            B.q("""INSERT INTO ad_watches (user_id, ad_id, ts) VALUES (?,?,?)
                   ON CONFLICT(user_id, ad_id) DO UPDATE SET ts=excluded.ts""",
                (uid, ad_id, now))
        else:
            B.q("DELETE FROM ad_watches WHERE user_id=? AND ad_id=?", (uid, ad_id))
        n = B.q("SELECT COUNT(*) AS n FROM ad_watches WHERE ad_id=?", (ad_id,), "one")["n"]
        return web.json_response({"ok": True, "watching": on, "watchers": n})

    # ---------- торг: предложения цены по объявлению ----------
    async def offer_create(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
            ad_id = int(d.get("id") or 0)
            if 'at_price' in d:
                return err('Прямой запрос сделки отключён',400)
            raw = str(d.get("amount") or "")
            if not re.fullmatch(r"[0-9]{1,10}", raw):
                raise ValueError()
            amount = int(raw)
        except Exception:
            return err("Сумма: только цифры")
        ad = B.get_ad(ad_id)
        now = int(time.time())
        if not ad or ad["status"] != "active" or ((ad.get("expires_at") or 0) and ad["expires_at"] <= now):
            return err("Объявление недоступно", 404)
        if ad["user_id"] == uid:
            return err("Это твоё объявление", 400)
        if B.q("SELECT 1 FROM deals WHERE ad_id=? AND status IN ('agreed','handed_over','completed')", (ad_id,), "one"):
            return err("По объявлению уже согласована сделка", 409)
        if not 1 <= amount <= 1_000_000_000:
            return err("Сумма — от 1 до 1.000.000.000")
        row = B.q("""SELECT id,amount FROM offers WHERE ad_id=? AND buyer_id=? AND status='new'
                     ORDER BY id DESC LIMIT 1""", (ad_id, uid), "one")
        if row:
            if row['amount'] == amount:
                return web.json_response({'ok':True,'unchanged':True})
            B.q("UPDATE offers SET amount=?, ts=? WHERE id=?", (amount, now, row["id"]))
        else:
            if B.q("SELECT COUNT(*) AS n FROM offers WHERE ad_id=?", (ad_id,), "one")["n"] >= 100:
                return err("Слишком много предложений по этому лоту", 429)
            B.q("INSERT INTO offers (ad_id, buyer_id, amount, status, ts) VALUES (?,?,?,'new',?)",
                (ad_id, uid, amount, now))
        bu = B.q("SELECT game_nick, display_name FROM users WHERE user_id=?", (uid,), "one") or {}
        bname = (pubtxt(B.dec(bu.get("game_nick") or "")) or pubtxt(bu.get("display_name"))
                 or (f"@{request['user'].get('username')}" if request["user"].get("username") else f"Игрок {uid}"))
        seller = ad["user_id"]
        try:
            B.q("""INSERT INTO notifications (user_id, kind, title, text, link, ts, read)
                   VALUES (?,?,?,?,?,?,0)""",
                (seller, "offer", "Предложение по объявлению",
                 f"{bname} готов отдать {B.price_label(str(amount))} — «{ad['title'][:50]}»",
                 f"ad:{ad_id}", now))
        except Exception:
            pass
        try:
            await bot.send_message(
                seller, f"{B.BRAND}\n{B.DIV}\n\n// <b>предложение по объявлению</b>\n\n"
                        f"«{B.esc(ad['title'])}»\n"
                        f"{bname} предлагает {B.price_label(str(amount))}.\n"
                        "Открой доску → «Мои объявления» → лот — там можно принять или отклонить.")
        except Exception:
            pass
        return web.json_response({"ok": True})

    async def offer_act(request):
        uid = request["user"]["id"]
        try:
            d = await request.json()
            oid = int(d.get("id") or 0)
            action = d.get("action")
        except Exception:
            return err("Ошибка")
        if action not in ("accept", "decline"):
            return err("Неизвестное действие")
        o = B.q("""SELECT o.id, o.ad_id, o.buyer_id, o.amount, o.status, a.user_id AS seller, a.title, a.kind, a.status AS ad_status
                  FROM offers o JOIN ads a ON a.id=o.ad_id WHERE o.id=?""", (oid,), "one")
        if not o or o["seller"] != uid:
            return err("Нет доступа", 403)
        if action == 'accept' and o['kind'] in (None, '', 'sell'):
            try:
                did, changed = deals.accept(B, oid, uid)
            except deals.DealError as exc:
                return err(str(exc), exc.status)
            if changed:
                try:
                    await bot.send_message(o['buyer_id'], f"Предложение принято · сделка №{did}. Откройте «Мои сделки».")
                except Exception:
                    logging.warning('Deal Telegram notification failed: %s', did)
            return web.json_response({'ok': True, 'status': 'accepted', 'deal_id': did})
        if o["status"] != "new":
            return err("Предложение уже обработано")
        now = int(time.time())
        status = "accepted" if action == "accept" else "declined"
        B.q("UPDATE offers SET status=?, decided_ts=? WHERE id=?", (status, now, oid))
        verb = "принял" if action == "accept" else "отклонил"
        try:
            B.q("""INSERT INTO notifications (user_id, kind, title, text, link, ts, read)
                   VALUES (?,?,?,?,?,?,0)""",
                (o["buyer_id"], "offer",
                 "Предложение " + ("принято" if action == "accept" else "отклонено"),
                 f"Продавец {verb} твои {B.price_label(str(o['amount']))} по «{o['title'][:50]}» — свяжитесь в Telegram.",
                 f"ad:{o['ad_id']}", now))
        except Exception:
            pass
        try:
            await bot.send_message(
                o["buyer_id"], f"{B.BRAND}\n{B.DIV}\n\n// <b>твоё предложение</b>\n\n"
                               f"Продавец {verb} {B.price_label(str(o['amount']))} по «{B.esc(o['title'])}».\n"
                               "Договоритесь о сделке в Telegram — контакт у продавца в объявлении.")
        except Exception:
            pass
        return web.json_response({"ok": True, "status": status})

    async def ad_verify(request):
        """Галочка «Проверен» на лоте — только staff (модераторы и выше)."""
        need(request)
        try:
            d = await request.json()
            ad_id = int(d.get("id") or 0)
        except Exception:
            return err("Ошибка")
        ad = B.get_ad(ad_id)
        if not ad:
            return err("Объявление не найдено", 404)
        if ad["status"] != "active":
            return err("Отметить можно только активное объявление")
        on = bool(d.get("on", True))
        B.q("UPDATE ads SET verified=? WHERE id=?", (1 if on else 0, ad_id))
        return web.json_response({"ok": True, "verified": on})

    # ---------- лента сделок ----------
    async def activity_list(request):
        rows = B.q("""SELECT a.kind, a.ad_id, a.title, a.price, a.ts, a.actor,
                            u.display_name, u.game_nick
                     FROM activity a LEFT JOIN users u ON u.user_id=a.actor
                     ORDER BY a.ts DESC LIMIT 40""", fetch="all")
        FEED_OK = re.compile(r"[^\w\sА-Яа-яЁёЇїІіЄєҐґ''«»()\-–—.,:;!?№]+")
        def clean(v, n):
            v = FEED_OK.sub("", str(v or "")).strip()
            return re.sub(r"\s+", " ", v)[:n] if v else ""
        items = [{"kind": r["kind"], "ad_id": r["ad_id"], "title": clean(r["title"], 120),
                  "price": r["price"], "ts": r["ts"],
                  "name": clean(r["game_nick"] or r["display_name"], 30)} for r in rows]
        return web.json_response({"items": items})

    async def casino_dice(request):
        """SAMP-style dice table: three dice, server-side result, atomic coin settlement."""
        uid = request["user"]["id"]
        try:
            d = await request.json()
            stake = int(d.get("stake") or 0)
            mode = str(d.get("mode") or "ordinary")
        except (ValueError, TypeError):
            return err("Укажи ставку")
        if mode not in ("ordinary", "professional"):
            return err("Неизвестный режим")
        if not 1 <= stake <= 2_000_000:
            return err("Ставка должна быть от 1 до 2 000 000 койнов")
        # Three dice as in the SAMP table. The server owns the random result.
        player = [random.randint(1, 6) for _ in range(3)]
        dealer = [random.randint(1, 6) for _ in range(3)]
        p_total, d_total = sum(player), sum(dealer)
        if p_total > d_total:
            payout, winner = stake * (2 if mode == "ordinary" else 3), "player"
        elif p_total == d_total:
            payout, winner = stake, "draw"
        else:
            payout, winner = 0, "dealer"
        rows = B.q("UPDATE users SET coins=coins-?+? WHERE user_id=? AND COALESCE(coins,0)>=?",
                   (stake, payout, uid, stake), "rows")
        if not rows:
            return err("Не хватает койнов для ставки", 402)
        bal = B.q("SELECT COALESCE(coins,0) AS c FROM users WHERE user_id=?", (uid,), "one")
        return web.json_response({"ok": True, "mode": mode, "stake": stake, "player": player,
                                  "dealer": dealer, "player_total": p_total, "dealer_total": d_total,
                                  "winner": winner, "payout": payout, "net": payout-stake,
                                  "coins": (bal or {}).get("c") or 0})

    async def casino_spin(request):
        uid = request["user"]["id"]
        try:
            bets = (await request.json()).get("bets") or {}
        except Exception:
            return err("Ошибка")
        if not isinstance(bets, dict) or len(bets) > 60:
            return err("Ставки не распознаны")
        clean_bets, total = {}, 0
        for k, v in bets.items():
            key = str(k)
            ok_key = key == "n0" or (key.startswith("n") and key[1:].isdigit() and 1 <= int(key[1:]) <= 36) \
                or key in ("row0", "row1", "row2", "d1", "d2", "d3", "low", "even", "red", "black", "odd", "high")
            if not ok_key:
                return err("Неизвестная ставка")
            try:
                amt = int(v)
            except (TypeError, ValueError):
                return err("Ставка не число")
            if amt < 1 or amt > 100000:
                return err("Ставка от 1 до 100 000")
            clean_bets[key] = amt
            total += amt
        if total < 1:
            return err("Сделай ставку")
        num = random.randint(0, 36)
        payout = sum(amt * (35 if k.startswith("n") else 2)
                     for k, amt in clean_bets.items() if _cz_win(k, num))
        rows = B.q("UPDATE users SET coins=coins-?+? WHERE user_id=? AND COALESCE(coins,0)>=?",
                   (total, payout, uid, total), "rows")
        if not rows:
            return err("Не хватает койнов — продай объявление или забери ежедневный бонус", 402)
        bal = B.q("SELECT COALESCE(coins,0) AS c FROM users WHERE user_id=?", (uid,), "one")
        return web.json_response({"ok": True, "number": num, "payout": payout,
                                  "total": total, "net": payout - total,
                                  "coins": (bal or {}).get("c") or 0})

    # ======================= УМНЫЙ ШТАБ: ДОПОЛНИТЕЛЬНЫЕ ЭНДПОИНТЫ =======================

    async def admin_warns(request):
        """Варны: GET список всех, POST выдать варн пользователю."""
        uid = need(request, True)
        if request.method == "GET":
            rows = B.q("""SELECT w.id, w.user_id, u.display_name, w.moderator_id, w.reason, w.ts
                          FROM user_warns w LEFT JOIN users u ON u.user_id=w.user_id
                          ORDER BY w.ts DESC LIMIT 100""", fetch="all")
            for r in rows:
                r["display_name"] = r["display_name"] or f"Игрок {r['user_id']}"
            return web.json_response({"items": rows})
        try:
            d = await request.json()
            target = int(d["user_id"])
            reason = B.clean(d.get("reason", ""))[:200]
        except (ValueError, KeyError, TypeError):
            return err("Укажи user_id и причину")
        if target == uid:
            return err("Нельзя выдать варн себе")
        if B.role_name(target) != "user":
            return err("Нельзя варновать сотрудника")
        if not B.q("SELECT 1 FROM users WHERE user_id=?", (target,), "one"):
            return err("Пользователь не найден", 404)
        B.q("INSERT INTO user_warns (user_id, moderator_id, reason, ts) VALUES (?,?,?,?)",
            (target, uid, reason, int(time.time())))
        warns = B.q("SELECT COUNT(*) AS n FROM user_warns WHERE user_id=?", (target,), "one")["n"]
        # Автобан при 3 варнах
        if warns >= 3:
            removed = await B.do_ban(bot, target, 24, "3 варна — автоматический бан", uid)
            await B.mod_log(bot, B.log_block("Варн + автоматический бан 24 ч",
                                             ("игрок", f"id {target}"), ("варнов", "3/3"),
                                             ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
            return web.json_response({"ok": True, "warns": warns, "auto_ban": True, "removed": removed})
        await B.mod_log(bot, B.log_block("Выдан варн",
                                         ("игрок", f"id {target}"), ("варнов", f"{warns}/3"),
                                         ("причина", B.esc(reason) or "—"),
                                         ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True, "warns": warns, "auto_ban": False})

    async def admin_warn_remove(request):
        """Снять варн пользователя по ID варна."""
        uid = need(request, True)
        try:
            d = await request.json()
            wid = int(d["id"])
        except (ValueError, KeyError, TypeError):
            return err("Укажи ID варна")
        row = B.q("SELECT user_id FROM user_warns WHERE id=?", (wid,), "one")
        if not row:
            return err("Варн не найден", 404)
        B.q("DELETE FROM user_warns WHERE id=?", (wid,))
        await B.mod_log(bot, B.log_block("Варн снят",
                                         ("варн", f"#{wid}"), ("игрок", f"id {row['user_id']}"),
                                         ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True})

    async def admin_user_history(request):
        """Полная история пользователя: объявления, репорты, варны."""
        need(request, True)
        try:
            target = int(request.match_info["uid"])
        except (ValueError, KeyError):
            return err("Укажи числовой ID пользователя", 404)
        if not B.q("SELECT 1 FROM users WHERE user_id=?", (target,), "one"):
            return err("Пользователь не найден", 404)
        ads = []
        for r in B.q("""SELECT id, category, title, price, status, created_at, expires_at
                        FROM ads WHERE user_id=? ORDER BY id DESC LIMIT 30""", (target,), "all"):
            status = r["status"]
            if status == "active" and r["expires_at"] and r["expires_at"] <= int(time.time()):
                status = "expired"
            ads.append({"id": r["id"], "category": r["category"], "title": B.dec(r["title"]),
                        "price": B.price_label(B.dec(r["price"]) or ""), "status": status})
        warns = []
        for r in B.q("""SELECT id, reason, ts FROM user_warns WHERE user_id=? ORDER BY ts DESC LIMIT 20""",
                     (target,), "all"):
            warns.append({"id": r["id"], "reason": r["reason"], "ts": r["ts"]})
        reports = []
        for r in B.q("""SELECT id, ad_id, reason, status, created_at FROM reports WHERE user_id=? ORDER BY created_at DESC LIMIT 20""",
                     (target,), "all"):
            reports.append({"id": r["id"], "ad_id": r["ad_id"], "reason": r["reason"],
                            "status": r["status"], "ts": r["created_at"]})
        return web.json_response({
            "id": target,
            "ads": ads, "warns": warns, "reports": reports,
            "warns_count": len(warns), "reports_count": len(reports), "ads_count": len(ads)
        })

    async def admin_ads_search(request):
        """Поиск объявлений для штаба с фильтрами."""
        need(request, True)
        q_param = (request.query.get("q") or "").strip()
        status = request.query.get("status", "")
        category = request.query.get("category", "")
        user_id = request.query.get("user_id", "")
        where, args = "1=1", []
        q_id = 0
        if q_param:
            # title в базе зашифрован — LIKE по нему не работает.
            # Точный id фильтруем в SQL, текст ищем после расшифровки ниже.
            q_id = int(q_param) if q_param.lstrip("-").isdigit() else 0
            if q_id:
                where += " AND id = ?"
                args.append(q_id)
        if status:
            where += " AND status=?"
            args.append(status)
        if category:
            where += " AND category=?"
            args.append(category)
        if user_id and user_id.lstrip("-").isdigit():
            where += " AND user_id=?"
            args.append(int(user_id))
        rows = B.q(f"""SELECT id, user_id, category, subcategory, title, price, status, created_at, expires_at
                       FROM ads WHERE {where} ORDER BY id DESC LIMIT 500""", args, "all")
        now = int(time.time())
        items = []
        needle = q_param.lower() if q_param and not q_id else ""
        for r in rows:
            title = B.dec(r["title"]) or ""
            if needle and needle not in title.lower():
                continue
            st = r["status"]
            if st == "active" and r["expires_at"] and r["expires_at"] <= now:
                st = "expired"
            items.append({"id": r["id"], "user_id": r["user_id"], "category": r["category"],
                          "subcategory": r.get("subcategory") or "", "title": title,
                          "price": B.price_label(B.dec(r["price"]) or ""), "status": st})
            if len(items) >= 100:
                break
        return web.json_response({"items": items})

    async def admin_ads_bulk(request):
        """Массовые действия с объявлениями: удалить, одобрить, отклонить, забанить автора."""
        uid = need(request, True)
        try:
            d = await request.json()
            action = d["action"]
            ids = d["ids"] if isinstance(d.get("ids"), list) else [int(d["id"])]
            ids = [int(x) for x in ids[:100]]   # не даём прокачать тысячи id за один запрос
        except (ValueError, KeyError, TypeError):
            return err("Укажи action и список id")
        if action not in ("remove", "ban_author", "approve"):
            return err("Неизвестное действие")
        removed = 0
        banned = set()
        for ad_id in ids:
            ad = B.get_ad(int(ad_id))
            if not ad:
                continue
            if action == "remove":
                await B.remove_from_channel(bot, ad)
                await B.remove_moderation_message(bot, ad)
                B.q("UPDATE ads SET status='removed', moderated_by=?, moderated_at=? WHERE id=?",
                    (uid, int(time.time()), ad["id"]))
                removed += 1
            elif action == "ban_author":
                if ad["user_id"] not in banned and B.role_name(ad["user_id"]) == "user":
                    removed2 = await B.do_ban(bot, ad["user_id"], 24, "Бан из штаба (массовое действие)", uid)
                    banned.add(ad["user_id"])
                    removed += removed2
            elif action == "approve":
                if ad["status"] == "pending":
                    ok, _ = await B.approve_ad(bot, ad, uid)
                    if ok:
                        removed += 1
        await B.mod_log(bot, B.log_block("Массовое действие (штаб)",
                                         ("действие", action), ("обработано", str(removed)),
                                         ("кем", f"id {uid}"), ("когда", B.fmt_msk())))
        return web.json_response({"ok": True, "processed": removed})

    async def admin_stats(request):
        """Расширенная статистика для штаба."""
        need(request, True)
        now = int(time.time())
        day_ago = now - 86400
        week_ago = now - 7 * 86400
        stats = {
            "ads_total": B.q("SELECT COUNT(*) AS n FROM ads", fetch="one")["n"],
            "ads_active": B.q("SELECT COUNT(*) AS n FROM ads WHERE status='active' AND (expires_at=0 OR expires_at>?)", (now,), "one")["n"],
            "ads_pending": B.q("SELECT COUNT(*) AS n FROM ads WHERE status='pending'", fetch="one")["n"],
            "ads_today": B.q("SELECT COUNT(*) AS n FROM ads WHERE created_at>?", (day_ago,), "one")["n"],
            "ads_week": B.q("SELECT COUNT(*) AS n FROM ads WHERE created_at>?", (week_ago,), "one")["n"],
            "users_total": B.q("SELECT COUNT(*) AS n FROM users", fetch="one")["n"],
            "users_banned": B.q("SELECT COUNT(*) AS n FROM users WHERE banned=1", fetch="one")["n"],
            "reports_open": B.q("SELECT COUNT(*) AS n FROM reports WHERE status='open'", fetch="one")["n"],
            "warns_total": B.q("SELECT COUNT(*) AS n FROM user_warns", fetch="one")["n"],
            "warns_today": B.q("SELECT COUNT(*) AS n FROM user_warns WHERE ts>?", (day_ago,), "one")["n"],
        }
        # Топ категорий
        cats = []
        for r in B.q("""SELECT category, COUNT(*) AS n FROM ads GROUP BY category ORDER BY n DESC LIMIT 10""", fetch="all"):
            cats.append({"category": r["category"], "count": r["n"]})
        stats["top_categories"] = cats
        # Топ продавцов
        sellers = []
        for r in B.q("""SELECT user_id, COUNT(*) AS n FROM ads WHERE status='sold' GROUP BY user_id ORDER BY n DESC LIMIT 10""", fetch="all"):
            u = B.q("SELECT display_name FROM users WHERE user_id=?", (r["user_id"],), "one")
            sellers.append({"user_id": r["user_id"], "name": (u["display_name"] if u else f"Игрок {r['user_id']}"), "sold": r["n"]})
        stats["top_sellers"] = sellers
        return web.json_response(stats)

    async def admin_broadcast(request):
        """Рассылка сообщения всем пользователям (только для админов/владельца)."""
        uid = need(request, True)
        if not B.is_owner(uid) and not B.is_admin(uid):
            return err("Только админ может делать рассылку", 403)
        try:
            d = await request.json()
            text = B.clean(d.get("text", ""))[:1000]
        except Exception:
            return err("Ошибка")
        if not text:
            return err("Текст пуст")
        if B.URL_RE.search(text):
            return err("Ссылки в рассылке запрещены")
        users = B.q("SELECT user_id FROM users WHERE banned=0", fetch="all")
        sent = 0
        for r in users:
            try:
                await bot.send_message(r["user_id"], f"{B.BRAND}\n{B.DIV}\n\n// <b>сообщение от администрации</b>\n\n{text}")
                sent += 1
                await asyncio.sleep(0.1)   # щадим лимиты Telegram при большой базе
            except Exception:
                pass
        await B.mod_log(bot, B.log_block("Рассылка от администрации",
                                         ("получателей", str(sent)), ("кем", f"id {uid}"),
                                         ("когда", B.fmt_msk()),
                                         ("текст", f"«{B.esc(text[:80])}»")))
        return web.json_response({"ok": True, "sent": sent})

    # 5 фото x 5 МБ + служебные поля формы. 14 МБ отклоняли корректные альбомы.
    app = web.Application(client_max_size=B.MAX_PHOTOS * 5_000_000 + 1024 * 1024, middlewares=[ip_guard, guard])
    app.add_routes([
        web.get("/market-design.css", market_design),
        web.post("/api/listing/description", describe_listing),
        web.get("/api/prices/{id}", price_history),
        web.get("/api/admin/errors", errors_list),
        web.get("/", index), web.get("/health", health), web.get("/car_db.js", car_db), web.get("/biz_db.js", biz_db), web.get("/biz_full.js", biz_full), web.get("/acc_db.js", acc_db), web.get("/catalog", catalog), web.get("/accessories/{cat}/{name}", accimg_file), web.get("/car_img.js", car_img), web.get("/make_img.js", make_img), web.get("/carimg/{name}", carimg_file), web.get("/carimg/biz/{name}", carimg_biz_file), web.get("/mkimg/{name}", mkimg_file), web.get("/plates/{name}", plate_file), web.get("/logo.png", logo_png), web.get("/logo.svg", logo_svg), web.get("/logo/{theme}.svg", theme_logo), web.get("/u/{name}", photo), web.get("/track/{name}", track_file), web.get("/api/ads", ads_list), web.get("/api/ad/{id}", ad_one), web.get("/api/version", app_version),
        web.get("/api/me", me), web.post("/api/profile", profile_update), web.post("/api/theme", theme_update), web.post("/api/key", key_check), web.post("/api/rules", rules_accept), web.post("/api/avatar", avatar_upload), web.post("/api/profile/track", track_update), web.delete("/api/profile/track", track_delete), web.get("/api/users/{uid}", user_profile),
        web.post("/api/ads", create), web.post("/api/ad/update", ad_update), web.post("/api/tear", tear), web.post("/api/deal/intent", deal_intent), web.post("/api/promote", promote), web.post("/api/ad/remove", ad_remove), web.post("/api/sold", sold), web.get("/api/coins", coins_get), web.post("/api/coins/bonus", coins_bonus), web.post("/api/owner/coins", owner_coins_grant), web.post("/api/casino/dice", casino_dice), web.post("/api/casino", casino_spin),
        web.post("/api/search/sub", search_sub), web.get("/api/activity", activity_list),
        web.post("/api/ad/watch", ad_watch), web.post("/api/offer", offer_create),
        web.post("/api/offer/act", offer_act), web.post("/api/ad/verify", ad_verify),
        web.get("/api/reviews", reviews_for), web.post("/api/review", add_review), web.post("/api/review/report", review_report),
        web.post("/api/review/helpful", review_helpful),
        web.post("/api/fav", fav), web.post("/api/view", view), web.post("/api/report", report), web.post("/api/bug", bug_report), web.get("/api/staff/queue", queue),
        web.get("/api/stream", stream_get), web.post("/api/stream", stream_save),
        web.get("/api/notify", notify_list), web.post("/api/notify/read", notify_read),
        web.post("/api/seller/fav", seller_fav), web.get("/api/leaderboard", leaderboard),
        web.get("/api/analytics", analytics),
        web.post("/api/staff/act", staff_act), web.post("/api/staff/review", staff_review_act), web.post("/api/admin/mod", admin_mod), web.post("/api/owner/admin", owner_admin),
        web.post("/api/admin/vip", admin_vip), web.get("/api/admin/overview", admin_overview), web.get("/api/admin/users", admin_users), web.get("/api/admin/staff_online", admin_staff_online), web.get("/api/admin/team", admin_team),
        web.post("/api/admin/privilege", admin_privilege), web.post("/api/admin/role", admin_role),
        web.post("/api/admin/user", admin_user_act), web.get("/api/admin/bans", admin_bans), web.get("/api/admin/reports", admin_reports), web.post("/api/admin/report", admin_report_close),
        web.post("/api/admin/review/delete", admin_review_delete), web.post("/api/admin/ad/remove", admin_ad_remove),
        web.get("/api/admin/modlog", admin_modlog), web.get("/api/admin/categories", admin_categories), web.post("/api/admin/category", admin_category),
        # Умный штаб: варны, история, поиск, массовые действия, статистика, рассылка
        web.get("/api/admin/warns", admin_warns), web.post("/api/admin/warns", admin_warns),
        web.post("/api/admin/warn/remove", admin_warn_remove),
        web.get("/api/admin/user/{uid}/history", admin_user_history),
        web.get("/api/admin/ads/search", admin_ads_search),
        web.post("/api/admin/ads/bulk", admin_ads_bulk),
        web.get("/api/admin/stats", admin_stats),
        web.post("/api/admin/broadcast", admin_broadcast),
    ])
    app.add_routes(deals.routes(B, bot))

    async def cleanup_loop():
        # раз в час: снимаем истёкшие объявления + удаляем проданные старше 15 дней с фото
        while True:
            try:
                await B.expire_ads(bot)
            except Exception:
                logging.exception("expire_ads")
            try:
                await asyncio.get_running_loop().run_in_executor(None, B.cleanup_old_sold)
            except Exception:
                logging.exception("cleanup_old_sold")
            try:
                await B.cleanup_digest_posts(bot)
            except Exception:
                logging.exception("cleanup_digest_posts")
            try:
                B.q("DELETE FROM moderation_log WHERE ts<?", (int(time.time()) - 3 * 86400,))
            except Exception:
                logging.exception("moderation_log cleanup")
            await asyncio.sleep(3600)

    async def start_cleanup(app):
        task = asyncio.create_task(cleanup_loop())
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    app.cleanup_ctx.append(start_cleanup)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    return runner
