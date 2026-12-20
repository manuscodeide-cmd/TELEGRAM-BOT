# Задача: фото бизнесов RADMIR (продолжение)

## Цель
У каждого бизнеса в справочнике (biz_db.js, поле "t" = тип) должно быть своё фото.
Сейчас: BIZ_IMG в car_img.js — 1 фото на тип (b000000000NN.jpg, со вики-скринов).
Новые фото: carimg/biz2/<slug>_<i>.jpg — до 4 скринов на тип с wiki.radmir.online.
Плюс carimg/biz/*.png — 49 реальных иконок бизнесов с rmrp.ru (уже подключены через "img" в biz_db.js).

## Что сделано
- Скачано через браузер (wiki за JS-челленджем; картинки /images/ отдаются свободно,
  index.php/API — только после прохождения челленджа в браузере).
- Локальный приёмник: http://127.0.0.1:8899/?f=ИМЯ — старый imgsrv.py (Temp),
  сохраняет в carimg/. Eval в браузере: fetch(url).blob() -> POST на 8899.
- Уже в carimg/ (полный размер):
  bz_oruzhie_0-3.jpg (Магазин оружия), bz_salon_0-2.png (Салон красоты),
  bz_supm_0-2.jpg (Супермаркет=Продуктовый), bz_kond_0-2 (Кондитерская),
  bz_bar_0-2.jpg (Бар), bz_klub_0-2.png (Клуб)
- biz2/ (уменьшенные 300px версии, заменю/дополню полными):
  azs_0-3 (Заправка), myk_0-1 (Мойка), restoran_0-1, apteka_0-2,
  supm_0-2, zakuska_0-2, odezhda_0-1 (Магазин одежды)
- Вики-страницы без больших фото (>200px): Ветряная электростанция, Электростанция, Детейлинг.

## ОСТАЛОСЬ
1. Доскачать типы (navigate->sleep6->eval паттерн, page_id меняется!):
   Парикмахерская, Банк, Автосалон, Спортзал, Сотовый салон, Рыболовный магазин,
   Аренда авто, СТО, Нотариус, Транспортная компания, Авторынок, Шиномонтаж, Тир,
   Зоомагазин, Букмекерская контора, Магазин антиквариата, Магазин аксессуаров,
   Мото-вело салон, Мото-вело рынок, Магазин игрушек, Магазин пиротехники,
   Риэлторское агенство, Гостиница, Казино, Ферма, Аукцион недвижимости, Садовод,
   Автозапчасти, Прачечная, Клуб парашютистов, Бильярдный клуб, Лесопилка,
   Таксопарк, Управление статистики, Каршеринг, Нефтяная вышка, НПЗ,
   + перекачать в полном размере: Заправка(АЗС), Мойка, Ресторан, Аптека, Закусочная, Магазин одежды
2. Eval-паттерн (после navigate + sleep 6):
   (async()=>{for(let i=0;i<16;i++){const ok=[...document.querySelectorAll('#mw-content-text img, .mw-parser-output img')].some(im=>im.complete&&im.naturalWidth>=200);if(ok)break;await new Promise(r=>setTimeout(r,500))}const seen=new Set(),urls=[];document.querySelectorAll('#mw-content-text img, .mw-parser-output img').forEach(im=>{const s=im.currentSrc||im.src||'';if(!/images\//.test(s)||!im.complete||im.naturalWidth<200)return;if(seen.has(s))return;seen.add(s);urls.push(s)});const res=[];for(let i=0;i<Math.min(urls.length,4);i++){try{const b=await(await fetch(urls[i])).blob();const ext=b.type.includes('png')?'png':b.type.includes('webp')?'webp':'jpg';const r=await fetch('http://127.0.0.1:8899/?f=bz_SLUG_'+i+'.'+ext,{method:'POST',body:b});res.push(await r.text())}catch(e){res.push('ERR')}}return JSON.stringify({t:document.title,n:urls.length,res})})()
3. В index.html: bizImgOf должна выбирать фото по хешу названия бизнеса из массива
   (несколько фото на тип -> разные бизнесы = разные фото). Сейчас берёт 1 картинку.
   Реализовать: BIZ_IMG2={тип:[urls]} в car_img.js или отдельный файл; хеш bizNorm(имя)%len.
4. Фикс: 'Мото-Вело рынок/салон' не матчатся (в BIZ_IMG ключи без дефиса) — нормализовать.
5. Тесты python -m unittest, коммит, пуш, changelog.txt.
