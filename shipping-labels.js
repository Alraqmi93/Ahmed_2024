/* Arabic thermal-label editor and print preview. No external barcode service. */
const ShippingLabels = (() => {
 const titles={sender:'رقم المرسل',phone:'رقم المستلم',wilayat:'الولاية',delivery:'التوصيل',payment:'حالة الدفع',barcode:'رقم الطلب',customer:'اسم المستلم',address:'العنوان',order:'رقم الطلب',amount:'المبلغ المطلوب تحصيله (ر.ع.)',social:'انستغرام',thanks:'',custom:'عنوان إضافي'};
 const sources={sender:'Sender phone',phone:'Recipient phone',wilayat:'Wilayat',delivery:'Delivery method',payment:'Payment status',barcode:'Order barcode',customer:'Customer name',address:'Delivery address',order:'Order number',amount:'Amount to collect',social:'Social media',thanks:'Thank-you message',custom:'Custom fixed text'};
 const defaults=()=>({width:100,height:150,margin:3,font_size:13,sender:'',show_logo:true,logo:'/brand-logo.png',social:'@lil.marvels.om',thanks:'شكراً لتسوقكم معنا ♡',sections:['sender','phone','wilayat','delivery','payment','barcode','social','thanks'].map(source=>({source,title:titles[source],text:''}))});
 const sample={id:12345,customer:'اسم العميل',phone:'+96890000000',wilayat:'السيب',address:'العنوان التفصيلي',delivery_method:'home',status:'paid',total:5000,delivery_fee:2000};
 const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const copy=o=>JSON.parse(JSON.stringify(o));
 const label=(ar,en)=>t(ar,en);
 // ISO/IEC 15417 Code 128 symbol patterns (alternating black/white widths).
 const patterns='212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 211232 2331112'.split(' ');
 function barcodeSymbols(value){
  value=String(value);
  if(!/^[ -~]+$/.test(value)||value.length>64)throw new Error('Invalid barcode value');
  // Use compact Code C for even-length numeric order IDs; otherwise Code B.
  const numeric=/^(?:\d{2})+$/.test(value);
  const start=numeric?105:104;
  const data=numeric?value.match(/../g).map(Number):[...value].map(c=>c.charCodeAt(0)-32);
  const check=(start+data.reduce((sum,v,i)=>sum+v*(i+1),0))%103;
  return [start,...data,check,106];
 }
 function barcode(value){
  const symbols=barcodeSymbols(value);
  const quiet=10;let x=quiet,bars='';
  for(const s of symbols){
   [...patterns[s]].forEach((n,i)=>{const w=Number(n);if(i%2===0)bars+='<rect x="'+x+'" y="0" width="'+w+'" height="48"/>';x+=w});
  }
  const modules=x+quiet;
  return '<svg class="sl-barcode" data-modules="'+modules+'" viewBox="0 0 '+modules+' 48" preserveAspectRatio="none" role="img" aria-label="Code 128 '+escape(value)+'" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges"><rect width="'+modules+'" height="48" fill="white"/><g fill="black">'+bars+'</g></svg>';
 }
 function amount(order){
  if(['paid','completed'].includes(order.status))return '0.000';
  if(!['new','confirmed'].includes(order.status)||order.delivery_fee==null||!Number.isFinite(order.total))return '';
  return ((order.total+order.delivery_fee)/1000).toFixed(3);
 }
 function options(values,selected){
  return '<div class="sl-options">'+values.map(([k,v])=>'<span><i class="sl-check '+(k===selected?'checked':'')+'" aria-label="'+(k===selected?'✓':'')+'">'+(k===selected?'✓':'')+'</i>'+v+'</span>').join('')+'</div>';
 }
 function recipientPhone(value){
  const text=String(value??'').trim();
  // Normalize only complete Omani international numbers for sticker display.
  // Keep local/foreign numbers and the original order record unchanged.
  const match=text.replace(/[\s()-]/g,'').match(/^\+?968(\d{8})$/);
  return match?'+968 '+match[1]:text;
 }
 function sectionContent(section,config,order){
  const key=section.source, title=escape(section.title);
  const titleHtml=title?'<div class="sl-field-title">'+title+'</div>':'';
  let content='';
  if(key==='delivery'){
   content=options([['office','المكتب'],['home','المنزل']],order.delivery_method);
  }else if(key==='payment'){
   const status=['paid','completed'].includes(order.status)?'paid':['new','confirmed'].includes(order.status)?'unpaid':'';
   content=options([['paid','مدفوع'],['unpaid','غير مدفوع']],status);
  }else if(key==='barcode'){
   return '<section class="sl-bc-section">'+titleHtml+barcode(String(order.id))+'<div class="sl-bc-text" dir="ltr">'+escape(order.id)+'</div></section>';
  }else{
   const values={sender:config.sender,phone:recipientPhone(order.phone),wilayat:order.wilayat,customer:order.customer,address:order.address,order:'#'+order.id,amount:amount(order),social:config.social,thanks:config.thanks,custom:section.text};
   const text=values[key]||'—';
   const dir=['sender','phone','order','amount','social'].includes(key)?'ltr':'auto';
   content='<div class="sl-field-value" dir="'+dir+'">'+escape(text)+'</div>';
   if(key==='social'||key==='thanks')return '<section class="sl-footer-line '+(key==='social'?'sl-social-line':'')+'">'+titleHtml+content+'</section>';
  }
  return '<section class="sl-field '+(['delivery','payment'].includes(key)?'sl-choices':section.deliveryNote?'sl-note':'')+'">'+titleHtml+content+'</section>';
 }
 function dimensions(config){
  return '--sl-w:'+Number(config.width)+'mm;--sl-h:'+Number(config.height)+'mm;--sl-m:'+Number(config.margin)+'mm;--sl-font:'+Number(config.font_size)+'pt';
 }
 function renderLabel(config,order){
  // File URLs are constrained server-side to the store logo or validated raster uploads.
  const logo=config.logo=== '/brand-logo.png'||/^\/uploads\/[a-f0-9]{64}\.(jpg|png|webp)$/.test(config.logo)?config.logo:'/brand-logo.png';
  const sections=config.sections.slice();
  const wilayat=sections.findIndex(s=>s.source==='wilayat');
  if(wilayat>=0 && order.address?.trim() && !sections.some(s=>s.source==='address')){
   sections.splice(wilayat+1,0,{source:'address',title:'ملاحظات التوصيل',deliveryNote:true});
  }
  return '<article class="sl-label" lang="ar" dir="rtl" style="'+dimensions(config)+'">'+
   (config.show_logo?'<div class="sl-brand"><img src="'+escape((typeof location==='object'?location.origin:'')+logo)+'" alt="" /><div dir="ltr">lil.Marvels<small>Little Marvels</small></div></div>':'')+
   '<div class="sl-sections">'+sections.map(s=>sectionContent(s,config,order)).join('')+'</div></article>';
 }
 function fitProblems(root){
  const overflow=[...root.querySelectorAll('.sl-label')].filter(el=>el.scrollHeight>el.clientHeight+2||el.scrollWidth>el.clientWidth+2).length;
  const narrow=[...root.querySelectorAll('.sl-barcode')].filter(svg=>svg.getBoundingClientRect().width/Number(svg.dataset.modules)<0.25*96/25.4).length;
  // Each barcode includes its minimum 10-module white quiet zone on both ends.
  return {overflow,narrow};
 }
 const fitText=({overflow,narrow})=>[overflow?label('بعض البيانات لا تتسع ضمن الملصق. زد المقاس أو قلّل الأقسام أو حجم الخط.','Some content does not fit. Increase the label size or reduce sections or font size.'):null,narrow?label('الباركود ضيق جداً. زد عرض الملصق.','The barcode is too narrow. Increase the label width.'):null].filter(Boolean).join(' ');
 function settingsPanel(config){
  return '<section class="sl-settings"><div class="section-top"><div><h2>'+label('إعدادات ملصق الشحن','Shipping label settings')+'</h2><p class="inventory-note">'+label('إعدادات عامة لجميع الطلبات · Marklife U4','Global settings for all orders · Marklife U4')+'</p></div></div><div class="sl-settings-grid"><form id="sl-form"><div class="sl-settings-card"><h3>'+label('المقاس والطباعة','Size & printing')+'</h3><div class="form-grid">'+
   [['width',label('العرض (مم)','Width (mm)'),40,110],['height',label('الارتفاع (مم)','Height (mm)'),30,300],['margin',label('الهامش (مم)','Margin (mm)'),1,10],['font_size',label('حجم الخط (نقطة)','Font size (pt)'),8,24]].map(([key,title,min,max])=>'<label>'+title+'<input name="'+key+'" type="number" min="'+min+'" max="'+max+'" step="0.1" required dir="ltr" value="'+escape(config[key])+'"></label>').join('')+
   '</div><label>'+label('رقم المرسل','Sender phone number')+'<input name="sender" type="tel" maxlength="40" dir="ltr" placeholder="+968" value="'+escape(config.sender)+'"></label><label>'+label('حساب التواصل','Social media handle')+'<input name="social" maxlength="100" dir="ltr" value="'+escape(config.social)+'"></label><label>'+label('عبارة الشكر','Thank-you message')+'<input name="thanks" maxlength="200" value="'+escape(config.thanks)+'"></label><label class="sl-checkbox-label"><input type="checkbox" name="show_logo" '+(config.show_logo?'checked':'')+'>'+label('إظهار الشعار','Show logo')+'</label><div class="sl-editor-controls"><button type="button" id="sl-logo-upload">'+label('رفع شعار','Upload logo')+'</button><button type="button" id="sl-logo-default">'+label('الشعار الأصلي','Original logo')+'</button><input id="sl-logo-file" type="file" accept="image/jpeg,image/png,image/webp" hidden></div><p id="sl-upload-feedback" role="status"></p></div>'+
   '<div class="sl-settings-card"><h3>'+label('أقسام الملصق','Label sections')+'</h3><p class="inventory-note">'+label('أضف أو احذف أو أعد ترتيب الأقسام. ترتبط الحقول تلقائياً ببيانات الطلب.','Add, remove, or reorder sections. Order fields populate automatically.')+'</p><div id="sl-section-editor"></div><div class="sl-editor-controls"><select id="sl-add-source" aria-label="'+label('قسم جديد','New section')+'"></select><button type="button" id="sl-add-section">+ '+label('إضافة قسم','Add section')+'</button></div></div><div class="sl-editor-controls"><button type="submit">'+label('حفظ الإعدادات','Save label settings')+'</button><button type="button" id="sl-reset">'+label('استعادة الافتراضي','Restore defaults')+'</button></div><p id="sl-save-feedback" role="status"></p></form>'+
   '<aside class="sl-settings-card sl-preview-card"><div class="section-top"><h3>'+label('معاينة الملصق','Label preview')+'</h3><span id="sl-size"></span></div><p class="inventory-note">'+label('طلب تجريبي، ليس طلباً حقيقياً.','Sample order, not a real order.')+'</p><div id="sl-overflow" class="sl-warning" role="status"></div><div id="sl-preview"></div></aside></div></section>';
 }
 function bindSettings(saved){
  let config=copy(saved||defaults()),dirty=false,uploading=false;
  const form=document.getElementById('sl-form'),editor=document.getElementById('sl-section-editor'),preview=document.getElementById('sl-preview');
  const feedback=document.getElementById('sl-save-feedback');
  const sync=()=>{
   for(const key of ['width','height','margin','font_size'])config[key]=Number(form.elements[key].value);
   for(const key of ['sender','social','thanks'])config[key]=form.elements[key].value;
   config.show_logo=form.elements.show_logo.checked;
  };
  function markDirty(){dirty=true;feedback.textContent=label('تغييرات غير محفوظة','Unsaved changes');}
  function updatePreview(){
   sync();
   document.getElementById('sl-size').textContent=config.width+' × '+config.height+' mm';
   const valid=['width','height','margin','font_size'].every(k=>form.elements[k].validity.valid);
   const warning=document.getElementById('sl-overflow');
   if(!valid){preview.innerHTML='';warning.textContent=label('أدخل مقاسات صالحة.','Enter valid dimensions.');return}
   preview.innerHTML=renderLabel(config,sample);
   requestAnimationFrame(()=>{
    if(!preview.isConnected)return;
    const problems=fitText(fitProblems(preview));
    warning.textContent=problems||(!config.sender&&config.sections.some(s=>s.source==='sender')?label('أدخل رقم المرسل قبل الطباعة.','Enter the sender phone before printing.'):'');
   });
  }
  function drawSections(){
   editor.innerHTML=config.sections.map((section,i)=>'<div class="sl-section-edit"><div class="sl-section-top"><strong>'+escape(label(titles[section.source]||'عبارة الشكر',sources[section.source]))+'</strong><div class="sl-editor-controls"><button type="button" data-sl-move="-1" data-i="'+i+'" '+(i===0?'disabled':'')+' aria-label="'+label('نقل لأعلى','Move up')+'">↑</button><button type="button" data-sl-move="1" data-i="'+i+'" '+(i===config.sections.length-1?'disabled':'')+' aria-label="'+label('نقل لأسفل','Move down')+'">↓</button><button type="button" data-sl-remove="'+i+'" '+(config.sections.length===1?'disabled':'')+' aria-label="'+label('إزالة القسم','Remove section')+'">×</button></div></div><label>'+label('العنوان على الملصق','Heading on label')+'<input data-sl-title="'+i+'" value="'+escape(section.title)+'" maxlength="60"></label>'+(section.source==='custom'?'<label>'+label('النص الثابت','Fixed text')+'<input data-sl-text="'+i+'" maxlength="200" value="'+escape(section.text)+'"></label>':'')+'</div>').join('');
   const add=document.getElementById('sl-add-source');
   add.innerHTML=Object.keys(sources).filter(s=>s==='custom'||!config.sections.some(item=>item.source===s)).map(s=>'<option value="'+s+'">'+escape(label(titles[s]||'عبارة الشكر',sources[s]))+'</option>').join('');
   document.getElementById('sl-add-section').disabled=config.sections.length>=18;
  }
  form.addEventListener('input',event=>{
   if(event.target.matches('[data-sl-title]'))config.sections[Number(event.target.dataset.slTitle)].title=event.target.value;
   if(event.target.matches('[data-sl-text]'))config.sections[Number(event.target.dataset.slText)].text=event.target.value;
   if(event.target.id==='sl-add-source'||event.target.id==='sl-logo-file')return;
   markDirty();updatePreview();
  });
  form.addEventListener('change',e=>{if(e.target.name==='show_logo'){markDirty();updatePreview()}});
  editor.onclick=e=>{
   const button=e.target.closest('button');if(!button)return;
   sync();
   if('slRemove' in button.dataset){if(config.sections.length>1)config.sections.splice(Number(button.dataset.slRemove),1)}
   else if('slMove' in button.dataset){
    const i=Number(button.dataset.i),next=i+Number(button.dataset.slMove);
    if(next>=0&&next<config.sections.length)[config.sections[i],config.sections[next]]=[config.sections[next],config.sections[i]];
   }else return;
   markDirty();drawSections();updatePreview();
  };
  document.getElementById('sl-add-section').onclick=()=>{
   sync();const source=document.getElementById('sl-add-source').value;
   if(!source||config.sections.length>=18)return;
   config.sections.push({source,title:titles[source],text:''});markDirty();drawSections();updatePreview();
  };
  document.getElementById('sl-reset').onclick=()=>{
   if(!confirm(label('استعادة الإعدادات الافتراضية؟ احفظ لتطبيقها على جميع الطلبات.','Restore defaults? Save to apply them to all orders.')))return;
   config=defaults();for(const key of ['width','height','margin','font_size','sender','social','thanks'])form.elements[key].value=config[key];
   form.elements.show_logo.checked=true;markDirty();drawSections();updatePreview();
  };
  document.getElementById('sl-logo-default').onclick=()=>{config.logo='/brand-logo.png';markDirty();updatePreview()};
  const file=document.getElementById('sl-logo-file'),uploadFeedback=document.getElementById('sl-upload-feedback');
  const submit=form.querySelector('[type=submit]');
  document.getElementById('sl-logo-upload').onclick=()=>file.click();
  file.onchange=async()=>{
   if(!file.files.length||uploading)return;
   uploading=true;submit.disabled=true;uploadFeedback.textContent=label('جارٍ رفع الشعار…','Uploading logo…');
   try{
    const data=new FormData();data.append('photos',file.files[0]);const response=await fetch('/api/admin/upload',{method:'POST',body:data});const result=await response.json();
    if(!response.ok||!result.images?.length)throw Error(result.error||'Upload failed');
    config.logo=result.images[0];markDirty();updatePreview();uploadFeedback.textContent=label('تم الرفع. احفظ الإعدادات لتطبيق الشعار.','Uploaded. Save settings to apply the logo.');
   }catch(error){uploadFeedback.textContent=error.message}finally{uploading=false;submit.disabled=false;file.value=''}
  };
  form.onsubmit=async e=>{
   e.preventDefault();if(uploading)return;sync();submit.disabled=true;
   try{
    const savedConfig=await api('/api/admin/shipping-label-settings',config);
    if(adminData)adminData.shipping_label_settings=savedConfig;
    dirty=false;config=copy(savedConfig);
    if(form.isConnected){feedback.textContent=label('تم حفظ إعدادات الملصق العامة','Global label settings saved');updatePreview()}
    toast(label('تم الحفظ','Saved'));
   }catch(e){feedback.textContent=e.message}finally{submit.disabled=false}
  };
  drawSections();updatePreview();
 }
 // Image loading must never prevent shipment printing. Retry the original
 // shop logo, then retain the printed business name if images are unavailable.
 function waitForLabelImage(img,replacement){
  return new Promise(resolve=>{
   let timer,finished=false;
   const finish=ok=>{
    if(finished)return;
    finished=true;clearTimeout(timer);
    img.removeEventListener('load',loaded);img.removeEventListener('error',failed);
    resolve(ok);
   };
   const loaded=()=>finish(Boolean(img.naturalWidth));
   const failed=()=>finish(false);
   img.addEventListener('load',loaded);img.addEventListener('error',failed);
   timer=setTimeout(failed,3500);
   if(replacement)img.src=replacement;
   if(img.complete)finish(Boolean(img.naturalWidth));
  });
 }
 async function preparePrintLogos(doc,origin){
  const results=await Promise.all([...doc.querySelectorAll('.sl-brand img')].map(async img=>{
   if(await waitForLabelImage(img))return 'original';
   if(await waitForLabelImage(img,origin+'/brand-logo.png?label-logo=1'))return 'fallback';
   img.remove();return 'text-only';
  }));
  return {fallback:results.includes('fallback'),textOnly:results.includes('text-only')};
 }
 async function printOrders(ids){
  if(!ids.length)return;
  if(ids.length>500){toast(label('حدد ٥٠٠ طلب أو أقل في كل مرة.','Select 500 orders or fewer per print job.'));return;}
  // Open synchronously from the click so the browser does not block the print preview.
  const popup=window.open('','_blank');
  if(!popup){toast(label('اسمح بالنوافذ المنبثقة للمتجر.','Allow pop-ups for the store.'));return}
  const doc=popup.document;
  doc.open();doc.write('<!doctype html><html><head><meta charset="utf-8"><title>Little Marvels · Shipping labels</title></head><body><p style="font-family:Arial;padding:24px">'+escape(label('جارٍ تجهيز الملصقات…','Preparing shipping labels…'))+'</p></body></html>');doc.close();
  try{
   const response=await api('/api/admin/shipping-labels/print',{ids});
   if(popup.closed)return;
   const config=response.settings, orders=response.orders;
   const styleUrl=location.origin+'/shipping-labels.css?v=2';
   const title=label('ملصقات الشحن','Shipping labels');
   const senderMissing=config.sections.some(s=>s.source==='sender')&&!config.sender;
   doc.open();doc.write('<!doctype html><html lang="'+escape(lang)+'" dir="'+(lang==='ar'?'rtl':'ltr')+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+'</title><link rel="stylesheet" href="'+escape(styleUrl)+'"><style>@page{size:'+Number(config.width)+'mm '+Number(config.height)+'mm;margin:0}</style></head><body class="sl-print-document"><div class="sl-print-toolbar"><div><strong>'+escape(title)+'</strong><span>'+orders.length+' · '+config.width+' × '+config.height+' mm · Marklife U4</span></div><button type="button" id="sl-print-button" disabled>'+escape(label('طباعة الملصقات','Print stickers'))+'</button><button type="button" id="sl-print-close">'+escape(label('إغلاق','Close'))+'</button><p>'+escape(label('اختر Marklife U4، والمقاس المطابق، ومقياس 100%، وبدون رؤوس أو تذييلات.','Choose Marklife U4, matching paper size, 100% scale, and no headers or footers.'))+'</p><p id="sl-print-errors" role="status"></p></div><main class="sl-print-pages">'+orders.map(o=>renderLabel(config,o)).join('')+'</main></body></html>');doc.close();
   // Give the stylesheet time to apply without waiting indefinitely on an image.
   const error=doc.getElementById('sl-print-errors'),print=doc.getElementById('sl-print-button');
   doc.getElementById('sl-print-close').onclick=()=>popup.close();
   error.textContent=label('جارٍ تجهيز معاينة الطباعة…','Preparing print preview…');
   const ready=()=>new Promise(resolve=>{
    if(doc.readyState==='complete'){resolve();return}
    let timer;
    const done=()=>{clearTimeout(timer);popup.removeEventListener('load',done);resolve()};
    popup.addEventListener('load',done,{once:true});timer=setTimeout(done,5000);
   });
   await ready();if(popup.closed)return;
   const logos=await preparePrintLogos(doc,location.origin);
   if(popup.closed)return;
   if(doc.fonts)await Promise.race([doc.fonts.ready,new Promise(resolve=>setTimeout(resolve,2500))]);
   if(popup.closed)return;
   const check=()=>{
    const problems=fitText(fitProblems(doc));
    const styleReady=Boolean(doc.querySelector('link[rel="stylesheet"]')?.sheet);
    const styleProblem=styleReady?'':label('تعذّر تحميل تنسيق الملصق. أغلق المعاينة وحاول مجدداً.','The label stylesheet failed to load. Close the preview and try again.');
    const logoNotice=logos.textOnly?label('تعذّر تحميل صورة الشعار؛ ستطبع الملصقات باسم المتجر بدلاً منها.','Logo image unavailable; labels will print with the business name instead.'):logos.fallback?label('استُخدم شعار المتجر الأصلي بدلاً من الشعار غير المتاح.','The original store logo was used instead of the unavailable logo.'):null;
    error.textContent=[problems,styleProblem,logoNotice,senderMissing?label('تنبيه: رقم المرسل غير محدد في الإعدادات.','Note: sender phone is not configured.'):null].filter(Boolean).join(' ');
    print.disabled=Boolean(problems||styleProblem);
   };
   print.onclick=()=>{check();if(!print.disabled)popup.print()};
   check();popup.addEventListener('resize',check);
  }catch(error){
   if(popup.closed)return;
   doc.body.textContent=error.message;doc.body.style.cssText='padding:24px;font-family:Arial,sans-serif';
  }
 }
 return {defaults,renderLabel,barcodeSymbols,barcode,settingsPanel,bindSettings,printOrders,preparePrintLogos};
})();
if(typeof module==='object'&&module.exports)module.exports=ShippingLabels;
