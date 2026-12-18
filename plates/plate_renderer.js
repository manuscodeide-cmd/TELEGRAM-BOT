/* Local, editable plates for game listings. Country identifiers and the
   photographic plate material are in the PNG; every registration glyph is
   rendered separately. No remote generator, and no fabricated fallback. */
const PLATE_ART = {
  rus: 'ru', bel: 'by', ukr: 'ua', kaz: 'kz'
};
const PLATE_IMAGES = Object.create(null);
const PLATE_LATIN = {А:'A',В:'B',Е:'E',К:'K',М:'M',Н:'H',О:'O',Р:'P',С:'C',Т:'T',У:'Y',Х:'X',І:'I'};

function plateTpl(key) {
  if (!PLATE_ART[key]) return Promise.reject(new Error('Unknown plate format'));
  if (!PLATE_IMAGES[key]) {
    PLATE_IMAGES[key] = new Promise((resolve,reject) => {
      const im = new Image();
      const fail = () => {clearTimeout(timer);delete PLATE_IMAGES[key];reject(new Error('Plate template unavailable'));};
      const timer = setTimeout(fail,12000);
      im.onload = () => {clearTimeout(timer);resolve(im)};
      im.onerror = fail;
      im.src = '/plates/plate_'+PLATE_ART[key]+'_v2.png';
    });
  }
  return PLATE_IMAGES[key];
}

function plateGlyph(ctx, character, cx, baseline, width, height, ink) {
  if (!character) return;
  character = PLATE_LATIN[character] || character;
  ctx.save();
  // Fit the actual outline rather than measuring the font's em box. This
  // also keeps region codes and mixed letter/digit groups aligned on iOS.
  ctx.font = (ink==='#252629'?'500':'600')+' 250px "Bahnschrift SemiCondensed", "DIN Alternate", "Arial Narrow", "Roboto Condensed", Arial, sans-serif';
  ctx.textBaseline = 'alphabetic';
  const m = ctx.measureText(character);
  const l = m.actualBoundingBoxLeft || 0;
  const r = m.actualBoundingBoxRight || m.width;
  const a = m.actualBoundingBoxAscent || 180;
  const d = m.actualBoundingBoxDescent || 0;
  // Preserve the unusually narrow stroke of a 1, and give digits the
  // uniform spacing of a stamped licence plate rather than text layout.
  const targetW = (character === '1' ? .66 : character === 'I' ? .42 : 1) * width;
  ctx.translate(cx,baseline);
  ctx.scale(targetW/Math.max(1,l+r),height/Math.max(1,a+d));
  const px=(l-r)/2;
  ctx.fillStyle='rgba(255,255,255,.55)';
  ctx.fillText(character,px+1.6,-d+1.8);
  ctx.shadowColor='rgba(0,0,0,.24)';ctx.shadowBlur=1.4;ctx.shadowOffsetY=1.2;
  ctx.fillStyle=ink;
  ctx.fillText(character,px,-d);
  ctx.restore();
}

// Positions are in normalized 1670 x 360 plate coordinates.
function plateGroup(ctx,text,from,to,slots,baseline,height,width,ink) {
  const step=(to-from)/slots;
  for (let i=0;i<Math.min(text.length,slots);i++) {
    const h=typeof height==='function'?height(text[i],i):height;
    const w=typeof width==='function'?width(text[i],i):width;
    plateGlyph(ctx,text[i],from+step*(i+.5),baseline,Math.min(w,step*.86),h,ink);
  }
}

async function plateCanvas(key,text) {
  const im=await plateTpl(key);
  const c=document.createElement('canvas');c.width=1670;c.height=360;
  const ctx=c.getContext('2d');
  if (!ctx) throw new Error('Canvas unavailable');
  ctx.drawImage(im,0,0,c.width,c.height);
  const t=plateNorm(text).replace(/[^A-ZА-ЯІ0-9]/g,'');
  const black='#151719',photoInk='#252629';
  if(key==='rus') {
    plateGroup(ctx,t.slice(0,6),67,1235,6,307,(_,i)=>i>=1&&i<=3?252:199,151,black);
    const region=t.slice(6,9),n=region.length===3?3:2;
    plateGroup(ctx,region,1300,1647,n,220,155,n===3?94:126,black);
  } else if(key==='bel') {
    plateGroup(ctx,t.slice(0,4),265,905,4,300,245,143,photoInk);
    plateGroup(ctx,t.slice(4,6),947,1299,2,300,245,151,photoInk);
    if(t.length>6) {
      ctx.fillStyle=photoInk;ctx.fillRect(1342,163,75,27);
      plateGroup(ctx,t.slice(6,7),1435,1617,1,300,245,137,photoInk);
    }
  } else if(key==='ukr') {
    plateGroup(ctx,t.slice(0,2),182,520,2,291,223,142,black);
    plateGroup(ctx,t.slice(2,6),555,1197,4,291,223,138,black);
    plateGroup(ctx,t.slice(6,8),1230,1640,2,291,223,149,black);
  } else if(key==='kaz') {
    plateGroup(ctx,t.slice(0,3),274,762,3,300,238,143,photoInk);
    const complete=/^\d{3}([A-Z]{2,3})(\d{2})$/.exec(t);
    const letters=complete?complete[1]:t.slice(3).replace(/[^A-Z]/g,'').slice(0,3);
    const region=complete?complete[2]:t.slice(3).replace(/[^0-9]/g,'').slice(0,2);
    plateGroup(ctx,letters,769,1257,letters.length===2&&complete?2:3,300,180,138,photoInk);
    plateGroup(ctx,region,1290,1642,2,300,239,145,photoInk);
  }
  return c;
}

async function renderPlate(text,key) {
  if(!plateValid(key,text)) throw new Error('Invalid registration');
  const cv=await plateCanvas(key,text);
  const blob=await new Promise(resolve=>cv.toBlob(resolve,'image/jpeg',.97));
  if(!blob) throw new Error('JPEG encoding failed');
  return blob;
}
