"""Private, persistent shipping-label configuration and current order print data."""
import json
import math
import re
from product_photos import UPLOAD_PATTERN

SECTION_TITLES = {
    'sender': 'رقم المرسل', 'phone': 'رقم المستلم', 'wilayat': 'الولاية',
    'delivery': 'التوصيل', 'payment': 'حالة الدفع', 'barcode': 'رقم الطلب',
    'customer': 'اسم المستلم', 'address': 'العنوان', 'order': 'رقم الطلب',
    'amount': 'المبلغ المطلوب تحصيله (ر.ع.)', 'social': 'انستغرام',
    'thanks': '', 'custom': 'عنوان إضافي',
}
DEFAULT_SECTIONS = ('sender','phone','wilayat','delivery','payment','barcode','social','thanks')
PRINTABLE_STATUSES = ('new','confirmed','paid','completed')

def defaults():
    return {
        'width':100, 'height':150, 'margin':3, 'font_size':13,
        'sender':'', 'show_logo':True, 'logo':'/brand-logo.png',
        'social':'@lil.marvels.om', 'thanks':'شكراً لتسوقكم معنا ♡',
        'sections':[{'source':s,'title':SECTION_TITLES[s],'text':''} for s in DEFAULT_SECTIONS],
    }

def init(c):
    # Keep label settings separate: /api/settings and customer checkout return public settings.
    c.execute('CREATE TABLE IF NOT EXISTS shipping_label_config (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL)')

def _text(value, name, max_length):
    if not isinstance(value,str) or len(value)>max_length:
        raise ValueError(f'Invalid {name} / قيمة غير صالحة')
    return value.strip()

def _number(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError(f'{name}: {low}–{high}')
    return round(value, 1)

def validate(data):
    if not isinstance(data,dict):
        raise ValueError('Invalid label settings')
    config=defaults()
    for key,low,high in [('width',40,110),('height',30,300),('margin',1,10),('font_size',8,24)]:
        config[key]=_number(data.get(key),key,low,high)
    if 2*config['margin']+20>min(config['width'],config['height']):
        raise ValueError('Margins are too large for the label')
    for key,limit in [('sender',40),('social',100),('thanks',200)]:
        config[key]=_text(data.get(key),key,limit)
    logo=data.get('logo')
    if not isinstance(logo,str) or not (logo=='/brand-logo.png' or re.fullmatch(UPLOAD_PATTERN,logo)):
        raise ValueError('Choose the store logo or upload a logo')
    config['logo']=logo
    if not isinstance(data.get('show_logo'),bool):
        raise ValueError('Invalid logo setting')
    config['show_logo']=data['show_logo']
    sections=data.get('sections')
    if not isinstance(sections,list) or not 1<=len(sections)<=18:
        raise ValueError('Choose 1–18 sections / اختر من قسم إلى ١٨ قسماً')
    config['sections']=[]
    seen=set()
    for section in sections:
        if not isinstance(section,dict) or not isinstance(section.get('source'),str) or section['source'] not in SECTION_TITLES:
            raise ValueError('Invalid section source')
        source=section['source']
        if source!='custom' and source in seen:
            raise ValueError('Each order field can be added once')
        seen.add(source)
        title=_text(section.get('title',''),'section title',60)
        text=_text(section.get('text',''),'section text',200)
        config['sections'].append({'source':source,'title':title,'text':text if source=='custom' else ''})
    return config

def read(c):
    row=c.execute('SELECT config FROM shipping_label_config WHERE id=1').fetchone()
    return validate(json.loads(row[0])) if row else defaults()

def save(c,data):
    config=validate(data)
    c.execute('INSERT OR REPLACE INTO shipping_label_config(id,config) VALUES(1,?)',(json.dumps(config,ensure_ascii=False),))
    return config

def print_data(c,data):
    ids=data.get('ids') if isinstance(data,dict) else None
    if not isinstance(ids,list) or not 1<=len(ids)<=500 or any(type(i) is not int or not 1<=i<=2**53-1 for i in ids):
        raise ValueError('Choose 1–500 orders / اختر من طلب إلى ٥٠٠ طلب')
    ids=list(dict.fromkeys(ids))
    placeholders=','.join('?' for _ in ids)
    rows=c.execute(f'SELECT id,customer,phone,wilayat,address,delivery_method,status,total,delivery_fee FROM orders WHERE id IN ({placeholders})',ids)
    by_id={row['id']:dict(row) for row in rows}
    if any(i not in by_id or by_id[i]['status'] not in PRINTABLE_STATUSES for i in ids):
        raise ValueError('An order is no longer available for printing. Refresh orders. / حدّث الطلبات؛ أحدها غير متاح للطباعة.')
    return {'settings':read(c),'orders':[by_id[i] for i in ids]}
