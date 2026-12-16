
/* Telegram WebApp грузим неблокирующе: вне Telegram (локальный запуск) скрипт может быть недоступен */
const tgReady=new Promise(res=>{const s=document.createElement('script');s.src='https://telegram.org/js/telegram-web-app.js';const t=setTimeout(res,2000);s.onload=s.onerror=()=>{clearTimeout(t);res()};document.head.appendChild(s)});

;

/* совместимость со старыми WebView в Telegram: полифиллы базовых API */
if(!Element.prototype.replaceChildren)Element.prototype.replaceChildren=function(){this.textContent='';for(var i=0;i<arguments.length;i++){var n=arguments[i];this.append(n&&n.nodeType?n:document.createTextNode(n))}};
if(!Array.prototype.flat)Array.prototype.flat=function(){var r=[];for(var i=0;i<this.length;i++){var v=this[i];if(Array.isArray(v))for(var j=0;j<v.length;j++)r.push(v[j]);else r.push(v)}return r};
if(!Object.fromEntries)Object.fromEntries=function(a){var o={};for(var i=0;i<a.length;i++)o[a[i][0]]=a[i][1];return o};
/* логотип-эмблема: цвета берутся из переменных темы (--lg1/--lg2/--lgdot/--lgink) */
let _logoN=0;
function logoEl(cls){
  const uid='lgg'+(++_logoN);
  const t=document.createElement('template');
  t.innerHTML='<span class="logo-wrap"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" class="'+cls+'" aria-hidden="true"><defs><linearGradient id="'+uid+'" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--lg1)"/><stop offset="1" style="stop-color:var(--lg2)"/></linearGradient></defs><rect width="128" height="128" rx="30" fill="url(#'+uid+')"/><g transform="rotate(-10 64 64)"><path d="M22 52 46 30h52a9 9 0 0 1 9 9v50a9 9 0 0 1-9 9H46L22 76q-10-12 0-24z" fill="#fff"/><circle cx="36" cy="64" r="6" style="fill:var(--lgdot)"/><g fill="none" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" style="stroke:var(--lgink)"><path d="M52 52l9-7v38"/><path d="M89 83V45L69 71h29"/></g></g></svg><svg class="ny-ded" viewBox="0 0 64 64" aria-hidden="true"><ellipse cx="32" cy="44" rx="24" ry="8" fill="#f4f4f6"/><path d="M10 42C14 20 24 8 36 6 46 8 52 20 54 42Z" fill="#d64545"/><path d="M10 42C14 20 24 8 36 6 46 8 52 20 54 42" fill="none" stroke="#f4f4f6" stroke-width="6" stroke-linecap="round"/><circle cx="50" cy="9" r="6" fill="#f4f4f6"/><path d="M30 22l2.2 5.4 5.8.6-4.3 3.8 1.2 5.7-5-3-5 3 1.2-5.7-4.3-3.8 5.8-.6z" fill="#ffd166"/></svg><svg class="xmas-scene" viewBox="0 0 132 60" aria-hidden="true"><defs><radialGradient id="'+uid+'g" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffd166" stop-opacity=".5"/><stop offset="1" stop-color="#ffd166" stop-opacity="0"/></radialGradient></defs><ellipse cx="48" cy="45" rx="42" ry="7" fill="url(#'+uid+'g)"/><g class="xs-flake" transform="translate(20 9)" style="animation-delay:-.8s"><path d="M0-5l1.5 3.5L5 0l-3.5 1.5L0 5l-1.5-3.5L-5 0l3.5-1.5z" fill="#bcd4ea"/></g><g class="xs-flake" transform="translate(78 7) scale(.8)" style="animation-delay:-2.6s"><path d="M0-5l1.5 3.5L5 0l-3.5 1.5L0 5l-1.5-3.5L-5 0l3.5-1.5z" fill="#bcd4ea"/></g><g class="xs-flake" transform="translate(103 18) scale(.65)" style="animation-delay:-4s"><path d="M0-5l1.5 3.5L5 0l-3.5 1.5L0 5l-1.5-3.5L-5 0l3.5-1.5z" fill="#cfe0f2"/></g><g class="xs-flake" transform="translate(35 4) scale(.55)" style="animation-delay:-1.7s"><path d="M0-5l1.5 3.5L5 0l-3.5 1.5L0 5l-1.5-3.5L-5 0l3.5-1.5z" fill="#cfe0f2"/></g><g class="xs-gift" transform="translate(8 36)"><rect x="0" y="7" width="21" height="14" rx="2.5" fill="#2f6fb8"/><rect x="-1.6" y="3" width="24.2" height="4.6" rx="2" fill="#24598f"/><rect x="8.7" y="3" width="3.6" height="18" fill="#d4a94e"/><path class="xs-bow" d="M10.5 4C8.6 3 6 3.4 6 5.6 6 7.8 8.8 7.6 10.5 4Z" fill="#d4a94e"/><path class="xs-bow" d="M13.5 4c1.9-1 4.5-.6 4.5 1.6 0 2.2-2.8 2-4.5-1.6Z" fill="#d4a94e"/><circle cx="12" cy="4.4" r="1.5" fill="#b8892f"/></g><g class="xs-gift" transform="translate(88 13) scale(.82)"><rect x="0" y="7" width="20" height="13" rx="2.5" fill="#eef4fa" stroke="#c9d6e6"/><rect x="-1.5" y="3" width="23" height="4.4" rx="2" fill="#dfe9f4" stroke="#c9d6e6"/><rect x="8.2" y="3" width="3.4" height="17" fill="#c1272d"/><path class="xs-bow" d="M10.3 4C8.5 3 6 3.3 6 5.4 6 7.5 8.7 7.3 10.3 4Z" fill="#c1272d"/><path class="xs-bow" d="M13 4c1.8-1 4.3-.7 4.3 1.4 0 2.1-2.7 1.9-4.3-1.4Z" fill="#c1272d"/></g><g class="xs-ded"><path d="M46 20 55 6l9 14z" fill="#a81e30"/><ellipse cx="55" cy="20" rx="10" ry="2.8" fill="#fff"/><circle cx="55" cy="5" r="2.4" fill="#fff"/><circle cx="55" cy="26.5" r="6.2" fill="#f0c9a0"/><path d="M49 28.5q6 7.5 12 0-1.2 6-6 6t-6-6z" fill="#f7f8fa"/><path d="M44 35h22v9a4 4 0 0 1-4 4h-14a4 4 0 0 1-4-4z" fill="#b3243c"/><rect x="44" y="39.5" width="22" height="2.6" fill="#d4a94e"/><rect x="53" y="39" width="4" height="4" rx="1" fill="#8a6a1f"/><path d="M45 36l-5 5.5M65 36l5 5.5" stroke="#a81e30" stroke-width="3.4" stroke-linecap="round" fill="none"/><circle cx="39.5" cy="42.3" r="2.2" fill="#f0c9a0"/><circle cx="70.5" cy="42.3" r="2.2" fill="#f0c9a0"/><g transform="translate(47 40)"><rect x="0" y="5" width="16" height="10" rx="2" fill="#d4a94e"/><rect x="-1.3" y="1.8" width="18.6" height="3.6" rx="1.6" fill="#b8892f"/><rect x="6.2" y="1.8" width="3.2" height="13.2" fill="#b3243c"/><path d="M8 2.6C6.5 1.5 4.5 1.9 4.5 3.7 4.5 5.6 6.8 5.4 8 2.6Z" fill="#b3243c"/><path d="M9.2 2.6c1.5-1.1 3.5-.7 3.5 1.1 0 1.9-2.3 1.7-3.5-1.1Z" fill="#b3243c"/></g></g></svg></span>';
  return t.content.firstChild;
}
let tg=null;
tgReady.then(()=>{tg=window.Telegram&&Telegram.WebApp;if(tg){try{tg.ready();tg.expand()}catch(e){}}});
const splashEl=document.getElementById('splash');
try{document.querySelector('.sp-logo').replaceWith(logoEl('sp-logo'))}catch(e){}
const splashStart=Date.now();
let splashDone=false;
function hideSplash(){if(splashDone)return;splashDone=true;splashEl.classList.add('out');setTimeout(()=>splashEl.remove(),600)}
function splashReady(){setTimeout(hideSplash,Math.max(0,2000-(Date.now()-splashStart)))}
setTimeout(hideSplash,6000);
const THEME_KEY='doska_theme';
const THEME_COLORS={light:{h:'#ffffff',b:'#f4f4f6'},dark:{h:'#17212b',b:'#0e1621'},beta:{h:'#fffdf9',b:'#f7f4ee'},ny:{h:'#14202f',b:'#0d1622'},xmas:{h:'#ffffff',b:'#eef4fa'}};
function curTheme(){const t=localStorage.getItem(THEME_KEY);
  if(t==='dark'||t==='beta'||t==='ny'||t==='xmas')return t;
  if(t==='auto'&&tg&&tg.colorScheme==='dark')return 'dark';
  return 'light';}
function applyTheme(){const t=curTheme();document.documentElement.dataset.theme=t;
  const c=THEME_COLORS[t]||THEME_COLORS.light;
  try{tg&&tg.setHeaderColor(c.h);tg&&tg.setBackgroundColor(c.b)}catch(e){}
}
applyTheme();

/* ---------- мелочи ---------- */
const CATS=[
 {v:'Транспорт',l:'Транспорт',subs:['Эконом','Средний','Премиум','Грузовой','Водный','Воздушный','Мото-Вело','Автодом','Редкие','Эксклюзив']},
 {v:'Недвижимость',l:'Недвижимость',subs:['Дома','Квартиры','Гаражи','Огороды']},
 {v:'Бизнесы',l:'Бизнесы',subs:[]},
 {v:'Номера',l:'Номера',subs:['Беларусь','Россия','Украина','Казахстан','Кастомные']},
 {v:'Аксессуары',l:'Аксессуары',subs:['Шапки и головные уборы','Сумки и рюкзаки','Часы и украшения','Автомобильные']},
 {v:'Скины',l:'Скины',subs:['Обычные','Редкие','Эксклюзивные']},
 {v:'Кейсы',l:'Кейсы',subs:['Форсаж','Тёмные дела','Велесова ночь 1','Велесова ночь 2','Оперской','Новогодний','Чёрное золото','Охотничий','Египетская сила','Рождественский экспресс','Путь воина','Пиратский','Проклятие Велеса','Бандитский','Тихая роскошь','Мандариновый кейс']},
 {v:'Прочее',l:'Прочее',subs:['Инструменты','Для крафта','Другое']},
];
const CAT_SUBS=Object.fromEntries(CATS.map(c=>[c.v,c.subs]));

const KIND=[['sell','Продам'],['buy','Куплю']];
const KIND_TEXT={
 sell:{price:'Цена',phint:'Только цифры — можно 350.000.000 или 5кк.',desc:'Что продаёшь, где находится, основные детали (от 10 символов)'},
 buy:{price:'Бюджет',phint:'За сколько хочешь купить — только цифры.',desc:'Что хочешь купить, важные детали (от 10 символов)',descCond:'Что хочешь купить, в каком состоянии, важные детали (от 10 символов)'}
};
const COND_CATS=['Транспорт','Недвижимость'];
const MAX_CATEGORY=40;
const catLabel=v=>(CATS.find(c=>c.v===v)||{l:v}).l;
const SORTS={new:'Сначала новые',cheap:'Сначала дешёвые',exp:'Сначала дорогие',pop:'Популярные'};
const STATUS={pending:'На проверке',active:'В ленте',rejected:'Отклонено',sold:'Снято',removed:'Удалено модератором',publishing:'Публикуется',expired:'Срок истёк'};
const DURS=[[3600,'1 час'],[21600,'6 часов'],[86400,'1 день'],[259200,'3 дня'],[604800,'7 дней'],[1209600,'14 дней'],[2592000,'30 дней']];
const ICON={
  heart:'<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
  eye:'<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  home:'<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
  user:'<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  shield:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
  back:'<path d="M15 5l-7 7 7 7"/>',
  next:'<path d="M9 5l7 7-7 7"/>',
  x:'<path d="M6 6l12 12M18 6L6 18"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
  copy:'<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  img:'<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/>',
  tg:'<path d="M21 4L3 11l6 2 2 6 3-4 5 4z"/><path d="M9 13l8-6"/>',
  flag:'<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
  star:'<path d="M12 3l2.6 5.3 5.9.8-4.3 4.1 1 5.8L12 16.9 6.8 19l1-5.8L3.5 9.1l5.9-.8z"/>',
  edit:'<path d="M4 20h4l11-11-4-4L4 16v4z"/><path d="M13 7l4 4"/>',
  users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.5 3.4-5 6.5-5s5.7 1.5 6.5 5"/><circle cx="17" cy="9" r="2.5"/><path d="M16 15c2.8.2 4.8 1.7 5.5 5"/>',
  check:'<path d="M4 12l5 5L20 6"/>',
  tag:'<path d="M4 4h7l9 9-5 5-9-9V4z"/><circle cx="8.6" cy="8.6" r="1.4"/>',
};
Object.assign(ICON,{
  all:'<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><rect x="13" y="13" width="7" height="7" rx="2"/>',
  building:'<path d="M5 21V4h10v17M15 9h4v12M3 21h18M8 8h4M8 12h4M8 16h4"/>',
  car:'<path d="M3 16v-4l2.5-5h13L21 12v4zM3 12h18M6 16v3M18 16v3"/>',
  biz:'<rect x="3" y="8" width="18" height="12" rx="2"/><path d="M9 8V5h6v3M3 13h18"/>',
  tool:'<path d="M14 6a4 4 0 0 0 5 5l-9 9-4-4 9-9z"/>',
  settings:'<path d="M4 8h9M17 8h3M4 16h3M11 16h9"/><circle cx="15" cy="8" r="2"/><circle cx="9" cy="16" r="2"/>',
  theme:'<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor" stroke="none"/>',
  help:'<circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.6 2.6 0 1 1 3.5 2.4c-.8.4-1.1 1-1.1 1.8v.4"/><circle cx="12" cy="16.6" r="1" fill="currentColor" stroke="none"/>',
  trophy:'<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H4.5a3.5 3.5 0 0 0 3.6 3.4M16 6h3.5a3.5 3.5 0 0 1-3.6 3.4"/><path d="M12 13v4M8.5 20h7M9.5 17h5"/>',
  hash:'<path d="M9.5 4 7.5 20M16.5 4l-2 16M4.5 9.5h15M3.5 15h15"/>',
  bag:'<path d="M5.5 8h13l-1.1 12.2a1.6 1.6 0 0 1-1.6 1.5H8.2a1.6 1.6 0 0 1-1.6-1.5z"/><path d="M9 8V6.8a3 3 0 0 1 6 0V8"/>',
  gem:'<path d="M6.5 3h11L21 9l-9 12L3 9z"/><path d="M3 9h18M9.8 3 12 9l2.2-6"/>',
  box:'<path d="M3.5 8 12 3.5 20.5 8v8L12 20.5 3.5 16z"/><path d="M3.5 8 12 12.5 20.5 8M12 12.5V20.5"/>',
  flame:'<path d="M12 3c1 3-1.5 4.5-1.5 7a1.6 1.6 0 0 0 3.2 0c0-1 .5-1.8 1.3-2.6.9 1.3 1.5 2.4 1.5 3.6a5.2 5.2 0 0 1-10.5 0c0-4.5 3-6 4.5-8z"/>',
  snow:'<path d="M12 3v18M4.4 7.6l15.2 8.8M19.6 7.6 4.4 16.4"/><path d="M12 3l-1.8 1.8M12 3l1.8 1.8M12 21l-1.8-1.8M12 21l1.8-1.8"/>',
  gift:'<rect x="4" y="10" width="16" height="10" rx="1.2"/><path d="M12 10v10M4 14h16"/><path d="M12 10c-2-.8-3.5-.3-3.5 1.2 0 1.5 2 1.8 3.5-1.2z"/><path d="M12 10c2-.8 3.5-.3 3.5 1.2 0 1.5-2 1.8-3.5-1.2z"/><circle cx="12" cy="9.6" r="1.1"/>'
});
const catIcon=v=>({'':'all','Транспорт':'car','Недвижимость':'building','Бизнесы':'biz','Номера':'hash','Аксессуары':'bag','Скины':'gem','Кейсы':'box','Прочее':'box'})[v]||'tag';
/* иконки категорий — линейные SVG в общем стиле интерфейса */
const svg=(n,cls)=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');if(cls)s.setAttribute('class',cls);s.innerHTML=ICON[n];return s};
const h=(t,a={},...k)=>{const e=document.createElement(t);for(const[n,v]of Object.entries(a)){if(v==null||v===false)continue;if(n==='class')e.className=v;else if(n.startsWith('on'))e.addEventListener(n.slice(2),v);else e.setAttribute(n,v===true?'':String(v).replace(/^(null|undefined|None)$/,'')||'') }for(const c of k.flat()){if(c==null||c===false)continue;const s=(typeof c==='string'||typeof c==='number')?String(c):null;if(s!=null&&(s==='null'||s==='undefined'||s==='None'))continue;e.append(c.nodeType?c:document.createTextNode(s==null?c:s))}return e};
function closeSheet(el){if(!el||el.dataset.closing)return;el.dataset.closing='1';el.classList.add('out');setTimeout(()=>el.remove(),190)}
const root=document.getElementById('root');
function toast(m){const t=h('div',{class:'toast'},m);document.body.append(t);setTimeout(()=>t.remove(),3000)}
async function api(p,o={}){
  const headers={'X-Init-Data':tg?tg.initData:'',...(o.headers||{})};
  if(typeof o.body==='string'&&!(o.headers&&o.headers['Content-Type']))headers['Content-Type']='application/json';
  const r=await fetch(p,{...o,headers});
  const j=await r.json().catch(()=>({}));
  if(!r.ok)throw new Error(j.error||'Нет связи, попробуй ещё раз');
  return j
}
const post=(p,b)=>api(p,{method:'POST',body:JSON.stringify(b)});
const haptic=k=>{try{tg&&tg.HapticFeedback&&tg.HapticFeedback.impactOccurred(k||'light')}catch(e){}};
function ago(ts){const s=Date.now()/1000-ts;if(s<3600){const m=Math.max(1,Math.floor(s/60));return m+' '+plural(m,['минуту','минуты','минут'])+' назад'}if(s<86400){const h=Math.floor(s/3600);return h+' '+plural(h,['час','часа','часов'])+' назад'}const d=Math.floor(s/86400);if(d===1)return'вчера';if(d<30)return d+' '+plural(d,['день','дня','дней'])+' назад';return new Date(ts*1000).toLocaleDateString('ru')}
function parsePrice(t){t=(t||'').toLowerCase();const m=t.match(/(\d+(?:[ .,]\d+)*)\s*(млрд|ккк|kkk|млн|кк|kk|к|k|м|m)?(?![a-zа-я])/);if(!m)return null;const mul={'млрд':1e9,'ккк':1e9,'kkk':1e9,'млн':1e6,'кк':1e6,'kk':1e6,'м':1e6,'m':1e6,'к':1e3,'k':1e3}[m[2]]||1;const v=m[2]?parseFloat(m[1].replace(/ /g,'').replace(',','.')):parseFloat(m[1].replace(/[ .,]/g,''));return isNaN(v)?null:Math.round(v*mul)}
const fmtGP=s=>{let d=(s||'').replace(/\D/g,'').slice(0,8),p=[];while(d.length>2){p.unshift(d.slice(-2));d=d.slice(0,-2)}if(d)p.unshift(d);return p.join('-')};
const fmt=n=>n==null?'':String(Math.floor(n)).replace(/\B(?=(\d{3})+(?!\d))/g,'.');
/* живая расстановка точок: пользователь печатает цифры — поле само показывает 1.000.000.
   Ввод с буквами/суффиксами (5кк, договорная) не трогаем — его разбирает parsePrice. */
function livePriceFormat(inp){
  inp.addEventListener('input',()=>{
    const v=inp.value;
    if(!/^[\d\s.,]*$/.test(v))return;
    const d=v.replace(/\D/g,'').slice(0,10);
    const before=(v.slice(0,inp.selectionStart).match(/\d/g)||[]).length;
    const nv=d?fmt(+d):'';
    if(inp.value===nv)return;
    inp.value=nv;
    let pos=0,c=0;
    while(pos<nv.length&&c<before){if(/\d/.test(nv[pos]))c++;pos++}
    try{inp.setSelectionRange(pos,pos)}catch(e){}
  });
}
function agoS(ts){const s=Date.now()/1000-ts;if(s<3600)return Math.max(1,Math.floor(s/60))+' мин';if(s<86400)return Math.floor(s/3600)+' ч';const d=Math.floor(s/86400);return d<30?d+' дн':new Date(ts*1000).toLocaleDateString('ru')}
const fmtR=v=>v==null||v===''?'—':(+v).toFixed(1).replace('.',',');
const wearFmt=w=>{w=(w||'').trim();return /^\d{1,3}%?$/.test(w)?(w.endsWith('%')?w:w+'%'):w};
async function copy(t){try{await navigator.clipboard.writeText(t)}catch(e){const i=h('textarea');i.value=t;document.body.append(i);i.select();try{document.execCommand('copy')}catch(e){}i.remove()}toast('Скопировано');haptic()}
function openTg(u){const l='https://t.me/'+u.replace(/^@/,'');tg&&tg.openTelegramLink?tg.openTelegramLink(l):open(l)}
const ask=(m,cb)=>tg&&tg.showConfirm?tg.showConfirm(m,ok=>ok&&cb()):confirm(m)&&cb();

/* ---------- фото: сначала миниатюра, потом оригинал ---------- */
function lazyImg(src,alt='',fallback='',onload){
  const i=h('img',{alt,decoding:'async',loading:'lazy'});
  i.onload=()=>{i.classList.add('in');if(onload)onload(i)};
  i.onerror=()=>{if(fallback&&i.src!==location.origin+fallback){i.src=fallback;return}i.replaceWith(h('div',{class:'none'},svg('img')))};
  i.src=src;return i
}
function progressive(thumb,full,onload){
  const i=h('img',{alt:'',decoding:'async'});
  let tried=false;
  const loaded=()=>{if(onload)onload(i)};
  i.addEventListener('load',loaded);
  i.onerror=()=>{
    if(!tried&&full&&i.src!==location.origin+full){tried=true;i.src=full;return}
    i.replaceWith(h('div',{class:'none'},svg('img')))
  };
  i.src=thumb;const f=new Image();f.onload=()=>{i.src=full};f.src=full;return i
}

/* карусель на pointer events: свайп работает одинаково на iOS, Android и ПК */
function dragStrip(view,track,n,onIdx,onSwipe,startIdx,canDrag){
  let idx=startIdx||0,sx=0,px=0,base=0,dx=0,mt=0,drag=false,w=0;
  const act=new Set();
  const pos=(off,anim)=>{track.style.transition=anim?'transform .3s cubic-bezier(.25,.8,.3,1)':'none';track.style.transform='translateX('+off+'px)'};
  const go=i=>{idx=Math.max(0,Math.min(n-1,i));pos(-idx*w,true);if(onIdx)onIdx(idx)};
  view.addEventListener('pointerdown',e=>{act.add(e.pointerId);if(act.size>1){drag=false;return}if(canDrag&&canDrag())return;if(e.button!=null&&e.button!==0)return;w=view.clientWidth||1;sx=e.clientX;px=e.clientX;base=-idx*w;dx=0;mt=0;drag=true;try{view.setPointerCapture(e.pointerId)}catch(_){};pos(base,false)});
  view.addEventListener('pointermove',e=>{if(!drag||!act.has(e.pointerId))return;dx=e.clientX-sx;mt+=Math.abs(e.clientX-px);px=e.clientX;let off=base+dx;const min=-(n-1)*w;off=off>0?off*.25:off<min?min+(off-min)*.25:off;pos(off,false)});
  const end=e=>{act.delete(e.pointerId);if(!drag)return;drag=false;const th=w*.18;go(dx<-th?idx+1:dx>th?idx-1:idx);if(onSwipe)onSwipe(mt>12)};
  view.addEventListener('pointerup',end);view.addEventListener('pointercancel',end);
  return{go,relayout:()=>{w=view.clientWidth||1;pos(-idx*w,true)}};
}
/* ---------- состояние ---------- */
const S={tab:'feed',cat:localStorage.cat||'',sub:localStorage.sub||'',q:'',pmin:(()=>{const v=+localStorage.pmin;return v>0&&v<=1e9?v:null})(),pmax:(()=>{const v=+localStorage.pmax;return v>0&&v<=1e9?v:null})(),sort:localStorage.sort||'new',ads:[],hidden:new Set(),me:{role:'user',favs:[],fav_sellers:[],mine:[],profile:{}},shown:20,loaded:false,favTab:'ads',lbKind:'users'};
const saved=()=>{localStorage.cat=S.cat;localStorage.sub=S.sub;localStorage.sort=S.sort};
const isFav=id=>S.me.favs.includes(id);
const isSellerFav=id=>(S.me.fav_sellers||[]).some(x=>x.id===id);
const sellerNotify=id=>{const x=(S.me.fav_sellers||[]).find(x=>x.id===id);return x?x.notify:true};
async function toggleSellerFav(p,btn){
  try{const r=await post('/api/seller/fav',{id:p.id,on:!isSellerFav(p.id)});S.me.fav_sellers=r.fav_sellers||[];haptic();
    document.querySelectorAll('[data-sfav="'+p.id+'"]').forEach(x=>x.classList.toggle('on',isSellerFav(p.id)));
    if(btn)btn.classList.toggle('on',isSellerFav(p.id));
    if(S.tab==='favs'&&S.favTab==='sellers')render()}
  catch(e){toast(e.message)}
}
const fmtGameId=v=>{v=(v||'').replace(/\D/g,'');return v.length===6?v.slice(0,3)+'-'+v.slice(3):v.length===7?v.slice(0,3)+'-'+v.slice(3):v};
const GAME_ID_OK=/^\d{6,7}$/;
const gameIdOk=v=>{const d=(v||'').replace(/[\s\-]/g,'');return !d||GAME_ID_OK.test(d)};
const goHome=()=>{S.tab='feed';S.cat='';S.sub='';S.q='';saved();S.shown=20;render()};
const gpRow=(l,v,extra='')=>v==null||v===''?null:h('div',{class:'gp-row'},h('div',{},h('small',{},l),h('b',{},v)),extra?h('span',{class:'val'},extra):null);
const gpCard=rows=>rows.filter(Boolean).length?h('div',{class:'card',style:'margin-top:12px;padding:2px 14px'},...rows.filter(Boolean)):null;

function sorted(list){
  const a=list.slice();
  const price=x=>x.price_num==null?null:x.price_num;
  const cmp=({
    new:(x,y)=>y.id-x.id,
    cheap:(x,y)=>((price(x)==null?Infinity:price(x))-(price(y)==null?Infinity:price(y)))||y.id-x.id,
    exp:(x,y)=>((price(y)==null?-1:price(y))-(price(x)==null?-1:price(x)))||y.id-x.id,
    pop:(x,y)=>(y.likes*3+y.views)-(x.likes*3+x.views)||y.id-x.id,
  }[S.sort])||((x,y)=>y.id-x.id);
  a.sort((x,y)=>(y.vip-x.vip)||cmp(x,y));
  return a;
}
function filtered(){
  let r=S.tab==='favs'?S.ads.filter(a=>isFav(a.id)):S.ads;
  if(S.tab!=='favs'){
    const s=S.q.trim().toLowerCase();
    if(S.pmin!=null||S.pmax!=null)r=r.filter(a=>a.price_num!=null&&(S.pmin==null||a.price_num>=S.pmin)&&(S.pmax==null||a.price_num<=S.pmax));
    r=r.filter(a=>(!S.cat||a.category===S.cat)&&(!S.sub||a.subcategory===S.sub)&&(!s||((a.title||'')+' '+(a.description||'')+' '+(a.price||'')+' '+(a.price_num!=null?String(a.price_num):'')+' '+(a.category||'')+' '+(a.subcategory||'')+' '+(a.vehicle||'')+' '+(a.tuning||'')+' '+(a.stage||'')+' '+(a.wear||'')+' '+(a.nick||'')+' '+(a.seller_name||'')).toLowerCase().includes(s)));
  }
  return sorted(r);
}

/* ---------- плитка ---------- */
function tile(a){
  const like=h('button',{class:'like'+(isFav(a.id)?' on':''),'data-fav':a.id,'aria-label':'В избранное',onclick:e=>{e.stopPropagation();toggleFav(a,like)}},svg('heart'));
  const photos=a.photos||[];
  let picInner,picCount=null,swiped=false,curIdx=0;
  const ratios=[];
  if(photos.length){
    const strip=h('div',{class:'ps'}),track=h('div',{class:'ps-t'});
    photos.forEach((p,i)=>{const w=h('div',{class:'ps-i'});w.append(lazyImg((a.thumbs&&a.thumbs[i])||p,'',p,el=>{const r=el.naturalWidth/el.naturalHeight;if(r>0&&isFinite(r)){ratios[i]=r;if(i===curIdx)pic.style.aspectRatio=(r>=0.4&&r<=2.5)?r:''}}));track.append(w)});
    strip.append(track);
    strip.addEventListener('pointerdown',()=>{swiped=false});
    dragStrip(strip,track,photos.length,i=>{curIdx=i;if(picCount)picCount.textContent=(i+1)+'/'+photos.length;if(ratios[i])pic.style.aspectRatio=(ratios[i]>=0.4&&ratios[i]<=2.5)?ratios[i]:''},m=>{if(m)swiped=true});
    picInner=strip;
    if(photos.length>1)picCount=h('div',{class:'n'},'1/'+photos.length);
  }else picInner=h('div',{class:'none'},svg(catIcon(a.category)));
  const pic=h('div',{class:'pic'},picInner,a.status==='sold'?h('div',{class:'tag'},'Снято'):(a.vip&&h('div',{class:'tag vip'},svg('flame','em'),' ТОП')),a.kind==='buy'&&h('div',{class:'tag'},'Куплю'),like,picCount);
  return h('div',{class:'tile'+(a.status==='sold'?' sold':''),onclick:()=>{if(!swiped)openAd(a)}},pic,h('div',{class:'tb'},h('div',{class:'price'},a.price),h('div',{class:'ttl'},a.title||''),
    h('div',{class:'sub'},h('span',{},svg('heart'),a.likes),a.reviews_n?h('span',{class:'rate'},'★ ',h('b',{},fmtR(a.rating))):null,h('span',{},agoS(a.ts)))));
}
async function toggleFav(a,btn){
  try{const r=await post('/api/fav',{id:a.id});S.me.favs=r.favs;a.likes=r.likes;haptic();
    document.querySelectorAll('[data-fav="'+a.id+'"]').forEach(x=>x.classList.toggle('on',isFav(a.id)));
    if(btn)btn.classList.toggle('on',isFav(a.id));
    if(S.tab==='favs'&&!isFav(a.id)&&btn&&!btn.closest('.sheet'))render()}
  catch(e){toast(e.message)}
}

/* ---------- каркас ---------- */
let headEl,listEl,chipsEl,chips2El,catsBarEl,sentinel,io;
function scramblePh(input){
  const words=['Тачка','Недвижка','Участок','Бизнес','Номерок','Скин'];
  const chars='!<>-_\\/[]{}=+*^?#';
  let w=0,p=0;
  const iv=setInterval(()=>{
    if(!input.isConnected){clearInterval(iv);return}
    if(input.value||document.hidden)return;
    const t=words[w];
    if(p<t.length+7){
      let s='';
      for(let i=0;i<t.length;i++)s+=i<p?t[i]:chars[(Math.random()*chars.length)|0];
      input.placeholder=s+' — что ищешь?';
      p+=0.85;
    }else{w=(w+1)%words.length;p=0}
  },45);
}
function shell(){
  root.replaceChildren();
  chipsEl=null;chips2El=null;catsBarEl=null;
  if(io)io.disconnect();
  if(S.tab==='feed'||S.tab==='favs'){
    let searchEl=null,chips=null,chips2=null,favChips=null;
    if(S.tab==='feed'){
      const input=h('input',{placeholder:'Тачка, недвижка, участочек — что ищешь?',value:S.q,enterkeyhint:'search'});
      input.oninput=()=>{S.q=input.value;S.shown=20;drawList();updClear()};
      input.onkeydown=e=>{if(e.key==='Enter')input.blur()};
      const clearBtn=h('button',{type:'button',class:'search-x','aria-label':'Очистить поиск',style:'display:none',onclick:()=>{S.q='';input.value='';S.shown=20;drawList();updClear();input.focus()}});clearBtn.append(svg('x'));
      const updClear=()=>{clearBtn.style.display=S.q?'':'none'};
      updClear();
      scramblePh(input);
      searchEl=h('div',{class:'search'},svg('search'),input,clearBtn);
      chips=h('div',{class:'chips'});chipsEl=chips;
      chips2=h('div',{class:'chips'});chips2El=chips2;
    }else{
      favChips=h('div',{class:'chips'});
      favChips.replaceChildren(...[['ads','Объявления'],['sellers','Продавцы']].map(([k,l])=>
        h('button',{class:'chip'+(S.favTab===k?' on':''),onclick:()=>{S.favTab=k;render()}},l)));
    }
    const priceOn=S.pmin!=null||S.pmax!=null;
    const sel=h('div',{class:'sort'},S.tab==='feed'?h('button',{type:'button',class:'sbtn'+(priceOn?' on':''),onclick:priceSheet},priceOn?'Цена: '+(S.pmin!=null?'от '+fmt(S.pmin):'')+(S.pmax!=null?' до '+fmt(S.pmax):''):'Цена'):null,Object.entries(SORTS).map(([k,v])=>h('button',{type:'button',class:'sbtn'+(S.sort===k?' on':''),onclick:e=>{S.sort=k;saved();S.shown=20;drawList();e.currentTarget.parentElement.querySelectorAll('.sbtn').forEach(b=>b.classList.toggle('on',b===e.currentTarget))}},v)));
    const count=h('span',{id:'cnt'});
    headEl=h('div',{class:'head'},h('div',{class:'brand'},
      h('button',{class:'home-link',onclick:goHome,'aria-label':'На главную'},h('div',{class:'logo'},logoEl('logo-img'),S.tab==='favs'?h('span',{class:'brand-fav'},svg('heart')):null,h('b',{},S.tab==='favs'?'Избранное':'Купи-продай'))),
      h('div',{class:'brand-r'},h('button',{class:'ib gift-btn','aria-label':'Праздничный подарок',onclick:giftSheet},svg('gift')),h('button',{class:'ib gear','aria-label':'Оформление',onclick:themeSheet},svg('theme')))),
      searchEl,favChips);
    /* категории живут в отдельной липкой панели — шапка может уезжать при скролле,
       а разделы всегда остаются под рукой и не перекрываются лентой */
    catsBarEl=S.tab==='feed'?h('div',{class:'catsbar'},chips,chips2):null;
    listEl=h('div');
    root.append(headEl,...(catsBarEl?[catsBarEl]:[]),h('div',{class:'bar'},count,sel),listEl);
    measureHead();
  }
  nav();
  drawChips();
}
/* Категории берём и из объявлений: свои категории появляются в фильтре автоматически */
function drawChips(){
  if(!chipsEl)return;
  const syncHead=()=>{if(headEl&&headEl.classList.contains('hide'))measureHead();else layoutCats()};
  const cats=[...new Set([...CATS.map(c=>c.v),...S.ads.map(a=>a.category).filter(c=>c&&!S.hidden.has(c)&&!/аккаунт|account/i.test(c))])];
  chipsEl.replaceChildren(...[{v:'',l:'Все'},...cats.map(v=>({v,l:catLabel(v)}))].map(c=>
    h('button',{class:'chip'+(S.cat===c.v?' on':''),onclick:()=>{
      S.cat=c.v;if(!(CAT_SUBS[c.v]||[]).includes(S.sub))S.sub='';saved();S.shown=20;drawChips();drawList();
    }},c.l)));
  if(chips2El){
    const subs=CAT_SUBS[S.cat]||[];
    chips2El.style.display=subs.length?'flex':'none';
    chips2El.replaceChildren(...subs.map(sv=>
      h('button',{class:'chip'+(S.sub===sv?' on':''),onclick:()=>{
        S.sub=S.sub===sv?'':sv;saved();S.shown=20;drawChips();drawList();
      }},sv)));
  }
  syncHead();
}
function nav(){
  var _oldNav=document.querySelector('.nav');if(_oldNav)_oldNav.remove();
  const pend=S.me.pending||0;
  const b=(id,ic,t,extra)=>h('button',{class:S.tab===id?'on':'',onclick:()=>go(id)},svg(ic),t,extra);
  const n=h('div',{class:'nav'},b('feed','home','Лента'),b('top','trophy','Рейтинг'),
    h('button',{class:'add',onclick:openForm,'aria-label':'Подать объявление'},h('div',{class:'plus'},svg('plus'))),
    b('favs','heart','Избранное'),b('mine','user','Профиль'),((S.me.role==='admin'||S.me.role==='owner'||S.me.role==='support'||S.me.role==='dev'||S.me.role==='creator')?b('staff','shield','Штаб',pend?h('i',{class:'dot'},pend):null):null));
  document.body.append(n);
}
function go(t){S.tab=t;S.shown=20;load()}

/* прилипание панели категорий: под видимой шапкой — на её высоту, под уехавшей — к верху.
   Высоту шапки меряем только при смене раскладки, не на каждый скролл — иначе reflow лагает. */
let headH=0;
function measureHead(){
  headH=headEl?headEl.offsetHeight:0;
  if(headEl&&headEl.classList.contains('hide'))headEl.style.marginTop=(-headH)+'px';
  layoutCats();
}
function layoutCats(){
  if(!catsBarEl)return;
  catsBarEl.style.top=(headEl&&headEl.classList.contains('hide'))?'0px':headH+'px';
}
function drawList(){
  if(!listEl)return;
  if(S.tab==='favs'&&S.favTab==='sellers'){favSellersView();return}
  const r=filtered();
  const cnt=document.getElementById('cnt');if(cnt)cnt.textContent=S.loaded?(r.length?r.length+' '+plural(r.length,['объявление','объявления','объявлений']):''):'';
  if(!S.loaded){listEl.replaceChildren(h('div',{class:'grid'},[1,2,3,4].map(()=>h('div',{class:'tile sk'},h('div',{class:'pic'}),h('div',{class:'tb'},h('div',{class:'l',style:'width:60%'}),h('div',{class:'l'}))))));return}
  if(!r.length){const xm=document.documentElement.dataset.theme==='xmas'&&S.tab!=='favs'&&!S.ads.length;listEl.replaceChildren(h('div',{class:'empty'},h('b',{},S.tab==='favs'?'В избранном пусто':xm?'Время найти что-то особенное':'Ничего не найдено'),S.tab==='favs'?'Нажми на сердечко у объявления, чтобы сохранить его.':(S.ads.length?'Попробуй другое слово или категорию.':xm?'Подарки уже ждут своего хозяина — подай объявление или загляни позже.':'Объявлений пока нет. Нажми «+» внизу и подай первое.')));return}
  const g=h('div',{class:'grid'},r.slice(0,S.shown).map(tile));
  sentinel=h('div',{class:'more'});
  listEl.replaceChildren(g,r.length>S.shown?sentinel:'');
  if(io)io.disconnect();
  if(r.length>S.shown){io=new IntersectionObserver(en=>{if(en[0].isIntersecting){S.shown+=20;drawList()}},{rootMargin:'400px'});io.observe(sentinel)}
}
function leftTxt(a){if(!a.expires_at)return'';const s=a.expires_at-Date.now()/1000;
  if(s<=0)return'срок истёк';if(s<3600)return'осталось '+Math.max(1,Math.floor(s/60))+' мин';
  if(s<86400)return'осталось '+Math.floor(s/3600)+' ч';const d=Math.floor(s/86400);return'осталось '+d+' '+plural(d,['день','дня','дней'])}
const plural=(n,f)=>{n=Math.abs(n)%100;const k=n%10;return n>10&&n<20?f[2]:k>1&&k<5?f[1]:k===1?f[0]:f[2]};

/* ---------- профиль ---------- */
function sheetShell(title,locked){
  if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();
  const sh=h('div',{class:'sheet'});
  if(locked)sh.dataset.locked='1';
  const close=()=>{closeSheet(sh);tg&&tg.BackButton&&tg.BackButton.hide()};
  const body=h('div',{class:'pad'});
  sh.append(h('div',{class:'top'},locked?null:h('button',{class:'ib',onclick:close,'aria-label':'Назад'},svg('back')),h('h2',{},title)),body);
  document.body.append(sh);
  if(!locked&&tg&&tg.BackButton){tg.BackButton.show()}
  return {sh,body,close};
}
function priceSheet(){
  const s=sheetShell('Цена');s.body.classList.add('f');
  const pmaxN=1000000000;
  const cleanPriceInput=inp=>{inp.oninput=()=>{inp.value=inp.value.replace(/[^\d\s.,кКмМ]/g,'').replace(/\.{2,}/g,'.').replace(/\s{2,}/g,' ');
    const n=parsePrice(inp.value);if(n!=null&&n>pmaxN){inp.value=fmt(pmaxN)}}};
  const lo=h('input',{type:'text',inputmode:'text',maxlength:15,placeholder:'от, например 500000',value:S.pmin!=null?fmt(S.pmin):''});
  const hi=h('input',{type:'text',inputmode:'text',maxlength:15,placeholder:'до, например 5000000',value:S.pmax!=null?fmt(S.pmax):''});
  cleanPriceInput(lo);cleanPriceInput(hi);livePriceFormat(lo);livePriceFormat(hi);
  const hint=h('div',{class:'hint'},'Только цифры, до 1.000.000.000. Объявления с ценой «договорная» под фильтр не попадают.');
  const apply=h('button',{class:'btn',type:'button',onclick:()=>{
    const a=lo.value.trim()?parsePrice(lo.value):null,b=hi.value.trim()?parsePrice(hi.value):null;
    if((lo.value.trim()&&a==null)||(hi.value.trim()&&b==null))return toast('Не понял цену, напиши число');
    if(a!=null&&a>pmaxN||b!=null&&b>pmaxN)return toast('Максимум 1.000.000.000');
    if(a!=null&&b!=null&&a>b)return toast('«От» больше, чем «до»');
    S.pmin=a;S.pmax=b;localStorage.pmin=a==null?'':a;localStorage.pmax=b==null?'':b;S.shown=20;s.close();render()}},'Показать');
  const reset=h('button',{class:'btn sec',type:'button',onclick:()=>{S.pmin=S.pmax=null;localStorage.pmin='';localStorage.pmax='';S.shown=20;s.close();render()}},'Сбросить');
  s.body.append(h('label',{},'Цена от'),lo,h('label',{},'Цена до'),hi,hint,h('div',{class:'acts'},reset,apply));
}
function themeSheet(){
  const s=sheetShell('Оформление');
  const cur=localStorage.getItem(THEME_KEY)||'';
  const opt=(v,label,sub,dot)=>{const on=cur===v;
    return h('button',{class:'theme-opt'+(on?' on':''),onclick:()=>{v?localStorage.setItem(THEME_KEY,v):localStorage.removeItem(THEME_KEY);applyTheme();try{measureHead()}catch(e){}haptic();s.close()}},
      h('span',{class:'theme-dot '+dot}),h('div',{},h('b',{},label),h('small',{},sub)),on?svg('check'):null)};
  s.body.append(h('div',{class:'sec'},
    opt('','Светлая','Белая, как в Telegram днём','lt'),opt('dark','Тёмная','Тёмно-синяя, как ночная тема Telegram','dk'),opt('auto','Авто','Подстраивается под тему Telegram','au'),
    opt('beta','Бета','Новая тема: тёплая бумага и глубокий зелёный','bt'),
    opt('ny','Новогодняя','Зимняя ночь: глубокий синий и лёд','ny'),
    opt('xmas','Новогодняя BETA','Праздник: красный, золото и зима — тестовая тема','xm')));

}
const XMAS_LINES=[
 'Пусть этот год будет щедрым на хорошие находки.',
 'Маленький подарок тем, кто делает доску живой.',
 'Подарки уже ждут своего хозяина — загляни в ленту.',
 'Пусть сделки будут честными, а цены — приятными.',
 'Счастья в новом году и выгодных находок каждый день.'
];
function giftSheet(){
  const s=sheetShell('С праздником');s.body.classList.add('f');
  const line=XMAS_LINES[Math.floor(Math.random()*XMAS_LINES.length)];
  const gp=h('div',{class:'gp'});
  gp.innerHTML='<svg viewBox="0 0 120 120" class="gp-svg" aria-hidden="true">'
    +'<ellipse cx="60" cy="100" rx="36" ry="7" fill="#e7eff9"/>'
    +'<g class="gp-box"><rect x="27" y="60" width="66" height="42" rx="7" fill="#c1272d"/><rect x="56" y="60" width="8" height="42" fill="#d4a94e"/><rect x="27" y="60" width="66" height="9" rx="4" fill="#a81e30"/></g>'
    +'<g class="gp-lid"><rect x="22" y="44" width="76" height="18" rx="6" fill="#d64545"/><rect x="55" y="44" width="10" height="18" fill="#d4a94e"/>'
    +'<path d="M60 46c-5-4-10-3-10 0 0 3.4 5 3.6 10 0z" fill="#d4a94e"/><path d="M60 46c5-4 10-3 10 0 0 3.4-5 3.6-10 0z" fill="#d4a94e"/><circle cx="60" cy="45.4" r="2.2" fill="#b8892f"/></g>'
    +'<g fill="#d4a94e"><path class="gp-sp" style="animation-delay:.75s" transform="translate(24 26)" d="M0-8l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/>'
    +'<path class="gp-sp" style="animation-delay:.95s" transform="translate(96 20) scale(.8)" d="M0-8l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/>'
    +'<path class="gp-sp" style="animation-delay:1.1s" transform="translate(80 10) scale(.6)" d="M0-8l2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="#2f6fb8"/></g></svg>';
  s.body.append(h('div',{class:'gp-wrap'},gp,
    h('h3',{class:'gp-t'},'С праздником!'),
    h('p',{class:'gp-s'},line),
    h('button',{class:'btn',onclick:s.close},'Понятно')));
}
function bugSheet(){
  const s=sheetShell('Нашли баг?');s.body.classList.add('f');
  const tx=h('textarea',{maxlength:1000,rows:5,placeholder:'Что случилось, где и как повторить'});
  const send=h('button',{class:'btn',type:'button'},'Отправить');
  send.onclick=async()=>{send.disabled=true;try{await post('/api/bug',{text:tx.value});toast('Отправили — спасибо!');s.close()}catch(e){toast(e.message);send.disabled=false}};
  s.body.append(h('div',{class:'sec'},
    h('p',{class:'desc'},'Расскажи, что сломалось или выглядит не так. Уйдёт в админ-чат — без ссылок, до 1000 символов.'),
    h('label',{},'Что случилось'),tx,
    h('div',{class:'hint',style:'margin:8px 0 14px'},'Чем подробнее — тем быстрее найдём.'),
    send));
}
const DEF_AVATAR='data:image/svg+xml;utf8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><rect width="96" height="96" fill="#2457e6"/><circle cx="48" cy="34" r="14" fill="#ffffff" opacity=".95"/><path d="M20 78c3-19 14-28 28-28s25 9 28 28z" fill="#ffffff" opacity=".95"/></svg>');
function avatarEl(p,cls='avatar sm'){
  const fb=()=>h('img',{class:cls,src:DEF_AVATAR,alt:''});
  if(!(p&&p.avatar))return fb();
  const im=h('img',{class:cls,src:p.avatar,alt:'',referrerpolicy:'no-referrer'});
  let fell=false;
  im.onerror=()=>{if(!fell){fell=true;im.src=DEF_AVATAR}};
  return im;
}
const ROLE_LABEL={owner:'Владелец',creator:'Создатель',admin:'Админ',dev:'Кодер',mod:'Модератор',support:'Поддержка',user:'Игрок'};
const roleBadge=r=>ROLE_LABEL[r]?h('span',{class:'badge role r-'+r},ROLE_LABEL[r]):null;
const PRIV_LABEL={youtuber:'Ютубер',streamer:'Стример'};
const privBadge=p=>p&&PRIV_LABEL[p.privilege]?h('span',{class:'badge role r-'+p.privilege},PRIV_LABEL[p.privilege]):null;
const lvlCls=n=>n>=50?'lvl-50':n>=25?'lvl-25':n>=10?'lvl-10':'lvl-1';
const lvlBadge=(n,txt)=>h('span',{class:'badge lvl '+lvlCls(n)},txt||('Уровень '+n));
function xpLine(p){
  const l=p&&p.level||{level:1,xp:0,into:0,need:100};
  return h('div',{},h('div',{class:'badges'},lvlBadge(l.level),h('span',{class:'badge'},l.xp+' XP')),
    h('div',{class:'xpbar'},h('i',{style:'width:'+Math.min(100,l.into)+'%'})));
}
function profileMini(p){
  if(!p)return null;
  const st=p.stats||{};
  const isSelf=p.id===S.me.id;
  const star=isSelf?null:h('button',{class:'star-btn'+(isSellerFav(p.id)?' on':''),'data-sfav':p.id,'aria-label':'Подписаться на продавца',onclick:e=>{e.stopPropagation();toggleSellerFav(p,star)}},svg('star'));
  return h('div',{class:'seller',style:'cursor:pointer',onclick:()=>openProfile(p.id)},avatarEl(p),
    h('div',{class:'who'},h('b',{},p.game_nick||p.name||'Игрок',' ',roleBadge(p.role),privBadge(p)),h('small',{},'Ур. '+(p.level&&p.level.level||1),' · ',(p.reviews||0),' ',plural(p.reviews||0,['отзыв','отзыва','отзывов']))),
    star,
    p.rating!=null?h('span',{class:'rate'},h('b',{},fmtR(p.rating)),' / 5'):null,
    svg('next'));
}
function openProfile(uid){
  const sh=h('div',{class:'sheet'});
  const close=()=>{closeSheet(sh);tg&&tg.BackButton&&tg.BackButton.hide()};
  sh.append(h('div',{class:'top'},h('button',{class:'ib',onclick:close,'aria-label':'Назад'},svg('back')),h('h2',{},'Профиль')),
    h('div',{class:'pad'},h('div',{class:'hint'},'Загрузка...')));
  document.body.append(sh);
  if(tg&&tg.BackButton){tg.BackButton.show()}
  api('/api/users/'+uid).then(p=>{
    const st=p.stats||{};
    const ach=(p.achievements||[]).map(a=>h('span',{class:'badge'},a.title));
    const gpRows=gpCard([
      gpRow('Игровой ник',p.game_nick),
      gpRow('Игровой номер',p.game_id?fmtGameId(p.game_id):''),
      gpRow('Telegram',p.tg_link===false?'отключён':'привязан')]);
    const starBtn=p.id===S.me.id?null:(()=>{const b=h('button',{class:'star-btn'+(isSellerFav(p.id)?' on':''),'data-sfav':p.id,'aria-label':'Подписаться на продавца',style:'width:42px;height:42px',onclick:()=>toggleSellerFav(p,b)},svg('star'));return b})();
    sh.querySelector('.pad').replaceChildren(
      h('div',{class:'prof'},avatarEl(p,'avatar'),h('div',{class:'who'},h('b',{},p.game_nick||p.name||'Игрок',' ',roleBadge(p.role),privBadge(p)),h('small',{},'Продавец на доске'),xpLine(p)),starBtn),
      gpRows,
      p.bio?h('p',{class:'desc',style:'margin-top:12px'},p.bio):null,
      h('div',{class:'stat-grid'},
        h('div',{class:'stat'},h('b',{},st.ads_active||0),h('span',{},'активных')),
        h('div',{class:'stat'},h('b',{},st.ads_sold||0),h('span',{},'продано')),
        h('div',{class:'stat'},h('b',{},fmtR(p.rating)),h('span',{},'рейтинг')),
        h('div',{class:'stat'},h('b',{},p.reviews||0),h('span',{},'отзывов')),
        h('div',{class:'stat'},h('b',{},st.unlocks||0),h('span',{},'контактов')),
        h('div',{class:'stat'},h('b',{},st.reviews_given||0),h('span',{},'оставлено'))),
      ach.length?h('div',{class:'badges',style:'margin-top:12px'},...ach):null,
      (()=>{const own=S.ads.filter(x=>x.seller_id===uid&&x.status==='active');return own.length?h('div',{style:'margin:18px -16px 0'},h('h3',{style:'margin:0 16px 10px;font-size:15px'},'Объявления продавца · '+own.length),h('div',{class:'grid'},own.map(tile))):null})(),
      p.member_since?h('div',{class:'hint',style:'margin-top:12px'},'На доске с '+new Date(p.member_since*1000).toLocaleDateString('ru')):null);
  }).catch(e=>{sh.querySelector('.pad').replaceChildren(h('div',{class:'empty'},e.message))});
}

/* ---------- мастер отзыва: оценка → отзыв → советы другим ---------- */
function reviewWizard(adId,onDone){
  const RATE_TXT=['Выбери оценку','Ужасно','Плохо','Нормально','Хорошо','Отлично'];
  let ratingVal=0;
  const rateTxt=h('div',{class:'rz-rate-txt'},RATE_TXT[0]);
  const stars=h('div',{class:'rz-stars'},[1,2,3,4,5].map(n=>h('button',{type:'button',class:'rz-star',onclick:()=>{ratingVal=n;paintStars()}},svg('star'))));
  function paintStars(){[...stars.children].forEach((b,i)=>b.classList.toggle('on',i<ratingVal));rateTxt.textContent=RATE_TXT[ratingVal]}
  paintStars();
  const txt=h('textarea',{maxlength:300,placeholder:'Что было хорошо, как прошла сделка, что можно улучшить'});
  const tips=h('textarea',{maxlength:300,placeholder:'Например: отвечает быстро, цена адекватная, товар соответствует описанию и фото'});
  const steps=[
    {t:'Оценка',d:'Поставь оценку продавцу — она пойдёт в его рейтинг и в таблицу лидеров.',n:h('div',{},stars,rateTxt)},
    {t:'Отзыв',d:'Расскажи, как прошла сделка. Этот текст увидят другие покупатели.',n:txt},
    {t:'Советы другим',d:'Что важно знать тем, кто собирается купить у этого продавца.',n:tips},
  ];
  let step=0;
  const dots=h('div',{class:'rz-dots'},steps.map(()=>h('i')));
  const ttl=h('div',{class:'rz-title'}),ds=h('div',{class:'rz-desc'}),body=h('div');
  const back=h('button',{class:'btn sec',type:'button'},'Назад');
  const next=h('button',{class:'btn',type:'button'},'Далее');
  const send=h('button',{class:'btn',type:'button'},'Отправить отзыв');
  back.onclick=()=>{if(step>0){step--;paint()}};
  next.onclick=()=>{if(step===0&&!ratingVal)return toast('Поставь оценку от 1 до 5');if(step<steps.length-1){step++;paint()}};
  send.onclick=async()=>{
    const tx=txt.value.trim(),tp=tips.value.trim();
    if(!tx&&!tp)return toast('Напиши хотя бы пару слов — пустой отзыв не опубликуется');
    send.disabled=true;
    try{await post('/api/review',{id:adId,rating:ratingVal,text:tx,tips:tp});toast('Отзыв опубликован');onDone()}catch(e){toast(e.message);send.disabled=false}
  };
  function paint(){
    const s=steps[step];
    ttl.textContent=s.t;ds.textContent=s.d;body.replaceChildren(s.n);
    back.style.visibility=step?'visible':'hidden';
    next.style.display=step===steps.length-1?'none':'';
    send.style.display=step===steps.length-1?'':'none';
    [...dots.children].forEach((d,i)=>d.classList.toggle('on',i<=step));
  }
  paint();
  return h('div',{class:'rev-wiz'},h('div',{class:'rz-head'},h('span',{class:'rz-kick'},'Новый отзыв'),dots),ttl,ds,body,h('div',{class:'rz-foot'},back,next,send));
}

/* ---------- объявление ---------- */
function openAd(a,fromMine){
  if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();
  if(!fromMine)post('/api/view',{id:a.id}).then(()=>{if(!a._v){a._v=1;a.views++}}).catch(()=>{});
  const sh=h('div',{class:'sheet col'});
  const close=()=>{closeSheet(sh);tg&&tg.BackButton&&tg.BackButton.hide()};
  const likeBtn=h('button',{class:'btn sec','data-fav':a.id},svg('heart'),'В избранное');
  likeBtn.classList.toggle('on',isFav(a.id));
  likeBtn.onclick=async()=>{await toggleFav(a,likeBtn);likeCount.textContent=a.likes};
  const likeCount=h('span',{},a.likes);
  let carMoved=false;
  const car=h('div',{class:'car'}),carTrack=h('div',{class:'car-t'});
  const carDims=[];
  const carFit=j=>{const d=carDims[j];if(d&&d[0]&&d[1])car.style.aspectRatio=(d[0]/d[1]>=0.4&&d[0]/d[1]<=2.5)?d[0]/d[1]:''};
  carTrack.append(...a.photos.map((p,i)=>{const s=h('div',{class:'s',onclick:()=>{if(!carMoved)viewer(a.photos,i)}});const im=progressive(a.thumbs[i]||a.photos[i],p,el=>{carDims[i]=[el.naturalWidth,el.naturalHeight];if(i===0)carFit(0)});s.append(im);return s}));
  car.append(carTrack);
  const dots=h('div',{class:'dots'},a.photos.map((_,i)=>h('i',{class:i?'':'on'})));
  car.addEventListener('pointerdown',()=>{carMoved=false});
  dragStrip(car,carTrack,Math.max(1,a.photos.length),i=>{[...dots.children].forEach((d,j)=>d.classList.toggle('on',j===i));carFit(i)},m=>{if(m)carMoved=true});
  const box=h('div');
  const sellerBox=h('div',{class:'card',style:'padding:12px'},h('div',{class:'hint'},'Загрузка продавца...'));
  const revBox=h('div',{class:'card'},h('h3',{},'Отзывы'),h('div',{class:'hint'},'Загрузка...'));
  async function loadSeller(){
    try{const p=await api('/api/users/'+a.seller_id);const mini=profileMini(p);if(mini)sellerBox.replaceChildren(mini);else sellerBox.remove()}
    catch(e){sellerBox.replaceChildren(h('div',{class:'hint'},'Профиль продавца недоступен'))}
  }
  async function loadReviews(){
    try{
      const r=await api('/api/reviews?ad_id='+a.id);
      const summary=r.count?h('div',{class:'rate'},h('b',{},fmtR(r.rating)),' / 5 · ',r.count,' ',plural(r.count,['отзыв','отзыва','отзывов'])):h('div',{class:'hint'},'Отзывов пока нет');
      const helpBtn=v=>{const b=h('button',{class:'rev-help'+(v.helped?' on':''),type:'button'},(v.helped?'✓ ':'')+'Полезно'+(v.helpful?' · '+v.helpful:''));
        b.onclick=async()=>{try{const r=await post('/api/review/helpful',{id:v.id});v.helpful=r.helpful;v.helped=r.on;b.textContent=(r.on?'✓ ':'')+'Полезно'+(r.helpful?' · '+r.helpful:'');b.classList.toggle('on',r.on);haptic()}catch(x){toast(x.message)}};return b};
      const items=r.items.map(v=>h('div',{class:'rev'},
        h('div',{class:'rev-h'},
          h('div',{class:'rev-who'},h('b',{},v.author||'Покупатель'),v.level?lvlBadge(v.level,'ур. '+v.level):null),
          h('span',{},(v.rating==null?'—':v.rating)+' / 5 · ',ago(v.ts)),
          h('button',{class:'ib','aria-label':'Пожаловаться на отзыв',style:'width:30px;height:30px',onclick:()=>ask('Пожаловаться на этот отзыв?',async()=>{try{await post('/api/review/report',{id:v.id,reason:'Похоже на фейковый отзыв'});toast('Жалоба отправлена')}catch(e){toast(e.message)}})},svg('flag'))),
        v.ad?h('div',{class:'hint',style:'margin:-4px 0 4px'},'к объявлению «'+v.ad+'»'):null,
        v.text?h('p',{},v.text):null,
        v.tips?h('div',{class:'rev-tips'},h('b',{},'Важно знать другим'),v.tips):null,
        helpBtn(v)));
      const note=r.can||!r.reason?null:h('div',{class:'hint',style:'margin-top:8px'},r.reason);
      revBox.replaceChildren(...[h('h3',{},'Отзывы'),summary,...items,note,r.can?reviewWizard(a.id,loadReviews):null].filter(Boolean));
    }catch(e){revBox.replaceChildren(h('h3',{},'Отзывы'),h('div',{class:'hint'},e.message))}
  }
  const reveal=h('button',{class:'btn',onclick:async()=>{
    reveal.disabled=true;
    try{const r=await post('/api/tear',{id:a.id});box.replaceChildren(contactCard(r));reveal.remove();box.scrollIntoView({behavior:'smooth',block:'center'});haptic('medium');loadReviews()}catch(e){toast(e.message);reveal.disabled=false}}},'Показать контакты');
  const fmtCD=s=>s>=3600?(Math.floor(s/3600)+' ч. '+Math.floor(s%3600/60)+' мин.'):(Math.max(1,Math.ceil(s/60))+' мин.');
  const promoBtn=fromMine&&a.status==='active'?(()=>{let left=S.me.promo_left||0;
    const b=h('button',{class:'btn sec',style:'width:100%'},left>0?'ТОП через '+fmtCD(left):'Поднять в ТОП на 1 час');
    b.onclick=async()=>{if(left>0){toast('Поднять в ТОП можно через '+fmtCD(left));return}b.disabled=true;
      try{const r=await post('/api/promote',{id:a.id});a.vip=true;left=r.promo_left||0;S.me.promo_left=left;
        b.textContent='ТОП через '+fmtCD(left);haptic('medium');toast('Объявление в ТОП на 1 час')}
      catch(e){toast(e.message)}b.disabled=false};
    return h('div',{style:'margin-top:14px'},b,h('div',{class:'hint',style:'text-align:center'},'Игроки — раз в 6 ч, ютуберы и стримеры — раз в 3 ч · в ТОПе 3 места'))})():null;
  sh.append(h('div',{class:'top'},h('button',{class:'ib',onclick:close,'aria-label':'Назад'},svg('back')),h('h2',{},catLabel(a.category))),
    a.photos.length?car:h('div',{class:'car',style:'aspect-ratio:3/1;display:grid;place-items:center;color:var(--muted)'},'Без фото'),a.photos.length>1?dots:'',
    h('div',{class:'pad ad'},h('div',{class:'d-price'},a.price),h('div',{class:'d-ttl'},a.title),
      h('div',{class:'meta'},a.kind==='buy'?h('span',{},svg('tag'),'Куплю'):null,h('span',{},svg('clock'),ago(a.ts)),h('span',{},svg('eye'),a.views),h('span',{},svg('heart'),likeCount),a.subcategory?h('span',{},svg('tag'),a.subcategory):null,a.expires_at?h('span',{},svg('clock'),leftTxt(a)):null),
      fromMine?null:h('div',{style:'margin-top:14px'},box),
      h('div',{class:'card'},h('h3',{},'Описание'),h('p',{class:'desc'},a.description)),
      (a.vehicle||a.tuning||a.stage||a.wear)?h('div',{class:'card',style:'margin-top:10px'},
        h('h3',{},'Техника'),
        a.vehicle?h('div',{class:'row'},h('div',{},h('small',{},'Модель')),h('b',{},a.vehicle)):null,
        a.tuning?h('div',{class:'row'},h('div',{},h('small',{},'Тюнинг')),h('b',{},a.tuning)):null,
        a.stage?h('div',{class:'row'},h('div',{},h('small',{},'Стейдж')),h('b',{},a.stage)):null,
        a.wear?h('div',{class:'row'},h('div',{},h('small',{},'Износ')),h('b',{},wearFmt(a.wear))):null):null,
      a.category==='Кейсы'&&a.unit_price?h('div',{class:'card',style:'margin-top:10px'},
        h('h3',{},'Параметры кейса'),
        h('div',{class:'row'},h('div',{},h('small',{},'Количество')),h('b',{},(a.qty||1)+' '+plural(a.qty||1,['шт.','шт.','шт.']))),
        h('div',{class:'row'},h('div',{},h('small',{},'Цена за штуку')),h('b',{},fmt(a.unit_price)+' ₽')),
        h('div',{class:'row'},h('div',{},h('small',{},'Итого')),h('b',{},a.price))):null,
      promoBtn,
      fromMine?null:sellerBox,
      revBox,
      fromMine||a.status!=='active'?'':h('button',{class:'link',onclick:()=>ask('Пожаловаться на это объявление?',async()=>{try{await post('/api/report',{id:a.id});toast('Жалоба отправлена')}catch(e){toast(e.message)}})},'Пожаловаться')));
  if(!fromMine&&['active','sold'].includes(a.status))sh.append(h('div',{class:'dock'},likeBtn,reveal));
  else if(!fromMine)sh.append(h('div',{class:'dock'},likeBtn));
  document.body.append(sh);
  if(tg&&tg.BackButton){tg.BackButton.show()}
  loadReviews();if(!fromMine)loadSeller();
}
function contactCard(r){
  const row=(label,val,extra)=>val?h('div',{class:'row'},h('div',{},h('small',{},label),h('b',{},val)),extra):null;
  const cp=v=>h('button',{class:'ib','aria-label':'Скопировать',onclick:()=>copy(v)},svg('copy'));
  const tgu=r.phone&&r.phone.startsWith('@')?r.phone:(r.username?'@'+r.username:'');
  const realPhone=r.phone&&!r.phone.startsWith('@')?r.phone:'';
  const rows=[row('Ник в игре',r.nick,r.nick&&cp(r.nick)),row('Номер телефона в игре',r.game_phone,r.game_phone&&cp(r.game_phone)),row('Телефон',realPhone,realPhone&&cp(realPhone)),row('Telegram',tgu,tgu&&h('button',{class:'btn sm',onclick:()=>openTg(tgu)},svg('tg'),'Написать'))].filter(Boolean);
  return h('div',{class:'card',style:'margin-top:0'},h('h3',{},'Контакты продавца'),...(rows.length?rows:[h('p',{class:'desc'},'Контакты не указаны.')]));
}
function viewer(photos,i){
  const v=h('div',{class:'view'},h('div',{onclick:()=>v.remove(),style:'position:absolute;inset:0'}));
  const strip=h('div',{class:'strip'}),track=h('div',{class:'strip-t'});
  const dims=[];let dg=null,lastD=null,cur=i,zoom=1,zt=[0,0],ptrs=new Map(),pinch=null,lp=null;
  const actImg=()=>{const d=track.children[cur];return d?d.querySelector('img'):null};
  const applyZoom=()=>{const im=actImg();if(im)im.style.transform='translate('+zt[0]+'px,'+zt[1]+'px) scale('+zoom+')'};
  const resetZoom=()=>{zoom=1;zt=[0,0];ptrs.clear();pinch=null;[...track.querySelectorAll('img')].forEach(x=>x.style.transform='')};
  const fit=()=>{
    const d=dims[cur]||lastD||dims[i];if(!d)return;
    lastD=d;
    const vw=innerWidth*.92,vh=innerHeight*.82,s=Math.min(vw/d[0],vh/d[1]);
    strip.style.width=Math.round(d[0]*s)+'px';strip.style.height=Math.round(d[1]*s)+'px';
    if(dg)requestAnimationFrame(()=>dg.relayout());
  };
  track.append(...photos.map((p,pi)=>{const d=h('div',{onclick:e=>e.stopPropagation()});const im=h('img',{src:p,alt:''});im.onload=()=>{dims[pi]=[im.naturalWidth,im.naturalHeight];if(pi===cur)fit()};im.onerror=()=>im.replaceWith(h('div',{class:'none',style:'width:100%;height:100%;display:grid;place-items:center'},svg('img')));d.append(im);return d}));
  strip.append(track);
  const cl=h('button',{class:'cl',onclick:()=>v.remove(),'aria-label':'Закрыть'},svg('x'));
  const navBtn=(dir,txt)=>h('button',{class:'cl',style:'top:auto;bottom:12px;'+(dir<0?'left:12px;right:auto':'right:12px'),onclick:()=>dg&&dg.go(cur+dir),'aria-label':dir<0?'Назад':'Вперёд'},txt);
  /* нижняя пилюля: точки-«шторки» + разделитель + счётчик — в стиле интерфейса */
  const dotEls=photos.map((_,j)=>h('i',{class:'vdot'+(j===i?' on':'')}));
  const cntTxt=h('span',{},(i+1)+' / '+photos.length);
  const vbar=h('div',{class:'vbar'},photos.length>1?h('span',{class:'vdots'},...dotEls):null,photos.length>1?h('i',{class:'vsep'}):null,cntTxt);
  v.append(strip,vbar,cl);document.body.append(v);
  if(photos.length>1){v.append(navBtn(-1,'‹'),navBtn(1,'›'))}
  dg=dragStrip(strip,track,photos.length,j=>{cur=j;cntTxt.textContent=(j+1)+' / '+photos.length;dotEls.forEach((d,k)=>d.classList.toggle('on',k===j));fit();resetZoom()},null,i,()=>zoom>1.05);
  /* pinch-зум и панорамирование пальцами — как в обычном просмотрщике */
  const dist=()=>{const a=[...ptrs.values()];return Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)};
  const mid=()=>{const a=[...ptrs.values()];return{x:(a[0].x+a[1].x)/2,y:(a[0].y+a[1].y)/2}};
  strip.addEventListener('pointerdown',e=>{ptrs.set(e.pointerId,{x:e.clientX,y:e.clientY});lp={x:e.clientX,y:e.clientY};
    if(ptrs.size===2){const m=mid();pinch={d:dist()||1,z:zoom,tx:zt[0],ty:zt[1],mx:m.x,my:m.y};try{strip.setPointerCapture(e.pointerId)}catch(_){}}});
  strip.addEventListener('pointermove',e=>{if(!ptrs.has(e.pointerId))return;
    const prev=ptrs.get(e.pointerId);ptrs.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pinch&&ptrs.size>=2){const d=dist()||1,nz=Math.min(4,Math.max(1,pinch.z*d/pinch.d));
      const m=mid();zt[0]=pinch.tx+(m.x-pinch.mx);zt[1]=pinch.ty+(m.y-pinch.my);
      zoom=nz<=1.02?1:nz;if(zoom===1)zt=[0,0];applyZoom();
    }else if(ptrs.size===1&&zoom>1&&lp){zt[0]+=e.clientX-lp.x;zt[1]+=e.clientY-lp.y;applyZoom()}
    lp={x:e.clientX,y:e.clientY}});
  const up=e=>{ptrs.delete(e.pointerId);if(ptrs.size<2)pinch=null;if(ptrs.size===0){lp=null;if(zoom<=1.02)resetZoom()}};
  strip.addEventListener('pointerup',up);strip.addEventListener('pointercancel',up);
  fit();
}

/* ---------- форма ---------- */
const objURL=b=>b._url||(b._url=URL.createObjectURL(b));
async function shrink(file){
  let src,w,h;
  try{const b=await createImageBitmap(file,{imageOrientation:'from-image'});src=b;w=b.width;h=b.height}
  catch(e){const i=new Image();i.src=URL.createObjectURL(file);await new Promise((ok,no)=>{i.onload=ok;i.onerror=no});src=i;w=i.naturalWidth;h=i.naturalHeight}
  const s=Math.min(1,2560/Math.max(w,h));const c=document.createElement('canvas');c.width=Math.round(w*s);c.height=Math.round(h*s);
  const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(src,0,0,c.width,c.height);
  return new Promise((res,rej)=>c.toBlob(b=>b?res(b):rej(new Error('empty')),'image/jpeg',.92))
}
function readContact(v){
  v=v.trim();const d=v.replace(/[\s.\-]/g,'');
  if(/^\d{3,8}$/.test(d))return{phone:'',gp:d};
  const u=v.replace(/^@/,'');
  return /^[A-Za-z0-9_]{5,32}$/.test(u)?{phone:'@'+u,gp:''}:null;
}
const NICK_OK=/^[A-Za-z]{2,12}_[A-Za-z]{2,12}$/;
const nickOk=v=>{v=(v||'').trim();return !!v&&NICK_OK.test(v)};
const CLASS_MAP={'Низкий класс':'Эконом','Средний класс':'Средний','Премиум класс':'Премиум','Грузовой класс':'Грузовой'};
const VEHICLES=[
'Porsche Cayenne E3','IG 2715','Mercedes E63s AMG W212','Daf XF 105','Volvo 850R','Audi RS6 C7','ZIL 130A','KAMAZ 43253 (Пожарная)','ZIL 130 (Мусоровоз)','Rolls Royce Phantom VII','Mercedes C63s AMG C205','Mitsubishi Lancer EVO IX','Mercedes 190E W201','Toyota GR GT','LIAZ 5256','Lamborghini Aventador SV','Mercedes Sprinter W907 A','Leviathn','Moonbeam','Ford Focus RS','SKODA Octavia (Такси)','Peugeot 406','Jeep GC XJ','GAZ Spooky Bus','YAMAHA Wolverine','Ми-24','Daewoo Matiz L','GAZ Бизнес (Автозак)','Ford Инкасатор','MAYBACH X222','Predator','LIAZ 677','Т-80УД','KRAZ 6322','Ford Model B','ПП-рефрижератор','KIA Rio','Икарус','Porsche Cayenne 957 Rally','LADA 2101','Rumpo','RC Car','GAZ М11','Автовоз','БРДМ','SKODA Octavia A4 RS','Scania Squalo','Robinson R44 Clipper II','Pizzaboy','Цистерна','ПП-тент','Ferrari 488','Scania Speeder','Fishermax','Scania Tropic','GAZ Грейдер','GAZ Next','Ferrari Purosanque M','Audi A4 B5','Mercedes Vito W447','Водный самолёт','Honda CB400 SF Revo','BIKE Scooter','Harley Company Chopper','RC Plane','RCheli','BMW 540i G30 LCI','LADA 2107','YAMAHA DT-1','Robinson R22','Тигр','Snow SnowFury','Coastg','Honda Dinghy','Volkswagen Passat B8','BMW X5 E53','Истребитель','Mazda RX-7 Spirit R','IG 27151','Renault Logan','AUDI R8','YAMAHA BMX','GAZ Бизнес','PAZ 3205','Теплоход','Аэрофлот','Бульдозер','Robinson R44','Robinson R44 News','Toyota LC200 III','Land Rover SVA L405','Honda Civic Si','LADA 2109','Amber Wave','Dodge Challenger SRT','Ford Raptor F150','Honda CRX','Robinson R44 Police','KAMAZ К2 (Автозак)','GAZ 3309','UAZ 469','RC Drone','Rolls Royce Wraith','NISSAN GT-R 35','Honda NSX GP','Bentley Bentayga','Porsche 911 / 991','BMW 540i E34','UAZ Патриот Пикап','BIKE Snowboard','BIKE MTB','Ту-144','Кукурузник','Stunt','KAMAZ 53212 К1','Peterbilt 389','Ford Focus 3','UAZ 3303','GAZ Газель 3302','Phenom 300','IG Юпитер-5','Ducati Desmosed. RR','KTM 450 XC Police','Maz 5336','GAZ Next (Эвакуатор)','Ford Sierra','Volkswagen Golf Mk II','UAZ Патриот','Mercedes 560SEL W126','Погрузчик','МТЗ 82.1','Комбайн','Audi TT RS','BMW 323i E30','Subaru Impreza WRX','Volvo 242 Turbo','Воздушная подушка','Mercedes E420 W210','Ferrari Portofino','LUAZ 969','Tesla Model S P90D','ZIL 131 АЦ-40','Moskvich АЗЛК-400','IG Комби','Audi 80 B4 Avant','МИ-8 АМТ ВЧ','LADA ОКА','LADA Priora','BMW 540i E39','Nevada','ZAZ 968М','Brabus Crawler','XLP 900 6x6','BMW M4 F82 LCI','Toyota Supra A80','Subaru WRX Sti','LADA 2115','Nissan Skyline ER34','МИ-8 АМТ','RC Tank','LADA 2108','Daewoo Lanos','LADA 2106','Bandos','Kart','Iseki 26','Mercedes G63 6x6 W463 II','Ferrari F80','GAZ М20В Победа','Moskvich АЗЛК-408','AT 400','KAMAZ 5350','Mercedes G63 W463 II','GAZ 13 Чайка','Suzuki Hayabusa','Mercedes Sprinter 311 CDI (ТРК)','LADA 2107 Kart','ПП-цистерна','Mercedes S600 W140','Harley Company Fat Boy Lo','AUDI QUATTRO','Автобус (Кафе)','Volkswagen Golf R','Вагон','Прицеп платформа','Ил-76 МД','Винтовой самолет Cessna 172','RC Camera','Cartagena Dream','LADA Vesta','BMW 540i G30','Ford SG Spartan','Volkswagen Bora','Bucephalus','Lexus RC-F','Dodge Charger R/T Hemi','Porsche Panamera 971','Lamborghini Huracan','Прицеп','Лестница','KAMAZ 5325 К4','Плуг','Прицеп уборщ','BMW M5 E60','LADA Niva Urban','BMW X6M E71','MINI JCW GP','Audi Q7 V12 TDI','BMW M2 F87','Mercedes G63 AMG 4x4','Mercedes G63 W463 III','Ford Mustang GT VI FL','Mercedes S65 AMG V221','GAZ 31105 Волга','BMW X5M F85','BMW X5M E70','Porsche Cayenne 957','Maybach S650 Pullman','LAMBORGHINI URUS','Mercedes ML63 AMG W164','Toyota Chaser','Volkswagen Touareg I','BMW 750i E38','Toyota Mark II 90','Toyota Camry V55','UAZ 452 Буханка','Lexus LX570','Toyota Altezza','BMW 740 F02','Lada 2114','Jeep GC WK2 Trackhawk','Cadilac Escalade K2XL','Honda Accord Type S','Lada 2110','LADA 21045','LADA 2105','Volkswagen Scirocco','Mercedes 560 SEC C126','GAZ 66','Alfa Romeo 155','BUGATTI CHIRON','Lexus IS F','Mazda 3 MPS','Mazda MX-5 Miata NA','Mercedes 300SL','Nissan Silvia S15','VOLVO XC90','Mercedes W124 E500','BMW X6M F86','Mercedes Actros MP4','Volvo FH16 750','Daf XF 105 Fuel','KAMAZ 54115 К2','Maz 6422','Scania R730','ZIL 133ВЯ','Man TGX','ZIL 131В','Tesla Cybertruck','BMW M1 E26','Toyota Supra GR A90','BMW M5 F90','BMW X3M F97 LCI','BMW I8 L12 LCI','Tesla Cybertruck NY','Прицеп Tesla Cybertruck','Прицеп новогодней Tesla Cybertruck','Chevrolet Corvette C7','Mercedes GT63s AMG E','Jeep GC ZJ','MCLAREN P1','UAZ Инкассация','Toyota LC Prado 150','UAZ 3153','Mercedes E63s AMG W213','BMW 525i E34 Ж','GAZ 3102 Волга','Mitsubishi Evo X','Tesla Model X','BMW 1000R','Toyota Camry V40','KTM 1290 Super Duke','KTM 450 XC','Subaru Impreza WRX STI','DUCATI Diavel','IG Планета-5','Kawasaki Ninja H2R','Motocross THZ','W Company Fenyr SuperSport','BMW S 1000 RR','Harley Company RSR','Mercedes C63 W204','Mercedes CLS63s AMG C218','Mercedes E63s AMG W213 FL','Audi S3 8V','LADA 21099','Rolls Royce CULLINAN','Mercedes X-Class','Land Rover Velar','Audi RS6 C5 Avant','LADA 21123 Купе','LADA 2112','Volvo V60','BMW X7 G07','ПП-платформа','Mercedes С124 AMG Hammer','Bentley Turbo R','Toyota Camry V70','BMW M5 F90 LCI','Acura NSX','Mercedes SLR McLaren','BMW 850 CSI','Toyota Mark II 100','Honda S2000','BMW M8 F92','BMW M4 G82','Mercedes S63 AMG V222','Mercedes S500 W222','BMW 325i E36','Chevrolet Corvette C8','Ferrari F40','Honda Civic TypeR FK8','Lexus LFA','Porsche 911 992','Ford Shelby Cobra 427','BMW M5 F90 CS','Mercedes SLS AMG','HUMMER H1','Mercedes SL65 AMG','Bentley 8-Liter','BMW M3 E46','BMW 1M E82','Ferrari LaFerrari','Honda Civic TypeR FN2','Toyota AE86','SKODA Octavia RS','SKODA Octavia','Ferrari F430','BMW X6M F96','Dodge RAM srt','Mercedes 280SL','Nissan 370Z','Porsche Taycan Turbo S','Урал 4320 Лесовоз','GAZon Next А','UAZ 469 Разбойник','Porsche 718 Spyder RS','BMW M6 F12','Daewoo Damas','Mercedes E500 W212','Porsche Panamera 970','Land Rover RR L322','Alfa Romeo Giulia','Audi RS7 C8','Austin Seven 24','BMW M635CSI E24','BMW 5er E28','LADA Инвалидка 2.0','BMW M3 E92','BMW M5 F10','BMW M6 F13','BMW Z8 E52','Chevrolet Camaro ZL1','Chevrolet Suburban','Citroen DS 23','DMC 12','Ford VelociRaptor','Ford Mustang GT V','Infiniti Q50','Jeep Gladiator','Koenigsegg Jesko','Lamborghini Aventador J','Lamborghini Aventador SVJ','Lamborghini Countach','Land Rover Defender','McLaren Senna','Mercedes AMG GT R','Mercedes CLK-GTR','Porsche 918 Spyder','Mercedes S320 CDI W221','Mercedes Unimog U5023','Napier Railton','Subaru Impreza WRX P','Noble M600','Pagani Huayra','Porsche 911 930','Quadra V-Tech','Sherp Вездеход','Toyota LC 100','KAMAZ К2 КДМ','Lagoon','Marina','Мотоблок','Audi RS4 B9 Avant','Audi RS5 F5','Audi RSQ8','BMW X7 G07 LCI','Bugatti Divo','Robinson R44 Ambulance','Ferrari SF90','Dodge Charger FF7','Mazda RX-7 FF1','Mazda RX-7 FF3','Mitsubishi EVO 9 FF3','Nissan Skyline GT-R 34 2F2F','Toyota Supra A80 F&F','Ford GT','Ford Transit MK7','Lamborghini Centenario','Land Rover Series I','McLaren 765LT','Mercedes C63 C204 BS','Mercedes GL63 AMG X166','Mercedes G650 Landaulet','IG 2715 Турбо','Mercedes Sprinter W906','Mercedes S63 AMG V223','Mercedes S500 W223','Nissan 400Z','Saab 9.3 Turbo','Toyota 4Runner','Toyota Tundra','Volkswagen Touareg NF','KAMAZ 5350 K2 Camper','Mercedes Sprinter Camper','Toyota Tundra Camper','Mercedes E63 AMG W211','LADA Инвалидка','Rolls Royce Cullinan Bunker','Rolls Royce Phantom Bunker','Dodge RAM TRX','MBB Bo 105','Mercedes GLS 63 AMG','Rolls Royce Phantom VIII','Audi Etron GT','BMW X5M F95','Toyota LC 300','Bell 206','Regina','Ford Mustang','P900 R HW','Ford HotRod','P900 R','Porsche 959','Ferrari Monza','ZAZ 1102 Таврия','Ferrari 512 TR','Mercedes CLS53 C257','Lada Granta','GAZ 24 Волга КГБ','Hummer H2','LADA Granta Police','BMW X5M','BMW 1000R Police','Bugatti Veyron','GAZ 52 Тайга','Koenigsegg Gemera','Snow Snow','Bentley UltraTank','LADA 2101 Пикап','International LT','Kia K5','KIA K5 Police','GAZ 24 Волга','BMW M3 F80 CS','Bentley Continental','Ferrari Enzo','Газель Next','Lamborghini Sian','Mercedes EQG','Porsche Cayenne E3 Coupe','UAZ Патриот (Электросети)','Mercedes V Class','UAZ 452 Концепт','Toyota LC 300 GR Safari','BMW M4 CSL','Mercedes G500 W463 I','UAZ 452 Концепт Пикап','BMW M3 G80 CS','ZAZ Project 965','ZAZ EV','Bentley Flying Spur','Honda Ami','Lamborghini Urus TS','Mercedes AMG Project One','Скейтборд','Mercedes CLS63 AMG C219','Lamborghini Tecnomar','GMC Hummer EV','Lada 2103','Chevrolet Camper BB','Lamborghini Diablo','BMW 330D G20','BMW 760i G70','BMW M3 G81','Lada 2113','Audi A4 B6 Avant','Toyota Supra A90 H','Harley Company Chopper Skeleton','Rolls Royce Phantom VII H','BMW M5 G90 M','Lamborghini Huracan Sterrato','Bugatti Mistral','Mercedes E63s A.W213 Estate','Lada 2102','Mercedes S320 CDI W220','Tesla Semi','BMW XM','BMW XM OR','BMW M4 G82 Camper','BMW M8 GC','KAMAZ К3 (Мусоровоз)','Dodge Viper ACR','Chevrolet Camaro Yenko','Ferrari 812','Porsche 911 GT3','Sotiladi ZEERK 001','BMW M2 G87','Chevrolet Corvette C6','Maybach GLS 600 X167','Maybach Vision 6','ZIL 131 КУНГ','ZIL 130 600hp','Porsche 911 Mansory','Гидроцикл','Mercedes SL 63 AMG','Mercedes SL 63 MANSORY','Rolls Royce Spectre','LADA Niva Cabrio','Porsche Gemballa Marsien','Lamborghini Revuelto','Rolls Royce Cullinan II','Gaz 21 Volga Coupe V12','GAZ School Bus','Toyota LC200 II','GAZ 21 Волга','Li9','BMW M5 G90','BMW M5 G99','Volkswagen Passat B3','IG Педальный','Dodge Reaper','Koenigsegg Agera RS','BIKE Hearse','Moskvich 2141','Audi R8 Titan','GAZ 24-95 Кочевник','Mercedes 190E W201 EVO II','Ferrari Purosangue','Aston Martin Victor','Lamborghini Aventador Pickup','KAMAZ Тайфун','ZAZ 965','Nissan 180SX','Ford GT40','Dodge Challenger R/T Hemi','Audi S8 D4','Mercedes GLE63s W166','Mercedes GLE63s C292','Mercedes GLE63s W167','Porsche 911/993 GT2','KAMAZ Hooligan','LADA 2106 Hooligan','Mercedes Sprinter W901 B','PAZ Vector Next','BMW M6 E64 Cabrio','GAZ Volgatti','Porsche 911/993 RWB','Lamborghini Urus FL','Mercedes Sprinter W901','Mercedes Sprinter W907','Mercedes AMG GT C192','Chevrolet Impala SS LR','Ferrari SF90 XX','BMW M4 GT3 G82','Lamborghini Murcielago','Land Rover L460','Land Rover L460 Bunker','Dodge Viper SRT-10','Chevrolet Impala SS SN','Bentley Continental GT IV','Bell 430','Mitsubishi Lancer EVO IX WB','Ferrari 12 Cilindri','Rocket GTS','Ford GT MK II','Mercedes G-EVO','Cadilac Escalade V T1XX','BMW M3 E46 Drift','Скейт','Lamborghini Fenomeno','Volkswagen Multivan','Volkswagen Multivan Bunker','Ford Mustang GT VII','Bugatti Tourbillon','Toyota Yaris GR','Toyota Yaris GR Varis','Su 7','Su 7 Ultra','9X','9X M','Audi RS6 C8 Avant GT','Porsche Kart','LADA 21099 У','BMW X5 E53 У','Mazda RX-8','BMW 330i F30'
];
const VEH_NORM=s=>(s||'').toLowerCase().replace(/ё/g,'е');
const carNorm=s=>VEH_NORM(s).replace(/[^a-zа-я0-9]+/g,' ').replace(/\s+/g,' ').trim();
const CAR_INDEX=(typeof CAR_DB==='object'&&CAR_DB)?CAR_DB:{};
const CAR_NAMES=[...VEHICLES];const _carSeen=new Set(VEHICLES.map(carNorm));
for(const k in CAR_INDEX){const n=CAR_INDEX[k].n;if(!_carSeen.has(carNorm(n))){_carSeen.add(carNorm(n));CAR_NAMES.push(n)}}
const VEHICLE_LIST=[...new Map(CAR_NAMES.map(v=>[v.toLowerCase(),v])).values()].sort((a,b)=>a.localeCompare(b,'ru',{sensitivity:'base'}));
const carInfo=name=>CAR_INDEX[carNorm(name)]||null;
const BIZ_INDEX=(typeof BIZ_DB==='object'&&BIZ_DB)?BIZ_DB:{};
const bizNorm=s=>VEH_NORM(s).replace(/[^a-zа-я0-9]+/g,' ').replace(/\s+/g,' ').trim();
const BIZ_NAMES=Object.keys(BIZ_INDEX).map(k=>BIZ_INDEX[k].n);
const BIZ_LIST=[...new Map(BIZ_NAMES.map(v=>[bizNorm(v),v])).values()].sort((a,b)=>a.localeCompare(b,'ru',{sensitivity:'base'}));
const bizInfo=name=>BIZ_INDEX[bizNorm(name)]||null;
function vehiclePicker(value='',onsel,pool=VEHICLE_LIST,ph='Начни вводить модель'){
  const input=h('input',{type:'text',maxlength:120,placeholder:ph,autocomplete:'off',value});
  const list=h('div',{class:'veh-list',style:'display:none'});
  const show=()=>{
    const q=VEH_NORM(input.value.trim());
    const P=typeof pool==='function'?pool():pool;const items=q?P.filter(v=>VEH_NORM(v).includes(q)):P.slice(0,80);
    list.replaceChildren(...(items.length?items.slice(0,100).map(v=>h('button',{type:'button',class:'veh-item',onmousedown:e=>{e.preventDefault();input.value=v;list.style.display='none';onsel&&onsel(v)}},v)):h('div',{class:'veh-empty'},'Не нашёл — можно вписать модель вручную')));
    list.style.display='block';
  };
  input.addEventListener('focus',show);
  input.oninput=show;
  input.onblur=()=>setTimeout(()=>{list.style.display='none'},120);
  return{box:h('div',{class:'veh'},input,list),input};
}
const subLabel=c=>c;
const SUB_CLASS={'Эконом':'Низкий класс','Средний':'Средний класс','Премиум':'Премиум класс'};
const vehiclesForSub=sub=>{
  if(SUB_CLASS[sub])return VEHICLE_LIST.filter(n=>{const i=carInfo(n);return i&&i.c===SUB_CLASS[sub]});
  if(sub==='Мото-Вело')return VEHICLE_LIST.filter(n=>{const i=carInfo(n);return i&&(i.m||i.c==='')});
  return [];
};
function openForm(){
  const st={cat:'',subcat:'',item:'',kind:'sell',files:[],ttl:604800,tuning:'',stage:'',wear:''};
  const verb=()=>st.kind==='buy'?'Куплю ':'Продам ';
  const sh=h('div',{class:'sheet col'});
  const close=()=>{closeSheet(sh);tg&&tg.BackButton&&tg.BackButton.hide()};
  const title=h('input',{type:'text',maxlength:80,placeholder:'Например: Продам BMW M5 F90'});
  const subEl=h('div',{class:'chips',style:'display:none;padding:0;flex-wrap:wrap;gap:8px;margin-top:12px'});
  const subFree=h('input',{type:'text',maxlength:40,placeholder:'Подкатегория, например: АЗС у метро'});
  const subFreeBox=h('div',{style:'display:none'},h('label',{},'Подкатегория ',h('em',{},'необязательно')),subFree);
  subFree.oninput=()=>{st.subcat=subFree.value.trim();st.item=''};
  const kindRows=[];
  const setKind=k=>{st.kind=k;
    const kt=KIND_TEXT[k];priceLab.textContent=kt.price;phint.textContent=kt.phint;
    desc.placeholder=(k==='buy'&&COND_CATS.includes(st.cat))?kt.descCond:kt.desc;
    const buying=k==='buy';
    qtyLab.replaceChildren(buying?'Сколько кейсов ищешь':'Количество кейсов',h('em',{},'шт.'));
    unitLab.replaceChildren(buying?'Цена за штуку, которую готов отдать':'Цена за одну штуку, ₽');
    kindRows.forEach(r=>[...r.children].forEach(b=>b.classList.toggle('on',b._k===k)))};
  const kindRow=(label)=>{const r=h('div',{class:'chips',style:'padding:0;flex-wrap:wrap;gap:8px'},
    ...KIND.map(([k,l])=>{const b=h('button',{type:'button',class:'chip'+(st.kind===k?' on':''),onclick:()=>setKind(k)},l);b._k=k;return b}));
    kindRows.push(r);return label?h('div',{class:'sec',style:'margin-top:14px'},h('label',{},label),r):r};
  const catEl=h('div',{class:'cats catpick'},CATS.map(c=>h('button',{type:'button',onclick:e=>{
    st.cat=c.v;st.subcat='';st.item='';subFree.value='';subEl.replaceChildren();
    const subs=c.subs||[];
    subEl.style.display=subs.length?'flex':'none';
    subFreeBox.style.display=subs.length?'none':'block';
    st.cat=c.v;vehPick.input.value='';syncCar();syncCase();
    bizFields.style.display=c.v==='Бизнесы'?'block':'none';
    subs.forEach(s=>subEl.append(h('button',{type:'button',class:'chip',onclick:ee=>{st.subcat=s;st.item='';subFree.value='';vehPick.input.value='';syncCar();[...subEl.children].forEach(b=>b.classList.remove('on'));ee.currentTarget.classList.add('on')}},subLabel(s))));
    title.placeholder=c.v==='Транспорт'?'Например: Продам BMW M5 F90, 2020, пробег 90 000':(c.v==='Бизнесы'?'Например: Продаю АЗС у метро':(c.v==='Недвижимость'?'Например: Продаю дом в Графе, 3 комнаты, все документы':(c.v==='Номера'?'Например: Продам номер А111АА77, Россия':'Например: '+verb().toLowerCase()+' '+c.l.toLowerCase())));
    desc.placeholder=(st.kind==='buy'&&COND_CATS.includes(c.v))?KIND_TEXT.buy.descCond:KIND_TEXT[st.kind].desc;
    [...catEl.children].forEach(b=>b.classList.toggle('on',b===e.currentTarget));
  }},h('span',{class:'cat-l'},c.l))));
  const price=h('input',{type:'text',inputmode:'numeric',maxlength:20,placeholder:'Например: 5.200.000'});
  const phint=h('div',{class:'hint'},'Только цифры — можно 350.000.000 или 5кк.');
  const priceLab=h('label',{},KIND_TEXT.sell.price);
  price.oninput=()=>{price.value=price.value.replace(/[^\d.\sa-zA-Zа-яА-Я]/g,'').replace(/\.{2,}/g,'.').replace(/^\./,'').replace(/\s{2,}/g,' ');const n=parsePrice(price.value);phint.textContent=n?'Получится '+fmt(n)+' ₽':'Можно писать 350.000.000 или 5кк.'};
  livePriceFormat(price);
  const desc=h('textarea',{maxlength:400,placeholder:'Что продаёшь, где находится, основные детали (от 10 символов)'});
  const cnt=h('div',{class:'hint'},'0 из 400');desc.oninput=()=>cnt.textContent=desc.value.length+' из 400';
  const nick=h('input',{type:'text',maxlength:33,placeholder:'Name_Surname',autocapitalize:'words'});
  nick.oninput=()=>{nick.value=nick.value.replace(/[^A-Za-z_ ]/g,'').replace(/\s+/g,'_')};
  const uname=tg&&tg.initDataUnsafe&&tg.initDataUnsafe.user&&tg.initDataUnsafe.user.username;
  const contact=h('input',{type:'text',maxlength:33,value:uname?'@'+uname:'',placeholder:'@username или 22-22-88'});
  const tuning=h('input',{type:'text',maxlength:100,placeholder:'Например: чип-тюнинг, обвес, выпуск'});
  const wear=h('input',{type:'text',inputmode:'numeric',maxlength:3,placeholder:'0–100'});
  wear.oninput=()=>{wear.value=wear.value.replace(/\D/g,'').slice(0,3)};
  const stageRow=h('div',{class:'cats',style:'gap:6px;flex-wrap:wrap'});
  const stageBtns=[];
  const stageVal=s=>{st.stage=s;stageBtns.forEach(b=>b.classList.toggle('on',b._v===s))};
  ['Нет','Stage 1','Stage 2','Stage 3'].forEach(sv=>{const b=h('button',{type:'button',onclick:()=>stageVal(sv==='Нет'?'':sv)},sv);b._v=sv==='Нет'?'':sv;stageBtns.push(b);stageRow.append(b)});
  stageVal('');
  const stageBox=h('div',{},h('label',{},'Стейдж'),stageRow);
  const vehPick=vehiclePicker('',applyCar,()=>vehiclesForSub(st.subcat));
  const carHint=h('div',{class:'hint',style:'display:none'},'Сначала выбери подгруппу транспорта — появится список моделей.');
  const carFields=h('div',{class:'sec',style:'display:none'},
    h('label',{},'Модель ТС'),vehPick.box,
    h('label',{},'Тюнинг'),tuning,
    stageBox,
    h('label',{},'Износ'),wear,
    h('div',{class:'hint',style:'margin-top:8px'},'Модель можно выбрать из списка или вписать вручную — подставятся класс, цена и характеристики.'));
  function syncCar(){
    const isT=st.cat==='Транспорт';
    carFields.style.display=isT&&st.subcat?'block':'none';
    carHint.style.display=isT&&!st.subcat?'block':'none';
    const n=vehiclesForSub(st.subcat).length;
    vehPick.input.placeholder=n?'Выбери '+st.subcat.toLowerCase()+' из списка ('+n+')':'Впиши модель вручную';
  }
  function applyCar(car){
    const info=carInfo(car);
    const moto=info?!!info.m:/(yamaha|harley|honda cb|bike|скутер|мото|scooter|wolverine|dt-1|bmx|snowboard|mtb|chopper|revo|pcx|cbr|xsr|байк|мотоцикл|vespa|piaggio|kymco|suzuki|kawasaki|ducati|ktm|husqvarna|triumph|indian|victory|bajaj|tvs|hero|cfmoto|qjmotor)/i.test(car);
    stageBox.style.display=moto?'none':'block';
    if(moto)st.stage='';
    if(!info)return;
    if(info.c){const ns=CLASS_MAP[info.c]||info.c;if((CAT_SUBS['Транспорт']||[]).includes(ns)){st.subcat=ns;st.item='';subFree.value='';[...subEl.children].forEach(b=>b.classList.toggle('on',b.textContent===ns))}}
    if(info.p){price.value=fmt(info.p);price.oninput()}
    const lines=[];
    if(info.d)lines.push('Привод: '+info.d);
    if(info.s)lines.push('Максимальная скорость: '+info.s);
    if(info.t){const ev=/%/.test(info.t)||/электро/i.test(info.f||'');lines.push((ev?'Аккумулятор: ':'Объём: ')+info.t)}
    if(info.f)lines.push('Тип топлива: '+info.f);
    /* Не затираем текст пользователя: характеристики добавляем, только если описание пустое
       или в нём уже лежат автоподставленные характеристики этой же модели. */
    const spec=lines.join('\n');
    if(!desc.value.trim()||desc.value.includes('Привод:')||desc.value.includes('Максимальная скорость:'))desc.value=spec;
    else if(spec&&!desc.value.includes(spec))desc.value=desc.value.replace(/\s+$/,'')+'\n'+spec;
  }
  const bizPick=vehiclePicker('',applyBiz,BIZ_LIST,'Начни вводить бизнес');
  const bizFields=h('div',{class:'sec',style:'display:none'},
    h('label',{},'Бизнес'),bizPick.box,
    h('div',{class:'hint',style:'margin-top:8px'},'Бизнес можно выбрать из списка или вписать вручную — подставятся тип, цена и локация.'));
  function applyBiz(biz){
    const info=bizInfo(biz);
    if(!info)return;
    if(info.t){st.subcat=info.t;subFree.value=info.t;st.item='';}
    if(info.p){price.value=fmt(info.p);price.oninput()}
    const lines=[];
    if(info.t)lines.push('Тип: '+info.t);
    if(info.l)lines.push('Локация: '+info.l);
    const spec=lines.join('\n');
    if(!desc.value.trim()||desc.value.includes('Тип:')||desc.value.includes('Локация:'))desc.value=spec;
    else if(spec&&!desc.value.includes(spec))desc.value=desc.value.replace(/\s+$/,'')+'\n'+spec;
  }
  /* Кейсы: количество × цена за штуку = итоговая цена */
  const qtyIn=h('input',{type:'text',inputmode:'numeric',maxlength:6,placeholder:'Например: 10'});
  qtyIn.oninput=()=>{qtyIn.value=qtyIn.value.replace(/\D/g,'').slice(0,3);syncCase()};
  const unitIn=h('input',{type:'text',inputmode:'numeric',maxlength:20,placeholder:'Например: 150'});
  unitIn.oninput=()=>{unitIn.value=unitIn.value.replace(/[^\d.\sa-zA-Zа-яА-Я]/g,'').replace(/\.{2,}/g,'.').replace(/^\./,'').replace(/\s{2,}/g,' ');syncCase()};
  livePriceFormat(unitIn);
  const caseTotal=h('div',{class:'hint',style:'margin-top:6px'});
  const qtyLab=h('label',{},'Количество кейсов',h('em',{},'шт.'));
  const unitLab=h('label',{},'Цена за одну штуку, ₽');
  const caseFields=h('div',{class:'sec',style:'display:none'},
    qtyLab,qtyIn,unitLab,unitIn,caseTotal);
  function syncCase(){
    if(st.cat!=='Кейсы'){caseFields.style.display='none';price.readOnly=false;price.placeholder='Например: 5.200.000';return}
    const buying=st.kind==='buy';
    caseFields.style.display='block';price.readOnly=true;
    price.placeholder=buying?'Твой бюджет: количество × цена за штуку':'Итог: количество × цена за штуку';
    const q=parseInt(qtyIn.value,10)||0,u=parsePrice(unitIn.value)||0;
    const totWord=buying?'Бюджет':'Итого';
    if(q>0&&u>0){price.value=fmt(q*u);phint.textContent=totWord+': '+q+' '+plural(q,['кейс','кейса','кейсов'])+' × '+fmt(u)+' ₽ = '+fmt(q*u)+' ₽';caseTotal.textContent=''}
    else{price.value='';phint.textContent=(buying?'Укажи, сколько кейсов ищешь и цену за штуку':'Укажи количество и цену за штуку')+' — итог посчитается сам';caseTotal.textContent=''}
  }
  const ph=h('div',{class:'ph'});const file=h('input',{type:'file',accept:'image/*',multiple:true,style:'display:none'});
  const drawPh=()=>{ph.replaceChildren(...st.files.map((b,i)=>h('div',{},h('img',{src:objURL(b)}),i===0&&h('span',{class:'cover'},'Обложка'),h('button',{class:'x',type:'button',onclick:()=>{st.files.splice(i,1);drawPh()}},svg('x')))),...(st.files.length<5?[h('button',{type:'button',class:'add',onclick:()=>file.click()},svg('img'),st.files.length+' / 5')]:[]))};
  file.onchange=async()=>{const list=[...file.files];file.value='';for(const f of list){if(st.files.length>=5)break;try{const b=await shrink(f);st.files.push(b||f);drawPh()}catch(e){st.files.push(f);drawPh()}}};drawPh();
  const durRow=h('div',{class:'chips',style:'padding:0;flex-wrap:wrap;gap:8px'},DURS.map(([s,l])=>h('button',{type:'button',class:'chip'+(st.ttl===s?' on':''),onclick:e=>{st.ttl=s;[...durRow.children].forEach(b=>b.classList.remove('on'));e.currentTarget.classList.add('on')}},l)));
  const prog=h('div',{class:'prog'},h('i'));
  const send=h('button',{class:'btn',type:'button'},'Отправить на проверку');
  send.onclick=()=>{
    const cat=st.cat||'';
    if(cat.length<2)return toast('Выбери категорию и что продаёшь или покупаешь');
    if(/https?:\/\/|www\.|t\.me\//i.test(cat))return toast('Ссылки в категории запрещены');
    if(title.value.trim().length<3)return toast('Заголовок: от 3 символов');
    const pn=parsePrice(price.value);
    if(!price.value.trim())return toast('Укажи цену');
    if(pn==null)return toast('Цена не распознана: напиши 350.000.000 или 5кк');
    if(pn>1000000000)return toast('Максимум 1.000.000.000');
    if(desc.value.trim().length<10)return toast('Описание: минимум 10 символов');
    const c=readContact(contact.value);if(!c)return toast('Контакт: @username или номер в игре (22-22-88)');
    if(!nickOk(nick.value))return toast('Ник в игре: только латиница и подчёркивание, например Name_Surname');
    const needSubs=CAT_SUBS[cat]||[];
    if(needSubs.length&&!needSubs.includes(st.subcat))return toast(cat==='Кейсы'?'Выбери кейс из списка':'Выбери подкатегорию');
    let caseQty=1,caseUnit=0;
    if(cat==='Кейсы'){
      caseQty=parseInt(qtyIn.value,10)||0;
      caseUnit=parsePrice(unitIn.value)||0;
      if(!caseQty||caseQty>999)return toast('Количество: от 1 до 999');
      if(!caseUnit||caseUnit<1)return toast('Укажи цену за одну штуку');
      if(caseQty*caseUnit>1000000000)return toast('Итого больше 1.000.000.000');
    }
    const fd=new FormData();fd.append('kind',st.kind);fd.append('category',cat);fd.append('subcategory',st.subcat||'');
    const isCar=cat==='Транспорт';fd.append('vehicle',isCar?vehPick.input.value.trim():'');fd.append('tuning',isCar?tuning.value.trim():'');fd.append('stage',isCar?st.stage:'');fd.append('wear',isCar?wear.value.trim():'');
    fd.append('title',title.value);fd.append('price',String(pn));fd.append('description',desc.value);
    if(cat==='Кейсы'){fd.append('qty',String(caseQty));fd.append('unit_price',String(caseUnit))}
    fd.append('phone',c.phone);fd.append('nick',nick.value.trim());fd.append('game_phone',c.gp);fd.append('tg','0');fd.append('duration',st.ttl);
    st.files.forEach(b=>fd.append('f',b,'p.jpg'));
    send.disabled=true;prog.style.display='block';
    const x=new XMLHttpRequest();x.open('POST','/api/ads');x.setRequestHeader('X-Init-Data',tg?tg.initData:'');
    x.upload.onprogress=e=>{if(e.lengthComputable)prog.firstChild.style.width=(e.loaded/e.total*100)+'%'};
    x.onload=()=>{let j={};try{j=JSON.parse(x.responseText)}catch(e){}
      if(x.status>=200&&x.status<300){haptic('medium');sh.replaceChildren(h('div',{class:'top'},h('button',{class:'ib',onclick:close,'aria-label':'Назад'},svg('back')),h('h2',{},'Готово')),h('div',{class:'pad'},h('div',{class:'empty'},h('b',{},'Объявление на проверке'),'Модератор проверит его — после одобрения объявление появится в ленте. Сообщение придёт в Telegram.'),h('div',{class:'acts'},h('button',{class:'btn',onclick:()=>{close();go('mine')}},'В профиль'))))}
      else{toast(j.error||'Не удалось отправить');send.disabled=false;prog.style.display='none'}};
    x.onerror=()=>{toast('Нет связи, попробуй ещё раз');send.disabled=false;prog.style.display='none'};
    x.send(fd);
  };
  sh.append(h('div',{class:'top'},h('button',{class:'ib',onclick:close,'aria-label':'Назад'},svg('back')),h('h2',{},'Новое объявление')),
    h('div',{class:'pad f'},h('div',{class:'sec'},
      h('label',{},'Фото ',h('em',{},'до 5, первое будет обложкой')),ph,file),h('div',{class:'sec'},
      h('label',{},'Тип объявления'),kindRow(),
      h('label',{},'Категория'),catEl,subEl,subFreeBox,
      h('label',{},'Заголовок'),title,
      priceLab,price,phint,caseFields,
      h('label',{},'Описание'),desc,cnt),h('div',{class:'sec'},
      h('label',{},'Срок публикации ',h('em',{},'объявление уйдёт из ленты по истечении')),durRow,
      h('label',{},'Контакт для связи ',h('em',{},'username или номер в игре')),contact,
      h('label',{},'Ник в игре ',h('em',{},'обязательно · Name_Username')),nick,
      carHint,carFields,bizFields,
      h('div',{class:'hint',style:'margin-top:12px'},'Контакты видны только тем, кто нажал «Показать контакты». Ссылки в тексте запрещены.')),
      prog),h('div',{class:'dock'},send));
  document.body.append(sh);
  if(tg&&tg.BackButton){tg.BackButton.show()}
}

/* ---------- мои ---------- */
/* ---------- профиль: карточка с уровнями и статистикой ---------- */
function profileCard(){
  const p=S.me.profile||{};const st=p.stats||{};const uname=p.username?'@'+p.username:'';
  const l=p.level||{level:1,xp:0,into:0,need:100};
  const pfc=(ic,txt,sub)=>h('span',{class:'pf-chip'},svg(ic),h('span',{},h('b',{},txt),sub?h('small',{},sub):null));
  const pfs=(v,t)=>h('div',{class:'pf-stat'},h('b',{},v),h('span',{},t));
  return h('div',{class:'pf'},
    h('div',{class:'pf-top'},avatarEl(p,'avatar pf-av'),
      h('div',{class:'pf-id'},h('b',{},p.name||'Игрок',' ',roleBadge(S.me.role),privBadge(p)),h('small',{},uname||'Игрок на доске')),
      h('button',{class:'btn sm sec pf-edit',onclick:editProfile},'Изменить')),
    h('div',{class:'pf-chips'},
      p.game_nick?pfc('user',p.game_nick,'ник в игре'):null,
      p.game_id?pfc('hash',fmtGameId(p.game_id),'номер в игре'):null,
      pfc('tg',uname||'не привязан',p.tg_link===false?'отвязано':'Telegram'),
      p.member_since?pfc('clock','с '+new Date(p.member_since*1000).toLocaleDateString('ru'),null):null),
    h('div',{class:'pf-xp'},
      h('div',{class:'pf-lvl'},lvlBadge(l.level,'Уровень '+l.level),h('span',{class:'pf-xpnum'},l.xp+' XP')),
      h('div',{class:'xpbar pf-bar'},h('i',{style:'width:'+Math.min(100,l.into)+'%'})),
      h('small',{class:'pf-xpnext'},'До '+(l.level+1)+' уровня ещё '+Math.max(0,l.need-l.into)+' XP')),
    h('div',{class:'pf-stats'},
      pfs(st.ads_active||0,'Активных'),pfs(st.ads_sold||0,'Продано'),
      pfs(st.reviews||0,'Отзывов'),pfs(fmtR(p.rating),'Рейтинг')));
}
function editProfile(){
  const p=S.me.profile||{};const s=sheetShell('Профиль');s.body.classList.add('f');
  const avPrev=h('div');
  const drawAv=u=>avPrev.replaceChildren(avatarEl({avatar:u},'avatar'));
  drawAv(p.avatar);
  const file=h('input',{type:'file',accept:'image/*',style:'display:none'});
  const upAv=h('button',{class:'btn sm',type:'button',onclick:()=>file.click()},'Загрузить');
  file.onchange=async()=>{const f=file.files[0];file.value='';if(!f)return;upAv.disabled=true;
    try{let blob=f;try{blob=await shrink(f)||f}catch(e){}
      drawAv(objURL(blob));
      const fd=new FormData();fd.append('f',blob,'a.jpg');
      const r=await fetch('/api/avatar',{method:'POST',headers:{'X-Init-Data':tg?tg.initData:''},body:fd});
      const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||'Ошибка');
      S.me.profile.avatar=j.avatar;drawAv(j.avatar);toast('Фото обновлено')}catch(e){toast(e.message||'Не удалось загрузить фото')}upAv.disabled=false};
  const name=h('input',{type:'text',maxlength:40,value:p.name&&p.name!=='Игрок'&&p.name!=='Игрок '+S.me.id?p.name:'',placeholder:'Как тебя показывать'});
  const bio=h('textarea',{maxlength:300,placeholder:'Пара слов о себе: что продаёшь, как торгуешь'},p.bio||'');
  const gNick=h('input',{type:'text',maxlength:33,value:p.game_nick||'',placeholder:'Name_Username'});
  const gNickErr=h('div',{class:'field-err'},'Только латиница и подчёркивание, например Name_Surname');
  gNick.oninput=()=>{gNick.value=gNick.value.replace(/[^A-Za-z_ ]/g,'').replace(/\s{2,}/g,' ');gNickErr.classList.remove('show');gNick.classList.remove('invalid')};
  const gId=h('input',{type:'text',maxlength:8,value:p.game_id?p.game_id.replace(/\D/g,''): '',placeholder:'222-223 или 222-2223',inputmode:'numeric'});
  const gIdErr=h('div',{class:'field-err'},'6–7 цифр, например 222-223 или 222-2223');
  gId.oninput=()=>{gId.value=gId.value.replace(/[^\d\-]/g,'').replace(/(\d{3})-(\d{4})[^\d]/,'$1-$2');if(gId.value.replace(/\D/g,'').length>7)gId.value=gId.value.slice(0,-1);gIdErr.classList.remove('show');gId.classList.remove('invalid')};
  const uname=p.username?'@'+p.username:'';
  const tgRow=h('div',{class:'gp-row',style:'border-top:0'},h('div',{},h('small',{},'Telegram'),h('b',{},uname||(p.tg_link===false?'отключён':'не привязан'))),
    uname||p.tg_link!==false?h('button',{class:'btn sm sec',type:'button',id:'tgTg'},p.tg_link===false?'Привязать':'Отвязать'):null);
  const save=h('button',{class:'btn',type:'button'},'Сохранить');
  save.onclick=async()=>{
    const gn=gNick.value.trim().replace(/ /g,'_');
    if(gn&&!NICK_OK.test(gn)){gNickErr.classList.add('show');gNick.classList.add('invalid');gNick.focus();return toast('Игровой ник: латиница и подчёркивание, например Name_Surname')}
    const gid=gId.value.replace(/[\s\-]/g,'');
    if(gid&&!GAME_ID_OK.test(gid)){gIdErr.classList.add('show');gId.classList.add('invalid');gId.focus();return toast('Игровой номер: 6–7 цифр')}
    save.disabled=true;
    try{const r=await post('/api/profile',{name:name.value,bio:bio.value,game_nick:gn,game_id:gid});S.me.profile=Object.assign(S.me.profile||{},r.profile||{});toast('Профиль сохранён');s.close();load()}catch(e){toast(e.message);save.disabled=false}};
  const tgBtn=tgRow.querySelector('#tgTg');
  if(tgBtn)tgBtn.onclick=async()=>{tgBtn.disabled=true;try{const r=await post('/api/profile',{tg_link:p.tg_link===false});S.me.profile=Object.assign(S.me.profile||{},r.profile||{});p.tg_link=S.me.profile.tg_link;s.close();editProfile();toast(S.me.profile.tg_link?'Telegram привязан':'Telegram отвязан')}catch(e){toast(e.message);tgBtn.disabled=false}};
  s.body.append(h('label',{},'Фото профиля'),h('div',{style:'display:flex;align-items:center;gap:14px;margin-bottom:14px'},avPrev,h('div',{class:'tools',style:'margin:0'},upAv),file),
    h('label',{},'Имя'),name,h('label',{},'О себе'),bio,
    h('div',{class:'card',style:'margin-top:16px;padding:4px 14px 12px'},
      h('h3',{},'Игровой профиль'),
      h('label',{},'Игровой ник ',h('em',{},'Name_Username, необязательно')),gNick,gNickErr,
      h('label',{},'Игровой номер / SIM-код ',h('em',{},'6–7 цифр, необязательно')),gId,gIdErr,
      tgRow),
    h('div',{style:'margin-top:16px'},save));
}
/* ---------- первичное заполнение игрового профиля ---------- */
function setupProfile(){
  const s=sheetShell('Игровой профиль',true);s.body.classList.add('f');
  const p=S.me.profile||{};
  const gn=h('input',{type:'text',maxlength:33,placeholder:'Name_Username',value:p.game_nick||'',autocapitalize:'words'});
  const gnErr=h('div',{class:'field-err'},'Только латиница и подчёркивание, например Name_Surname');
  gn.oninput=()=>{gn.value=gn.value.replace(/[^A-Za-z_ ]/g,'').replace(/\s{2,}/g,' ');gnErr.classList.remove('show');gn.classList.remove('invalid')};
  const gid=h('input',{type:'text',maxlength:8,placeholder:'222-223 или 222-2223',value:p.game_id?p.game_id.replace(/\D/g,''):'',inputmode:'numeric'});
  const gidErr=h('div',{class:'field-err'},'6–7 цифр, например 222-223 или 222-2223');
  gid.oninput=()=>{gid.value=gid.value.replace(/[^\d\-]/g,'');if(gid.value.replace(/\D/g,'').length>7)gid.value=gid.value.slice(0,-1);gidErr.classList.remove('show');gid.classList.remove('invalid')};
  const save=h('button',{class:'btn',type:'button'},'Продолжить');
  save.onclick=async()=>{
    const nv=gn.value.trim().replace(/ /g,'_'),dv=gid.value.replace(/[\s\-]/g,'');
    if(!nv||!NICK_OK.test(nv)){gnErr.classList.add('show');gn.classList.add('invalid');gn.focus();return toast('Укажи игровой ник: латиница и подчёркивание, например Name_Surname')}
    if(!dv||!GAME_ID_OK.test(dv)){gidErr.classList.add('show');gid.classList.add('invalid');gid.focus();return toast('Укажи игровой номер: 6–7 цифр')}
    save.disabled=true;
    try{const r=await post('/api/profile',{game_nick:nv,game_id:dv});S.me.profile=Object.assign(S.me.profile||{},r.profile||{});toast('Игровой профиль сохранён');s.close()}catch(e){toast(e.message);save.disabled=false}};
  s.body.append(h('p',{class:'setup-note'},'Обязательный шаг: укажи данные из игры — они видны в профиле и помогают покупателям связаться с тобой.'),
    h('label',{},'Игровой ник ',h('em',{},'Name_Username')),gn,gnErr,
    h('label',{},'Игровой номер / SIM-код ',h('em',{},'6–7 цифр')),gid,gidErr,
    h('div',{style:'margin-top:18px'},save));
}
function editAd(a){
  const s=sheetShell('Редактировать #'+a.id);s.body.classList.add('f');
  const cats=[...new Set([...CATS.map(c=>c.v),...S.ads.map(x=>x.category),a.category].filter(Boolean))];
  const cat=h('select',{style:'width:100%;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:12px;outline:0'},cats.map(c=>h('option',{value:c,selected:c===a.category},catLabel(c))));
  const kind=h('select',{style:'width:100%;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:12px;outline:0;margin-top:8px'},KIND.map(([k,l])=>h('option',{value:k,selected:(a.kind||'sell')===k},l)));
  const title=h('input',{type:'text',maxlength:80,value:a.title});
  const price=h('input',{type:'text',inputmode:'numeric',maxlength:20,value:String((a.price||'').replace(/\D/g,''))});
  price.oninput=()=>{price.value=price.value.replace(/[^\d.\sa-zA-Zа-яА-Я]/g,'').replace(/\.{2,}/g,'.').replace(/^\./,'').replace(/\s{2,}/g,' ')};
  livePriceFormat(price);
  const desc=h('textarea',{maxlength:400},a.description||'');
  const subcat=h('input',{type:'text',maxlength:40,value:a.subcategory||'',placeholder:'Например: Средний'});
  const subChips=h('div',{class:'chips',style:'gap:6px;flex-wrap:wrap;display:none;padding:0'});
  const syncSub=()=>{const subs=CAT_SUBS[cat.value]||[];
    subChips.style.display=subs.length?'flex':'none';
    subcat.style.display=subs.length?'none':'block';
    subChips.replaceChildren(...subs.map(sv=>h('button',{type:'button',class:'chip'+(subcat.value===sv?' on':''),onclick:e=>{subcat.value=sv;[...subChips.children].forEach(b=>b.classList.remove('on'));e.currentTarget.classList.add('on')}},sv)));
    if(subs.length&&!subs.includes(subcat.value))subcat.value='';};
  const contact=h('input',{type:'text',maxlength:33,value:a.contact||a.game_phone||'',placeholder:'@username или 22-22-88'});
  const nick=h('input',{type:'text',maxlength:33,value:a.nick||'',placeholder:'Name_Surname'});
  nick.oninput=()=>{nick.value=nick.value.replace(/[^A-Za-z_ ]/g,'').replace(/\s+/g,'_')};
  const vehPick=vehiclePicker(a.vehicle||'');
  const tuning=h('input',{type:'text',maxlength:100,value:a.tuning||'',placeholder:'Например: чип-тюнинг'});
  const stage=h('input',{type:'text',maxlength:50,value:a.stage||'',placeholder:'Например: Stage 1, Stage 2'});
  const wear=h('input',{type:'text',inputmode:'numeric',maxlength:3,value:(a.wear||'').replace(/\D/g,'').slice(0,3),placeholder:'0–100'});
  wear.oninput=()=>{wear.value=wear.value.replace(/\D/g,'').slice(0,3)};
  const carBox=h('div',{style:'margin-top:10px'},h('label',{},'Модель ТС'),vehPick.box,h('label',{},'Тюнинг'),tuning,h('label',{},'Стейдж'),stage,h('label',{},'Износ'),wear);
  const syncCar=()=>{carBox.style.display=cat.value==='Транспорт'?'block':'none'};
  /* Кейсы: количество × цена за штуку */
  const isCase=()=>cat.value==='Кейсы';
  const qtyIn=h('input',{type:'text',inputmode:'numeric',maxlength:6,value:String(a.qty||1),placeholder:'Например: 10'});
  qtyIn.oninput=()=>{qtyIn.value=qtyIn.value.replace(/\D/g,'').slice(0,3);syncCaseE()};
  const unitIn=h('input',{type:'text',inputmode:'numeric',maxlength:20,value:a.unit_price?fmt(a.unit_price):'',placeholder:'Например: 150'});
  unitIn.oninput=()=>{unitIn.value=unitIn.value.replace(/[^\d.\sa-zA-Zа-яА-Я]/g,'').replace(/\.{2,}/g,'.').replace(/^\./,'').replace(/\s{2,}/g,' ');syncCaseE()};
  livePriceFormat(unitIn);
  const caseHint=h('div',{class:'hint',style:'margin-top:6px'});
  const qtyLabE=h('label',{},'Количество кейсов');
  const unitLabE=h('label',{},'Цена за одну штуку, ₽');
  const caseBox=h('div',{style:'margin-top:10px',display:isCase()?'block':'none'},
    qtyLabE,qtyIn,unitLabE,unitIn,caseHint);
  function syncCaseE(){
    const buying=kind.value==='buy';
    qtyLabE.textContent=buying?'Сколько кейсов ищешь':'Количество кейсов';
    unitLabE.textContent=buying?'Цена за штуку, которую готов отдать, ₽':'Цена за одну штуку, ₽';
    if(!isCase()){caseBox.style.display='none';price.readOnly=false;return}
    caseBox.style.display='block';price.readOnly=true;
    const q=parseInt(qtyIn.value,10)||0,u=parsePrice(unitIn.value)||0;
    if(q>0&&u>0){price.value=fmt(q*u);caseHint.textContent=(buying?'Бюджет':'Итого')+': '+q+' '+plural(q,['кейс','кейса','кейсов'])+' × '+fmt(u)+' ₽ = '+fmt(q*u)+' ₽'}
    else{price.value='';caseHint.textContent=(buying?'Укажи, сколько кейсов ищешь и цену за штуку':'Укажи количество и цену за штуку')+' — итог посчитается сам'}
  }
  kind.onchange=syncCaseE;cat.onchange=()=>{syncCar();syncSub();syncCaseE()};syncCar();syncSub();syncCaseE();
  const save=h('button',{class:'btn',type:'button'},'Сохранить и отправить на проверку');
  save.onclick=async()=>{
    if(title.value.trim().length<3)return toast('Заголовок: от 3 символов');
    const pn=parsePrice(price.value);
    if(!price.value.trim())return toast('Укажи цену');
    if(pn==null)return toast('Цена не распознана: напиши 350.000.000 или 5кк');
    if(pn>1000000000)return toast('Максимум 1.000.000.000');
    if(desc.value.trim().length<10)return toast('Описание: минимум 10 символов');
    const subs=CAT_SUBS[cat.value]||[];if(subs.length&&!subs.includes(subcat.value))return toast(cat.value==='Кейсы'?'Выбери кейс из списка':'Выбери подкатегорию');
    let caseQty=1,caseUnit=0;
    if(isCase()){
      caseQty=parseInt(qtyIn.value,10)||0;
      caseUnit=parsePrice(unitIn.value)||0;
      if(!caseQty||caseQty>999)return toast('Количество: от 1 до 999');
      if(!caseUnit||caseUnit<1)return toast('Укажи цену за одну штуку');
      if(caseQty*caseUnit>1000000000)return toast('Итого больше 1.000.000.000');
    }
    const c=readContact(contact.value);if(!c)return toast('Контакт: @username или номер в игре (22-22-88)');if(!nickOk(nick.value))return toast('Ник в игре: только латиница и подчёркивание, например Name_Surname');const isCar=cat.value==='Транспорт';save.disabled=true;try{await post('/api/ad/update',{id:a.id,kind:kind.value,category:cat.value,subcategory:subcat.value,title:title.value,price:String(pn),description:desc.value,contact:c.phone,nick:nick.value,game_phone:c.gp,tg:'0',vehicle:isCar?vehPick.input.value.trim():'',tuning:isCar?tuning.value.trim():'',stage:isCar?stage.value.trim():'',wear:isCar?wear.value.trim():'',qty:caseQty,unit_price:caseUnit});toast('Объявление отправлено на повторную проверку');s.close();load()}catch(e){toast(e.message);save.disabled=false}};
  s.body.append(h('label',{},'Тип объявления'),kind,h('label',{},'Категория'),cat,h('label',{},'Подкатегория'),subChips,subcat,h('label',{},'Заголовок'),title,h('label',{},'Цена'),price,h('label',{},'Описание (кратко)'),desc,
    h('label',{},'Контакт для связи (@username или номер в игре)'),contact,h('label',{},'Ник в игре'),nick,
    carBox,caseBox,
    h('div',{class:'hint',style:'margin-top:10px'},'Фото в этой форме не меняются. После сохранения объявление снова уйдёт на проверку.'),
    h('div',{style:'margin-top:16px'},save));
}
const brandBtn=(label)=>h('button',{class:'home-link',onclick:goHome,'aria-label':'На главную'},h('div',{class:'logo'},logoEl('logo-img'),h('b',{},label||'Купи-продай')));
function mineView(){
  const p=S.me.profile||{};
  headEl=h('div',{class:'head'},h('div',{class:'brand'},
    h('button',{class:'home-link',onclick:()=>editProfile(),'aria-label':'Мой профиль'},h('div',{class:'logo'},avatarEl(p,'avatar'),h('b',{},p.name||'Профиль'))),
    h('div',{class:'brand-r'},h('button',{class:'ib gear','aria-label':'Нашли баг?',onclick:bugSheet},svg('help')))));
  root.replaceChildren(headEl);
  root.append(h('div',{class:'profile-box'},profileCard()));
  if(!S.me.mine.length){root.append(h('div',{class:'empty'},h('b',{},'Пока пусто'),'Нажми «+» внизу.'));return}
  const mineItem=a=>{
    const tools=h('div',{class:'tools'},
      ['pending','rejected','active','expired'].includes(a.status)&&h('button',{class:'btn sm sec',onclick:e=>{e.stopPropagation();editAd(a)}},a.status==='expired'?'Продлить':'Редактировать'),
      a.status==='active'&&h('button',{class:'btn sm sec',onclick:e=>{e.stopPropagation();ask('Отметить объявление проданным?',async()=>{try{await post('/api/sold',{id:a.id});toast('Объявление продано');load()}catch(x){toast(x.message)}})}},'Отметить проданным'),
      !['sold','removed'].includes(a.status)&&h('button',{class:'btn sm sec danger',onclick:e=>{e.stopPropagation();ask('Снять объявление с доски?',async()=>{try{await post('/api/ad/remove',{id:a.id});toast('Объявление снято');load()}catch(x){toast(x.message)}})}},'Снять'));
    const reason=a.status==='rejected'&&a.reject_reason?h('div',{class:'hint',style:'margin-top:6px'},'Причина: '+a.reject_reason):null;
    const left=a.status==='active'&&a.expires_at?h('div',{class:'hint',style:'margin-top:4px'},'В ленте: '+leftTxt(a)):null;
    return h('div',{class:'line',onclick:()=>openAd(a,1)},h('div',{class:'pic'},a.thumbs[0]?lazyImg(a.thumbs[0],'',a.photos[0]):h('div',{class:'none'},svg('img'))),
      h('div',{class:'tb'},h('span',{class:'st '+a.status},STATUS[a.status]||a.status),h('div',{class:'price'},a.price),h('div',{class:'ttl'},a.title),
        h('div',{class:'sub'},a.kind==='buy'?h('span',{},svg('tag'),'Куплю'):null,h('span',{},svg('eye'),a.views),h('span',{},svg('heart'),a.likes),h('span',{},ago(a.ts))),reason,left,tools));
  };
  const live=S.me.mine.filter(a=>!['sold','removed'].includes(a.status));
  const old=S.me.mine.filter(a=>['sold','removed'].includes(a.status));
  live.forEach(a=>root.append(mineItem(a)));
  if(old.length){root.append(h('div',{class:'hint',style:'margin:18px 16px 8px;font-weight:600'},'Архив · проданные и снятые'));old.forEach(a=>root.append(mineItem(a)))}
}

/* ---------- штаб ---------- */
async function staffView(){
  const roleName=ROLE_LABEL[S.me.role]||'Штаб';
  headEl=h('div',{class:'head'},h('div',{class:'brand'},brandBtn('Штаб'),h('span',{},roleName)));
  root.replaceChildren(headEl);
  root.append(h('div',{class:'hint',style:'padding:2px 16px 10px'},'Решения по объявлениям — в группе модерации. Здесь только просмотр и инструменты.'));
  try{
    const r=await api('/api/staff/queue');
    if(S.tab!=='staff')return;
    S.me.pending=r.items.length;nav();
    const qsec=h('div',{class:'f box'},h('h3',{},'На проверке'),
      h('div',{class:'hint',style:'margin-bottom:8px'},r.items.length?r.items.length+' '+plural(r.items.length,['объявление','объявления','объявлений'])+' ждут решения модератора в группе':'Очередь пуста — всё проверено.'));
    const canDel=S.me.role==='owner'||S.me.role==='admin';
    if(!r.items.length)qsec.append(h('div',{class:'hint'},'Новых объявлений нет.'));
    r.items.forEach(a=>{
      const kids=[h('h3',{},'#'+a.id+' '+(a.title||'')),
        a.photos.length?h('div',{class:'ph',style:'margin-top:10px'},a.thumbs.map((t,i)=>h('div',{onclick:()=>viewer(a.photos,i)},lazyImg(t,'',a.photos[i])))):null,
        h('div',{class:'price',style:'margin-top:10px'},a.price+' · '+catLabel(a.category)),h('p',{class:'desc'},a.description),
        h('div',{class:'hint'},'Автор: '+(a.author||'—')+(a.nick?' · ник '+a.nick:'')+(a.game_phone?' · номер '+a.game_phone:'')+(a.phone?' · '+a.phone:'')),
        h('div',{class:'hint'},'Решение принимается в группе модерации.')];
      if(canDel)kids.push(h('div',{class:'tools'},h('button',{class:'btn sm sec',onclick:()=>ask('Удалить объявление #'+a.id+'?',async()=>{try{await post('/api/admin/ad/remove',{id:a.id,reason:'удалено из штаба'});toast('Объявление удалено');staffView()}catch(e){toast(e.message)}})},'Удалить')));
      qsec.append(h('div',{style:'margin-top:14px;padding-top:14px;border-top:1px solid var(--line)'},...kids));
    });
    root.append(qsec);
    root.append(adminPanel());
  }catch(e){if(S.tab==='staff')root.append(h('div',{class:'empty'},e.message))}
}
function adminPanel(){
  const box=h('div',{class:'f box'});
  box.append(h('h3',{},'Управление'));
  const isSup=S.me.role==='support';
  const canRoles=S.me.role==='owner'||S.me.role==='creator'||S.me.role==='admin';
  if(!canRoles&&!isSup&&S.me.role!=='dev'){
    box.append(h('div',{class:'admin-sec'},h('div',{class:'hint'},'Жалобы, баны и пользователи доступны только администраторам. Модерация объявлений — в группе.')));
    return box;
  }
  const sec=(title,desc)=>{const d=h('div',{class:'admin-sec'},h('h3',{},title),desc?h('div',{class:'hint',style:'margin-bottom:8px'},desc):null);box.append(d);return d};
  const mini=()=>h('div',{class:'mini-list',style:'margin-top:4px'});
  const IN='width:100%;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:10px;outline:0;margin-top:8px';

  /* --- Жалобы (единственный раздел поддержки) --- */
  const dRep=sec('Жалобы','Сюда попадают жалобы игроков. «Закрыть» — вопрос решён, «Удалить» — убрать контент.');
  const lRep=mini();dRep.append(lRep);
  api('/api/admin/reports').then(r=>{
    const rows=[];
    (r.ads||[]).forEach(x=>rows.push(h('div',{class:'mini-row'},h('div',{},h('b',{},'Объявление #'+x.ad_id+' · '+(x.title||'?')),h('small',{},'от '+x.user_id+(x.reason?' · '+x.reason:'')+' · '+ago(x.ts))),
      h('button',{class:'btn sm sec',onclick:async()=>{try{await post('/api/admin/report',{kind:'ad',id:x.id});toast('Жалоба закрыта');staffView()}catch(e){toast(e.message)}}},'Закрыть'))));
    (r.reviews||[]).forEach(x=>{
      const acts=[h('button',{class:'btn sm sec',onclick:async()=>{try{await post('/api/admin/report',{kind:'review',id:x.id});toast('Жалоба закрыта');staffView()}catch(e){toast(e.message)}}},'Закрыть')];
      if(!isSup)acts.push(h('button',{class:'btn sm',onclick:()=>ask('Удалить отзыв #'+x.review_id+'?',async()=>{try{await post('/api/admin/review/delete',{id:x.review_id});toast('Отзыв удалён');staffView()}catch(e){toast(e.message)}})},'Удалить'));
      rows.push(h('div',{class:'mini-row'},h('div',{},h('b',{},'Отзыв #'+x.review_id+' · '+x.rating+' / 5'),h('small',{},(x.text||'').slice(0,80)+(x.reason?' · '+x.reason:'')+' · '+ago(x.ts))),h('div',{class:'tools',style:'margin:0'},...acts)));
    });
    lRep.replaceChildren(...(rows.length?rows:[h('div',{class:'hint'},'Открытых жалоб нет')]));
  }).catch(e=>lRep.replaceChildren(h('div',{class:'hint'},e.message)));
  if(isSup)return box;

  /* --- Онлайн --- */
  const dOn=sec('Онлайн','Кто из сотрудников сейчас в сети.');
  const onl=mini();dOn.append(onl);
  api('/api/admin/staff_online').then(r=>{
    const items=r.items||[];
    const rows=items.map(x=>{
      const av=x.avatar?h('img',{class:'avatar sm',src:x.avatar,alt:'',referrerpolicy:'no-referrer'}):h('img',{class:'avatar sm',src:DEF_AVATAR,alt:''});
      const priv=x.privilege&&PRIV_LABEL[x.privilege]?h('span',{class:'badge role r-'+x.privilege},PRIV_LABEL[x.privilege]):null;
      const seen=x.online?'в сети '+ago(x.active):(x.active?'был в сети '+ago(x.active):'ещё не заходил');
      return h('div',{class:'mini-row'},h('div',{class:'rev-who'},av,h('div',{},h('b',{},x.name,' ',roleBadge(x.role),priv),h('small',{},'ID '+x.id+' · '+seen))),
        h('span',{class:'badge '+(x.online?'online':'offline')},x.online?'в сети':'offline'));
    });
    onl.replaceChildren(...(rows.length?rows:[h('div',{class:'hint'},'Сотрудников нет')]),
      h('div',{class:'hint',style:'margin-top:8px'},'«В сети» — активность за последние 5 минут.'));
  }).catch(e=>onl.replaceChildren(h('div',{class:'hint'},e.message)));

  /* --- Баны --- */
  const dBan=sec('Баны','Забаненные игроки не могут подавать объявления и писать боту.');
  const lBan=mini();dBan.append(lBan);
  api('/api/admin/bans').then(r=>{
    const rows=(r.items||[]).map(x=>{
      const term=x.ban_until?('до '+new Date(x.ban_until*1000).toLocaleDateString('ru-RU')):'навсегда';
      return h('div',{class:'mini-row'},h('div',{},h('b',{},x.display_name||('Игрок '+x.user_id)),h('small',{},'ID '+x.user_id+' · '+term+(x.reason?' · '+x.reason:''))),
        h('button',{class:'btn sm',onclick:async()=>{try{await post('/api/admin/user',{who:x.user_id,action:'unban'});toast('Разбанен');staffView()}catch(e){toast(e.message)}}},'Разбанить'));
    });
    lBan.replaceChildren(...(rows.length?rows:[h('div',{class:'hint'},'Забаненных нет')]));
  }).catch(e=>lBan.replaceChildren(h('div',{class:'hint'},e.message)));

  /* --- Люди --- */
  const dPpl=sec('Люди','Привилегии, роли и баны. Найди игрока по @username или ID.');
  const pq=h('input',{type:'text',placeholder:'@username или ID',style:IN});
  const pl=h('div',{class:'mini-list',style:'margin-top:8px'},h('div',{class:'hint'},'Введи ник или ID — поиск по Enter'));
  const doGrant=async(kind)=>{
    const who=pq.value.trim();if(!who)return toast('Введи @username или ID');
    try{
      if(['admin','mod','support','dev','creator'].includes(kind)){await post('/api/admin/role',{who,role:kind});toast('Роль отправлена: '+(ROLE_LABEL[kind]||kind))}
      else{await post('/api/admin/privilege',{who,priv:kind});toast(kind?'Привилегия отправлена':'Привилегия снята')}
      privFind();
    }catch(e){toast(e.message)}
  };
  const grantRow=h('div',{class:'tools',style:'margin-top:8px;flex-wrap:wrap'},
    canRoles&&S.me.role==='owner'&&h('button',{class:'btn sm sec',onclick:()=>doGrant('creator')},'Создатель'),
    canRoles&&S.me.role==='owner'&&h('button',{class:'btn sm sec',onclick:()=>doGrant('admin')},'Админ'),
    canRoles&&h('button',{class:'btn sm sec',onclick:()=>doGrant('dev')},'Кодер'),
    canRoles&&h('button',{class:'btn sm sec',onclick:()=>doGrant('mod')},'Мод'),
    canRoles&&h('button',{class:'btn sm sec',onclick:()=>doGrant('support')},'Поддержка'),
    h('button',{class:'btn sm sec',onclick:()=>doGrant('youtuber')},'Ютубер'),
    h('button',{class:'btn sm sec',onclick:()=>doGrant('streamer')},'Стример'),
    h('button',{class:'btn sm sec',onclick:()=>doGrant('')},'Снять привилегию'));
  dPpl.append(pq,pl,grantRow,h('div',{class:'hint',style:'margin-top:8px'},
    canRoles?'Можно выдать прямо по @username — сработает при первом входе игрока. «Админ» и «Создатель» видны только владельцу.':'Ролями управляют администраторы — кодеру доступны баны, категории и контент.'));
  const privFind=async()=>{
    pl.replaceChildren(h('div',{class:'hint'},'Загрузка...'));
    try{
      const r=await api('/api/admin/users?q='+encodeURIComponent(pq.value));
      const items=(r.items||[]).map(x=>{
        const cur=PRIV_LABEL[x.privilege]?h('span',{class:'badge role r-'+x.privilege},PRIV_LABEL[x.privilege]):null;
        const acts=[['youtuber','Ютубер'],['streamer','Стример'],['','Снять']].map(([v,l])=>
          h('button',{class:'btn sm sec',onclick:async()=>{try{await post('/api/admin/privilege',{who:x.user_id,priv:v});toast(l==='Снять'?'Привилегия снята':'Выдано: '+l);privFind()}catch(e){toast(e.message)}}},l));
        const racts=x.role==='owner'||!canRoles?[]:[
          ...(S.me.role==='owner'?[['creator','Создатель']]:[]),
          ['admin','Админ'],['dev','Кодер'],['mod','Мод'],['support','Поддержка'],['user','Снять роль']
        ].map(([v,l])=>h('button',{class:'btn sm sec',onclick:async()=>{try{await post('/api/admin/role',{who:x.user_id,role:v});toast('Роль обновлена');privFind()}catch(e){toast(e.message)}}},l));
        const bact=x.role!=='user'?[]:[x.banned
          ?h('button',{class:'btn sm',onclick:async()=>{try{await post('/api/admin/user',{who:x.user_id,action:'unban'});toast('Разбанен');privFind()}catch(e){toast(e.message)}}},'Разбанить')
          :h('button',{class:'btn sm sec',onclick:()=>ask('Забанить '+(x.display_name||x.user_id)+' навсегда?',async()=>{try{await post('/api/admin/user',{who:x.user_id,action:'ban',hours:0,reason:'бан из штаба'});toast('Забанен');privFind()}catch(e){toast(e.message)}})},'Бан')];
        return h('div',{class:'mini-row',style:'flex-wrap:wrap'},h('div',{},h('b',{},x.display_name||('Игрок '+x.user_id),' ',roleBadge(x.role),cur),h('small',{},'ID '+x.user_id+(x.banned?' · забанен':''))),
          h('div',{class:'tools',style:'margin:0'},...acts),racts.length?h('div',{class:'tools',style:'margin:0'},...racts):null,bact.length?h('div',{class:'tools',style:'margin:0'},...bact):null);
      });
      pl.replaceChildren(...(items.length?items:[h('div',{class:'hint'},'Никого не найдено')]));
    }catch(e){pl.replaceChildren(h('div',{class:'hint'},e.message))}
  };
  pq.onkeydown=e=>{if(e.key==='Enter')privFind()};

  /* --- Продвижение --- */
  const dVip=sec('Продвижение','Бейдж «ТОП» и верх ленты на выбранный срок.');
  const vipAd=h('input',{type:'text',inputmode:'numeric',placeholder:'ID объявления',style:IN});
  vipAd.oninput=()=>{vipAd.value=vipAd.value.replace(/\D/g,'')};
  const vipDays=h('input',{type:'text',inputmode:'numeric',placeholder:'Дней ТОП',style:IN});
  vipDays.oninput=()=>{vipDays.value=vipDays.value.replace(/\D/g,'')};
  dVip.append(vipAd,vipDays,h('div',{class:'tools',style:'margin-top:8px'},
    h('button',{class:'btn sm',onclick:async()=>{try{await post('/api/admin/vip',{id:+vipAd.value,days:+vipDays.value||7});toast('ТОП применён')}catch(e){toast(e.message)}}},'Закрепить ТОП')),
    h('div',{class:'hint',style:'margin-top:8px'},'Роли и привилегии — в разделе «Люди» выше.'));

  /* --- Категории --- */
  const dCat=sec('Категории','Свои категории добавляют игроки при подаче. Здесь их можно скрыть из фильтра и подачи.');
  const catName=h('input',{type:'text',maxlength:40,placeholder:'Название категории',style:IN});
  const cl=mini();dCat.append(catName,h('div',{class:'tools',style:'margin-top:8px'},
    h('button',{class:'btn sm',onclick:async()=>{try{await post('/api/admin/category',{name:catName.value,on:true});toast('Категория добавлена');staffView()}catch(e){toast(e.message)}}},'Добавить')),cl);
  api('/api/admin/categories').then(r=>{cl.replaceChildren(...((r.items||[]).map(c=>h('div',{class:'mini-row'},h('div',{},h('b',{},c.name),h('small',{},'объявлений '+c.ads+(c.custom?' · своя':' · базовая'))),c.custom?h('button',{class:'btn sm sec',onclick:async()=>{try{await post('/api/admin/category',{name:c.name,on:!c.active});toast(c.active?'Категория скрыта':'Категория показана');staffView()}catch(e){toast(e.message)}}},c.active?'Скрыть':'Показать'):h('span',{class:'badge'},'on')))))}).catch(()=>{});

  /* --- Обзор --- */
  const dOv=sec('Обзор','Статистика доски и последние действия модерации.');
  const ol=mini();dOv.append(ol);
  api('/api/admin/overview').then(r=>{
    const a=r.ads||{};const u=r.users||{};
    const modRows=(r.modlog||[]).slice(0,5).map(x=>h('div',{class:'mini-row'},
      h('div',{},h('b',{},'#'+x.ad_id+' '+(x.title||x.action||'')),h('small',{},(x.reason||'')+' · '+ago(x.ts))),
      h('span',{class:'badge'},'#'+(x.actor_id||x.actor))));
    ol.replaceChildren(
      h('div',{class:'mini-row'},h('div',{},h('b',{},'Пользователи'),h('small',{},'всего '+(u.total||0)+', забанено '+(u.banned||0))),h('span',{class:'badge lvl lvl-25'},'staff')),
      h('div',{class:'mini-row'},h('div',{},h('b',{},'Объявления'),h('small',{},'активно '+(a.active||0)+' · на проверке '+(a.pending||0)+' · продано '+(a.sold||0))),h('span',{class:'badge'},'лента')),
      h('div',{class:'mini-row'},h('div',{},h('b',{},'Модерация'),h('small',{},r.moderation_chat?'группа настроена':'проблема: '+(r.moderation_info||'не настроена'))),h('span',{class:'badge'},'chat')),
      ...modRows);
  }).catch(e=>ol.replaceChildren(h('div',{class:'hint'},e.message)));

  /* --- Журнал --- */
  const dLog=sec('Журнал модерации','Кто и что решил по объявлениям.');
  const ll=mini();dLog.append(ll);
  api('/api/admin/modlog').then(r=>{const list=(r.items||[]).slice(0,20);ll.replaceChildren(...(list.length?list.map(x=>h('div',{class:'mini-row'},h('div',{},h('b',{},'#'+x.ad_id+' '+x.action),h('small',{},(x.reason||'')+' · '+ago(x.ts))),h('span',{class:'badge'},'#'+(x.actor_id||x.actor)))):[h('div',{class:'hint'},'Пока пусто')]))}).catch(()=>{});
  return box;
}

/* ---------- рейтинг ---------- */
function lbRow(x,metric){
  const place=h('div',{class:'lb-place p'+(x.place<=3?x.place:'')},x.place);
  const sub=[x.game_id?fmtGameId(x.game_id):''].filter(Boolean).join(' · ')||'на доске';
  return h('div',{class:'lb-row',onclick:()=>openProfile(x.id)},place,avatarEl({avatar:x.avatar},'avatar sm'),
    h('div',{class:'who'},h('b',{},x.name||'Игрок'),h('small',{},sub)),
    h('div',{class:'m'},metric));
}
async function topView(){
  const kinds=h('div',{class:'lb-kinds'},...([['users','Игроки'],['sellers','Продавцы']].map(([k,l])=>
    h('button',{class:'chip'+(S.lbKind===k?' on':''),onclick:()=>{S.lbKind=k;topView()}},l))));
  const box=h('div');
  headEl=h('div',{class:'head'},h('div',{class:'brand'},brandBtn('Рейтинг')));
  root.replaceChildren(headEl,kinds,box);
  box.replaceChildren(h('div',{class:'lb-empty'},'Загрузка...'));
  try{
    const r=await api('/api/leaderboard?kind='+S.lbKind);
    if(S.tab!=='top')return;
    const items=r.items||[];
    if(!items.length){box.replaceChildren(h('div',{class:'lb-empty'},S.lbKind==='sellers'?'Продавцов с продажами пока нет':'Рейтинг появится после первых сделок и отзывов'));return}
    const metric=x=>S.lbKind==='sellers'
      ?h('span',{},h('b',{},x.sold+' '+plural(x.sold,['продажа','продажи','продаж'])),(x.rating!=null?'★ '+fmtR(x.rating):'без оценок')+' · '+x.reviews+' '+plural(x.reviews,['отзыв','отзыва','отзывов']))
      :h('span',{},h('b',{},x.xp+' XP'),'сделок '+x.sold+' · ★ '+(x.rating!=null?fmtR(x.rating):'—')+' · '+x.reviews+' '+plural(x.reviews,['отзыв','отзыва','отзывов']));
    const kids=[];
    if(r.me)kids.push(h('div',{class:'lb-me'},'Твоё место в рейтинге: ',h('b',{},r.me)));
    items.forEach(x=>kids.push(lbRow(x,metric(x))));
    box.replaceChildren(...kids);
  }catch(e){box.replaceChildren(h('div',{class:'lb-empty'},e.message))}
}

/* ---------- избранные продавцы ---------- */
function favSellersView(){
  const cnt=document.getElementById('cnt');
  const favs=S.me.fav_sellers||[];
  if(cnt)cnt.textContent=favs.length?favs.length+' '+plural(favs.length,['продавец','продавца','продавцов']):'';
  if(!favs.length){listEl.replaceChildren(h('div',{class:'empty'},h('b',{},'Избранных продавцов нет'),'Нажми на звезду у продавца — и он появится здесь. Уведомления о новых товарах приходят в Telegram.'));return}
  listEl.replaceChildren(h('div',{class:'lb-empty',style:'margin:24px 16px'},'Загрузка...'));
  Promise.all(favs.map(f=>api('/api/users/'+f.id).then(p=>({f,p})).catch(()=>null))).then(rows=>{
    rows=rows.filter(Boolean);
    if(!rows.length){listEl.replaceChildren(h('div',{class:'empty'},h('b',{},'Продавцы недоступны'),'Возможно, профили были удалены.'));return}
    listEl.replaceChildren(...rows.map(({f,p})=>{
      const st=p.stats||{};
      const star=h('button',{class:'star-btn'+(isSellerFav(p.id)?' on':''),'data-sfav':p.id,'aria-label':'Отписаться',onclick:e=>{e.stopPropagation();toggleSellerFav(p,star)}},svg('star'));
      const nt=h('button',{class:'btn sm sec',onclick:async e=>{e.stopPropagation();try{const r=await post('/api/seller/fav',{id:p.id,notify:!sellerNotify(p.id)});S.me.fav_sellers=r.fav_sellers||[];haptic();nt.textContent=sellerNotify(p.id)?'Уведомления: вкл':'Уведомления: выкл'}catch(x){toast(x.message)}}},sellerNotify(p.id)?'Уведомления: вкл':'Уведомления: выкл');
      const unsub=h('button',{class:'btn sm sec',onclick:async e=>{e.stopPropagation();try{const r=await post('/api/seller/fav',{id:p.id,on:false});S.me.fav_sellers=r.fav_sellers||[];toast('Вы отписались');render()}catch(x){toast(x.message)}}},'Отписаться');
      return h('div',{class:'line',style:'cursor:default'},star,
        h('div',{class:'tb',style:'flex:1'},h('div',{class:'price',style:'font-size:16px'},p.game_nick||p.name||'Игрок'),
          h('div',{class:'sub'},h('span',{},svg('check'),st.ads_sold||0+' '+plural(st.ads_sold||0,['продажа','продажи','продаж'])),p.rating!=null?h('span',{class:'rate'},'★ ',h('b',{},fmtR(p.rating))):null,h('span',{},p.reviews||0+' '+plural(p.reviews||0,['отзыв','отзыва','отзывов']))),
          h('div',{class:'tools',style:'margin-top:8px'},nt,unsub)));
    }));
  }).catch(e=>{listEl.replaceChildren(h('div',{class:'empty'},e.message))});
}

/* Клавиатура: поле, в которое пишут, всегда остаётся видимым над клавиатурой */
document.addEventListener('focusin',e=>{
  const t=e.target;
  if(t&&(t.tagName==='INPUT'||t.tagName==='TEXTAREA'||t.tagName==='SELECT')&&t.isConnected){
    setTimeout(()=>{try{t.scrollIntoView({block:'center',behavior:'smooth'})}catch(_){}},320);
    setTimeout(()=>{try{t.scrollIntoView({block:'center'})}catch(_){}},700);
  }
});
if(window.visualViewport){let vvT=null;visualViewport.addEventListener('resize',()=>{clearTimeout(vvT);vvT=setTimeout(()=>{const a=document.activeElement;if(a&&(a.tagName==='INPUT'||a.tagName==='TEXTAREA')&&a.isConnected){try{a.scrollIntoView({block:'center'})}catch(_){}}},150)})}
/* ---------- кнопка «Назад» Telegram: закрывает только верхний экран ---------- */
if(tg&&tg.BackButton){
  try{
    const topOverlay=()=>{const l=document.querySelectorAll('.sheet,.view');return l.length?l[l.length-1]:null};
    tg.BackButton.onClick(()=>{
      const t=topOverlay();
      if(t){if(!(t.dataset&&t.dataset.locked))closeSheet(t);return}
      if(S.tab&&S.tab!=='feed')go('feed');
    });
    new MutationObserver(()=>{
      const t=topOverlay();
      ((t&&!t.dataset.locked)||(!t&&S.tab&&S.tab!=='feed'))?tg.BackButton.show():tg.BackButton.hide()
    }).observe(document.body,{childList:true});
  }catch(e){}
}

/* ---------- запуск ---------- */
async function load(){
  await tgReady;
  try{
    S.me=Object.assign({pending:0,profile:{}},await api('/api/me'));
    const feed=await api('/api/ads');S.ads=feed.items;S.hidden=new Set(feed.hidden||[]);if(S.cat&&S.hidden.has(S.cat)){S.cat='';saved()}S.loaded=true; // в т.ч. для списка категорий в фильтре
  }catch(e){root.replaceChildren(h('div',{class:'empty'},h('b',{},'Не открывается'),e.message,h('button',{class:'btn',style:'margin-top:14px',onclick:()=>{root.replaceChildren();S.loaded=false;shell();drawList();load()}},'Попробовать ещё раз')));splashReady();return}
  render();splashReady();
  const prof=S.me.profile||{};
  if(!(prof.game_nick&&prof.game_id))setupProfile();
}
function render(){
  scrollTo(0,0);
  if(S.tab==='mine'){shell();mineView()}
  else if(S.tab==='staff'){shell();staffView()}
  else if(S.tab==='top'){shell();topView()}
  else{shell();drawList()}
}
let lastY=0,scrollRaf=0;
addEventListener('scroll',()=>{
  if(scrollRaf)return;
  scrollRaf=requestAnimationFrame(()=>{
    scrollRaf=0;
    const y=scrollY;
    if(headEl)headEl.classList.toggle('stuck',y>4);
    if(headEl&&(S.tab==='feed'||S.tab==='favs')){
      const hide=y>headH+24&&y>lastY+6, show=y<lastY-6||y<=headH+24;
      if(hide&&!headEl.classList.contains('hide')){headEl.style.marginTop=(-headH)+'px';headEl.classList.add('hide')}
      else if(show&&headEl.classList.contains('hide')){headEl.classList.remove('hide');headEl.style.marginTop='0px'}
    }
    layoutCats();
    lastY=y;
  });
},{passive:true});
addEventListener('resize',()=>{measureHead()});
S.loaded=false;shell();drawList();load();

;

/* локальный запуск: автоперезагрузка при изменении index.html */
if(['localhost','127.0.0.1'].includes(location.hostname)){
  let sig='';
  const tick=async()=>{try{const t=await(await fetch('/',{cache:'no-store'})).text();let x=0;for(let i=0;i<t.length;i+=89)x=(x*31+t.charCodeAt(i))>>>0;if(sig&&x!==sig)location.reload();sig=x}catch(e){}};
  tick();setInterval(tick,3000);
}
