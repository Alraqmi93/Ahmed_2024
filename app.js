let lang=localStorage.getItem('language')||'ar', products=[],settings={},cart=JSON.parse(localStorage.getItem('cart')||'[]'),selectedCategories=new Set(),adminData=null,view='inventory',orderFilter='all',orderSearch='';
let activePhotoUpload=false, offersOnly=false;
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),t=(ar,en)=>lang==='ar'?ar:en,price=n=>(n/1000).toFixed(3)+' '+t('ر.ع.','OMR');
const seedNames=['My Arabic Alphabet','My Little Animal World','Bedtime Stories','My First Words','Think & Play','Silicone Stacking Rings'];
const pname=p=>lang==='en'?(p.name_en||seedNames[p.id-1]||p.name):p.name;
const productRoute=location.pathname.match(/^\/products\/([1-9][0-9]*)\/?$/);
let productPhotoIndex=0;
const productPhotos=p=>Array.isArray(p.images)&&p.images.length?p.images:p.image_url?[p.image_url]:[];
const ageRanges=['0–1','1–2','2–3','3–5','5–8'];
const productAges=p=>Array.isArray(p.ages)?p.ages:ageRanges.includes(p.age)?[p.age]:[];
const ageLabel=p=>productAges(p).length?productAges(p).join(' / ')+' '+t('سنوات','years'):t('العمر غير محدد','Age not specified');
const desc=p=>lang==='en'?(p.description_en||p.description||'Description coming soon.'):p.description;
function toast(s){$('#toast').textContent=s;$('#toast').style.display='block';setTimeout(()=>$('#toast').style.display='none',4000)}
async function api(path,data){
 const response=await fetch(path,{method:data?'POST':'GET',headers:data?{'Content-Type':'application/json'}:{},body:data?JSON.stringify(data):undefined});
 let result;
 try{result=await response.json()}
 catch{
  const message=response.status===401?t('انتهت الجلسة. سجّل الدخول مجدداً.','Your session expired. Sign in again.'):
   t('تعذر الاتصال بخدمة المتجر','The shop service returned an unexpected response')+' ('+response.status+').';
  throw Object.assign(new Error(message),{status:response.status});
 }
 if(!response.ok)throw Object.assign(new Error(result.error||'Request failed'),{status:response.status});
 return result;
}
function modal(html){$('#modal-content').innerHTML=html;if(!$('#modal').open)$('#modal').showModal()}
$('.close').onclick=()=>{if(!activePhotoUpload)$('#modal').close()};$('#modal').onclick=e=>{if(e.target===$('#modal')&&!activePhotoUpload)$('#modal').close()};
$('#modal').addEventListener('cancel',e=>{if(activePhotoUpload)e.preventDefault()});
const languageButton=$('#language');languageButton.onclick=()=>{lang=lang==='ar'?'en':'ar';localStorage.setItem('language',lang);$('#modal').close();translate();render();if(adminData)renderAdmin()};
const arOriginal=new Map();
const translations={'#clear-search':'Clear','#clear-filters':'Clear filters','.category-filter-help':'Categories: select more than one. Matches any selected category; age and search narrow the results.','.floating-tag':'Made for little discoveries ♡','.announcement':'✦ Delivery within Oman · See available options and fees at checkout ✦','nav a[data-nav="collection"]':'Shop collection','nav a[data-nav="ages"]':'Shop by age','#admin-open':'Manage shop','.hero-copy .eyebrow':'LITTLE CURIOSITIES. ENDLESS POSSIBILITIES.','.hero-copy h1':'Little stories,<br><em>big worlds.</em>','.hero-copy>p':'Arabic and English books and thoughtful play.<br>For growing imaginations and everyday discoveries.','.hero-copy .button':'Explore their world <span>→</span>','.hero-note':'✧ Little moments of learning. Memories that stay.','.benefits':'<span>✧ Chosen for every little stage</span><span>◉ Arabic & English books</span><span>♡ From our family to yours</span>','.age-section .eyebrow':'EVERY STAGE HAS A STORY','.age-section h2':'Find their next little discovery','.age-options':'<button data-age="0–1">First discoveries <b>Ages 0–1 ↗</b></button><button data-age="1–2">Little steps <b>Ages 1–2 ↗</b></button><button data-age="2–3">Growing curiosity <b>Ages 2–3 ↗</b></button><button data-age="3–5">Learn & play <b>Ages 3–5 ↗</b></button><button data-age="5–8">Little adventurers <b>Ages 5–8 ↗</b></button>','#collection .eyebrow':'SMALL THINGS. MEANINGFUL DISCOVERIES.','#collection h2':'Made for moments together','.filters .tabs':'<button class="active" data-category="all">All discoveries</button><button data-category="books">Books</button><button data-category="fabric-books">Fabric books</button><button data-category="board-books">Board books</button><button data-category="cards">Cards</button><button data-category="hardcover-books">Hardcover books</button><button data-category="english">English</button><button data-category="toys">Toys</button><button data-category="starting-school">Starting school</button><button data-category="new-baby">Welcoming a new baby</button><button data-category="potty-training">Potty training</button>','.demo-note':'Prices are in OMR. Choose home delivery or office pickup at checkout. Products marked unavailable cannot be ordered.','.story .eyebrow':'MORE THAN A BOOK OR A TOY','.story h2':'A little space for their big dreams.','.story p':'The best learning starts with curiosity, and time spent together.','.story a':'Start your story →','footer p':'Read. Play. Grow together.','footer>span':'Sultanate of Oman · OMR'};
function translate(){document.title=t('Little Marvels | lil.Marvels | حكاية صغيرة، عالم كبير','Little Marvels | lil.Marvels | Little stories, big worlds');document.documentElement.lang=lang;document.documentElement.dir=lang==='ar'?'rtl':'ltr';for(const [s,en] of Object.entries(translations)){const el=$(s);if(!arOriginal.has(s))arOriginal.set(s,el.innerHTML);el.innerHTML=lang==='en'?en:arOriginal.get(s)}$('#language').dataset.currentLanguage=lang;$('#language').setAttribute('aria-label',lang==='ar'?'Switch to English':'التبديل إلى العربية');$('#language').title=lang==='ar'?'Switch to English':'التبديل إلى العربية';$('#search').placeholder=t('ابحث عن حكاية أو لعبة…','Find a story or a toy…');$('#search').ariaLabel=t('البحث','Search');$('#age-filter').ariaLabel=t('العمر','Age');$('#age-filter option').textContent=t('كل الأعمار','All ages');$('#cart-open').innerHTML=t('حقيبة التسوّق','Shopping bag')+' <b id="cart-count">0</b>';bindFilters();updateCount()}
function bindFilters(){$$('[data-category]').forEach(b=>{const key=b.dataset.category,selected=key==='all'?selectedCategories.size===0&&!offersOnly:selectedCategories.has(key);b.classList.toggle('active',selected);b.setAttribute('aria-pressed',String(selected));b.onclick=()=>{if(key==='all'){selectedCategories.clear();offersOnly=false}else if(selectedCategories.has(key))selectedCategories.delete(key);else selectedCategories.add(key);render();bindFilters()}});$$('[data-age]').forEach(b=>b.onclick=()=>{$('#age-filter').value=b.dataset.age;render();$('#collection').scrollIntoView()})}
$('#search').oninput=render;
$('#age-filter').onchange=render;
$('#clear-search').onclick=()=>{
 const search=$('#search');
 search.value='';
 render();
 search.focus();
};
$('#clear-filters').onclick=()=>{
 selectedCategories.clear();
 offersOnly=false;
 $('#age-filter').value='all';
 bindFilters();
 render();
};
function updateCount(){localStorage.setItem('cart',JSON.stringify(cart));$('#cart-count').textContent=cart.reduce((n,l)=>n+l.quantity,0);renderQuickCart()}
const optionsFor=p=>p?.options||[];
const displayPrice=p=>optionsFor(p).length?Math.min(...optionsFor(p).map(o=>o.price??p.price)):p.price;
const omanDate=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Muscat',year:'numeric',month:'2-digit',day:'2-digit'});
const omanDateTime=new Intl.DateTimeFormat('sv-SE',{
 timeZone:'Asia/Muscat',year:'numeric',month:'2-digit',day:'2-digit',
 hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',
});
function omanTimestamp(value,dateOnly=false){
 if(!value)return '';
 // SQLite's CURRENT_TIMESTAMP omits the timezone and is stored in UTC.
 const input=value.replace(' ','T');
 const date=new Date(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?$/.test(input)?input+'Z':input);
 return Number.isFinite(date.getTime())?(dateOnly?omanDate:omanDateTime).format(date):'';
}
function offerPrice(product,regular){
 const offer=product.offer_price;
 return offer!=null&&offer<regular&&(!product.offer_until||product.offer_until>=omanDate.format(new Date()))?offer:null;
}
function hasProductOffer(product){
 const options=optionsFor(product);
 return options.length
  ? options.some(option=>offerPrice(product,option.price??product.price)!==null)
  : offerPrice(product,product.price)!==null;
}
function renderOfferFilter(hasOffers){
 let button=$('#offer-filter');
 if(!hasOffers){
  if(offersOnly){offersOnly=false;bindFilters()}
  button?.remove();
  return;
 }
 if(!button){
  button=document.createElement('button');
  button.id='offer-filter';
  button.type='button';
  button.onclick=()=>{
   offersOnly=!offersOnly;
   bindFilters();
   render();
  };
  $('.filters .tabs').append(button);
 }
 button.textContent=t('عرض','Offer');
 button.classList.toggle('active',offersOnly);
 button.setAttribute('aria-pressed',String(offersOnly));
}
function storefrontPrice(product,regular){
 const offer=offerPrice(product,regular);
 return offer===null?price(regular):`<span class="offer-pricing"><del>${price(regular)}</del> <bdi>${price(offer)}</bdi> <span class="offer-label">${t('عرض','Offer')}</span></span>`;
}
const giftCard={id:-1,name:'بطاقة هدية',name_en:'Gift card'};
// Keep decimal validation for typed amounts while stepping by one whole unit.
function amountControl(input){
 return `<span class="amount-control">${input}<span class="amount-arrows">
  <button type="button" data-unit="1" aria-label="${t('زيادة بمقدار واحد','Increase by one')}">▲</button>
  <button type="button" data-unit="-1" aria-label="${t('إنقاص بمقدار واحد','Decrease by one')}">▼</button>
 </span></span>`;
}
function changeAmount(input,delta){
 if(input.disabled||input.readOnly)return;
 const min=input.min===''?-Infinity:Number(input.min);
 const max=input.max===''?Infinity:Number(input.max);
 const value=input.valueAsNumber;
 const next=Number.isFinite(value)?Math.round(value*1000+delta*1000)/1000:delta;
 input.value=String(Math.min(max,Math.max(min,next)));
 for(const event of ['input','change'])input.dispatchEvent(new Event(event,{bubbles:true}));
}
document.addEventListener('click',event=>{
 const button=event.target.closest('.amount-control [data-unit]');
 if(button)changeAmount(button.closest('.amount-control').querySelector('input'),Number(button.dataset.unit));
});
document.addEventListener('keydown',event=>{
 if(!event.target.matches('.amount-control input')||!['ArrowUp','ArrowDown'].includes(event.key))return;
 event.preventDefault();
 changeAmount(event.target,event.key==='ArrowUp'?1:-1);
});
function giftFields(){
 return `<div class="gift-fields">
  <label>${t('رقم هاتف المستلم (مطلوب)','Recipient phone number (required)')}
   <input name="recipient" type="tel" dir="ltr" maxlength="30" autocomplete="off" required pattern=".*[0-9٠-٩۰-۹].*"></label>
  <label>${t('اسم المُرسل (اختياري)','Sender name (optional)')}
   <input name="sender" dir="auto" maxlength="80"></label>
  <label>${t('رسالة الإهداء (اختياري)','Gift message (optional)')}
   <textarea name="message" dir="auto" rows="2" maxlength="400"></textarea></label>
 </div>`;
}
function renderGiftCard(){
 const form=$('#gift-card');
 const previous=Object.fromEntries(new FormData(form));
 form.innerHTML=`
  <img src="/gift-card.png" alt="${pname(giftCard)}">
  <div><h3>${pname(giftCard)}</h3>
  <label>${t('اختر القيمة بالريال العُماني (الحد الأدنى ١٠)','Choose an amount in OMR (minimum 10)')}
  ${amountControl('<input name="amount" type="number" inputmode="decimal" dir="ltr" min="10" max="100000" step="0.001" required value="10">')}</label></div>
  <button type="submit">${t('أضف إلى الحقيبة','Add to bag')}</button>`;
 for(const [key,value] of Object.entries(previous))form.elements[key].value=value;
 form.onsubmit=event=>{
  event.preventDefault();
  modal(`<form id="gift-details">
   <h2>${pname(giftCard)}</h2>
   ${form.elements.amount.closest("label").outerHTML}
   ${giftFields()}
   <button type="submit">${t('تأكيد الإضافة إلى الحقيبة','Confirm and add to bag')}</button>
  </form>`);
  const details=$('#gift-details');
  details.elements.amount.value=form.elements.amount.value;
  details.elements.amount.focus();
  details.elements.amount.select();
  details.onsubmit=e=>{
   e.preventDefault();
   const option_id=String(Math.round(details.elements.amount.valueAsNumber*1000));
   const gift={};
   for(const field of ['sender','recipient','message'])gift[field]=details.elements[field].value.trim();
   const line=cart.find(row=>row.id===giftCard.id&&row.option_id===option_id&&
    Object.keys(gift).every(key=>row[key]===gift[key]));
   if(line?.quantity>=100)return toast(t('الحد الأقصى ١٠٠ بطاقة','Maximum 100 cards per amount'));
   if(line)line.quantity++;
   else cart.push({id:giftCard.id,quantity:1,option_id,...gift});
   $('#modal').close();
   form.reset();
   updateCount();
   toast(t('أُضيفت إلى الحقيبة ♡','Added to your bag ♡'));
  };
 };
}
function cartInfo(line){
 if(line.id===giftCard.id){
  const amount=Number(line.option_id);
  const valid=Number.isInteger(amount)&&amount>=10000&&amount<=100000000&&String(amount)===line.option_id;
  return {p:giftCard,valid,regular:amount,price:amount,stock:100};
 }
 const p=products.find(p=>p.id===line.id);if(!p)return {valid:false,price:0,stock:0};const option=optionsFor(p).find(o=>o.id===line.option_id);const valid=optionsFor(p).length?Boolean(option):!line.option_id;const regular=option?.price??p.price;return {p,option,valid,regular,price:offerPrice(p,regular)??regular,stock:option?.stock??p.stock,label:option?.label||''}}
function cleanCart(){const old=cart.length;cart=cart.filter(line=>cartInfo(line).valid);if(old!==cart.length)toast(t('بعض المنتجات أو الخيارات تغيرت؛ أضفها مجدداً','Some products or options changed; please select them again'));updateCount()}
function renderQuickCart(){
 const bar=$('#quick-cart');if(!bar)return;
 const visible=cart.length>0&&(products.length>0||cart.every(line=>line.id===giftCard.id))&&$('#admin').hidden;
 bar.hidden=!visible;document.body.classList.toggle('has-quick-cart',visible);if(!visible)return;
 const count=cart.reduce((sum,item)=>sum+item.quantity,0),total=cart.reduce((sum,item)=>sum+cartInfo(item).price*item.quantity,0);
 bar.innerHTML=`<div class="quick-cart-summary"><strong>${t('في حقيبتك: ','In your cart: ')}${count} ${t('قطعة','items')}</strong><span>${t('مجموع المنتجات','Product subtotal')}: ${price(total)}</span></div><button type="button" id="quick-view-cart">${t('عرض الحقيبة','View cart')}</button><button type="button" id="quick-checkout">${t('إتمام الطلب','Checkout')} ←</button>`;
 $('#quick-view-cart').onclick=showCart;$('#quick-checkout').onclick=checkout;
}
// Option IDs and filenames stay stable when the gallery or options are reordered.
const listingPhotos = {
 272: {"forest": ["0c0a0b247e284101a22ea59b.webp"], "baby-animals": ["399ab4343f81647dc8e31460.webp"], "seas": ["c107f55977bb3923a24dd530.webp"], "farm": ["8c54cb00f0e6768b17eed827.webp"]},
 286: {"farm": ["0373e948ebbbe465ca455eeb.webp"], "body": ["2f15dc4c4610fc887651bb9d.webp"]},
 351: {"dragon-81336": ["71a1a42797d4bf3e23ea8250.webp", "1343b9557ab6c0cc3113df5b.webp"], "dragon-81337": ["c02781dea1e3bc16ca987863.webp", "38d8da83c246a252c5c16e27.webp"], "dragon-81334": ["dfc259e53081aaca6f49d68a.webp", "90913139e96be843e83f113a.webp"], "dragon-81333": ["582faa2fa70042405ce239f1.webp", "702462851e321b4b8a5cd167.webp"], "dragon-81335": ["46a0fe1596dd6c4ab8e5f0a9.webp", "c93b1491decea5aef85668df.webp"], "dragon-81339": ["2316de6b961b25c0b2d01553.webp", "791f6504b481f233996ca80d.webp"], "dragon-81338": ["4a96920de7b52d1f6d25162d.webp", "8829dcd554f5c74e4839e9f3.webp"], "dragon-81332": ["9fd3e85ca88c45327adea5a1.webp", "fedcb098ad10e9764bcdd1d5.webp"]},
 365: {"panda": ["ca7bf8ce6b7d5ab045be5f3c.webp", "eef63d16823572fa17d63416.webp"], "rabbit": ["f82561ea8fd14321d276d9df.webp"], "cat": ["9389051852a91eaff92cd481.webp"], "kitten": ["15864e561f3b0f9e0ca27857.webp", "ae5e93fc4545c0a9624a4589.webp"]},
 444: {"numbers": ["36e822d946d60f439ad02977.webp", "9ea2c4530a35154fe91cbe08.webp"], "colors": ["1200dce9d230fa6258933d47.webp", "674cbe923517d7986c00959a.webp"], "alphabet": ["279dee76b4f8a3351a7329e7.webp", "89995822d80d2ea741c8e388.webp"]},
 462: {"bear": ["4984885d0431a01705d390d5.webp", "0c65aa761e18eed37781c786.webp"], "duck": ["9cae30cada520a1b0db35e54.webp", "df1deeb0d02296937b2f4f39.webp", "f4d2f5ca4d7f1f1e705ed071.webp", "2e58d45af49efb170ef0add2.webp"]},
 474: {"RD29-B": ["eb83c041d3b84e3625c25949.webp", "5376880d43a532f8a4e2e0fa.webp"], "RD29-A": ["a2e80160848c5f496a90cb37.webp", "719be427f08bce5ef843be3c.webp"], "RD29-D": ["4256ea392c8ee53141dfc078.webp", "075f2ab54c0b9a182c313db5.webp"], "RD29-C": ["42ea38244b485f3e61963097.webp", "4fbc581ce5e6c2bb8b6df084.webp"]},
 476: {"RD91-C": ["537d5223dcc53ffa1d015a1f.webp"], "RD91-B": ["25a949118eef363e1717cb43.webp"], "RD91-D": ["b75811ed85988a5f8cc36f0e.webp"], "RD91-A": ["5607596daea9680e7c432c20.webp"]},
 477: {"RD113-B": ["4ca7ee556b353326e1f3e6fc.webp", "d9213020ae6d11b908b93aaa.webp", "e190a33a03673467dcc40f82.webp"], "RD113-C": ["885e81f05f363523e1f6b2ce.webp", "6710e917472f6fd256ff6834.webp", "43b62c3de1cd771fe29d730c.webp"], "RD113-D": ["b559f91804675876b383d27a.webp", "6b6ef9bbcf2d5139c81b4e6b.webp", "93443e561f1f58de24c36f1d.webp"], "RD113-A": ["eb466ce64f33b764e6d86fab.webp", "b6080b902eefc606fbc13f4c.webp", "01048f647db7e627a65fc584.webp"]},
 490: {"777": ["04de3d9b8f8352edcd4c5d09.webp"], "TRC0068": ["c45a7be586a7143c08e1ada3.webp", "8a8bd27c9a337f1fb131e4c2.webp"], "TRC0065": ["241f8cae2508a9830631dcde.webp"], "TRC0057": ["7c4fdabfc28d4fb802a94267.webp", "6a63a43af544414391f698d6.webp"], "TRC0059": ["63f6c2689bb78273443b794b.webp", "582d1222d3d66f3ad2a857ef.webp"], "TRC0060": ["655a423828f3676cbd547bbe.webp", "ce34960cc2ab953b03b3eb80.webp"], "TRC0066": ["15875b0c4575890bb9b40c5a.webp", "e1c7953896a260e15abfa4e6.webp"], "TRC0062": ["f13b8b94072f6f31eb177730.webp", "a958fc3f5314ab4d270d79d3.webp"], "bfbd6fb1af084c3bae6bb34163b89f3e": ["04de3d9b8f8352edcd4c5d09.webp"], "35308d6469c14911b61e9da1d5184294": ["04de3d9b8f8352edcd4c5d09.webp"], "1a1f86893a794f2d95be461037275fa9": ["04de3d9b8f8352edcd4c5d09.webp"], "f4d13fc53deb4260a133cc25cffd1d66": ["04de3d9b8f8352edcd4c5d09.webp"]},
 493: {"RD142-B": ["304c087a8ea48514ec04e780.webp"], "RD142-D": ["9a1322f7c58467fc8b8ad99d.webp"], "RD142-C": ["dd6d7964a530af0d9ab1fb40.webp"], "RD142-A": ["eb2acee0da2329320d787e81.webp"]},
 502: {"RD98-B": ["bc37e15bf55989f48471caab.webp"], "RD98-A": ["29b2f00d87e3df8533af6294.webp"]},
 503: {"RD80-A": ["a4e961a2b0803c83330579cc.webp"], "RD80-B": ["88650b5554ef0977a2d3ee26.webp"]},
 508: {"81245": ["1a9cdbd15c441cfb8a059563.webp", "78456ac7d917be9a4dc22f29.webp"], "81247": ["24e2d11f9591c0c2977b8447.webp", "f24015ccef9f2f41e085d2de.webp"], "81246": ["6e3fef1ca223f5b935a72848.webp", "d15b7f09be8568b93373c9b9.webp"]},
 544: {"RD156-B": ["8fece41a056e349ea68c256b.webp", "0676b98a554ba34240e035fe.webp"], "RD156-A": ["a6c95223fb42e7b22e16e735.webp", "85187f5b1455262622a9a40d.webp"]},
 580: {"chef": ["d570895d2056e2cf423b444e.webp", "cf53e9b27573704b89afccd9.webp", "94c77181de95c40b4411fdae.webp", "8032c7995b3f029875dfe7b8.webp"], "nutrition": ["537c51606f9dc8a174043ce7.webp", "6590cc5d659e29d7a43055f6.webp", "e5912d37f1ab65a92c24b821.webp"], "fruit": ["03a51316cb6f31cebd56d145.webp", "6f9cce18e6a2b83e3058034d.webp", "9162c6aefe60ff0c52da85b9.webp", "ee347c116f1306ab36b051f4.webp"], "seeds": ["f01405f95a31ae94a1264523.webp", "87d5c053ad87f680bb7cf913.webp", "86540da4776afb93b55a61c0.webp", "7d0350985064336a3a2ad83c.webp"], "complete": ["5c8b56c392cdf2699f7603d4.webp", "352342ac9429ca17f3b2abdf.webp", "537c51606f9dc8a174043ce7.webp", "f01405f95a31ae94a1264523.webp", "03a51316cb6f31cebd56d145.webp", "d570895d2056e2cf423b444e.webp"]},
 588: {"c39a2fbcee2a4bd493ac07643d0e8a89": ["8deb0b1b6c1c7b9166d64387.webp"], "8b8c3fdd687043a0890be0db6930c48d": ["4bac78fe820facfa7e2d8733.webp", "3edad256a911fbc4f8ab48e4.webp"], "d40a8cd5222b411cbb44b11275900172": ["0cb3239d6e4fb9662385eb7f.webp"], "ff417588f79e45228cc700c874333846": ["8deb0b1b6c1c7b9166d64387.webp"]},
 603: {"finger-puppet-duck": ["085df20c4a81d3765ae735ba.webp"], "finger-puppet-rabbit": ["b61eeeda0479a36ba0adcfa5.webp"]},
};
function storefrontListings(product){
 const options=optionsFor(product);
 if(product.id===260||!options.length)return [product];
 const gallery=productPhotos(product);
 return options.map((option,index)=>{
  const files=listingPhotos[product.id]?.[option.id]||[];
  const images=files.map(file=>gallery.find(url=>url.endsWith('/'+file))).filter(Boolean);
  if(!images.length&&gallery.length===options.length)images.push(gallery[index]);
  const title=product.id===462?'أتعلم بحاسة اللمس':product.name;
  return {...product,listingOption:option.id,options:[],stock:option.stock,
   price:option.price??product.price,name:title+' — '+option.label,
   name_en:product.name_en?product.name_en+' — '+option.label:'',
   description:product.description.replace(/ اختر .*/,'').replace(' تتوفر عناوين السلسلة والمجموعة الكاملة ضمن خيارات المنتج.',''),
   images:images.length?images:gallery,image_url:images[0]||product.image_url};
 });
}
function listingUrl(p){
 return '/products/'+p.id+(p.listingOption?'?option='+encodeURIComponent(p.listingOption):'');
}
function render(){
 if(productRoute){renderProductPage();updateCount();return}
 renderGiftCard();
 const listings=products.flatMap(storefrontListings);
 const offers=new Set(listings.filter(hasProductOffer));
 renderOfferFilter(offers.size>0);
 const q=$('#search').value.trim().toLowerCase(),age=$('#age-filter').value;
 const list=listings.filter(p=>(!offersOnly||offers.has(p))&&(selectedCategories.size===0||productCategories(p).some(key=>selectedCategories.has(key)))&&(age==='all'||productAges(p).includes(age))&&(p.name+' '+pname(p)+' '+p.description+' '+productCategories(p).map(categoryLabel).join(' ')).toLowerCase().includes(q))
  .sort((a,b)=>Number(offers.has(b))-Number(offers.has(a)));
 $('#result-count').textContent=list.length+' '+t('اكتشافات صغيرة','little discoveries');$('#products').innerHTML=list.length?list.map(p=>`<article class="product-card"><a class="product-image" href="${esc(listingUrl(p))}" data-detail="${p.id}" aria-label="${esc(pname(p))}"><span class="badge">${esc(ageLabel(p))}</span>${p.image_url?`<img class="product-photo" src="${esc(p.image_url)}" alt="${esc(pname(p))}" loading="lazy">`:`<div class="mini-book"><strong>${esc(p.emoji)}</strong><small>${esc(pname(p))}</small></div>`}</a><div class="product-meta"><span>${categoryLabel(p.category)}</span><span>${esc(p.language)}</span></div><h3><a href="${esc(listingUrl(p))}">${esc(pname(p))}</a></h3>${p.stock?'':`<p class="stock-note">${t('غير متوفر حالياً','Currently unavailable')}</p>`}<div class="product-bottom"><strong>${optionsFor(p).length?t('من ','From '):''}${storefrontPrice(p,displayPrice(p))}${offers.has(p)&&offerPrice(p,displayPrice(p))===null?` <span class="offer-label">${t('عرض على خيارات محددة','Offer on select options')}</span>`:''}</strong><button class="add" data-add="${p.id}" data-option="${esc(p.listingOption||'')}" ${p.stock<1?'disabled':''} aria-label="${t('أضف إلى الحقيبة','Add to bag')}">${p.stock?'+':'–'}</button></div></article>`).join(''):`<p class="empty">${t('لم نجد منتجات مطابقة','No matching discoveries yet.')}</p>`;$$('[data-add]').forEach(b=>b.onclick=()=>add(+b.dataset.add,1,b.dataset.option||null));updateCount()}
function add(id,quantity=1,optionId=null){const p=products.find(p=>p.id===id);if(!p||!Number.isInteger(quantity)||quantity<1)return;if(optionsFor(p).length&&!optionId){detail(id);return}const option=optionsFor(p).find(o=>o.id===optionId);if(optionId&&!option)return;const line=cart.find(l=>l.id===id&&(l.option_id||null)===(optionId||null));if((line?.quantity||0)+quantity>Math.min(option?.stock??p.stock,100))return toast(t('الكمية المطلوبة تتجاوز المخزون المتوفر','The requested quantity exceeds available stock'));if(line)line.quantity+=quantity;else cart.push({id,quantity,...(optionId?{option_id:optionId}:{})});updateCount();toast(t('أُضيف إلى الحقيبة ♡','Added to your bag ♡'))}
function detail(id){location.href='/products/'+id}
function renderProductPage(){
 $('#shop').hidden=true;const area=$('#product-page');area.hidden=!$('#admin').hidden;
 $('nav a[data-nav="collection"]').href='/#collection';$('nav a[data-nav="ages"]').href='/#ages';
 const parent=products.find(p=>p.id===+productRoute[1]);
 const requested=new URLSearchParams(location.search).get('option');
 const variants=parent?storefrontListings(parent):[];
 const p=requested&&parent?.id!==260?variants.find(item=>item.listingOption===requested):variants[0];
 if(!p){area.innerHTML=`<h1>${t('المنتج غير متوفر','Product unavailable')}</h1><a class="button" href="/">${t('العودة للمتجر','Back to shop')}</a>`;return}
 const photos=productPhotos(p);productPhotoIndex=Math.min(productPhotoIndex,Math.max(0,photos.length-1));
 document.title=pname(p)+' | Little Marvels';
 area.innerHTML=`<a class="product-back" href="/#collection">${t('← العودة إلى المجموعة','← Back to collection')}</a><section class="product-layout"><div class="product-gallery"><div class="gallery-stage">${photos.length?`<img id="gallery-main" src="${esc(photos[productPhotoIndex])}" alt="${esc(pname(p))}" fetchpriority="high">`:`<span class="gallery-placeholder">${esc(p.emoji||'📚')}</span>`}</div><div class="gallery-nav"><button id="photo-prev" ${photos.length<2?'disabled':''} aria-label="${t('الصورة السابقة','Previous photo')}">←</button><span id="photo-position">${photos.length?productPhotoIndex+1:0} / ${photos.length}</span><button id="photo-next" ${photos.length<2?'disabled':''} aria-label="${t('الصورة التالية','Next photo')}">→</button></div><div class="gallery-thumbs">${photos.map((url,index)=>`<button type="button" data-photo="${index}" aria-label="${t('عرض الصورة','Show photo')} ${index+1}" aria-pressed="${index===productPhotoIndex}"><img src="${esc(url)}" alt="${esc(pname(p))} · ${index+1}" loading="lazy"></button>`).join('')}</div></div><div class="product-information"><span class="eyebrow">LITTLE MARVELS</span><h1>${esc(pname(p))}</h1><div class="product-chips"><span>${esc(ageLabel(p))}</span><span>${p.language==='English'?t('الإنجليزية','English'):t('العربية','Arabic')}</span></div><strong id="detail-price" class="product-page-price">${optionsFor(p).length?t('من ','From '):''}${storefrontPrice(p,displayPrice(p))}</strong><p id="detail-stock">${p.stock>0?t('متوفر: ','In stock: ')+p.stock:t('غير متوفر حالياً','Currently unavailable')}</p>${optionsFor(p).length?`<label class="customer-option-label">${t('اختر الخيار','Choose an option')}<select id="product-option" required><option value="">${t('اختر قبل الإضافة إلى الحقيبة','Choose before adding to cart')}</option>${optionsFor(p).map(o=>`<option value="${esc(o.id)}" ${o.stock?'':'disabled'}>${esc(o.label)} · ${price(offerPrice(p,o.price??p.price)??(o.price??p.price))}${o.stock?'':' · '+t('غير متوفر','Unavailable')}</option>`).join('')}</select></label>`:''}<div class="product-buy"><label>${t('الكمية','Quantity')}<input id="detail-quantity" type="number" min="1" max="${p.stock}" step="1" value="1" ${p.stock?'':'disabled'}></label><button id="product-add" class="button" ${p.stock?'':'disabled'}>${t('أضف إلى الحقيبة','Add to bag')}</button></div><p class="notice">${t('التوصيل عبر جيناكم — للمنزل أو مكتب التوصيل. يُؤكد المبلغ النهائي عبر واتساب قبل التحويل.','Delivery through Geenakum · جيناكم, to your home or a delivery office. The final amount is confirmed on WhatsApp before transferring.')}</p><h2>${t('وصف المنتج','Product description')}</h2><div class="full-description">${esc(desc(p))}</div></div></section>`;
 const showPhoto=index=>{if(!photos.length)return;productPhotoIndex=(index+photos.length)%photos.length;$('#gallery-main').src=photos[productPhotoIndex];$('#photo-position').textContent=(productPhotoIndex+1)+' / '+photos.length;$$('[data-photo]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.photo===productPhotoIndex)))};
 const optionSelect=$('#product-option');if(optionSelect){const choose=()=>{const option=optionsFor(p).find(o=>o.id===optionSelect.value);$('#product-add').disabled=!option||!option.stock;$('#detail-quantity').disabled=!option||!option.stock;$('#detail-quantity').max=Math.min(option?.stock||0,100);$('#detail-quantity').value=1;$('#detail-price').innerHTML=`${option?'':t('من ','From ')}${storefrontPrice(p,option?.price??displayPrice(p))}`;$('#detail-stock').textContent=option?t('متوفر: ','In stock: ')+option.stock:t('اختر الخيار لمعرفة المخزون','Choose an option to see its stock')};optionSelect.onchange=choose;choose()}
 $('#photo-prev').onclick=()=>showPhoto(productPhotoIndex-1);$('#photo-next').onclick=()=>showPhoto(productPhotoIndex+1);$$('[data-photo]').forEach(b=>b.onclick=()=>showPhoto(+b.dataset.photo));
 $('#product-add').onclick=()=>{const q=$('#detail-quantity');if(!q.checkValidity()){q.reportValidity();return}const option=$('#product-option');if(option&&!option.value){option.reportValidity();return}add(p.id,Number(q.value),p.listingOption||option?.value||null)};
}

$('#cart-open').onclick=showCart;
function showCart(){cleanCart();let total=0;modal(`<h2>${t('حقيبة الاكتشافات','Your discovery bag')}</h2>${cart.map((line,index)=>{const item=cartInfo(line);total+=line.quantity*item.price;return `<div class="cart-line"><div>${esc(pname(item.p))}${line.id===giftCard.id?giftFields():''}${item.label?`<small class="cart-option-label">${esc(item.label)}</small>`:''}<small> · ${storefrontPrice(item.p,item.regular)}</small></div><input aria-label="${t('الكمية','Quantity')}" type="number" min="1" max="${Math.min(item.stock,100)}" step="1" value="${line.quantity}" data-qty="${index}"><button data-remove="${index}">×</button></div>`}).join('')||`<p>${t('الحقيبة فارغة بعد','Your bag is waiting for a discovery.')}</p>`}${cart.length?`<h3>${t('المجموع','Total')}: ${price(total)}</h3><button id="checkout">${t('متابعة الطلب','Continue to order')}</button>`:''}`);$$('[data-remove]').forEach(b=>b.onclick=()=>{cart.splice(+b.dataset.remove,1);showCart()});$$('[data-qty]').forEach(input=>input.onchange=()=>{const line=cart[+input.dataset.qty],item=cartInfo(line);line.quantity=Math.min(item.stock,100,Math.max(1,parseInt(input.value)||1));if(!line.quantity)cart.splice(+input.dataset.qty,1);showCart()});$$('.cart-line').forEach((row,index)=>{
 const line=cart[index];
 row.querySelectorAll('.gift-fields [name]').forEach(input=>{
  input.value=line[input.name]||'';
  input.oninput=()=>{line[input.name]=input.value.trim();updateCount()};
 });
});
if($('#checkout'))$('#checkout').onclick=checkout}

function bankInfo(){
const row=(label,value)=>value?`<div class="payment-row"><span>${label}</span><div><bdi>${esc(value)}</bdi><button type="button" class="copy-payment" data-copy="${esc(value)}">${t('نسخ','Copy')}</button></div></div>`:'';
return `<div class="payment-options">${settings.transfer_phone?`<section class="phone-transfer"><span class="eyebrow">${t('الخيار الأول · سهل وسريع','FIRST OPTION · QUICK & EASY')}</span><h3>${t('التحويل برقم الهاتف','Transfer by phone number')}</h3><p>${t('اختر التحويل برقم الهاتف من تطبيق البنك، ثم أدخل الرقم التالي.','Choose transfer by phone number in your banking app, then enter this number.')}</p>${row(t('رقم الهاتف','Phone number'),settings.transfer_phone)}<p class="payment-recipient">${t('المستفيد','Recipient')}: <bdi>${esc(settings.bank_holder||'')}</bdi></p></section>`:''}${settings.bank_account||settings.bank_iban?`<details class="bank-transfer" ${settings.transfer_phone?'':'open'}><summary>${t('أو التحويل إلى الحساب البنكي','Or transfer to the bank account')}</summary><h3>${esc(settings.bank_name||'')}</h3>${row(t('اسم صاحب الحساب','Account holder'),settings.bank_holder)}${row(t('رقم الحساب','Account number'),settings.bank_account)}${row('IBAN',settings.bank_iban)}${row(t('رمز SWIFT','SWIFT code'),settings.bank_swift)}</details>`:''}<p class="payment-help">${t('تأكد من اسم المستفيد داخل تطبيق البنك قبل تأكيد التحويل.','Check the recipient name in your banking app before confirming the transfer.')}</p></div>`;
}
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;try{await navigator.clipboard.writeText(b.dataset.copy);toast(t('تم النسخ','Copied'))}catch{toast(t('يمكنك تحديد الرقم ونسخه يدوياً','Select the number to copy it manually'))}});

const whatsappTemplateKeys=['brand','order_id','customer','phone','items','totals','delivery','payment'];
function defaultWhatsappTemplate(language){
 return language==='ar'
  ? '*طلب {{order_id}} | {{brand}}*\n\nالاسم: {{customer}}\n{{phone}}\n\n*المنتجات المطلوبة — قائمة تجهيز الطلب*\n\n{{items}}\n\n*ملخص المبالغ*\n\n{{totals}}\n\n*بيانات التوصيل*\n\n{{delivery}}\n\n*بيانات الدفع*\n\n{{payment}}\n\nيرجى تأكيد المبلغ النهائي والتوصيل لتجهيز الطلب. سأحوّل المبلغ وأرسل إثبات التحويل هنا في واتساب. الطلب غير مدفوع حتى التحقق من استلام المبلغ.'
  : '*{{brand}} | Order {{order_id}}*\n\nName: {{customer}}\n{{phone}}\n\n*Ordered products — packing list*\n\n{{items}}\n\n*Order totals*\n\n{{totals}}\n\n*Delivery details*\n\n{{delivery}}\n\n*Payment details*\n\n{{payment}}\n\nPlease confirm delivery and the final amount so my order can be prepared. I will transfer and share evidence of payment here in WhatsApp. This order remains unpaid until receipt is verified.';
}
function removeOldDeliveryPromotion(template){
 return template.replace(/^[ \t]*\{\{\s*delivery_promotion\s*\}\}[ \t]*\r?\n(?:\r?\n)?/gm,'')
  .replace(/\{\{\s*delivery_promotion\s*\}\}/g,'')
  .replace('توصيل مجاني داخل سلطنة عُمان للطلبات التي تزيد عن ٥٠ ر.ع. تُؤكد رسوم التوصيل للطلبات الأخرى قبل الدفع.','')
  .replace('Free delivery within Oman on orders over OMR 50. Delivery charges for other orders are confirmed before payment.','')
  .trim();
}
function whatsappTemplateEditor(){
 return `<fieldset><legend>${t('رسالة الطلب على واتساب','WhatsApp order message')}</legend>
 <p>${t('استخدم الحقول أدناه لإدراج بيانات الطلب تلقائياً. اترك الرسالة فارغة لاستعادة النص الافتراضي.','Use the placeholders below to insert order details automatically. Clear a message to restore its default.')}</p>
 <p dir="ltr">${whatsappTemplateKeys.map(key=>`<code>{{${key}}}</code>`).join(' ')}</p>
 <label>${t('الرسالة العربية','Arabic message')}<textarea name="whatsapp_template_ar" dir="rtl" lang="ar" rows="12" maxlength="4000">${esc(removeOldDeliveryPromotion(settings.whatsapp_template_ar||'')||defaultWhatsappTemplate('ar'))}</textarea></label>
 <label>${t('الرسالة الإنجليزية','English message')}<textarea name="whatsapp_template_en" dir="ltr" lang="en" rows="12" maxlength="4000">${esc(removeOldDeliveryPromotion(settings.whatsapp_template_en||'')||defaultWhatsappTemplate('en'))}</textarea></label>
 </fieldset>`;
}
function wilayatName(wilayat){
 if(!wilayat)return '';
 for(const [, , names] of settings.governorates||[]){
  const match=names.find(([ar])=>ar===wilayat);
  if(match)return t(...match);
 }
 return wilayat;
}
function wilayatOptions(selected=''){
 return (settings.governorates||[]).map(([ar,en,names])=>`<optgroup label="${esc(t(ar,en))}">${names.map(([arabic,english])=>`<option value="${esc(arabic)}" ${arabic===selected?'selected':''}>${esc(t(arabic,english))}</option>`).join('')}</optgroup>`).join('');
}
function setDeliveryOptions(form,previous,allowLegacy=false){
 const select=form.elements.delivery_method;
 const wilayat=form.elements.wilayat.value;
 const fees=settings.wilayat_fees?.[wilayat]||(allowLegacy?settings.delivery_fees:{})||{};
 const methods=Object.keys(fees);
 const prompt=methods.length?t('اختر طريقة التوصيل','Choose delivery method'):t('اختر الولاية أولاً','Choose a wilayat first');
 select.innerHTML=`<option value="">${prompt}</option>`+methods.map(method=>{
  const label=method==='home'?t('توصيل إلى المنزل','Home delivery'):t('استلام من مكتب التوصيل','Delivery-office pickup');
  return `<option value="${method}">${label} · ${price(fees[method])}</option>`;
 }).join('');
 select.disabled=!methods.length;
 select.required=!!wilayat;
 select.value=methods.includes(previous)?previous:methods.length===1?methods[0]:'';
}
function whatsappOrderMessage(order,paymentSettings){
 const ltr=value=>lang==='ar'?'\u2066'+String(value)+'\u2069':String(value);
 const items=[];
 for(const [index,item] of (order.lines||[]).entries()){
  const name=(lang==='en'&&item.name_en&&item.name_en!==item.name?item.name_en+' / '+item.name:item.name)+(item.option_label?' — '+item.option_label:'');
  items.push([
   ltr((index+1)+'.')+' '+name+(item.product_id?' '+ltr('[#'+item.product_id+']'):''),
   t('الكمية','Quantity')+': '+item.quantity,
   t('سعر الوحدة','Unit price')+': '+price(item.price),
   t('إجمالي الصنف','Line total')+': '+price(item.price*item.quantity),
  ].join('\n'));
 }
 const totals=[t('إجمالي عدد القطع','Total units')+': '+(order.lines||[]).reduce((sum,item)=>sum+item.quantity,0),'',
  t('مجموع المنتجات قبل الخصم','Product subtotal before discount')+': '+price(order.subtotal??order.total),
  ...(order.discount?[t('رمز الخصم','Promo code')+': '+ltr(order.promo_code),t('الخصم','Discount')+': '+price(order.discount).replace(/^\S+/,amount=>ltr('−'+amount)),'']:[]),
  t('مجموع المنتجات بعد الخصم','Product total after discount')+': '+price(order.total),
  t('رسوم التوصيل','Delivery fee')+': '+price(order.delivery_fee),'',
  '*'+t('الإجمالي شامل التوصيل','Total including delivery')+': '+price(order.total_due)+'*'];
 const delivery=[
  '*'+t('التوصيل داخل سلطنة عُمان فقط.','Delivery is available only within Oman.')+'*',
  '*'+t('التوصيل عبر جيناكم','Delivery through Geenakum · جيناكم')+'*',
  order.delivery_method==='office'?t('أرغب بالاستلام من مكتب التوصيل.','I would like delivery-office pickup.'):order.delivery_method==='home'?t('أرغب بالتوصيل إلى المنزل.','I would like home delivery.'):t('لم تُحدد طريقة التوصيل بعد.','Delivery preference not specified.'),
  ...(order.wilayat?[t('الولاية','Wilayat')+': '+wilayatName(order.wilayat)]:[]),
  ...(order.address?[t('العنوان / المكتب المفضل','Address / preferred office')+': '+order.address]:[])];
 const payment=[];
 if(paymentSettings.transfer_phone)payment.push(t('التحويل برقم الهاتف — الخيار الأول','Transfer by phone number — first option')+': '+ltr(paymentSettings.transfer_phone));
 for(const [key,label] of [['bank_name',t('البنك','Bank')],['bank_holder',t('المستفيد','Account holder')],['bank_account',t('رقم الحساب','Account number')],['bank_iban',ltr('IBAN')],['bank_swift',ltr('SWIFT')]]){
  const value=paymentSettings[key];
  if(value)payment.push(label+': '+(['bank_account','bank_iban','bank_swift'].includes(key)?ltr(value):value));
 }
 const fields={
  brand:ltr('Little Marvels'),order_id:ltr('#'+order.id),customer:order.customer,
  phone:order.phone?t('رقم الهاتف','Phone')+': '+ltr(order.phone):'',
  items:items.join('\n\n'),totals:totals.join('\n'),delivery:delivery.join('\n'),
  payment:payment.join('\n'),
 };
 const template=removeOldDeliveryPromotion(paymentSettings['whatsapp_template_'+lang]||'')||defaultWhatsappTemplate(lang);
 const message=template
  .replace(/^[ \t]*(\{\{[ \t]*(?:items|totals|delivery|payment)[ \t]*\}\})[ \t]*$/gm,'\n$1\n')
  .replace(/\{\{\s*([a-z_]+)\s*\}\}/g,(token,key)=>Object.hasOwn(fields,key)?fields[key]:token)
  .replace(/(?:\r?\n[ \t]*){3,}/g,'\n\n').trim();
 // Anchor every Arabic paragraph in RTL, including headings and address lines
 // that start with English text. The final mark anchors trailing punctuation.
 return message.split(/\r?\n/).map(line=>lang==='ar'&&line.trim()?'\u200f'+line+'\u200f':line).join('\n');
}
function whatsappPaymentUrl(message,paymentSettings){
 const number=String(paymentSettings.whatsapp_number||'').replace(/[^0-9]/g,'');
 return /^[1-9][0-9]{7,14}$/.test(number)?'https://wa.me/'+number+'?text='+encodeURIComponent(message):'';
}

function checkout(){
 cleanCart();if(!cart.length){showCart();return}
 if(cart.some(row=>row.id===giftCard.id&&!/[0-9٠-٩۰-۹]/.test(row.recipient||''))){
  showCart();
  $('.cart-line [name=recipient]:invalid')?.reportValidity();
  return;
 }
 if(!whatsappPaymentUrl('',settings))return modal(`<h2>${t('واتساب غير متاح حالياً','WhatsApp checkout is unavailable')}</h2><p>${t('يرجى المحاولة لاحقاً.','Please try again later.')}</p>`);
 if(!settings.transfer_phone&&!settings.bank_account&&!settings.bank_iban)return modal(`<h2>${t('الطلبات قريباً','Orders opening soon')}</h2><p>${t('يحتاج المتجر إلى إضافة بيانات التحويل قبل استقبال الطلبات.','The shop needs to configure transfer details before accepting orders.')}</p>`);
 modal(`<h2>${t('إتمام طلبك','Place your order')}</h2><p class="notice">${t('احفظ الطلب، ثم تابع إلى واتساب لإرسال الرسالة الجاهزة إلى المتجر. انتظر تأكيد المبلغ قبل التحويل.','Save your order, then continue to WhatsApp to send the prepared message. Wait for the shop to confirm the amount before transferring.')}</p><form id="checkout-form"><fieldset class="promo-checkout"><legend>${t('رمز خصم (اختياري)','Promo code (optional)')}</legend><label>${t('رمز الخصم','Promo code')}<input name="promo_code" maxlength="32" autocomplete="off" autocapitalize="characters" dir="ltr"></label><button type="button" id="apply-promo">${t('تطبيق الرمز','Apply code')}</button><div id="promo-status" role="status" aria-live="polite"></div></fieldset><label>${t('الاسم','Full name')}<input name="customer" required maxlength="150" autocomplete="name"></label><label>${t('رقم الهاتف','Phone number')}<input name="phone" type="tel" required maxlength="30" autocomplete="tel"></label><p class="notice">${t('نوصل طلباتكم داخل سلطنة عُمان فقط عبر جيناكم (Geenakum). اختر التوصيل للمنزل أو الاستلام من مكتب التوصيل. تظهر خيارات التوصيل ورسومها بعد اختيار الولاية.','We deliver only within Oman through Geenakum · جيناكم. Choose home delivery or delivery-office pickup. Available delivery methods and fees depend on your wilayat.')}</p><label>${t('الولاية','Wilayat')}<select name="wilayat" required><option value="">${t('اختر الولاية','Choose a wilayat')}</option>${wilayatOptions()}</select></label><label>${t('طريقة التوصيل','Delivery preference')}<select name="delivery_method" required disabled><option value="">${t('اختر الولاية أولاً','Choose a wilayat first')}</option></select></label><label><span id="delivery-address-label">${t('العنوان أو الولاية ومكتب التوصيل المفضل','Address or city and preferred delivery office')}</span><textarea name="address" required maxlength="1000" autocomplete="street-address"></textarea></label><div id="checkout-total" aria-live="polite"></div><button type="submit">${t('حفظ الطلب والمتابعة','Save order and continue')}</button></form>`);
 const subtotal=cart.reduce((sum,item)=>sum+cartInfo(item).price*item.quantity,0),form=$('#checkout-form');
 let quote;
 const showQuote=q=>{
  quote=q;
  const fee=settings.wilayat_fees?.[form.elements.wilayat.value]?.[form.elements.delivery_method.value];
  $('#checkout-total').innerHTML=discountSummary({...q,delivery_fee:fee,total_due:q.total+(fee??0)});
 };
 showQuote({subtotal,total:subtotal,discount:0});
 form.elements.promo_code.oninput=()=>{$('#promo-status').textContent='';showQuote({subtotal,total:subtotal,discount:0})};
 $('#apply-promo').onclick=async()=>{const button=$('#apply-promo'),code=form.elements.promo_code.value.trim();button.disabled=true;try{const q=await api('/api/promos/quote',{items:cart,promo_code:code});if(form.elements.promo_code.value.trim()!==code)return;form.elements.promo_code.value=q.promo_code;showQuote(q);$('#promo-status').textContent=q.promo_code?t('تم تطبيق الخصم','Discount applied'):t('بدون رمز خصم','No promo code applied')}catch(error){$('#promo-status').textContent=error.message;showQuote({subtotal,total:subtotal,discount:0})}finally{button.disabled=false}};
 const deliveryMethod=form.elements.delivery_method;
 const updateDelivery=()=>{
  const label=$('#delivery-address-label');
  const officePickup=deliveryMethod.value==='office';
  label.textContent=officePickup?t('مكتب جيناكم المفضل للاستلام (اختياري)','Preferred Geenakum pickup office (optional)'):t('العنوان (المنطقة ورقم المنزل)','Address (area and house number)');
  form.elements.address.required=!officePickup;
  showQuote(quote);
 };
 deliveryMethod.onchange=updateDelivery;
 form.elements.wilayat.onchange=()=>{
  setDeliveryOptions(form,deliveryMethod.value);
  updateDelivery();
 };
 form.onsubmit=async event=>{
  event.preventDefault();
  const button=form.querySelector('button[type=submit]');
  if(button.disabled)return;
  button.disabled=true;
  let order;
  try{
   order=await api('/api/orders',{...Object.fromEntries(new FormData(form)),items:cart,via_whatsapp:true});
  }catch(error){
   toast(error.message);
   button.disabled=false;
   return;
  }
  cart=[];
  updateCount();
  settings={...settings,...order.payment_settings};
  const url=whatsappPaymentUrl(whatsappOrderMessage(order,settings),settings);
  modal(`<h2>${t('تم تسجيل طلبك','Order recorded')} #${order.id}</h2>${discountSummary(order)}
   <p>${t('تابع إلى واتساب، ثم اضغط إرسال لمشاركة الطلب مع المتجر.','Continue to WhatsApp, then tap Send to share your order with the shop.')}</p>
   <a id="continue-whatsapp" class="button" href="${esc(url)}">${t('متابعة إلى واتساب','Continue to WhatsApp')} ↗</a>`);
  const whatsappLink=$('#continue-whatsapp');
  whatsappLink.onclick=()=>{
   fetch('/api/orders/whatsapp',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id:order.id,token:order.payment_token}),keepalive:true}).catch(()=>{});
  };
  whatsappLink.focus();
 };
}

$('#admin-open').onclick=async()=>{try{await loadAdmin();openAdmin()}catch{login()}};
function login(){
 modal(`<h2>${t('تسجيل دخول الإدارة','Shop management')}</h2><form id="login-form"><label>${t('كلمة المرور','Password')}<input id="admin-password" name="password" type="password" required autocomplete="current-password" aria-describedby="login-error"></label><label class="password-toggle"><input id="show-admin-password" type="checkbox" aria-controls="admin-password"><span>${t('إظهار كلمة المرور','Show password')}</span></label><p id="login-error" class="login-error" role="alert" hidden></p><button type="submit">${t('دخول','Sign in')}</button></form><button type="button" id="forgot-password" class="recovery-link">${t('نسيت كلمة المرور؟','Forgot password?')}</button>`);
 const form=$('#login-form'),password=form.elements.password,errorNote=$('#login-error'),button=form.querySelector('button[type=submit]'),forgot=$('#forgot-password');
 $('#show-admin-password').onchange=e=>{password.type=e.target.checked?'text':'password'};
 forgot.onclick=passwordRecovery;
 password.oninput=()=>{errorNote.hidden=true;errorNote.textContent='';password.removeAttribute('aria-invalid')};
 form.onsubmit=async e=>{
  e.preventDefault();button.disabled=true;forgot.disabled=true;errorNote.hidden=true;password.removeAttribute('aria-invalid');let authenticated=false;
  try{await api('/api/login',Object.fromEntries(new FormData(form)));authenticated=true;await loadAdmin();$('#modal').close();openAdmin()}
  catch(error){
   const wrongPassword=!authenticated&&error.status===401;
   errorNote.textContent=wrongPassword?t('كلمة المرور غير صحيحة. حاول مرة أخرى.','Password is incorrect. Please try again.'):error.status===429?t('محاولات كثيرة. انتظر خمس دقائق ثم حاول مجدداً.','Too many attempts. Please wait five minutes and try again.'):authenticated?t('تم تسجيل الدخول، لكن تعذّر تحميل الإدارة. حاول مجدداً.','Signed in, but management could not load. Please try again.'):t('تعذّر تسجيل الدخول. تحقق من الاتصال وحاول مجدداً.','Unable to sign in. Check your connection and try again.');
   errorNote.hidden=false;if(wrongPassword){password.setAttribute('aria-invalid','true');password.focus();password.select()}
  }finally{button.disabled=false;forgot.disabled=false}
 };
}

function passwordRecovery(){
 modal(`<h2>${t('استعادة دخول الإدارة','Recover admin access')}</h2><p>${t('لمالك المتجر: يمكنك تعيين كلمة مرور جديدة من حساب الاستضافة الخاص بك. لم تُفعّل خدمة إرسال روابط الاستعادة بالبريد الإلكتروني بعد.','For the store owner: set a new password through your hosting account. Email reset links have not been configured yet.')}</p><div class="recovery-contacts"><strong>${t('بريد التواصل لاستعادة الدخول','Recovery contact emails')}</strong><a href="mailto:ahmedalraqmi1993@gmail.com" dir="ltr">ahmedalraqmi1993@gmail.com</a><a href="mailto:ahmedalraqmi93@gmail.com" dir="ltr">ahmedalraqmi93@gmail.com</a><small>${t('هذه روابط للتواصل، ولا ترسل رسائل استعادة تلقائية.','These are contact links; they do not send automated password-reset emails.')}</small></div><ol class="recovery-steps"><li>${t('افتح لوحة Render وسجّل الدخول بحسابك.','Open the Render dashboard and sign in to your account.')}</li><li>${t('اختر خدمة lil-marvels ثم Environment.','Select the lil-marvels service, then Environment.')}</li><li>${t('عدّل ADMIN_PASSWORD وأدخل كلمة مرور جديدة قوية.','Edit ADMIN_PASSWORD and enter a strong new password.')}</li><li>${t('احفظ التغييرات وانتظر إعادة تشغيل الخدمة وظهور الحالة Live.','Save your changes and wait for the service to restart and show Live.')}</li><li>${t('ارجع إلى المتجر وسجّل الدخول بكلمة المرور الجديدة.','Return to the shop and sign in with your new password.')}</li></ol><p class="notice">${t('لا تشارك كلمة المرور في واتساب أو في المحادثات. تغييرها لا يحذف المنتجات أو الطلبات.','Keep your password private. Changing it does not delete products or orders.')}</p><a class="button" href="https://dashboard.render.com/" target="_blank" rel="noopener noreferrer">${t('فتح لوحة Render','Open Render dashboard')} ↗</a><button type="button" id="back-to-login" class="recovery-link">${t('العودة لتسجيل الدخول','Back to sign in')}</button>`);
 $('#back-to-login').onclick=login;
}
async function loadAdmin(){adminData=await api('/api/admin')}
function openAdmin(){$('#shop').hidden=true;$('#product-page').hidden=true;$('#admin').hidden=false;renderQuickCart();renderAdmin();scrollTo(0,0)}
$('#logout').onclick=async()=>{await api('/api/logout',{});adminData=null;statsPeriod='all';statsDate=omanToday();statsRequest++;$('#shop').hidden=Boolean(productRoute);$('#product-page').hidden=!productRoute;$('#admin').hidden=true;if(productRoute)renderProductPage();renderQuickCart()};
$$('[data-view]').forEach(b=>b.onclick=()=>{view=b.dataset.view;renderAdmin()});
const bankTab=document.createElement('button');bankTab.dataset.view='settings';$('.admin-tabs').append(bankTab);bankTab.onclick=()=>{view='settings';renderAdmin()};
const labelTab=document.createElement('button');labelTab.dataset.view='shipping-label-settings';$('.admin-tabs').append(labelTab);labelTab.onclick=()=>{view='shipping-label-settings';renderAdmin()};
const statuses=()=>({new:t('غير مدفوع','Unpaid'),confirmed:t('تم التأكيد · غير مدفوع','Confirmed · unpaid'),paid:t('تم التحقق من التحويل','Transfer verified'),completed:t('تم الدفع والمعالجة','Paid & processed'),cancelled:t('ملغي','Cancelled')});
let statsPeriod='all',statsRequest=0;
const omanToday=()=>omanDate.format(new Date());
let statsDate=omanToday();
async function renderStatistics(){
 const ticket=++statsRequest;
 const periods=[['all',t('تراكمي — كل الفترات','Cumulative — all time')],['day',t('يومي','Daily')],['week',t('أسبوعي','Weekly')],['month',t('شهري','Monthly')],['year',t('سنوي','Yearly')]];
 const inputType=statsPeriod==='month'?'month':statsPeriod==='year'?'number':'date';
 const value=statsPeriod==='month'?statsDate.slice(0,7):statsPeriod==='year'?statsDate.slice(0,4):statsDate;
 $('#stats-controls').innerHTML=`<div class="stats-heading"><h2>${t('إحصائيات المبيعات والتكاليف','Sales & cost statistics')}</h2><span>${t('توقيت سلطنة عُمان · الأسبوع من الأحد إلى السبت','Oman time · weeks run Sunday–Saturday')}</span></div><div class="stats-filters"><label>${t('الفترة','Period')}<select id="stats-period">${periods.map(([key,label])=>`<option value="${key}" ${key===statsPeriod?'selected':''}>${label}</option>`).join('')}</select></label>${statsPeriod==='all'?'':`<label>${statsPeriod==='week'?t('اختر أي يوم في الأسبوع المطلوب','Choose any day in the desired week'):t('التاريخ','Date')}<input id="stats-date" type="${inputType}" value="${esc(value)}" ${inputType==='number'?'min="1900" max="9998" step="1"':''}></label>`}<button id="stats-refresh">${t('تحديث الإحصائيات','Refresh statistics')}</button></div>`;
 $('#stats-period').onchange=e=>{statsPeriod=e.target.value;renderStatistics()};
 if($('#stats-date'))$('#stats-date').onchange=e=>{if(!e.target.value||!e.target.validity.valid)return;statsDate=statsPeriod==='month'?e.target.value+'-01':statsPeriod==='year'?e.target.value+'-01-01':e.target.value;renderStatistics()};
 $('#stats-refresh').onclick=renderStatistics;
 $('#metrics').setAttribute('aria-busy','true');$('#metrics').innerHTML=`<p>${t('جارٍ تحميل الإحصائيات…','Loading statistics…')}</p>`;
 try{
 const data=await api('/api/admin/stats?'+new URLSearchParams({period:statsPeriod,...(statsPeriod==='all'?{}:{date:value})}));
 if(ticket!==statsRequest||!adminData)return;
 const cards=[['sales',t('مبيعات مكتملة','Completed sales'),price(data.sales)],['product_cost',t('تكلفة المنتجات المباعة (المعروفة)','Cost of sold products (known)'),price(data.product_cost)],['gross_profit',t('الربح الإجمالي (بتكلفة معروفة)','Gross profit (known costs)'),price(data.gross_profit)],['additional_costs',t('مصاريف إضافية مسجلة','Recorded additional costs'),price(data.additional_costs)],['additional_income',t('دخل إضافي','Extra income'),price(data.additional_income)],['net_profit',t('صافي الربح (بالتكاليف المسجلة)','Net profit (recorded costs)'),price(data.net_profit)],['delivery_collected',t('رسوم التوصيل المحصّلة','Delivery fees collected'),price(data.delivery_collected)],['completed_orders',t('عدد الطلبات المكتملة','Completed orders'),data.completed_orders],['supplier_purchases',t('مشتريات الموردين المستلمة','Received supplier purchases'),price(data.supplier_purchases)],['unknown_cost_orders',t('طلبات بتكلفة غير معروفة','Orders with unknown cost'),data.unknown_cost_orders]];
 $('#metrics').innerHTML=cards.map(([key,label,amount])=>`<div data-stat="${key}">${label}<strong>${amount}</strong></div>`).join('');
 if(view==='expenses')drawExpenses(data);if(view==='analysis')loadSalesInsights(ticket);
 const periodLabel=data.period==='all'?t('إجمالي تراكمي لكل الفترات. ','Cumulative totals across all dates. '):data.start_date+' → '+data.end_date+' · ';
 const timing=t('تُحسب مبيعات المنتجات بتاريخ إكمال الطلب، ورسوم التوصيل بتاريخ تأكيد الدفع، والمشتريات بتاريخ الاستلام.','Product sales use the completion date, delivery fees use the payment verification date, and purchases use the receipt date.');
 const profit=t('صافي الربح = الربح الإجمالي + الدخل الإضافي − المصاريف المسجلة. رسوم التوصيل المحصّلة تُعرض منفصلة عن الربح.','Net profit = gross profit + recorded extra income − recorded expenses. Delivery fees collected are shown separately from profit.');
 const legacy=data.legacy_order_dates||data.legacy_purchase_dates||data.legacy_delivery_dates
  ?t(' تستخدم السجلات القديمة أقرب تاريخ متاح عند غياب تاريخ الإكمال أو الاستلام أو تأكيد الدفع.',' Older records use the nearest recorded date when completion, receipt, or payment verification dates are missing.'):'';
 $('#stats-note').textContent=periodLabel+timing+' '+profit+legacy;
 }catch(e){if(ticket===statsRequest){$('#metrics').innerHTML=`<p class="notice">${esc(e.message)}</p>`;$('#stats-note').textContent=''}}
 finally{if(ticket===statsRequest)$('#metrics').removeAttribute('aria-busy')}
}
let seasonYear='all',seasonProduct='all',insightsRequest=0,insightsData=null;
const monthName=(number,short=false)=>new Intl.DateTimeFormat(lang==='ar'?'ar-OM':'en-GB',{month:short?'short':'long',timeZone:'UTC'}).format(new Date(Date.UTC(2000,number-1,1)));
function insightName(row){const p=adminData.products.find(p=>p.id===row.product_id);return p?pname(p):row.name}
async function loadSalesInsights(ticket=statsRequest){
 if(view!=='analysis'||!$('#sales-insights'))return;const request=++insightsRequest;$('#sales-insights').innerHTML=`<p>${t('جارٍ تحليل المبيعات…','Loading sales analysis…')}</p>`;
 const date=statsPeriod==='month'?statsDate.slice(0,7):statsPeriod==='year'?statsDate.slice(0,4):statsDate;
 try{const data=await api('/api/admin/insights?'+new URLSearchParams({period:statsPeriod,year:seasonYear,...(statsPeriod==='all'?{}:{date})}));if(request!==insightsRequest||ticket!==statsRequest||view!=='analysis'||!adminData)return;insightsData=data;drawSalesInsights()}
 catch(error){if(request===insightsRequest&&view==='analysis')$('#sales-insights').innerHTML=`<p class="notice">${esc(error.message)}</p>`}
}
function drawSalesInsights(){
 if(!insightsData||view!=='analysis')return;const data=insightsData,products=data.seasonal_products;
 if(seasonProduct!=='all'&&!products.some(p=>String(p.product_id)===seasonProduct))seasonProduct='all';
 const selected=products.find(p=>String(p.product_id)===seasonProduct),months=selected?selected.months:data.monthly_totals,total=months.reduce((a,b)=>a+b,0),peak=Math.max(...months),peaks=months.map((n,i)=>n===peak&&n>0?i+1:null).filter(Boolean);
 const years=[...new Set([...data.years_available,...(seasonYear==='all'?[]:[seasonYear])])].sort((a,b)=>b-a);
 const peakText=total?t('أعلى الأشهر في السجلات: ','Peak recorded month(s): ')+peaks.map(n=>monthName(n)).join('، ')+' · '+peak+' '+t('قطعة في كل شهر ذروة','units in each peak month')+' ('+(100*peak/total).toFixed(1)+'% '+t('من الإجمالي لكل شهر','of total per month')+')':t('لا توجد مبيعات مكتملة لتحليلها بعد.','No completed sales to analyse yet.');
 $('#sales-insights').innerHTML=`<h2>${t('الأكثر مبيعاً','Best sellers')}</h2><p class="inventory-note">${t('حسب عدد القطع المباعة في الفترة المحددة أعلاه. تُجمع خيارات المنتج معاً، ولا تُحتسب الطلبات الملغية أو غير المكتملة.','Ranked by units sold in the period selected above. Product options are combined; cancelled and incomplete orders are excluded.')}</p>${data.bestsellers.length?`<div class="table-wrap"><table id="bestsellers-table"><thead><tr>${['#',t('المنتج','Product'),t('القطع المباعة','Units sold'),t('المبيعات','Sales'),t('عدد الطلبات','Orders')].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${data.bestsellers.map((row,index)=>{const product=adminData.products.find(p=>p.id===row.product_id);return `<tr><td>${index+1}</td><td><div class="inventory-product">${product?.image_url?`<img class="inventory-thumb" src="${esc(product.image_url)}" alt="${esc(insightName(row))}" loading="lazy">`:''}<div>${esc(insightName(row))}${product&&!product.active?`<small>${t('منتج مخفي','Hidden item')}</small>`:''}</div></div></td><td>${row.units}</td><td>${price(row.revenue)}</td><td>${row.orders}</td></tr>`}).join('')}</tbody></table></div>`:`<p class="empty">${t('لا توجد مبيعات مكتملة في هذه الفترة','No completed sales in this period.')}</p>`}<h2>${t('الأنماط الشهرية والموسمية','Monthly & seasonal patterns')}</h2><p class="notice">${t('هذه أنماط من المبيعات المسجلة، وليست توقعات. لا تكفي المبيعات القليلة أو تاريخ شهر واحد لإثبات موسمية الطلب. الأشهر بلا مبيعات مسجلة تظهر صفراً، وقد يكون السبب نفاد المخزون.','These are observed sales patterns, not forecasts. A few sales or one month of history cannot establish seasonality. Months without recorded sales show zero, which may also reflect unavailable stock.')}</p><div class="season-filters"><label>${t('سنة التحليل (مستقلة عن فلتر المبيعات)','History year (separate from sales filter)')}<select id="season-year"><option value="all">${t('كل السنوات المسجلة','All recorded years')}</option>${years.map(year=>`<option value="${year}" ${seasonYear===year?'selected':''}>${year}</option>`).join('')}</select></label><label>${t('المنتج','Product')}<select id="season-product"><option value="all">${t('جميع المنتجات','All products')}</option>${[...products].sort((a,b)=>insightName(a).localeCompare(insightName(b),lang==='ar'?'ar':'en')).map(p=>`<option value="${p.product_id}" ${seasonProduct===String(p.product_id)?'selected':''}>${esc(insightName(p))}</option>`).join('')}</select></label></div><p id="season-peak">${esc(peakText)}</p>${selected?`<p>${selected.units} ${t('قطعة مسجلة عبر','recorded units across')} ${selected.observed_month_count} ${t('أشهر فعلية','observed calendar months')} · ${selected.years.length} ${t('سنوات','years')}${selected.limited_history?' · '+t('تاريخ محدود — لا يؤكد موسمية متكررة','Limited history — recurring seasonality not established'):''}</p>`:''}<div class="month-chart-scroll"><div class="month-chart" role="img" aria-label="${esc(t('القطع المباعة حسب الشهر: ','Units sold by month: ')+months.map((n,i)=>monthName(i+1)+' '+n).join('، '))}">${months.map((n,i)=>`<div class="month-column" title="${esc(monthName(i+1))}: ${n}"><span>${n}</span><div class="month-bar ${n===peak&&n>0?'month-peak':''}" style="height:${peak?Math.max(3,Math.round(120*n/peak)):3}px"></div><small>${esc(monthName(i+1,true))}</small></div>`).join('')}</div></div><p class="inventory-note">${t('القياس بعدد القطع، بتوقيت عُمان. تُستخدم تواريخ إكمال الطلبات، وتاريخ الإنشاء للسجلات القديمة بلا تاريخ إكمال.','Measured in units, using Oman time. Completion dates are used; older records without a completion date use their creation date.')}</p>${products.length?`<div class="table-wrap"><table id="seasonal-table"><thead><tr>${[t('المنتج','Product'),t('ذروة المبيعات المسجلة','Recorded peak month(s)'),t('نسبة كل شهر ذروة','Share per peak month'),t('إجمالي القطع','Total units'),''].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${products.slice(0,10).map(p=>`<tr><td>${esc(insightName(p))}${p.limited_history?`<small>${t('تاريخ محدود','Limited history')}</small>`:''}</td><td>${p.peak_months.map(n=>monthName(n)).join('، ')}</td><td>${p.peak_share}%</td><td>${p.units}</td><td><button data-explore-season="${p.product_id}">${t('عرض الأشهر','View months')}</button></td></tr>`).join('')}</tbody></table></div>`:''}`;
 $('#season-year').value=seasonYear;$('#season-year').onchange=e=>{seasonYear=e.target.value;loadSalesInsights()};$('#season-product').onchange=e=>{seasonProduct=e.target.value;drawSalesInsights()};$$('[data-explore-season]').forEach(b=>b.onclick=()=>{seasonProduct=b.dataset.exploreSeason;drawSalesInsights();$('#season-peak').scrollIntoView({block:'center'})});
}
let inventoryCategory='visible',inventoryQuery='',inventorySelected=new Set();
const inventoryOut=p=>p.stock<=0||optionsFor(p).some(o=>o.stock<=0);
function inventoryItems(){const collator=new Intl.Collator(lang==='ar'?'ar':'en',{numeric:true,sensitivity:'base'}),query=inventoryQuery.trim().toLocaleLowerCase();return adminData.products.filter(p=>(inventoryCategory==='hidden'?!p.active:inventoryCategory==='out'?p.active&&inventoryOut(p):p.active)&&(!query||(p.name+' '+(p.name_en||'')+' '+(p.source_sku||'')+' '+p.id).toLocaleLowerCase().includes(query))).sort((a,b)=>collator.compare(pname(a),pname(b))||a.id-b.id)}
function inventoryPanel(){
 const all=adminData.products,items=inventoryItems(),ids=new Set(items.map(p=>p.id));inventorySelected=new Set([...inventorySelected].filter(id=>ids.has(id)));
 const hideCount=items.filter(p=>inventorySelected.has(p.id)&&p.active).length,unhideCount=items.filter(p=>inventorySelected.has(p.id)&&!p.active).length;
 return `<div class="inventory-top"><button id="new-product">+ ${t('إضافة منتج','Add product')}</button><label class="inventory-search-label">${t('بحث في المخزون','Search inventory')}<input id="inventory-search" value="${esc(inventoryQuery)}" placeholder="${t('اسم المنتج أو رقمه…','Product name or ID…')}"></label></div><div class="tabs inventory-categories">${[['visible',t('المنتجات الظاهرة','Visible items'),all.filter(p=>p.active).length],['out',t('نفد المخزون','Out of stock'),all.filter(p=>p.active&&inventoryOut(p)).length],['hidden',t('المنتجات المخفية','Hidden items'),all.filter(p=>!p.active).length]].map(([key,label,count])=>`<button type="button" data-inventory-category="${key}" class="${inventoryCategory===key?'active':''}">${label} (${count})</button>`).join('')}</div><p class="inventory-note">${t('مرتبة أبجدياً. تشمل قائمة نفاد المخزون المنتجات والخيارات غير المتوفرة.','Sorted alphabetically. The out-of-stock list includes unavailable products and options.')}</p><div class="inventory-bulk"><span>${inventorySelected.size} ${t('محدد','selected')}</span><button type="button" id="bulk-hide" ${hideCount?'':'disabled'}>${t('إخفاء المحدد','Hide selected')}</button><button type="button" id="bulk-unhide" ${unhideCount?'':'disabled'}>${t('إظهار المحدد','Unhide selected')}</button><button type="button" id="bulk-delete" ${inventorySelected.size?'':'disabled'}>${t('إلغاء / حذف المحدد','Cancel / delete selected')}</button><button type="button" id="clear-inventory-selection" ${inventorySelected.size?'':'disabled'}>${t('إلغاء التحديد','Clear selection')}</button></div><div class="table-wrap"><table id="inventory-table"><thead><tr><th><label><input type="checkbox" id="inventory-select-all" aria-label="${t('تحديد كل النتائج','Select all results')}"> ${t('تحديد الكل','Select all')}</label></th>${[t('المنتج','Product'),t('سعر البيع','Price'),t('التكلفة','Unit cost'),t('المخزون','Stock'),''].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${items.map(p=>`<tr data-inventory-row="${p.id}" class="${p.stock<=0?'inventory-row-out':''}"><td><input type="checkbox" data-inventory-select="${p.id}" aria-label="${t('تحديد','Select')} ${esc(pname(p))}" ${inventorySelected.has(p.id)?'checked':''}></td><td><div class="inventory-product">${p.image_url?`<img class="inventory-thumb" src="${esc(p.image_url)}" alt="${esc(pname(p))}" loading="lazy">`:`<span class="inventory-thumb inventory-placeholder" aria-hidden="true">${esc(p.emoji||'📚')}</span>`}<div>${esc(pname(p))}<small>#${p.id} · ${esc(ageLabel(p))} · ${esc(p.language)}${p.active?'':' · '+t('مخفي','Hidden')}${optionsFor(p).length?' · '+optionsFor(p).length+' '+t('خيارات','options'):''}</small>${optionsFor(p).some(o=>o.stock<=0)?`<small class="stock-alert">${t('خيارات غير متوفرة: ','Unavailable options: ')}${optionsFor(p).filter(o=>o.stock<=0).map(o=>esc(o.label)).join('، ')}</small>`:''}</div></div></td><td><button type="button" data-edit-prices="${p.id}" aria-label="${esc(t('تعديل أسعار','Edit prices for')+' '+pname(p))}">${optionsFor(p).length?t('من ','From '):''}${storefrontPrice(p,displayPrice(p))} · ${t('تعديل الأسعار','Edit prices')}</button></td><td>${p.edition_costs?optionsFor(p).map(o=>`<small>${esc(o.label)} · ${p.edition_costs[o.id]!=null?price(p.edition_costs[o.id]):p.cost_known?price(p.cost):t('غير معروفة','Unknown')}</small>`).join(''):p.cost_known?price(p.cost):t('غير معروفة','Unknown')}</td><td><strong>${p.stock}</strong>${p.stock<=0?`<small class="stock-alert">${t('نفد المخزون','Out of stock')}</small>`:''}</td><td><button data-edit="${p.id}">${t('تعديل','Edit')}</button> <button data-archive="${p.id}">${p.active?t('إخفاء','Hide'):t('إظهار','Unhide')}</button></td></tr>`).join('')||`<tr><td colspan="6" class="empty">${t('لا توجد منتجات مطابقة','No matching products.')}</td></tr>`}</tbody></table></div>`;
}
function drawInventory(){if(view!=='inventory')return;$('#admin-content').innerHTML=inventoryPanel();bindInventory()}
function bindInventory(){
 $$('[data-edit-prices]').forEach(button=>button.onclick=()=>priceForm(adminData.products.find(product=>product.id===+button.dataset.editPrices)));

 $('#new-product').onclick=()=>productForm();
 $('#inventory-search').oninput=e=>{const value=e.target.value,position=e.target.selectionStart;inventoryQuery=value;drawInventory();$('#inventory-search').focus();$('#inventory-search').setSelectionRange(position,position)};
 $$('[data-inventory-category]').forEach(b=>b.onclick=()=>{inventoryCategory=b.dataset.inventoryCategory;inventorySelected.clear();drawInventory()});
 $$('[data-inventory-select]').forEach(input=>input.onchange=()=>{if(input.checked)inventorySelected.add(+input.dataset.inventorySelect);else inventorySelected.delete(+input.dataset.inventorySelect);drawInventory()});
 const items=inventoryItems(),selectAll=$('#inventory-select-all');selectAll.checked=items.length>0&&items.every(p=>inventorySelected.has(p.id));selectAll.indeterminate=items.some(p=>inventorySelected.has(p.id))&&!selectAll.checked;selectAll.onchange=()=>{if(selectAll.checked)items.forEach(p=>inventorySelected.add(p.id));else inventorySelected.clear();drawInventory()};
 $('#clear-inventory-selection').onclick=()=>{inventorySelected.clear();drawInventory()};
 const bulk=async active=>{const ids=items.filter(p=>inventorySelected.has(p.id)&&Boolean(p.active)!==active).map(p=>p.id);if(!ids.length)return;if(!active&&!confirm(t('إخفاء المنتجات المحددة ونقلها إلى المخفية؟','Hide the selected products and move them to Hidden items?')))return;try{await api('/api/admin/archive-bulk',{ids,active});adminData.products.forEach(p=>{if(ids.includes(p.id))p.active=active?1:0});inventorySelected.clear();drawInventory();await refresh()}catch(error){toast(error.message)}};
 $('#bulk-hide').onclick=()=>bulk(false);$('#bulk-unhide').onclick=()=>bulk(true);$('#bulk-delete').onclick=async()=>{const ids=items.filter(p=>inventorySelected.has(p.id)).map(p=>p.id);if(!ids.length)return;if(!confirm(ids.length+' '+t('منتج محدد. هل تريد حذفها من المخزون والمتجر؟ ستُحفظ سجلات الطلبات والمشتريات السابقة. استخدم الإخفاء إذا أردت إظهارها لاحقاً.','selected products. Delete them from inventory and the shop? Past order and purchase records will be retained. Use Hide if you want to bring them back later.')))return;try{await api('/api/admin/delete-bulk',{ids});adminData.products=adminData.products.filter(p=>!ids.includes(p.id));inventorySelected.clear();drawInventory();await refresh()}catch(error){toast(error.message)}};
 $$('[data-edit]').forEach(b=>b.onclick=()=>productForm(adminData.products.find(p=>p.id===+b.dataset.edit)));
 $$('[data-archive]').forEach(b=>b.onclick=async()=>{const p=adminData.products.find(p=>p.id===+b.dataset.archive);if(p.active&&!confirm(t('إخفاء المنتج ونقله إلى المخفية؟','Hide this product and move it to Hidden items?')))return;try{await api('/api/admin/archive',{id:p.id,active:!p.active});inventorySelected.delete(p.id);await refresh()}catch(error){toast(error.message)}});
}
function lowStockPanel(report){
 const {items,email_configured,threshold,important_orders,order_days}=report;
 const caption=t(`الكميات أقل من ${threshold}. يُعدّ الصنف مهمًا إذا ظهر في ${important_orders} طلبات مؤكدة أو مدفوعة أو مكتملة على الأقل خلال آخر ${order_days} يومًا.`,
  `Fewer than ${threshold} in stock. Important means at least ${important_orders} confirmed, paid, or completed orders in the last ${order_days} days.`);
 const emailStatus=email_configured?t('تنبيهات البريد مفعّلة.','Email alerts are configured.'):
  t('يلزم إعداد البريد على Render لتفعيل التنبيهات.','Configure email in Render to enable alerts.');
 const rows=items.map(item=>`<tr>
  <td>${esc(lang==='en'&&item.name_en?item.name_en:item.name)}${item.option_label?`<small>${esc(item.option_label)}</small>`:''}
      ${item.active?'':`<small>${t('مخفي','Hidden')}</small>`}</td>
  <td>${item.stock}</td><td>${item.recent_orders}</td>
  <td>${item.important?`<strong class="low-stock-important">${t('مهم','Important')}</strong>`:t('عادي','Normal')}</td>
  <td><button data-edit="${item.product_id}">${t('تعديل','Edit')}</button></td>
 </tr>`).join('');
 return `<p>${caption}</p><p class="inventory-note">${emailStatus}</p>
  ${rows?`<div class="table-wrap"><table><thead><tr>
    <th scope="col">${t('المنتج / الخيار','Product / option')}</th>
    <th scope="col">${t('المخزون','Stock')}</th>
    <th scope="col">${t('الطلبات الأخيرة','Recent orders')}</th>
    <th scope="col">${t('الأهمية','Priority')}</th><th scope="col">${t('الإجراء','Action')}</th>
  </tr></thead><tbody>${rows}</tbody></table></div>`:`<p class="empty">${t('لا توجد أصناف بمخزون منخفض.','No items are low on stock.')}</p>`}`;
}
function customerPanel(){
 return `<label class="inventory-search-label">${t('البحث بالاسم أو رقم الهاتف','Search by name or phone')}
   <input id="customer-search" type="search"></label>
  <p class="inventory-note">${t('الإجمالي من الطلبات المدفوعة أو المكتملة، بعد الخصومات.','Total spent includes paid or completed orders, after discounts.')}</p>
  <div id="customer-results"></div>`;
}
function bindCustomers(){
 const search=$('#customer-search');
 function renderCustomers(){
  const query=search.value.trim().toLowerCase();
  const digits=query.replace(/[٠-٩۰-۹]/g,digit=>String(digit.charCodeAt(0)%16));
  const number=digits.replace(/[\s+.()-]/g,'').replace(/^00/,'');
  const rows=adminData.customers.filter(customer=>!query||customer.name.toLowerCase().includes(query)||
    (/^\d+$/.test(number)&&customer.phone.includes(number)));
  $('#customer-results').innerHTML=rows.length?`<div class="table-wrap"><table><thead><tr>
   ${[t('الاسم','Name'),t('الهاتف','Phone'),t('الطلبات','Orders'),t('الطلبات المدفوعة','Paid orders'),t('إجمالي الإنفاق','Total spent'),t('الإجراء','Action')].map(label=>`<th scope="col">${label}</th>`).join('')}
   </tr></thead><tbody>${rows.map((customer,index)=>`<tr><td>${esc(customer.name||'—')}</td>
    <td><bdi>${esc(customer.phone)}</bdi></td><td>${customer.order_ids.length}</td>
    <td>${customer.paid_orders}</td><td><strong>${price(customer.spent)}</strong></td>
    <td><button type="button" data-customer-history="${index}">${t('سجل الطلبات','Order history')}</button></td>
   </tr>`).join('')}</tbody></table></div>`:`<p class="empty">${t('لا يوجد عملاء مطابقون.','No matching customers.')}</p>`;
  $$('[data-customer-history]').forEach(button=>button.onclick=()=>customerHistory(rows[+button.dataset.customerHistory]));
 }
 search.oninput=renderCustomers;
 renderCustomers();
}
function customerHistory(customer){
 const ordersById=new Map(adminData.orders.map(order=>[order.id,order]));
 const labels=statuses();
 modal(`<h2>${esc(customer.name||customer.phone)}</h2><p><bdi>${esc(customer.phone)}</bdi> · ${t('إجمالي الإنفاق','Total spent')} ${price(customer.spent)}</p>
  <div class="table-wrap"><table><thead><tr><th scope="col">${t('الطلب','Order')}</th>
   <th scope="col">${t('التاريخ','Date')}</th><th scope="col">${t('الحالة','Status')}</th>
   <th scope="col">${t('المبلغ','Amount')}</th></tr></thead><tbody>
  ${customer.order_ids.map(id=>{const order=ordersById.get(id);
    return `<tr><td>#${id}</td><td><bdi>${esc(omanTimestamp(order.created,true)||'—')}</bdi></td>
     <td>${esc(labels[order.status]||order.status)}</td><td>${price(order.total)}</td></tr>`;
  }).join('')}</tbody></table></div>`);
}
const isNewOrder=order=>order.status==='new'&&order.edit_version===0;
const isUnpaidOrder=order=>['new','confirmed'].includes(order.status);
function orderDeliveryLabel(method){
 if(method==='home')return t('توصيل للمنزل','Home delivery');
 if(method==='office')return t('استلام من مكتب التوصيل','Delivery-office pickup');
 return t('طريقة التوصيل غير محددة','Delivery not specified');
}
function orderPaymentSummary(order){
 if(order.status==='paid'||order.status==='completed')return t('مدفوع','Paid');
 if(order.status==='cancelled')return order.ever_paid
  ?t('ملغى · سبق تأكيد الدفع','Cancelled · payment previously verified')
  :t('ملغى · غير مدفوع','Cancelled · unpaid');
 return order.ever_paid?t('بانتظار إعادة تأكيد الدفع','Payment needs reconfirmation'):t('غير مدفوع','Unpaid');
}
function orderSummaryText(orders){
 const rtl=lang==='ar';
 const ltr=value=>rtl?'\u2066'+value+'\u2069':value;
 const line=value=>rtl?'\u200f'+value+'\u200f':value;
 const unknown=t('غير محددة','Not specified');
 const blocks=orders.map(order=>[
  ltr('#'+order.id),
  t('الهاتف','Phone')+' · '+(order.phone?ltr(order.phone.replace(/\s+/g,' ')):unknown),
  t('الولاية','Wilayat')+' · '+(wilayatName(order.wilayat)||unknown),
  t('التوصيل','Delivery')+' · '+orderDeliveryLabel(order.delivery_method),
  t('الدفع','Payment')+' · '+orderPaymentSummary(order),
 ].map(line).join('\n'));
 const deliveryTotal=orders.reduce((sum,order)=>sum+(order.delivery_fee??0),0);
 const totalLabel=orders.some(order=>order.delivery_fee==null)
  ?t('إجمالي رسوم التوصيل المسجلة','Total recorded delivery fees')
  :t('إجمالي رسوم التوصيل','Total delivery fees');
 blocks.push(line(totalLabel+' · '+price(deliveryTotal)));
 return blocks.join('\n\n');
}
function showOrderSummary(orders){
 const text=orderSummaryText(orders);
 const title=t('ملخص الطلبات المحددة','Selected order summary');
 const canShare=typeof navigator.share==='function';
 const url='https://wa.me/?text='+encodeURIComponent(text);
 modal(`<h2>${title}</h2>
  <label for="selected-order-summary">${t('نص الملخص','Summary text')}</label>
  <textarea id="selected-order-summary" class="order-summary-text" rows="12" dir="${lang==='ar'?'rtl':'ltr'}" readonly></textarea>
  <div class="order-summary-actions">
   <button id="copy-order-summary" type="button">${t('نسخ النص','Copy text')}</button>
   <a class="button" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${t('مشاركة عبر واتساب','Share via WhatsApp')} ↗</a>
   ${canShare?`<button id="share-order-summary" type="button">${t('مشاركة…','Share…')}</button>`:''}
  </div>
  <p class="inventory-note" id="order-summary-feedback" role="status"></p>`);
 const output=$('#selected-order-summary'), feedback=$('#order-summary-feedback');
 output.value=text;
 $('#copy-order-summary').onclick=async()=>{
  try{
   await navigator.clipboard.writeText(text);
   feedback.textContent=t('تم نسخ الملخص','Summary copied');
  }catch{
   output.focus();
   output.select();
   feedback.textContent=t('حُدد النص. استخدم أمر النسخ على جهازك.','Text selected. Use your device’s Copy command.');
  }
 };
 if(canShare)$('#share-order-summary').onclick=async()=>{
  try{await navigator.share({title,text})}
  catch(error){
   if(error.name!=='AbortError')feedback.textContent=t('تعذّرت المشاركة من الجهاز. يمكنك نسخ النص أو فتح واتساب.','Device sharing was unavailable. You can copy the text or open WhatsApp.');
  }
 };
}
const selectedOrderIds=new Set();
function confirmOrderAction(orders){
 const label=t('نقل إلى الطلبات الملغاة والمحذوفة','Move to Cancelled & deleted orders');
 const target=orders.length===1?`#${orders[0].id}`:`${orders.length} ${t('طلبات','orders')}`;
 const summary=t('يمكن استعادة الطلبات لاحقاً. تعود الكميات المحجوزة للطلبات غير المدفوعة فقط إلى المخزون.','You can restore these orders later. Only unpaid reservations return to stock.');
 modal(`<h2>${label} · <bdi>${target}</bdi></h2><p>${summary}</p>
  <form id="confirm-order-action" class="order-confirm">
   <p id="confirm-order-error" class="stock-alert" role="alert"></p>
   <div class="order-controls">
    <button id="back-from-order-action" type="button">${t('رجوع','Go back')}</button>
    <button type="submit">${t('تأكيد النقل','Confirm move')}</button>
   </div>
  </form>`);
 const form=$('#confirm-order-action');
 $('#back-from-order-action').onclick=()=>$('#modal').close();
 form.onsubmit=async event=>{
  event.preventDefault();
  const button=form.querySelector('[type=submit]');
  if(button.disabled)return;
  button.disabled=true;
  try{
   const result=await api('/api/admin/order-bulk',{action:'delete',orders:orders.map(order=>({id:order.id,version:order.edit_version}))});
   for(const id of [...result.changed,...result.skipped])selectedOrderIds.delete(id);
   const changed=new Set(result.changed);
   for(const order of adminData.orders){
    if(changed.has(order.id)){order.previous_status=order.status;order.status='expired';order.edit_version++}
   }
   $('#modal').close();
   const message=t('طلبات منقولة','orders moved');
   const skipped=result.skipped.length?` · ${result.skipped.length} ${t('تغيّرت أو لم تعد متاحة','changed or unavailable')}`:'';
   toast(result.changed.length+' '+message+skipped);
   renderAdmin();
   refresh().catch(error=>toast(error.message));
  }catch(error){
   if(form.isConnected)$('#confirm-order-error').textContent=error.message;
   else toast(error.message);
  }finally{button.disabled=false}
 };
}
function bindOrderActions(orders){
 const inputs=$$('[data-select-order]');
 const selectAll=$('#select-visible-orders');
 const deleteSelected=$('#delete-selected-orders');
 const shareSelected=$('#summarize-selected-orders');
 const printSelected=$('#print-selected-orders');
 const countLabel=$('#selected-orders-count');
 const visible=new Set(inputs.map(input=>Number(input.value)));
 for(const id of selectedOrderIds)if(!visible.has(id))selectedOrderIds.delete(id);
 const selected=()=>orders.filter(order=>selectedOrderIds.has(order.id));
 const updateSelection=()=>{
  const count=selectedOrderIds.size;
  inputs.forEach(input=>input.checked=selectedOrderIds.has(Number(input.value)));
  if(!selectAll)return;
  selectAll.checked=count===inputs.length;
  selectAll.indeterminate=count>0&&count<inputs.length;
  deleteSelected.disabled=count===0;
  shareSelected.disabled=count===0;
  if(printSelected){printSelected.disabled=count===0;printSelected.textContent=t('طباعة الملصقات','Print stickers')+' ('+count+')';}
  countLabel.textContent=count+' '+t('محدد','selected');
 };
 inputs.forEach(input=>input.onchange=()=>{
  const id=Number(input.value);
  if(input.checked)selectedOrderIds.add(id);else selectedOrderIds.delete(id);
  updateSelection();
 });
 if(selectAll){
  selectAll.onchange=()=>{
   selectedOrderIds.clear();
   if(selectAll.checked)for(const id of visible)selectedOrderIds.add(id);
   updateSelection();
  };
  deleteSelected.onclick=()=>confirmOrderAction(selected());
  shareSelected.onclick=()=>showOrderSummary(selected());
  if(printSelected)printSelected.onclick=()=>ShippingLabels.printOrders(selected().map(order=>order.id));
 }
 $$('[data-print-order]').forEach(button=>button.onclick=()=>ShippingLabels.printOrders([Number(button.dataset.printOrder)]));
 $$('[data-delete-order]').forEach(button=>button.onclick=()=>{
  const order=orders.find(row=>row.id===Number(button.dataset.deleteOrder));
  if(order)confirmOrderAction([order]);
 });
 updateSelection();
}
function orderMatches(order,filter,query){
 if(order.status==='expired'||order.status==='cancelled')return false;
 if(![order.id,order.customer,order.phone].some(value=>String(value??'').toLowerCase().includes(query)))return false;
 return filter==='all'||(filter==='new'&&isNewOrder(order))||
  (filter==='unpaid'&&isUnpaidOrder(order))||(filter==='whatsapp'&&order.whatsapp_opened_at)||
  (['paid','completed'].includes(filter)&&order.status===filter);
}
function renderAdmin(){const a=adminData;$('#admin').classList.toggle('admin-orders-wide',view==='orders'||view==='deleted-orders');$('#admin h1').textContent=t('إدارة المتجر','Shop management');$('#logout').textContent=t('تسجيل الخروج','Sign out');$('#admin>p').textContent=t('يُحسب الربح الإجمالي من المبيعات المكتملة والتكاليف المعروفة، ويشمل صافي الربح المصاريف والدخل الإضافي المسجلين. تُستبعد الطلبات ذات التكلفة المجهولة من الربح، لذا يبقى الربح غير مكتمل حتى تُعرف تكاليفها. يتم التحقق من التحويلات يدوياً.','Gross profit uses completed sales and known product costs. Net profit also includes the expenses and extra income you record. Unknown-cost orders are excluded from profit, so the profit figure is incomplete until their costs are known. Transfers are verified manually.');const tabs={inventory:t('المخزون','Inventory'),'low-stock':t('المخزون المنخفض','Low stock'),orders:t('طلبات العملاء','Customer orders'),'deleted-orders':t('الطلبات الملغاة والمحذوفة','Cancelled & deleted orders'),customers:t('العملاء','Customers'),purchases:t('مشتريات الموردين','Supplier purchases'),promos:t('رموز الخصم','Promo codes'),expenses:t('التكاليف الإضافية','Additional costs'),visitors:t('زوار المتجر','Store visitors'),analysis:t('الأكثر مبيعاً والمواسم','Bestsellers & seasons'),settings:t('إعدادات الدفع','Payment settings'),'shipping-label-settings':t('إعدادات ملصق الشحن','Shipping label settings')};const newCount=a.orders.filter(isNewOrder).length;
$$('[data-view]').forEach(b=>{
 b.textContent=tabs[b.dataset.view];
 if(b.dataset.view==='orders'&&newCount){
  const badge=document.createElement('span');
  badge.className='new-order-count';
  badge.textContent='● '+newCount;
  badge.setAttribute('aria-label',t('طلبات جديدة','New orders')+ ' '+newCount);
  b.append(badge);
 }
 b.classList.toggle('active',view===b.dataset.view);
});renderStatistics();renderProductSales();$('#current-metrics').textContent=t('الوضع الحالي (كل التواريخ): ','Current snapshot (all dates): ')+t('طلبات مفتوحة: ','Open orders: ')+a.orders.filter(o=>!['completed','cancelled'].includes(o.status)).length+' · '+t('أصناف بمخزون منخفض: ','Low-stock items: ')+a.low_stock.items.length;let html='';
if(view==='inventory'){html=inventoryPanel()}
if(view==='low-stock'){html=lowStockPanel(a.low_stock)}
if(view==='customers'){html=customerPanel()}
if(view==='promos'){html=promoPanel()}
if(view==='orders'||view==='deleted-orders'){
 const deleted=view==='deleted-orders';
 const query=orderSearch.trim().toLowerCase().replace(/^#/,'');
 const list=a.orders.filter(order=>deleted
  ? ['expired','cancelled'].includes(order.status)&&[order.id,order.customer,order.phone].some(value=>String(value??'').toLowerCase().includes(query))
  : orderMatches(order,orderFilter,query));
 const filters=[['all',t('كل الطلبات','All orders')],['new',t('جديدة','New')],
  ['unpaid',t('غير مدفوعة','Unpaid')],['paid',t('تم التحقق من التحويل','Transfer verified')],
  ['completed',t('تم الدفع والمعالجة','Paid & processed')],['whatsapp',t('ضغطوا متابعة واتساب','WhatsApp payment clicked')]];
 html=`<div class="section-top order-controls">
  ${deleted?`<h2>${t('الطلبات الملغاة والمحذوفة','Cancelled & deleted orders')}</h2>`:`<label>${t('عرض الطلبات','Show orders')}
   <select id="order-filter">${filters.map(([key,label])=>`<option value="${key}" ${orderFilter===key?'selected':''}>${label}</option>`).join('')}</select></label>`}
  <label>${t('البحث في الطلبات','Search orders')}<input id="order-search" type="search" value="${esc(orderSearch)}" placeholder="${t('رقم الطلب أو اسم العميل أو الهاتف','Order number, customer, or phone')}"></label>
  <button id="refresh-orders">${t('تحديث الطلبات','Refresh orders')}</button>
 </div><p class="inventory-note">${t('تُعرض الأوقات بتوقيت مسقط (UTC+4).','Times are shown in Muscat time (UTC+4).')}</p>${deleted?'':`<p class="notice">${t('تُحذف الطلبات التي لم يُتحقق من دفعها بعد ٢٤ ساعة من تسجيلها، وتعود الكميات إلى المخزون. بعد التحقق من التحويل، حدّد حالة الطلب لتسجيل الدفع.','Orders without verified payment expire 24 hours after checkout and reserved stock is returned. After verifying a transfer, update the order status to record payment.')}</p>`}`;
 if(list.length&&!deleted)html+=`<div class="order-bulk-controls">
  <label><input id="select-visible-orders" type="checkbox"> ${t('تحديد الطلبات المعروضة','Select visible orders')}</label>
  <span id="selected-orders-count" aria-live="polite"></span>
  <button id="print-selected-orders" class="sl-print-action" type="button" disabled>${t('طباعة الملصقات','Print stickers')}</button>
  <button id="summarize-selected-orders" type="button" disabled>${t('مشاركة ملخص الطلبات','Share order summary')}</button>
  <button id="delete-selected-orders" class="order-delete" type="button" disabled>${t('إلغاء / حذف المحدد','Cancel / delete selected')}</button>
 </div>`;
 const headings=[t('الطلب','Order'),t('العميل والتوصيل','Customer & delivery'),t('المنتجات','Items'),
  t('المجموع','Subtotal'),t('خطوة واتساب','WhatsApp step'),t('الحالة','Status')];
 html+=list.length?`<div class="table-wrap order-table-wrap"><table class="order-table">
  <thead><tr>${headings.map(label=>`<th scope="col">${label}</th>`).join('')}</tr></thead>
  <tbody>${list.map(order=>{
   const delivery=orderDeliveryLabel(order.delivery_method);
   const cells=[
    `${deleted?`#${order.id}`:`<label class="order-select"><input type="checkbox" data-select-order value="${order.id}" aria-label="${t('تحديد طلب','Select order')} #${order.id}"> #${order.id}</label>`}${isNewOrder(order)?` <span class="new-order-badge"><span aria-hidden="true">●</span> ${t('جديد','New')}</span>`:''}<small><bdi>${esc(omanTimestamp(order.created))}</bdi></small>`,
    `${esc(order.customer)}<small>${esc(order.phone)}</small><small>${delivery}${order.delivery_method?' · Geenakum / جيناكم':''}</small><small>${esc(wilayatName(order.wilayat))}</small><small>${esc(order.address)}</small>`,
    order.lines.map(line=>`${esc(line.name)}${line.option_label?' — '+esc(line.option_label):''} × ${line.quantity}`).join('<br>'),
    `${price(order.total)}${order.delivery_fee!=null?`<small>${t('رسوم التوصيل','Delivery fee')}: ${price(order.delivery_fee)}<br>${t('الإجمالي شامل التوصيل','Total including delivery')}: ${price(order.total+order.delivery_fee)}</small>`:''}${order.discount?`<small>${t('خصم','Discount')}: ${price(order.discount)} · ${esc(order.promo_code)}</small>`:''}${order.cost_known?'':`<small class="low">${t('تكلفة غير معروفة: الربح غير محسوب','Unknown cost: profit excluded')}</small>`}`,
    `${order.whatsapp_opened_at?t('ضغط متابعة واتساب','Clicked WhatsApp'):t('وصل للدفع','Reached checkout')}<small><bdi>${esc(omanTimestamp(order.whatsapp_opened_at))}</bdi></small>`,
    `<div class="order-actions">
     ${deleted?`<small>${statuses()[order.previous_status||order.status]||statuses().new}</small><button type="button" data-restore-order="${order.id}">${t('استعادة الطلب','Restore order')}</button>`:`<button type="button" class="sl-print-action" data-print-order="${order.id}">${t('طباعة الملصق','Print sticker')}</button><button type="button" data-edit-order="${order.id}">${t('تعديل الطلب','Edit order')}</button><select data-status="${order.id}" aria-label="${t('حالة الطلب','Order status')} #${order.id}">${Object.entries(statuses()).filter(([key])=>key!=='cancelled').map(([key,label])=>`<option value="${key}" ${order.status===key?'selected':''}>${label}</option>`).join('')}</select>
     <button class="order-delete" type="button" data-delete-order="${order.id}">${t('إلغاء / حذف الطلب','Cancel / delete order')}</button>`}
    </div>`,
   ];
   return `<tr data-order-status="${esc(order.status)}">${cells.map((cell,index)=>`<td data-label="${esc(headings[index])}"><div class="order-cell">${cell}</div></td>`).join('')}</tr>`;
  }).join('')}</tbody>
 </table></div>`:`<p class="empty">${t('لا توجد طلبات مطابقة','No matching orders.')}</p>`;
}

if(view==='purchases'){html=`<button id="new-purchase">+ ${t('إضافة أمر شراء','Add purchase order')}</button><p class="notice">${t('تتبّع أوامر الشراء ثم سجّل الاستلام لإضافة المخزون وتحديث التكلفة بالمتوسط المرجّح.','Track purchase orders, then receive them to increase stock and update the weighted average unit cost.')}</p><div class="table-wrap"><table><thead><tr>${[t('المورد','Supplier'),t('المنتج','Product'),t('الكمية','Quantity'),t('التكلفة الإجمالية','Total cost'),t('التاريخ','Date'),t('الحالة','Status')].map(s=>`<th>${s}</th>`).join('')}</tr></thead><tbody>${a.purchases.map(p=>`<tr><td>${esc(p.supplier)}</td><td>${esc(pname(a.products.find(x=>x.id===p.product_id)||{name:p.product_name||'#'+p.product_id}))}${p.option_label?`<small>${esc(p.option_label)}</small>`:''}</td><td>${p.quantity}</td><td>${price(p.quantity*p.unit_cost)}</td><td><bdi>${esc(omanTimestamp(p.created))}</bdi></td><td>${p.status==='ordered'?`<button data-receive="${p.id}">${t('تسجيل الاستلام','Receive stock')}</button>`:t('مستلم','Received')}</td></tr>`).join('')}</tbody></table></div>`}
if(view==='analysis'){html='<section id="sales-insights"></section>'}
if(view==='visitors'){html='<section id="storefront-visitors" aria-live="polite"></section>'}
if(view==='expenses'){html=`<p>${t('جارٍ تحميل التكاليف…','Loading costs…')}</p>`}
if(view==='shipping-label-settings'){html=ShippingLabels.settingsPanel(a.shipping_label_settings||ShippingLabels.defaults())}
if(view==='settings'){html=`<h2>${t('إعدادات التحويل والدفع','Transfer & payment settings')}</h2><p class="notice">${t('عدّل البيانات هنا واضغط حفظ. يظهر التحويل برقم الهاتف أولاً، ثم الحساب البنكي. تُعرض هذه البيانات للعملاء ولا يتم خصم مبالغ تلقائياً.','Edit the details below and save. Phone transfer appears first, followed by bank transfer. Customers see these details; no automatic charges are made.')}</p><form id="bank-form">${[['whatsapp_number',t('رقم واتساب المتجر مع رمز الدولة (مثال: 96899192820)','Shop WhatsApp number with country code (e.g. 96899192820)')],['transfer_phone',t('رقم هاتف التحويل — الخيار الأول','Transfer phone number — first option')],['bank_name',t('اسم البنك','Bank name')],['bank_holder',t('اسم صاحب الحساب','Account holder')],['bank_account',t('رقم الحساب','Account number')],['bank_iban','IBAN'],['bank_swift',t('رمز SWIFT','SWIFT code')]].map(([k,v])=>`<label>${v}<input name="${k}" value="${esc(settings[k]||'')}" maxlength="200" dir="ltr" ${['transfer_phone','whatsapp_number'].includes(k)?'type="tel"':''}></label>`).join('')}${whatsappTemplateEditor()}<button type="submit">${t('حفظ إعدادات الدفع','Save payment settings')}</button></form><h3>${t('معاينة ما يظهر للعميل','Customer payment preview')}</h3>${bankInfo()}<p>${t('الدفع بالبطاقة يتطلب تكامل مزود دفع وحساب تاجر.','Card payments require a payment provider integration and a merchant account.')}</p>`}

$('#admin-content').innerHTML=html;if(view==='shipping-label-settings')ShippingLabels.bindSettings(a.shipping_label_settings);if(view==='visitors')loadStorefrontVisitors();$$('[data-edit-order]').forEach(button=>button.onclick=()=>orderEditForm(a.orders.find(order=>order.id===+button.dataset.editOrder)));bindOrderActions(a.orders);if(view==='customers')bindCustomers();if(view==='promos')bindPromos();if(view==='inventory')bindInventory();if($('#order-filter'))$('#order-filter').onchange=e=>{orderFilter=e.target.value;renderAdmin()};if($('#order-search'))$('#order-search').oninput=e=>{
 const caret=e.target.selectionStart;
 orderSearch=e.target.value;
 renderAdmin();
 const search=$('#order-search');
 search.focus();
 search.setSelectionRange(caret,caret);
};$$('[data-restore-order]').forEach(button=>button.onclick=async()=>{
 const order=a.orders.find(item=>item.id===+button.dataset.restoreOrder);
 button.disabled=true;
 try{
  await api('/api/admin/order-restore',{id:order.id,version:order.edit_version});
  view='orders';orderFilter='all';orderSearch='';
  await refresh();
  toast(t('تمت استعادة الطلب','Order restored'));
 }catch(error){button.disabled=false;toast(error.message)}
});if($('#refresh-orders'))$('#refresh-orders').onclick=()=>refresh().catch(e=>toast(e.message));$$('[data-archive]').forEach(b=>b.onclick=async()=>{const p=a.products.find(p=>p.id===+b.dataset.archive);if(p.active&&!confirm(t('إخفاء المنتج عن العملاء؟ سيبقى في قائمة المخزون مع بياناته وطلباته.','Hide this product from customers? It stays in inventory with its details and order history.')))return;try{await api('/api/admin/archive',{id:p.id,active:!p.active});await refresh()}catch(e){toast(e.message)}});if($('#new-product'))$('#new-product').onclick=()=>productForm();$$('[data-edit]').forEach(b=>b.onclick=()=>productForm(a.products.find(p=>p.id===+b.dataset.edit)));if($('#new-purchase'))$('#new-purchase').onclick=purchaseForm;$$('[data-receive]').forEach(b=>b.onclick=async()=>{try{await receivePurchase(+b.dataset.receive)}catch(e){toast(e.message)}});$$('[data-status]').forEach(select=>select.onchange=async()=>{
 const order=a.orders.find(item=>item.id===Number(select.dataset.status));
 const requestedStatus=select.value;
 select.value=order.status;
 if(requestedStatus===order.status)return;
 const alreadyPaid=['paid','completed'].includes(order.status);
 if(!alreadyPaid&&['paid','completed'].includes(requestedStatus)&&!confirm(t('هل تحققت من استلام التحويل في حسابك البنكي؟','Have you verified receipt in your bank account?')))return;
 const feedback=document.createElement('small');
 feedback.setAttribute('role','status');
 select.parentElement.querySelector('[data-order-status-feedback]')?.remove();
 feedback.dataset.orderStatusFeedback='';
 feedback.textContent=t('جارٍ حفظ الحالة…','Saving status…');
 select.after(feedback);
 select.disabled=true;
 let saved;
 try{
  saved=await api('/api/admin/status',{id:order.id,status:requestedStatus,payment_verified:requestedStatus==='completed'});
  if(saved.id!==order.id||saved.status!==requestedStatus)throw new Error(t('تعذّر تأكيد حفظ حالة الطلب. حدّث الصفحة.','Could not confirm the saved status. Refresh the page.'));
 }catch(error){
  select.disabled=false;
  feedback.textContent=error.message;
  feedback.setAttribute('role','alert');
  return;
 }
 Object.assign(order,saved);
 const current=adminData?.orders.find(item=>item.id===order.id);
 if(current&&current.edit_version<=saved.edit_version)Object.assign(current,saved);
 if(adminData)renderAdmin();
 toast(t('تم حفظ حالة الطلب','Order status saved'));
 if(adminData)refresh().catch(error=>toast(error.message));
});if($('#bank-form'))$('#bank-form').onsubmit=async e=>{e.preventDefault();try{await api('/api/admin/settings',Object.fromEntries(new FormData(e.target)));settings=await api('/api/settings');renderAdmin();toast(t('تم الحفظ','Saved'))}catch(err){toast(err.message)}}}
const costLabels=()=>({shipping:t('التوصيل','Shipping'),transfer:t('رسوم التحويل','Transfer fees'),packaging:t('التغليف','Packaging'),other:t('أخرى','Other')});
function drawExpenses(range){
 const rows=(adminData.adjustments||[]).filter(e=>!e.voided&&(!range.start_date||(e.incurred_on>=range.start_date&&e.incurred_on<=range.end_date)));
 $('#admin-content').innerHTML=`<button id="new-expense">+ ${t('إضافة تكلفة أو دخل','Add cost or income')}</button><p class="notice">${t('تظهر رسوم التوصيل من الطلبات المدفوعة تلقائياً. سجّل هنا التكاليف التي يتحملها المتجر، مثل التغليف أو رسوم التحويل، وأي دخل إضافي غير رسوم التوصيل.','Paid orders fill the delivery fees total automatically. Record costs the shop pays, such as packaging or transfer fees, and additional income earned outside delivery fees.')}</p><p>${t('السجلات ضمن الفترة المحددة أعلاه. ربط السجل بطلب اختياري.','Entries follow the statistics period above. Linking an entry to an order is optional.')}</p>${rows.length?`<div class="table-wrap"><table><thead><tr>${[t('التاريخ','Date'),t('النوع','Type'),t('الفئة','Category'),t('المبلغ','Amount'),t('الطلب / الملاحظات','Order / notes'),''].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(e=>`<tr><td>${esc(e.incurred_on)}</td><td>${e.kind==='expense'?t('تكلفة','Cost'):e.category==='shipping'?t('مبلغ توصيل محصّل','Delivery receipt'):t('دخل إضافي','Extra income')}</td><td>${costLabels()[e.category]}</td><td>${price(e.amount)}</td><td>${e.order_id?'#'+e.order_id:''}<small>${esc(e.note)}</small></td><td><button data-edit-expense="${e.id}">${t('تعديل','Edit')}</button> <button data-void-expense="${e.id}">${t('إزالة','Remove')}</button></td></tr>`).join('')}</tbody></table></div>`:`<p class="empty">${t('لا توجد سجلات في هذه الفترة','No entries for this period.')}</p>`}`;
 $('#new-expense').onclick=()=>expenseForm();
 $$('[data-edit-expense]').forEach(b=>b.onclick=()=>expenseForm(adminData.adjustments.find(e=>e.id===+b.dataset.editExpense)));
 $$('[data-void-expense]').forEach(b=>b.onclick=async()=>{if(!confirm(t('إزالة هذا السجل من حساب الربح؟','Remove this entry from the profit calculation?')))return;try{await api('/api/admin/void-adjustment',{id:+b.dataset.voidExpense});await refresh()}catch(e){toast(e.message)}});
}
function expenseForm(entry={}){
 modal(`<h2>${t('تكلفة أو دخل إضافي','Cost or extra income')}</h2><form id="expense-form"><label>${t('نوع السجل','Entry type')}<select name="kind"><option value="expense">${t('تكلفة مدفوعة','Expense paid')}</option><option value="income">${t('دخل أو مبلغ محصّل','Income or receipt')}</option></select></label><label>${t('الفئة','Category')}<select name="category"></select></label>${field('amount',t('المبلغ (ر.ع.)','Amount (OMR)'),entry.amount?entry.amount/1000:'','number')}${field('incurred_on',t('تاريخ التكلفة أو الدخل','Cost or income date'),entry.incurred_on||omanToday(),'date')}<label>${t('ربط بطلب (اختياري)','Link to order (optional)')}<select name="order_id"><option value="">${t('بدون طلب / تكلفة عامة','No order / general business cost')}</option>${adminData.orders.map(o=>`<option value="${o.id}">#${o.id} · ${esc(o.customer)}</option>`).join('')}</select></label><label>${t('ملاحظات (اختياري)','Notes (optional)')}<textarea name="note" maxlength="1000">${esc(entry.note||'')}</textarea></label><button type="submit">${t('حفظ السجل','Save entry')}</button></form>`);
 const form=$('#expense-form');form.elements.kind.value=entry.kind||'expense';form.elements.order_id.value=entry.order_id||'';
 const categories=()=>{const keys=form.elements.kind.value==='expense'?['shipping','transfer','packaging','other']:['shipping','other'];form.elements.category.innerHTML=keys.map(key=>`<option value="${key}">${costLabels()[key]}</option>`).join('')};
 categories();if(entry.category)form.elements.category.value=entry.category;form.elements.kind.onchange=categories;
 form.onsubmit=async e=>{e.preventDefault();const button=form.querySelector('button[type=submit]');button.disabled=true;try{await api('/api/admin/adjustment',{...Object.fromEntries(new FormData(form)),id:entry.id});$('#modal').close();await refresh()}catch(error){toast(error.message);button.disabled=false}};
}
function field(name,label,value='',type='text',required=true){
 const input=`<input name="${name}" type="${type}" value="${esc(value)}" ${type==='number'?`min="${name==='quantity'?1:0}" step="${['stock','quantity'].includes(name)?1:'0.001'}"`:''} ${required?'required':''}>`;
 const decimal=type==='number'&&!['stock','quantity'].includes(name);
 return `<label>${label}${decimal?amountControl(input):input}</label>`;
}
function setupProductPhotos(form,p){
 let photos=[...productPhotos(p)],busy=false;
 const renderPhotos=()=>{$('#product-photo-previews').innerHTML=photos.map((url,index)=>`<div class="photo-edit-card"><img src="${esc(url)}" alt="${t('صورة المنتج','Product photo')} ${index+1}"><button type="button" data-main-photo="${index}" ${index===0?'disabled':''}>${index===0?t('الصورة الرئيسية','Main photo'):t('اجعلها الرئيسية','Make main')}</button><button type="button" data-remove-photo="${index}">${t('إزالة','Remove')}</button></div>`).join('')||`<p>${t('لم تُضف صور بعد','No photos added yet.')}</p>`;$$('[data-main-photo]').forEach(b=>b.onclick=()=>{const [image]=photos.splice(+b.dataset.mainPhoto,1);photos.unshift(image);renderPhotos()});$$('[data-remove-photo]').forEach(b=>b.onclick=()=>{photos.splice(+b.dataset.removePhoto,1);renderPhotos()})};
 const addLink=()=>{const input=form.elements.image_url,url=input.value.trim();if(!url)return;if(!url.startsWith('https://')&&!/^\/(uploads|catalog-images)\/[a-f0-9]+\.(jpg|png|webp)$/.test(url))throw Error(t('أدخل رابط HTTPS صالحاً','Enter a valid HTTPS image link'));if(!photos.includes(url)){if(photos.length>=30)throw Error(t('الحد الأقصى ٣٠ صورة','Maximum 30 photos'));photos.push(url)}input.value='';renderPhotos()};
 $('#add-photo-link').onclick=()=>{try{addLink()}catch(e){toast(e.message)}};
 $('#upload-product-photos').onclick=()=>$('#product-photo-files').click();
 $('#product-photo-files').onchange=async e=>{const files=[...e.target.files];if(!files.length)return;if(photos.length+files.length>30||files.length>10||files.some(f=>f.size>8*1024*1024)||files.reduce((n,f)=>n+f.size,0)>20*1024*1024){toast(t('تأكد من عدد الصور وحجمها ضمن الحدود المعروضة','Check the photo count and size limits shown above'));e.target.value='';return}
 busy=true;activePhotoUpload=true;form.querySelector('button[type=submit]').disabled=true;$('#upload-product-photos').disabled=true;$('#photo-upload-status').textContent=t('جارٍ رفع الصور…','Uploading photos…');
 try{const data=new FormData();files.forEach(file=>data.append('photos',file));const response=await fetch('/api/admin/upload',{method:'POST',body:data});const result=await response.json();if(!response.ok)throw Error(result.error||'Upload failed');photos=[...new Set([...photos,...result.images])];renderPhotos();$('#photo-upload-status').textContent=t('تم رفع الصور. احفظ المنتج لتطبيق التغييرات.','Photos uploaded. Save the product to apply your changes.')}
 catch(error){$('#photo-upload-status').textContent=error.message}
 finally{busy=false;activePhotoUpload=false;form.querySelector('button[type=submit]').disabled=false;$('#upload-product-photos').disabled=false;e.target.value=''}
 };
 renderPhotos();return {getImages(){if(busy)throw Error(t('انتظر اكتمال رفع الصور','Wait for the photos to finish uploading'));addLink();return photos}};
}
function setupProductOptions(form,p){
 let options=optionsFor(p).map(o=>({...o,price:o.price===null?'':o.price/1000})),archived=[...(p.archived_options||[])];
 const capture=()=>{options=$$('[data-option-row]').map(row=>({id:row.dataset.id||undefined,components:options.find(o=>o.id===row.dataset.id)?.components,label:row.querySelector('[data-option-label]').value,stock:row.querySelector('[data-option-stock]').value,price:row.querySelector('[data-option-price]').value}))};
 const stockInput=form.elements.stock;
 const stockLabel=form.querySelector('#product-stock-label');
 const editStock=form.querySelector('#edit-option-stock');
 editStock.onclick=()=>form.querySelector('[data-option-stock]:not([readonly])')?.focus();
 const stockTotal=()=>{
  const individual=new Map(options.filter(o=>!o.components).map(o=>[o.id,Number(o.stock)||0]));
  const hasOptions=options.length>0;
  stockInput.readOnly=hasOptions;
  stockLabel.textContent=hasOptions?t('إجمالي مخزون الخيارات','Total option stock'):t('المخزون','Stock');
  editStock.hidden=!options.some(o=>!o.components);
  if(hasOptions)stockInput.value=options.filter(o=>!o.components).reduce((sum,o)=>sum+(Number(o.stock)||0),0);
  else if(optionsFor(p).length)stockInput.value=0;
  $$('[data-option-row]').forEach((row,index)=>{
   const components=options[index].components;
   if(components)row.querySelector('[data-option-stock]').value=Math.min(...components.map(id=>individual.get(id)||0));
  });
 };
 const renderOptions=()=>{$('#option-editor').innerHTML=options.map((o,i)=>`<div class="option-edit-row" data-option-row="${i}" data-id="${esc(o.id||'')}"><label>${t('اسم الخيار','Option name')}<input data-option-label value="${esc(o.label)}" maxlength="150" placeholder="${t('مثال: أولاد / أزرق','e.g. Boys / Blue')}" required></label><label>${o.components?t('المجموعات المتاحة','Available bundles'):t('مخزون الخيار','Option stock')}<input data-option-stock ${o.components?'readonly':''} type="number" min="0" step="1" value="${o.stock}" required></label><label>${t('سعر خاص (اختياري)','Price override (optional)')}<input data-option-price type="text" inputmode="decimal" dir="ltr" value="${esc(o.price)}" placeholder="${t('سعر المنتج','Product price')}"></label><button type="button" data-remove-option="${i}">${t('إزالة الخيار','Remove option')}</button></div>`).join('');$$('[data-option-row] input').forEach(input=>input.oninput=()=>{capture();stockTotal()});$$('[data-remove-option]').forEach(b=>b.onclick=()=>{capture();const [removed]=options.splice(+b.dataset.removeOption,1);if(removed.id)archived.push({...removed,price:removed.price===''?null:Number(removed.price)*1000});renderOptions()});$('#archived-option-editor').innerHTML=archived.length?`<details><summary>${t('خيارات سابقة / مخزون مخفي','Previous options / hidden stock')} (${archived.length})</summary>${archived.map((o,i)=>`<p>${esc(o.label)} · ${o.stock} <button type="button" data-restore-option="${i}">${t('استعادة الخيار','Restore option')}</button></p>`).join('')}</details>`:'';$$('[data-restore-option]').forEach(b=>b.onclick=()=>{capture();const [o]=archived.splice(+b.dataset.restoreOption,1);options.push({...o,price:o.price===null?'':o.price/1000});renderOptions()});stockTotal()};
 $('#add-product-option').onclick=()=>{capture();options.push({label:'',stock:0,price:''});renderOptions();$$('[data-option-label]').at(-1).focus()};
 renderOptions();return {getOptions(){capture();return options}};
}
function orderEditProductMatches(products,search){
 const query=search.trim().replace(/[٠-٩۰-۹]/g,digit=>String(digit.charCodeAt(0)%16))
  .replace(/^#\s*/,'').toLocaleLowerCase();
 if(!query)return products;
 if(/^\d+$/.test(query)){
  const id=query.replace(/^0+(?=\d)/,'');
  const exact=products.find(product=>String(product.id)===id);
  return exact?[exact]:products.filter(product=>String(product.id).startsWith(id));
 }
 return products.filter(product=>[product.name,pname(product),product.name_en]
  .some(name=>name&&name.toLocaleLowerCase().includes(query)));
}
function orderEditProductOption(product){
 return `<option value="${product.id}">${esc(pname(product))} · #${product.id}</option>`;
}
function orderEditForm(order){
 const products=adminData.products.filter(product=>product.active);
 let items=order.lines.map(line=>({id:line.product_id,option_id:line.option_id||'',
   name:line.name,option_label:line.option_label,quantity:line.quantity,price:line.price}));
 modal(`<h2>${t('تعديل الطلب','Edit order')} #${order.id}</h2>
  <form id="order-edit-form">
   <div class="form-grid">
    ${field('customer',t('اسم العميل','Customer name'),order.customer)}
    ${field('phone',t('رقم الهاتف','Phone number'),order.phone,'tel')}
   </div>
   <label>${t('الولاية','Wilayat')}<select name="wilayat" ${order.wilayat?'required':''}><option value="">${t('غير محددة','Not specified')}</option>${wilayatOptions(order.wilayat)}</select></label>
   <label>${t('طريقة التوصيل','Delivery method')}<select name="delivery_method"></select></label>
   <label><span id="order-edit-address-label"></span><textarea name="address" maxlength="1000">${esc(order.address)}</textarea></label>
   <div id="order-edit-lines"></div>
   <label>${t('ابحث برقم الصنف أو اسمه','Search by item number or name')}
    <input id="order-edit-product-search" type="search" autocomplete="off" aria-controls="order-edit-product" placeholder="${t('مثال: ٤٤٤','e.g. 444')}">
   </label>
   <div class="form-grid">
    <label>${t('إضافة صنف','Add item')}<select id="order-edit-product">
     <option value="">${t('اختر منتجاً','Choose a product')}</option>
     ${products.map(orderEditProductOption).join('')}
    </select></label>
    <label id="order-edit-option-label" hidden>${t('الخيار','Option')}<select id="order-edit-option"></select></label>
   </div>
   <button id="order-edit-add" type="button" disabled>${t('إضافة إلى الطلب','Add to order')}</button>
   <fieldset class="promo-checkout">
    <legend>${t('رمز الخصم','Promo code')}</legend>
    <label>${t('رمز الخصم (اختياري)','Promo code (optional)')}<input name="promo_code" value="${esc(order.promo_code)}" maxlength="32" dir="ltr" autocapitalize="characters" autocomplete="off"></label>
    <button id="order-edit-apply-promo" type="button">${t('تطبيق الرمز','Apply code')}</button>
    <p class="inventory-note">${t('عاين الإجمالي الجديد ثم احفظ الطلب لتأكيد التغيير. امسح الرمز لإزالة الخصم.','Preview the new total, then save the order to confirm the change. Clear the code to remove the discount.')}</p>
    <div id="order-edit-promo-total" aria-live="polite"></div>
   </fieldset>
   ${['paid','completed'].includes(order.status)?`<p class="notice">${t('تعديل الأصناف أو تغيير المبلغ يعيد الطلب إلى حالة انتظار تأكيد الدفع.','Changing items or the amount due sends this order back for payment verification.')}</p>`:''}
   <p id="order-edit-error" class="stock-alert" role="alert"></p>
   <button type="submit">${t('حفظ الطلب','Save order')}</button>
  </form>`);
 const form=$('#order-edit-form'), productInput=$('#order-edit-product'), optionInput=$('#order-edit-option');
 const addButton=$('#order-edit-add'), errorBox=$('#order-edit-error');
 const promoButton=$('#order-edit-apply-promo'), promoTotal=$('#order-edit-promo-total');
 const orderPayload=()=>({...Object.fromEntries(new FormData(form)),id:order.id,
  version:order.edit_version,status:order.status,items:items.map(({id,option_id,quantity})=>({id,option_id,quantity}))});
 const clearPromoPreview=()=>{promoTotal.textContent=''};
 form.addEventListener('input',clearPromoPreview);
 promoButton.onclick=async()=>{
  if(!form.reportValidity())return;
  const payload=orderPayload();
  promoButton.disabled=true;
  errorBox.textContent='';
  clearPromoPreview();
  try{
   const quote=await api('/api/admin/order-edit',{...payload,quote:true});
   if(form.isConnected&&JSON.stringify(payload)===JSON.stringify(orderPayload()))promoTotal.innerHTML=discountSummary(quote);
  }catch(error){if(form.isConnected)errorBox.textContent=error.message}
  finally{promoButton.disabled=false}
 };
 const editDeliveryMethod=form.elements.delivery_method;
 const updateEditAddress=()=>{
  const officePickup=editDeliveryMethod.value==='office';
  form.elements.address.required=!officePickup;
  $('#order-edit-address-label').textContent=officePickup?t('مكتب الاستلام المفضل (اختياري)','Preferred pickup office (optional)'):t('العنوان','Address');
 };
 editDeliveryMethod.onchange=updateEditAddress;
 form.elements.wilayat.onchange=()=>{
  setDeliveryOptions(form,editDeliveryMethod.value,!order.wilayat);
  updateEditAddress();
 };
 setDeliveryOptions(form,order.delivery_method,!order.wilayat);
 updateEditAddress();
 function drawLines(){
  clearPromoPreview();
  $('#order-edit-lines').innerHTML=items.map((item,index)=>`<div class="option-edit-row">
   <div>${esc(item.name)}${item.option_label?`<small> · ${esc(item.option_label)}</small>`:''}<small> · ${price(item.price)}</small></div>
   <label>${t('الكمية','Quantity')}<input data-order-quantity="${index}" type="number" min="1" max="100" step="1" required value="${esc(item.quantity)}"></label>
   <button type="button" data-order-remove="${index}">${t('إزالة الصنف','Remove item')}</button>
  </div>`).join('');
  form.querySelectorAll('[data-order-quantity]').forEach(input=>input.oninput=()=>{items[+input.dataset.orderQuantity].quantity=input.value});
  form.querySelectorAll('[data-order-remove]').forEach(button=>button.onclick=()=>{items.splice(+button.dataset.orderRemove,1);drawLines()});
 }
 productInput.onchange=()=>{
  const product=products.find(entry=>entry.id===+productInput.value);
  const options=optionsFor(product);
  $('#order-edit-option-label').hidden=!options.length;
  optionInput.innerHTML=options.map(option=>`<option value="${esc(option.id)}">${esc(option.label)}</option>`).join('');
  addButton.disabled=!product;
 };
 const productSearch=$('#order-edit-product-search');
 productSearch.oninput=()=>{
  const previous=productInput.value;
  const matches=orderEditProductMatches(products,productSearch.value);
  const prompt=matches.length?t('اختر منتجاً','Choose a product'):t('لا توجد أصناف مطابقة','No matching items');
  productInput.innerHTML=`<option value="">${prompt}</option>`+matches.map(orderEditProductOption).join('');
  productInput.value=productSearch.value.trim()&&matches.length===1?String(matches[0].id):
   matches.some(product=>String(product.id)===previous)?previous:'';
  productInput.onchange();
 };
 productSearch.onkeydown=event=>{
  if(event.key==='Enter'&&!event.isComposing){
   event.preventDefault();
   if(productInput.value)(optionInput.options.length?optionInput:addButton).focus();
   else productInput.focus();
  }
 };
 addButton.onclick=()=>{
  const product=products.find(entry=>entry.id===+productInput.value);
  const option=optionsFor(product).find(entry=>entry.id===optionInput.value);
  const optionId=option?.id||'';
  const existing=items.find(item=>item.id===product.id&&item.option_id===optionId);
  if(existing)existing.quantity=Math.min(100,(Number(existing.quantity)||0)+1);
  else{
   const regular=option?.price??product.price;
   items.push({id:product.id,option_id:optionId,name:pname(product),option_label:option?.label,
    quantity:1,price:offerPrice(product,regular)??regular});
  }
  drawLines();
 };
 form.onsubmit=async event=>{
  event.preventDefault();
  const submit=form.querySelector('[type=submit]');
  submit.disabled=true;
  errorBox.textContent='';
  try{
   await api('/api/admin/order-edit',orderPayload());
   $('#modal').close();
   toast(t('تم حفظ الطلب','Order saved'));
   await refresh();
  }catch(error){if(form.isConnected)errorBox.textContent=error.message;else toast(error.message)}
  finally{submit.disabled=false}
 };
 drawLines();
}
function priceField(name,label,value,required=true){
 return `<label>${label}<input name="${name}" type="text" inputmode="decimal" dir="ltr" value="${esc(value)}" ${required?'required':''}></label>`;
}
function priceForm(product){
 const options=optionsFor(product);
 modal(`<h2>${t('تعديل الأسعار','Edit prices')}</h2><p>${esc(pname(product))}</p>
  <form id="price-form">
   ${priceField('price',t('سعر البيع الأساسي (ر.ع.)','Base selling price (OMR)'),product.price/1000)}
   ${options.length?`<p class="inventory-note">${t('اترك سعر الخيار فارغاً لاستخدام السعر الأساسي.','Leave an option price blank to use the base price.')}</p>`:''}
   ${options.map((option,index)=>priceField('option-'+index,esc(option.label)+' ('+t('ر.ع.','OMR')+')',
      option.price===null?'':option.price/1000,false)).join('')}
   ${offerFields(product)}
   <p class="stock-alert" id="price-error" role="alert"></p>
   <button type="submit">${t('حفظ الأسعار','Save prices')}</button>
  </form>`);
 $('#price-form').onsubmit=async event=>{
  event.preventDefault();
  const form=event.currentTarget;
  const button=form.querySelector('button[type="submit"]');
  const values=new FormData(form);
  button.disabled=true;
  const errorBox=form.querySelector('#price-error');
  errorBox.textContent='';
  try{
   await api('/api/admin/product-prices',{id:product.id,price:values.get('price'),
    offer_amount:values.get('offer_amount'),offer_until:values.get('offer_until'),
    options:Object.fromEntries(options.map((option,index)=>[option.id,values.get('option-'+index)]))});
   $('#modal').close();
   toast(t('تم حفظ الأسعار','Prices saved'));
   await refresh();
  }catch(error){if(form.isConnected)errorBox.textContent=error.message;else toast(error.message)}
  finally{button.disabled=false}
 };
}
function offerFields(product){
 const amount=product.offer_price==null?'':product.offer_price/1000;
 return `<fieldset class="product-offer-fields"><legend>${t('عرض على المنتج','Product offer')}</legend>
 ${priceField('offer_amount',t('سعر العرض (ر.ع.)','Offer price (OMR)'),amount,false)}
 ${field('offer_until',t('آخر يوم للعرض (اختياري)','Offer end date (optional)'),product.offer_until,'date',false)}
 <p>${t('اترك التاريخ فارغاً لعرض دائم. اترك سعر العرض فارغاً لإزالته. ينتهي العرض بعد نهاية اليوم المحدد بتوقيت عُمان، ويسري على الخيارات التي يزيد سعرها العادي عن سعر العرض.','Leave the date blank for an ongoing offer. Clear the offer price to remove it. A dated offer runs through the end of that day in Oman and applies to options with a higher regular price.')}</p>
 </fieldset>`;
}
function productForm(p={}){modal(`<h2>${t('بيانات المنتج','Product details')}</h2><form id="product-form"><div class="form-grid">${field('name',t('الاسم العربي','Arabic name'),p.name)}${field('name_en',t('الاسم الإنجليزي','English name'),p.name_en|| (p.id?seedNames[p.id-1]||'':''),'text',false)}${priceField('price',t('سعر البيع (ر.ع.)','Selling price (OMR)'),(p.price||0)/1000)}${offerFields(p)}<label>${t('التكلفة (ر.ع.) — اتركها فارغة إن لم تُعرف','Cost (OMR) — leave blank if unknown')}<input name="cost" type="text" inputmode="decimal" dir="ltr" value="${p.cost_known?(p.cost||0)/1000:''}"></label><div class="product-stock-editor"><label><span id="product-stock-label">${t('المخزون','Stock')}</span><input name="stock" type="number" min="0" step="1" value="${esc(p.stock||0)}" required></label><button type="button" id="edit-option-stock" hidden>${t('تعديل مخزون الخيارات','Edit option stock')}</button></div>${field('emoji',t('رمز الغلاف','Cover symbol'),p.emoji||'📚')}<fieldset class="age-picker category-picker"><legend>${t('الفئات','Categories')}</legend><p>${t('اختر كل الفئات المناسبة. تُدرج الكتب القماشية والكرتونية وذات الغلاف الصلب ضمن الكتب أيضاً.','Select all suitable categories. Fabric, board and hardcover books also appear under Books.')}</p><div>${categoryChoices.map(key=>`<label><input type="checkbox" name="categories" value="${key}" ${productCategories(p).includes(key)?'checked':''}><span>${categoryLabel(key)}</span></label>`).join('')}</div></fieldset><fieldset class="age-picker"><legend>${t('الفئات العمرية','Age ranges')}</legend><p>${t('اختر كل الفئات المناسبة للمنتج. يمكنك اختيار أكثر من فئة، أو تركها فارغة إذا لم تُحدد بعد.','Select every suitable age range. You can select more than one, or leave all unchecked if not specified yet.')}</p><div>${ageRanges.map(age=>`<label><input type="checkbox" name="ages" value="${age}" ${productAges(p).includes(age)?'checked':''}><span><bdi>${age}</bdi> ${t('سنوات','years')}</span></label>`).join('')}</div></fieldset><label>${t('لغة المنتج','Product language')}<select name="language"><option value="العربية">${t('العربية','Arabic')}</option><option value="English">${t('الإنجليزية','English')}</option></select></label></div><fieldset class="option-picker"><legend>${t('خيارات المنتج','Product options')}</legend><p class="photo-help">${t('عدّل مخزون كل خيار هنا. تُحسب المجموعات الكاملة تلقائيًا من مخزون الكتب التي تضمها. اترك سعر الخيار فارغاً لاستخدام سعر المنتج.','Edit stock for each option here. Bundle availability is calculated from the stock of its books. Leave an option price blank to use the product price.')}<br>${t('تكلفة المنتج الأساسية تُستخدم لكل الخيارات.','The product unit cost applies to all options.')}</p><div id="option-editor"></div><button type="button" id="add-product-option">+ ${t('إضافة خيار','Add option')}</button><div id="archived-option-editor"></div></fieldset><fieldset class="photo-picker"><legend>${t('صور المنتج','Product photos')}</legend><button type="button" id="upload-product-photos">${t('رفع صور من الجهاز','Upload photos from device')}</button><input id="product-photo-files" type="file" accept="image/jpeg,image/png,image/webp" multiple hidden><p class="photo-help">${t('حتى ٣٠ صورة للمنتج، و١٠ صور لكل دفعة. JPG أو PNG أو WebP، حتى ٨ ميغابايت للصورة و٢٠ ميغابايت للدفعة. اختر الصورة الرئيسية من المعاينات.','Up to 30 photos per product, 10 per upload. JPG, PNG or WebP; up to 8 MB per photo and 20 MB per batch. Choose the main photo from the previews.')}</p><div id="photo-upload-status" role="status"></div><div id="product-photo-previews"></div><label>${t('أو أضف رابط صورة (اختياري)','Or add an image link (optional)')}<input name="image_url" type="text" placeholder="https://…"></label><button type="button" id="add-photo-link">${t('إضافة الرابط','Add link')}</button></fieldset><label>${t('الوصف العربي','Arabic description')}<textarea name="description" ${p.id?'':'required'} maxlength="10000">${esc(p.description||'')}</textarea></label><label>${t('الوصف الإنجليزي','English description')}<textarea name="description_en" maxlength="10000">${esc(p.description_en||'')}</textarea></label><button type="submit">${t('حفظ المنتج','Save product')}</button></form>`);$('#product-form').elements.language.value=p.language==='English'?'English':'العربية';$('#product-form').elements.language.onchange=e=>{if(e.target.value==='English')$('#product-form input[name=categories][value=english]').checked=true};$$('#product-form input[name=categories]').forEach(input=>input.onchange=()=>{if(['fabric-books','board-books','hardcover-books'].includes(input.value)&&input.checked)$('#product-form input[name=categories][value=books]').checked=true});const photoEditor=setupProductPhotos($('#product-form'),p);const optionEditor=setupProductOptions($('#product-form'),p);$('#product-form').onsubmit=async e=>{e.preventDefault();try{await api('/api/admin/product',{...Object.fromEntries(new FormData(e.target)),ages:new FormData(e.target).getAll('ages'),categories:new FormData(e.target).getAll('categories'),images:photoEditor.getImages(),options:optionEditor.getOptions(),id:p.id});$('#modal').close();await refresh()}catch(err){toast(err.message)}}}
function purchaseForm(){modal(`<h2>${t('أمر شراء مورد','Supplier purchase order')}</h2><form id="purchase-form"><label>${t('المنتج','Product')}<select name="product_id">${adminData.products.map(p=>`<option value="${p.id}">${esc(pname(p))}</option>`).join('')}</select></label><label id="purchase-option-row" hidden>${t('الخيار','Option')}<select name="option_id"></select></label>${field('supplier',t('اسم المورد','Supplier'))}${field('quantity',t('الكمية المستلمة','Quantity received'),1,'number')}${field('unit_cost',t('تكلفة الوحدة (ر.ع.)','Unit cost (OMR)'),0,'number')}<label>${t('الحالة','Status')}<select name="status"><option value="ordered">${t('قيد الانتظار','Ordered — awaiting delivery')}</option><option value="received">${t('تم الاستلام','Already received')}</option></select></label><button type="submit">${t('تسجيل الاستلام','Receive stock')}</button></form>`);const purchaseFormElement=$('#purchase-form');const updatePurchaseOptions=()=>{const product=adminData.products.find(p=>p.id===+purchaseFormElement.elements.product_id.value),options=optionsFor(product);$('#purchase-option-row').hidden=!options.length;purchaseFormElement.elements.option_id.innerHTML='<option value="">'+t('اختر الخيار','Choose option')+'</option>'+options.map(o=>`<option value="${o.id}">${esc(o.label)}</option>`).join('');purchaseFormElement.elements.option_id.required=options.length>0};purchaseFormElement.elements.product_id.onchange=updatePurchaseOptions;updatePurchaseOptions();$('#purchase-form').onsubmit=async e=>{e.preventDefault();try{await api('/api/admin/purchase',Object.fromEntries(new FormData(e.target)));$('#modal').close();await refresh()}catch(err){toast(err.message)}}}
async function receivePurchase(id){const purchase=adminData.purchases.find(p=>p.id===id),product=adminData.products.find(p=>p.id===purchase.product_id)||{options:purchase.product_options||[]},options=optionsFor(product).filter(o=>!o.components);if(options.length&&!options.some(o=>o.id===purchase.option_id)){modal(`<h2>${t('اختر خيار الاستلام','Choose the option received')}</h2><form id="receive-option-form"><select name="option_id" required>${options.map(o=>`<option value="${o.id}">${esc(o.label)}</option>`).join('')}</select><button type="submit">${t('تسجيل الاستلام','Receive stock')}</button></form>`);$('#receive-option-form').onsubmit=async e=>{e.preventDefault();try{await api('/api/admin/receive',{id,option_id:e.target.elements.option_id.value});$('#modal').close();await refresh()}catch(error){toast(error.message)}};return}await api('/api/admin/receive',{id});await refresh()}
async function loadProducts(){products=await api('/api/products');render()}
async function refresh(){await Promise.all([loadAdmin(),loadProducts()]);renderAdmin()}
translate();Promise.all([loadProducts(),api('/api/settings').then(s=>settings=s)]).catch(e=>toast(e.message));

function categoryLabel(value){const labels={'books':['كتب للصغار','Books'],'toys':['لعب واكتشاف','Toys'],'fabric-books':['كتب قماشية','Fabric books'],'board-books':['كتب كرتونية','Board books'],'cards':['بطاقات','Cards'],'hardcover-books':['كتب بغلاف صلب','Hardcover books'],'english':['الإنجليزية','English'],'starting-school':['التهيئة للمدرسة','Starting school'],'new-baby':['التهيئة لطفل جديد','Welcoming a new baby'],'potty-training':['التهيئة للحمام','Potty training']};const label=labels[value]||labels.books;return t(...label)}

function discountSummary(order){
 const delivery=order.delivery_fee==null?'':`<p>${t('رسوم التوصيل','Delivery fee')}: ${price(order.delivery_fee)}</p>`;
 return `<p>${t('مجموع المنتجات','Product subtotal')}: ${price(order.subtotal??order.total)}</p>${order.discount?`<p>${t('الخصم','Discount')} (${esc(order.promo_code)}): −${price(order.discount)}</p>`:''}${delivery}<p><strong>${order.delivery_fee==null?t('الإجمالي قبل التوصيل','Total before delivery'):t('الإجمالي شامل التوصيل','Total including delivery')}: ${price(order.total_due??order.total)}</strong></p>`;
}
function promoPayload(p){return {...p,value:p.value/(p.kind==='percent'?100:1000),minimum:p.minimum/1000,active:!!p.active}}
function promoPanel(){return `<button id="new-promo">+ ${t('إضافة رمز خصم','Add promo code')}</button><p class="notice">${t('خصم بنسبة مئوية أو مبلغ ثابت بالريال العُماني. يمكن تحديد حد أدنى للسلة وتاريخ انتهاء بتوقيت عُمان. يمكن استخدام رمز واحد لكل طلب. تشمل الإحصاءات جميع الطلبات منذ البداية، بما فيها المعلّقة، باستثناء الملغاة ومنتهية الصلاحية.','Offer a percentage or fixed OMR discount, with an optional minimum cart value and expiry date in Oman. One code per order. All-time totals include pending orders and exclude cancelled and expired orders.')}</p><div class="table-wrap"><table><thead><tr>${[t('الرمز','Code'),t('الخصم','Discount'),t('عدد الطلبات','Orders'),t('إجمالي الخصومات','Total discounted'),t('الحد الأدنى','Minimum cart'),t('الانتهاء','Expiry'),t('الحالة','Status'),''].map(s=>`<th>${s}</th>`).join('')}</tr></thead><tbody>${(adminData.promos||[]).map(p=>`<tr><td><bdi>${esc(p.code)}</bdi></td><td>${p.kind==='percent'?p.value/100+'%':price(p.value)}</td><td>${p.order_count}</td><td><bdi>${price(p.total_discount)}</bdi></td><td>${price(p.minimum)}</td><td>${esc(p.expires_on||'—')}</td><td>${p.active?t('مفعّل','Enabled'):t('معطّل','Disabled')}</td><td><button data-promo-edit="${esc(p.code)}">${t('تعديل','Edit')}</button> <button data-promo-toggle="${esc(p.code)}">${p.active?t('تعطيل','Disable'):t('تفعيل','Enable')}</button></td></tr>`).join('')||`<tr><td colspan="8">${t('لم تُضف رموز خصم بعد','No promo codes yet.')}</td></tr>`}</tbody></table></div>`}
function bindPromos(){
 $('#new-promo').onclick=()=>promoForm();
 $$('[data-promo-edit]').forEach(b=>b.onclick=()=>promoForm(adminData.promos.find(p=>p.code===b.dataset.promoEdit)));
 $$('[data-promo-toggle]').forEach(b=>b.onclick=async()=>{const p=adminData.promos.find(p=>p.code===b.dataset.promoToggle);b.disabled=true;try{await api('/api/admin/promo',{...promoPayload(p),active:!p.active});await refresh()}catch(error){toast(error.message);b.disabled=false}});
}
function promoForm(p=null){
 const data=p?promoPayload(p):{kind:'percent',value:'',minimum:0,expires_on:'',active:true};
 modal(`<h2>${t('رمز خصم','Promo code')}</h2><form id="promo-form"><label>${t('الرمز (حروف إنجليزية وأرقام)','Code (English letters and numbers)')}<input name="code" value="${esc(p?.code||'')}" required pattern="[A-Za-z0-9_-]{3,32}" maxlength="32" dir="ltr" ${p?'readonly':''}></label><label>${t('نوع الخصم','Discount type')}<select name="kind"><option value="percent">${t('نسبة مئوية','Percentage')}</option><option value="fixed">${t('مبلغ ثابت (ر.ع.)','Fixed amount (OMR)')}</option></select></label>${field('value',t('قيمة الخصم','Discount value'),data.value,'number')}${field('minimum',t('الحد الأدنى للسلة (ر.ع.)','Minimum cart (OMR)'),data.minimum,'number')}${field('expires_on',t('تاريخ الانتهاء (اختياري، بتوقيت عُمان)','Expiry date (optional, Oman time)'),data.expires_on,'date',false)}<label><input type="checkbox" name="active" ${data.active?'checked':''}> ${t('مفعّل','Enabled')}</label><button type="submit">${t('حفظ الرمز','Save code')}</button></form>`);
 const form=$('#promo-form');form.elements.kind.value=data.kind;
 const limits=()=>{const percent=form.elements.kind.value==='percent';form.elements.value.step=percent?'0.01':'0.001';form.elements.value.min=percent?'0.01':'0.001';if(percent)form.elements.value.max='100';else form.elements.value.removeAttribute('max')};limits();form.elements.kind.onchange=limits;
 form.onsubmit=async e=>{e.preventDefault();const button=form.querySelector('button[type=submit]');button.disabled=true;try{await api('/api/admin/promo',{...Object.fromEntries(new FormData(form)),active:form.elements.active.checked});$('#modal').close();await refresh()}catch(error){toast(error.message);button.disabled=false}};
}

const categoryChoices=['books','fabric-books','board-books','cards','hardcover-books','english','toys','starting-school','new-baby','potty-training'];
function productCategories(p){const values=Array.isArray(p.categories)?p.categories:p.category?.startsWith('[')?JSON.parse(p.category):[p.category||'books'];return [...new Set([...values,...(p.language==='English'?['english']:[]),...(values.some(v=>['fabric-books','board-books','hardcover-books'].includes(v))?['books']:[])])]}

let itemSalesProduct='',itemSalesPeriod='all',itemSalesDate=omanToday(),itemSalesStart=omanToday(),itemSalesEnd=omanToday(),itemSalesRequest=0;
function renderProductSales(){
 const entries=new Map(adminData.products.map(p=>[String(p.id),{id:p.id,name:pname(p),hidden:!p.active}]));
 for(const order of adminData.orders)for(const line of order.lines)if(!entries.has(String(line.product_id)))entries.set(String(line.product_id),{id:line.product_id,name:line.name,deleted:true});
 const list=[...entries.values()].sort((a,b)=>a.name.localeCompare(b.name,lang==='ar'?'ar':'en'));
 if(itemSalesProduct&&!entries.has(itemSalesProduct))itemSalesProduct='';
 const periods=[['all',t('تراكمي — كل الفترات','Cumulative — all time')],['day',t('يومي','Daily')],['week',t('أسبوعي','Weekly')],['month',t('شهري','Monthly')],['year',t('سنوي','Yearly')],['custom',t('فترة مخصصة','Custom date range')]];
 const type=itemSalesPeriod==='month'?'month':itemSalesPeriod==='year'?'number':'date',value=itemSalesPeriod==='month'?itemSalesDate.slice(0,7):itemSalesPeriod==='year'?itemSalesDate.slice(0,4):itemSalesDate;
 $('#product-sales').innerHTML=`<h2>${t('كم قطعة بعت من هذا المنتج؟','How many units did this product sell?')}</h2><p class="inventory-note">${t('اختر المنتج والفترة بشكل مستقل عن الإحصائيات العامة. تُجمع كل خيارات المنتج وتُحسب الطلبات المدفوعة والمكتملة فقط، بتوقيت عُمان.','Choose a product and period independently of the general statistics. All product options are combined. Only paid and processed orders count, using Oman time.')}</p><div class="stats-filters"><label>${t('المنتج','Product')}<select id="item-sales-product"><option value="">${t('اختر المنتج','Choose product')}</option>${list.map(p=>`<option value="${p.id}" ${String(p.id)===itemSalesProduct?'selected':''}>${esc(p.name)} · #${p.id}${p.deleted?' · '+t('محذوف — سجل المبيعات','Deleted — sales history'):p.hidden?' · '+t('مخفي','Hidden'):''}</option>`).join('')}</select></label><label>${t('الفترة','Period')}<select id="item-sales-period">${periods.map(([key,label])=>`<option value="${key}" ${key===itemSalesPeriod?'selected':''}>${label}</option>`).join('')}</select></label>${itemSalesPeriod==='custom'?`<label>${t('من تاريخ','From date')}<input id="item-sales-start" type="date" value="${itemSalesStart}" required></label><label>${t('إلى تاريخ (شامل)','To date (inclusive)')}<input id="item-sales-end" type="date" value="${itemSalesEnd}" required></label>`:itemSalesPeriod==='all'?'':`<label>${itemSalesPeriod==='week'?t('اختر أي يوم في الأسبوع','Choose any day in the week'):t('التاريخ','Date')}<input id="item-sales-date" type="${type}" value="${value}" ${type==='number'?'min="1900" max="9998" step="1"':''}></label>`}<button id="item-sales-refresh" type="button">${t('عرض المبيعات','Show sales')}</button></div><div id="item-sales-result" aria-live="polite"></div>`;
 $('#item-sales-product').onchange=e=>{itemSalesProduct=e.target.value;loadProductSales()};
 $('#item-sales-period').onchange=e=>{itemSalesPeriod=e.target.value;renderProductSales()};
 if($('#item-sales-date'))$('#item-sales-date').onchange=e=>{if(!e.target.value||!e.target.validity.valid)return;itemSalesDate=itemSalesPeriod==='month'?e.target.value+'-01':itemSalesPeriod==='year'?e.target.value+'-01-01':e.target.value;loadProductSales()};
 if($('#item-sales-start'))$('#item-sales-start').onchange=e=>{itemSalesStart=e.target.value;loadProductSales()};
 if($('#item-sales-end'))$('#item-sales-end').onchange=e=>{itemSalesEnd=e.target.value;loadProductSales()};
 $('#item-sales-refresh').onclick=loadProductSales;loadProductSales();
}
async function loadProductSales(){
 const ticket=++itemSalesRequest,result=$('#item-sales-result');if(!result)return;
 if(!itemSalesProduct){result.innerHTML=`<p>${t('اختر منتجاً لعرض عدد القطع المباعة.','Choose a product to see units sold.')}</p>`;return}
 result.setAttribute('aria-busy','true');result.innerHTML=`<p>${t('جارٍ حساب المبيعات…','Calculating sales…')}</p>`;
 const value=itemSalesPeriod==='month'?itemSalesDate.slice(0,7):itemSalesPeriod==='year'?itemSalesDate.slice(0,4):itemSalesDate;
 try{const data=await api('/api/admin/product-sales?'+new URLSearchParams({product_id:itemSalesProduct,period:itemSalesPeriod,...(itemSalesPeriod==='custom'?{start:itemSalesStart,end:itemSalesEnd}:itemSalesPeriod==='all'?{}:{date:value})}));
 if(ticket!==itemSalesRequest||!adminData||$('#admin').hidden)return;
 result.innerHTML=`<p><strong>${esc(lang==='en'&&data.name_en?data.name_en:data.name)}</strong> · ${data.start_date?data.start_date+' → '+data.end_date:t('كل الفترات','All time')}</p><div class="metrics"><div>${t('القطع المباعة','Units sold')}<strong data-product-stat="units">${data.units}</strong></div><div>${t('الطلبات المكتملة التي تضمنت المنتج','Completed orders containing product')}<strong data-product-stat="orders">${data.orders}</strong></div><div>${t('مبيعات المنتج بعد الخصم','Product sales after discounts')}<strong data-product-stat="revenue">${price(data.revenue)}</strong></div></div><p class="inventory-note">${t('تُستخدم تواريخ إكمال الطلبات. التوصيل غير داخل في مبيعات المنتج.','Uses order completion dates. Delivery is excluded from product sales.')}${data.legacy_order_dates?' '+t('بعض السجلات القديمة تستخدم تاريخ الإنشاء لغياب تاريخ الإكمال.','Some older records use creation dates because completion dates are unavailable.'):''}</p>`;
 }catch(error){if(ticket===itemSalesRequest&&adminData)result.innerHTML=`<p class="notice">${esc(error.message)}</p>`}finally{if(ticket===itemSalesRequest)result.removeAttribute('aria-busy')}
}

async function recordStorefrontVisit(){
 try{
  const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Muscat',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
  const previous=JSON.parse(localStorage.getItem('storefront-visit')||'null');
  if(previous?.day===day&&previous.sent)return;
  const browserId=previous?.day===day?previous.id:crypto.randomUUID().replaceAll('-','');
  localStorage.setItem('storefront-visit',JSON.stringify({day,id:browserId,sent:false}));
  await api('/api/storefront-visit',{browser_id:browserId});
  localStorage.setItem('storefront-visit',JSON.stringify({day,id:browserId,sent:true}));
 }catch{}
}

let storefrontVisitorRange=30;
async function loadStorefrontVisitors(){
 const panel=$('#storefront-visitors');
 panel.textContent=t('جارٍ تحميل أعداد الزوار…','Loading visitor counts…');
 try{
  const data=await api('/api/admin/visitors');
  const counts=new Map(data.days.map(row=>[row.day,row.visitors]));
  const today=Date.parse(data.today);
  const dates=Array.from({length:90},(_,index)=>new Date(today-(89-index)*86400000).toISOString().slice(0,10))
   .filter(day=>day>=data.started_on);
  const draw=()=>{
   const rows=dates.slice(-storefrontVisitorRange).map(day=>({day,count:counts.get(day)||0}));
   const peak=Math.max(1,...rows.map(row=>row.count));
   panel.innerHTML=`<h2>${t('زوار المتجر يومياً','Daily storefront visitors')}</h2>
    <p>${t('يُحسب كل متصفح مرة واحدة يومياً بتوقيت مسقط. بدأ التسجيل في','Each browser counts once per day in Muscat time. Tracking started on')} <bdi>${esc(data.started_on)}</bdi>.</p>
    <label>${t('الفترة','Date range')} <select id="visitor-range">${[7,30,90].map(n=>`<option value="${n}" ${n===storefrontVisitorRange?'selected':''}>${n} ${t('أيام','days')}</option>`).join('')}</select></label>
    <button type="button" id="visitor-refresh">${t('تحديث','Refresh')}</button>
    <table><thead><tr><th scope="col">${t('التاريخ','Date')}</th><th scope="col">${t('عدد الزوار','Visitors')}</th></tr></thead>
    <tbody>${rows.slice().reverse().map(({day,count})=>`<tr><th scope="row"><bdi>${day}</bdi></th><td><meter min="0" max="${peak}" value="${count}" style="width:min(60%, 22rem)" aria-label="${t('الزوار','Visitors')}"></meter> <strong>${count}</strong></td></tr>`).join('')}</tbody></table>`;
   panel.querySelector('#visitor-range').onchange=event=>{storefrontVisitorRange=Number(event.target.value);draw()};
   panel.querySelector('#visitor-refresh').onclick=loadStorefrontVisitors;
  };
  draw();
 }catch(error){panel.textContent=error.message}
}
recordStorefrontVisit();

