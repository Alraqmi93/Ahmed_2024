"""Little Marvels: dependency-free storefront and inventory service."""
import os, json, sqlite3, secrets, hmac, time, re, threading
import logging
import purchase_costs
import shipping_labels
from contextlib import closing
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlsplit
from decimal import Decimal, InvalidOperation
from datetime import date
from delivery import GOVERNORATES, STANDARD_DELIVERY_FEES, WILAYAT_FEES, delivery_fee
from order_edit import edit_order
from order_expiry import archive_order, init_order_expiry, next_order_id, restock_order, restore_expired_order, start_order_expiry
from product_offers import active_offer, oman_today, save_offer, unit_price as selling_price
from product_photos import MAX_BODY, UPLOAD_PATTERN, save_uploads, valid_image_url
from product_categories import normalize_categories,stored_categories
from product_options import (read_options, active_options, selected_option, save_options, adjust_stock,
                             physical_stock, stock_components)

ROOT = Path(__file__).parent
DATA = Path(os.environ.get('DATA_DIR', '/workspace/ahmed-business-data'))
DATA.mkdir(parents=True, exist_ok=True)
PASSWORD = os.environ.get('ADMIN_PASSWORD', '')
SESSIONS = {}
ATTEMPTS = {}
UPLOAD_LOCK = threading.BoundedSemaphore(1)
AGE_RANGES = ('0–1','1–2','2–3','3–5','5–8')
LEGACY_AGES = {'0–2':('0–1','1–2'), '6–8':('5–8',)}

def normalize_ages(value):
    if isinstance(value,str):
        if value.startswith('['):
            value=json.loads(value)
        else:
            value=[] if value in ('','unspecified') else [value]
    if not isinstance(value,list) or any(not isinstance(age,str) for age in value):
        raise ValueError('Choose valid age ranges / اختر فئات عمرية صحيحة')
    expanded=[]
    for age in value:
        age=age.replace('-','–')
        if age in LEGACY_AGES:
            expanded.extend(LEGACY_AGES[age])
        elif age in AGE_RANGES:
            expanded.append(age)
        else:
            raise ValueError('Choose valid age ranges / اختر فئات عمرية صحيحة')
    return [age for age in AGE_RANGES if age in expanded]

def product_json(row):
    product=dict(row)
    product['categories']=normalize_categories(product['category'],product['language'])
    product['category']=product['categories'][0]
    product['ages']=normalize_ages(product['age'])
    # Keep the original single-age field usable by older clients.
    product['age']=product['ages'][0] if product['ages'] else 'unspecified'
    product['images']=json.loads(product.get('images','[]'))
    if product['image_url'] and product['image_url'] not in product['images']:
        product['images'].insert(0,product['image_url'])
    options=read_options(product)
    product['options']=[o for o in options if o.get('active',True)]
    product['archived_options']=[o for o in options if not o.get('active',True)]
    return product

def db():
    c = sqlite3.connect(DATA / 'shop.sqlite3', timeout=20)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def init():
    load_bundled_catalog = os.environ.get('LOAD_BUNDLED_CATALOG', '1') != '0'
    with closing(db()) as c, c:
        # Restore rollback journaling before starting the app's transactions.
        journal_mode = c.execute('PRAGMA journal_mode=DELETE').fetchone()[0]
        if journal_mode != 'delete':
            raise RuntimeError(f'Could not restore SQLite rollback journaling (journal mode: {journal_mode})')
        existing_store=bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='products'").fetchone())
        if existing_store:existing_store=c.execute('SELECT count(*) FROM products').fetchone()[0]>0
        import logging, time
        can_split = True
        try:
            if existing_store and c.execute("SELECT 1 FROM sqlite_master WHERE name='maintenance_runs'").fetchone():
                if not c.execute("SELECT 1 FROM maintenance_runs WHERE action_id='owner-split-catalog-options-v1'").fetchone():
                    backup = DATA / 'before-option-split.sqlite3'
                    if not backup.exists():
                        temp = backup.with_suffix('.tmp')
                        temp.touch(mode=0o600)
                        deadline = time.monotonic() + 20
                        def check_backup(status, remaining, total):
                            if time.monotonic() > deadline:
                                raise TimeoutError("Catalog backup timed out")
                        with closing(sqlite3.connect(temp)) as snapshot:
                            c.backup(snapshot, pages=256, progress=check_backup)
                        temp.replace(backup)
        except (OSError, sqlite3.Error):
            logging.exception("Backup failed, leaving catalog grouped")
            can_split = False
        c.executescript('''
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, age TEXT NOT NULL, language TEXT NOT NULL, price INTEGER NOT NULL, cost INTEGER NOT NULL, stock INTEGER NOT NULL, emoji TEXT NOT NULL, description TEXT NOT NULL, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, customer TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new', total INTEGER NOT NULL, cost INTEGER NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS lines(order_id INTEGER REFERENCES orders(id), product_id INTEGER, name TEXT, quantity INTEGER, price INTEGER, cost INTEGER);
        CREATE TABLE IF NOT EXISTS purchases(id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id), supplier TEXT NOT NULL, quantity INTEGER NOT NULL, unit_cost INTEGER NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS adjustments(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, category TEXT NOT NULL, amount INTEGER NOT NULL, incurred_on TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', order_id INTEGER REFERENCES orders(id), voided INTEGER NOT NULL DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP);
        ''')
        shipping_labels.init(c)
        from promo_codes import init_promos
        init_promos(c)
        for col in ('name_en', 'description_en'):
            if col not in [r[1] for r in c.execute('PRAGMA table_info(products)')]:
                c.execute('ALTER TABLE products ADD COLUMN '+col+" TEXT NOT NULL DEFAULT ''")
        if 'image_url' not in [r[1] for r in c.execute('PRAGMA table_info(products)')]:
            c.execute("ALTER TABLE products ADD COLUMN image_url TEXT NOT NULL DEFAULT ''")
        if 'images' not in [r[1] for r in c.execute('PRAGMA table_info(products)')]:
            c.execute("ALTER TABLE products ADD COLUMN images TEXT NOT NULL DEFAULT '[]'")
        if 'options' not in [r[1] for r in c.execute('PRAGMA table_info(products)')]:
            c.execute("ALTER TABLE products ADD COLUMN options TEXT NOT NULL DEFAULT '[]'")
        if 'deleted' not in [r[1] for r in c.execute('PRAGMA table_info(products)')]:
            c.execute('ALTER TABLE products ADD COLUMN deleted INTEGER NOT NULL DEFAULT 0')
        for name,definition in [('offer_price','INTEGER'),('offer_until',"TEXT NOT NULL DEFAULT ''")]:
            if name not in {r[1] for r in c.execute('PRAGMA table_info(products)')}:
                c.execute(f'ALTER TABLE products ADD COLUMN {name} {definition}')
        for table,name,definition in [('lines','option_id','TEXT'),('lines','option_label',"TEXT NOT NULL DEFAULT ''"),('purchases','option_id','TEXT'),('purchases','option_label',"TEXT NOT NULL DEFAULT ''")]:
            if name not in [r[1] for r in c.execute('PRAGMA table_info('+table+')')]:
                c.execute('ALTER TABLE '+table+' ADD COLUMN '+name+' '+definition)
        if 'status' not in [r[1] for r in c.execute('PRAGMA table_info(purchases)')]:
            c.execute("ALTER TABLE purchases ADD COLUMN status TEXT NOT NULL DEFAULT 'received'")
        for name,definition in [('whatsapp_opened_at','TEXT'),('payment_token',"TEXT NOT NULL DEFAULT ''"),('delivery_method',"TEXT NOT NULL DEFAULT ''"),('delivery_fee','INTEGER'),('wilayat',"TEXT NOT NULL DEFAULT ''"),('completed_at','TEXT'),('payment_verified_at','TEXT'),('edit_version','INTEGER NOT NULL DEFAULT 0')]:
            if name not in [r[1] for r in c.execute('PRAGMA table_info(orders)')]:
                c.execute('ALTER TABLE orders ADD COLUMN '+name+' '+definition)
        if 'received_at' not in [r[1] for r in c.execute('PRAGMA table_info(purchases)')]:
            c.execute('ALTER TABLE purchases ADD COLUMN received_at TEXT')
        for table in ('products','orders'):
            if 'cost_known' not in [r[1] for r in c.execute('PRAGMA table_info('+table+')')]:
                c.execute('ALTER TABLE '+table+' ADD COLUMN cost_known INTEGER NOT NULL DEFAULT 1')
        if not c.execute('SELECT count(*) FROM products').fetchone()[0]:
            c.executemany('INSERT INTO products(name,category,age,language,price,cost,stock,emoji,description) VALUES(?,?,?,?,?,?,?,?,?)', [
                ('رحلتي مع الحروف','books','3–5','العربية',4500,2200,12,'أ ب ت','كتاب تجريبي للتعرف على الحروف العربية من خلال اللعب والألوان.'),
                ('عالم الحيوانات الصغير','books','0–2','العربية',3900,1800,8,'🦁','منتج تجريبي: رحلة مصوّرة في عالم الحيوانات للصغار.'),
                ('حكايات قبل النوم','books','3–5','العربية',6500,3200,6,'🌙','منتج تجريبي: حكايات قصيرة لوقت هادئ يجمع العائلة.'),
                ('My First Words','books','0–2','English',4200,2000,10,'ABC','Sample product: discover everyday words together.'),
                ('حلّ وامرح','books','6–8','العربية',5800,2800,4,'✏️','منتج تجريبي: أنشطة وألغاز لتطوير التفكير والإبداع.'),
                ('حلقات سيليكون ملونة','toys','0–2','—',7500,4000,5,'🌈','منتج تجريبي. أضف مواصفات العمر والسلامة من المورد قبل البيع.')])
        if load_bundled_catalog:
            from catalog_import import apply_catalog
            apply_catalog(c, ROOT)
        from maintenance import (
            split_catalog_options, apply_requested_stock_reset, group_dragon_series,
            group_i_spy_books, group_interactive_book, group_touch_books, update_education_first,
            group_little_explorer, group_mom_hug_books, group_first_words_books, group_little_touch_books,
            clear_owner_test_orders_and_promos,
        )
        apply_requested_stock_reset(c,existing_store)
        if load_bundled_catalog:
            from supplier_import import apply_supplier_catalog
            apply_supplier_catalog(c,ROOT)
            from maintenance import apply_seven_books_stock_reset
            apply_seven_books_stock_reset(c,existing_store)
            from maintenance import unhide_uploaded_batch_once
            unhide_uploaded_batch_once(c,ROOT,existing_store)
            unhide_uploaded_batch_once(c,ROOT,existing_store,'supplier-batch-20261206-08.json')
        if load_bundled_catalog:
            group_dragon_series(c)
            update_education_first(c, ROOT)
            group_interactive_book(c)
            group_i_spy_books(c)
            group_touch_books(c)
            group_little_explorer(c)
            group_mom_hug_books(c)
            group_first_words_books(c)
            group_little_touch_books(c)
        purchase_costs.setup(c)
        init_order_expiry(c)
        c.execute("""CREATE TABLE IF NOT EXISTS storefront_visitors (
            day TEXT NOT NULL,
            browser_id TEXT NOT NULL,
            PRIMARY KEY (day, browser_id)
        ) WITHOUT ROWID""")
        c.execute("""CREATE TABLE IF NOT EXISTS storefront_visitor_tracking (
            id INTEGER PRIMARY KEY CHECK(id=1),
            started_on TEXT NOT NULL
        )""")
        c.execute('INSERT OR IGNORE INTO storefront_visitor_tracking VALUES(1,?)', (str(oman_today()),))
        clear_owner_test_orders_and_promos(c)
        if can_split:
            c.execute("SAVEPOINT catalog_split")
            try:
                split_catalog_options(c)
            except Exception:
                c.execute("ROLLBACK TO catalog_split")
                logging.exception("Catalog conversion rolled back")
            finally:
                c.execute("RELEASE catalog_split")

PRICE_CHARACTERS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫,', '01234567890123456789..')


def money(value):
    error = 'Enter a valid amount in OMR / أدخل مبلغاً صالحاً بالريال العُماني'
    try:
        number = Decimal(str(value).strip().translate(PRICE_CHARACTERS))
        if not number.is_finite() or not 0 <= number <= 100000:
            raise ValueError(error)
        return round(number * 1000)
    except InvalidOperation:
        raise ValueError(error) from None


def whole_quantity(value, minimum=0, maximum=100000):
    try:
        number=Decimal(str(value))
        if not number.is_finite() or number!=number.to_integral_value() or not minimum<=number<=maximum:
            raise ValueError('Quantity must be a whole number / الكمية يجب أن تكون عدداً صحيحاً')
        return int(number)
    except InvalidOperation:
        raise ValueError('Quantity must be a whole number / الكمية يجب أن تكون عدداً صحيحاً')

def save_order_action(path, a):
    # Roll back and close before retrying. Recheck versions on every attempt.
    for attempt in range(6):
        try:
            with closing(db()) as c, c:
                c.execute(f'PRAGMA busy_timeout={1500 if attempt == 0 else 3500}')
                return apply_order_action(c, path, a)
        except sqlite3.OperationalError as error:
            if getattr(error, 'sqlite_errorcode', 0) & 255 != sqlite3.SQLITE_BUSY:
                raise
            if attempt == 5:
                return 503, {'error':'قاعدة البيانات مشغولة. لم يتم حفظ التغيير. حدّث الطلبات وحاول مجدداً. / Database busy. Change not saved. Refresh orders and try again.'}
            time.sleep(0.05 * (attempt + 1))


def apply_order_action(c, path, a):
    if path == '/api/admin/order-restore':
        restore_expired_order(c, int(a['id']), a['version'])
    elif path == '/api/admin/order-delete':
        oid=int(a['id'])
        c.execute('BEGIN IMMEDIATE')
        order=c.execute('SELECT status,edit_version,ever_paid FROM orders WHERE id=? AND status<>"expired"',(oid,)).fetchone()
        if not order:
            return (404,{'error':'الطلب غير موجود / Order not found'})
        if order['edit_version']!=a['version']:
            return (409,{'error':'تغيّر الطلب. حدّث الصفحة وحاول مجدداً / Order changed. Refresh and try again'})
        restock=order['status'] in ('new','confirmed') and not order['ever_paid']
        archive_order(c,oid,restock=restock)
    elif path == '/api/admin/order-bulk':
        action=a['action']; selection=a['orders']
        if action not in ('delete','cancel') or not isinstance(selection,list) or not selection:
            raise ValueError('Select orders and an action / اختر الطلبات والإجراء')
        requested={int(item['id']):item['version'] for item in selection}
        c.execute('BEGIN IMMEDIATE')
        changed=[]; skipped=[]
        for oid,version in requested.items():
            order=c.execute('SELECT status,edit_version,ever_paid FROM orders WHERE id=? AND status<>"expired"',(oid,)).fetchone()
            if not order or order['edit_version']!=version or (action=='cancel' and order['status']=='cancelled'):
                skipped.append(oid)
                continue
            if action=='delete':
                restock=order['status'] in ('new','confirmed') and not order['ever_paid']
                archive_order(c,oid,restock=restock)
            else:
                restock_order(c,oid)
                c.execute("UPDATE orders SET status='cancelled',edit_version=edit_version+1 WHERE id=?",(oid,))
            changed.append(oid)
        return (200,{'changed':changed,'skipped':skipped})
    return 200, {'ok':True}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers(); self.wfile.write(body)
    def admin(self):
        cookie = SimpleCookie()
        try: cookie.load(self.headers.get('Cookie',''))
        except Exception: return False
        token = cookie.get('session')
        return bool(token and SESSIONS.get(token.value,0) > time.time())
    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/api/settings':
            with closing(db()) as c, c: return self.send(200,{**dict(c.execute('SELECT key,value FROM settings').fetchall()),'delivery_fees':STANDARD_DELIVERY_FEES,'wilayat_fees':WILAYAT_FEES,'governorates':GOVERNORATES})
        if path == '/api/products':
            with closing(db()) as c, c:
                rows = [product_json(r) for r in c.execute('SELECT * FROM products WHERE active=1 AND deleted=0')]
            today=oman_today()
            for r in rows:
                r['offer_price']=active_offer(r,today)
                r.pop('cost')
                r.pop('cost_known',None)
                r.pop('archived_options',None)
            return self.send(200, rows)
        if path.startswith('/api/admin'):
            if not self.admin(): return self.send(401, {'error':'يرجى تسجيل الدخول'})
            if path == '/api/admin/shipping-label-settings':
                with closing(db()) as c, c: return self.send(200,shipping_labels.read(c))
            if path == '/api/admin/visitors':
                with closing(db()) as c, c:
                    started_on = c.execute('SELECT started_on FROM storefront_visitor_tracking WHERE id=1').fetchone()[0]
                    days = [dict(row) for row in c.execute("""SELECT day, COUNT(*) AS visitors
                        FROM storefront_visitors WHERE day >= date(?, '-89 days')
                        GROUP BY day ORDER BY day""", (str(oman_today()),))]
                    return self.send(200, {'started_on': started_on, 'today': str(oman_today()), 'days': days})
            if path == '/api/admin/product-sales':
                from product_sales import product_sales
                query=parse_qs(urlsplit(self.path).query)
                try:
                    with closing(db()) as c, c:return self.send(200,product_sales(c,query.get('product_id',[''])[0],query.get('period',['all'])[0],query.get('date',[None])[0],query.get('start',[None])[0],query.get('end',[None])[0]))
                except (ValueError,OverflowError):return self.send(400,{'error':'Choose a valid product and date range / اختر منتجاً وفترة زمنية صحيحة'})
            if path == '/api/admin/insights':
                from sales_insights import insights
                query=parse_qs(urlsplit(self.path).query)
                try:
                    with closing(db()) as c, c:return self.send(200,insights(c,query.get('period',['all'])[0],query.get('date',[None])[0],query.get('year',['all'])[0]))
                except (ValueError,OverflowError):return self.send(400,{'error':'Choose a valid period/year'})
            if path == '/api/admin/stats':
                from shop_stats import summary
                query=parse_qs(urlsplit(self.path).query)
                try:
                    with closing(db()) as c, c:
                        return self.send(200,summary(c,query.get('period',['all'])[0],query.get('date',[None])[0]))
                except (ValueError,OverflowError):
                    return self.send(400,{'error':'Choose a valid period and date / اختر فترة وتاريخاً صحيحين'})
            with closing(db()) as c, c:
                data = {k:[dict(r) for r in c.execute('SELECT * FROM '+ k + ' ORDER BY id DESC')] for k in ['products','orders','purchases','adjustments']}
                data['shipping_label_settings'] = shipping_labels.read(c)
                from low_stock import email_config, low_stock, IMPORTANT_ORDERS, ORDER_DAYS, THRESHOLD
                data['low_stock'] = {
                    'items': low_stock(c), 'email_configured': bool(email_config()),
                    'threshold': THRESHOLD, 'important_orders': IMPORTANT_ORDERS, 'order_days': ORDER_DAYS,
                }
                from customers import customer_summary
                data['customers'] = customer_summary([o for o in data['orders'] if o['status'] != 'expired'])
                from promo_codes import promo_usage
                data['promos'] = promo_usage(c, data['orders'])
                data['products']=[product_json(p) for p in data['products'] if not p['deleted']]
                by_id = {p['id']: p for p in data['products']}
                for pid, oid, amount in c.execute('SELECT product_id,option_id,cost FROM edition_costs'):
                    if pid in by_id:
                        by_id[pid].setdefault('edition_costs', {})[oid] = amount
                for purchase in data['purchases']:
                    product=c.execute('SELECT * FROM products WHERE id=?',(purchase['product_id'],)).fetchone()
                    purchase['product_name']=product['name'] if product else '#'+str(purchase['product_id'])
                    purchase['product_options']=[o for o in active_options(product) if not o.get('components')] if product else []
                for o in data['orders']:
                    o.pop('payment_token',None)
                    o['lines']=[dict(r) for r in c.execute('SELECT * FROM lines WHERE order_id=?',(o['id'],))]
            return self.send(200,data)
        names = {'/':'index.html','/app.js':'app.js','/style.css':'style.css','/brand-logo.png':'brand-logo.png','/gift-card.png':'gift-card.png','/shipping-labels.js':'shipping-labels.js','/shipping-labels.css':'shipping-labels.css'}
        if re.fullmatch(r'/products/[1-9][0-9]*/?',path):names[path]='index.html'
        if re.fullmatch(UPLOAD_PATTERN,path):
            photo=DATA/'uploads'/path.rsplit('/',1)[-1]
            if not photo.is_file():return self.send(404,{'error':'Photo not found'})
            self.send_response(200)
            self.send_header('Content-Type',{'jpg':'image/jpeg','png':'image/png','webp':'image/webp'}[photo.suffix[1:]])
            self.send_header('Cache-Control','public, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers();self.wfile.write(photo.read_bytes());return
        if re.fullmatch(r'/catalog-images/[a-f0-9]{24}\.webp',path):
            photo=ROOT/path.lstrip('/')
            if not photo.is_file(): return self.send(404,{'error':'Not found'})
            self.send_response(200)
            self.send_header('Content-Type','image/webp')
            self.send_header('Cache-Control','public, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers(); self.wfile.write(photo.read_bytes()); return
        if path not in names: return self.send(404,{'error':'Not found'})
        p = ROOT / names[path]
        self.send_response(200)
        self.send_header('Content-Type', {'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8','png':'image/png'}[p.suffix[1:]])
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers(); self.wfile.write(p.read_bytes())
    def do_POST(self):
        try:
            # Reject cross-site writes while allowing same-origin browser requests.
            origin = self.headers.get('Origin')
            if origin and origin not in ('http://'+self.headers.get('Host',''), 'https://'+self.headers.get('Host','')):
                return self.send(403, {'error':'Invalid origin'})
            length = int(self.headers.get('Content-Length','0'))
            if self.path=='/api/admin/upload':
                if not self.admin():return self.send(401,{'error':'Sign in first / سجّل الدخول أولاً'})
                if not 0<length<=MAX_BODY:return self.send(413,{'error':'Upload at most 20 MB at a time / الحد الأقصى للرفع ٢٠ ميغابايت'})
                if not UPLOAD_LOCK.acquire(blocking=False):return self.send(429,{'error':'Another photo upload is running; please retry'})
                try:
                    return self.send(200,{'images':save_uploads(self.headers.get('Content-Type',''),self.rfile.read(length),DATA)})
                finally:UPLOAD_LOCK.release()
            if length <= 0: return self.send(400, {'error':'Request body required'})
            if length > 128000: return self.send(413, {'error':'Request too large'})
            a = json.loads(self.rfile.read(length))
            path = self.path
            if path == '/api/storefront-visit':
                visitor = a.get('browser_id') if isinstance(a, dict) else None
                if not isinstance(visitor, str) or not re.fullmatch(r'[a-f0-9]{32}', visitor):
                    return self.send(400, {'error': 'Invalid visitor ID'})
                with closing(db()) as c, c:
                    c.execute('INSERT OR IGNORE INTO storefront_visitors VALUES(?,?)', (str(oman_today()), visitor))
                return self.send(200, {'ok': True})
            if path == '/api/login':
                ip=self.client_address[0]; recent=[t for t in ATTEMPTS.get(ip,[]) if t>time.time()-300]
                ATTEMPTS[ip]=recent
                if len(recent)>=10: return self.send(429,{'error':'حاول مرة أخرى بعد خمس دقائق'})
                recent.append(time.time())
                if not PASSWORD or not hmac.compare_digest(str(a.get('password','')).encode(),PASSWORD.encode()): return self.send(401,{'error':'كلمة المرور غير صحيحة'})
                token=secrets.token_urlsafe(32); SESSIONS[token]=time.time()+28800
                self.send_response(200)
                self.send_header('Set-Cookie', f'session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'+ ('; Secure' if os.environ.get('COOKIE_SECURE')=='1' else ''))
                self.end_headers(); self.wfile.write(b'{}'); return
            if path == '/api/logout':
                cookie=SimpleCookie(self.headers.get('Cookie',''))
                if 'session' in cookie: SESSIONS.pop(cookie['session'].value,None)
                return self.send(200,{})
            if path not in ('/api/orders','/api/orders/whatsapp','/api/promos/quote') and not self.admin(): return self.send(401,{'error':'يرجى تسجيل الدخول'})
            if path in ('/api/admin/order-restore','/api/admin/order-delete','/api/admin/order-bulk'):
                return self.send(*save_order_action(path, a))
            with closing(db()) as c, c:
                if path == '/api/admin/shipping-label-settings':
                    saved=shipping_labels.save(c,a)
                    c.commit()
                    return self.send(200,saved)
                if path == '/api/admin/shipping-labels/print':
                    return self.send(200,shipping_labels.print_data(c,a))
                if path == '/api/orders/whatsapp':
                    token=str(a.get('token',''))
                    if not token: return self.send(403,{'error':'Invalid order token'})
                    row=c.execute('SELECT id FROM orders WHERE id=? AND payment_token=? AND status<>\'expired\'',(int(a['id']),token)).fetchone()
                    if not row: return self.send(403,{'error':'Invalid order token'})
                    c.execute('UPDATE orders SET whatsapp_opened_at=COALESCE(whatsapp_opened_at,CURRENT_TIMESTAMP) WHERE id=?',(int(a['id']),))
                    c.commit()
                    return self.send(200,{'ok':True})
                if path == '/api/admin/promo':
                    from promo_codes import save_promo
                    save_promo(c,a)
                    c.commit()
                    return self.send(200,{'ok':True})
                if path in ('/api/orders','/api/promos/quote'):
                    payment = dict(c.execute('SELECT key,value FROM settings').fetchall())
                    whatsapp_checkout=path=='/api/orders' and a.get('via_whatsapp') is True
                    if whatsapp_checkout and not re.fullmatch(r'[1-9][0-9]{7,14}', payment.get('whatsapp_number','')):
                        raise ValueError('WhatsApp checkout is currently unavailable / إتمام الطلب عبر واتساب غير متاح حالياً')
                    if not any(payment.get(k) for k in ('transfer_phone', 'bank_account', 'bank_iban')):
                        raise ValueError('Bank transfer is not configured yet / التحويل البنكي غير مفعّل بعد')
                    if path=='/api/promos/quote':a={**a,'customer':'quote','phone':'quote','address':'quote','delivery_method':'home'}
                    customer=str(a['customer']).strip(); phone=str(a['phone']).strip(); address=str(a.get('address') or '').strip()
                    delivery=str(a.get('delivery_method',''))
                    if delivery not in ('home','office'):
                        raise ValueError('Choose home delivery or delivery-office pickup / اختر التوصيل للمنزل أو الاستلام من مكتب التوصيل')
                    if not customer or not phone or (delivery=='home' and not address) or max(map(len,[customer,phone,address]))>1000: raise ValueError('أكمل بيانات التواصل والتوصيل')
                    wilayat=a.get('wilayat','')
                    fee=delivery_fee(wilayat,delivery) if path=='/api/orders' else None
                    items=a['items']
                    if not items or len(items)>100: raise ValueError('السلة فارغة')
                    c.execute('BEGIN IMMEDIATE')
                    lines=[]; seen=set(); demand={}
                    today=oman_today()
                    for item in items:
                        pid=int(item['id']); qty=whole_quantity(item['quantity'],1,100)
                        option_id=str(item.get('option_id') or '')
                        if pid != -1 and (pid,option_id) in seen: raise ValueError('كمية غير صالحة')
                        seen.add((pid,option_id))
                        # Keep equally priced gifts distinct when editing saved orders.
                        if pid == -1:
                            if not re.fullmatch(r'[1-9][0-9]{4,8}',option_id) or int(option_id)>100000000:
                                raise ValueError('Minimum gift card amount is 10 OMR / الحد الأدنى للبطاقة ١٠ ر.ع.')
                            card = dict(id=-1,name='بطاقة هدية',name_en='Gift card',cost=0,cost_known=False)
                            details = []
                            for key, title, limit in [('sender','المُرسل / From',80),
                                                      ('recipient','هاتف المستلم / Recipient phone',30),
                                                      ('message','رسالة / Message',400)]:
                                value = item.get(key,'')
                                if not isinstance(value,str) or len(value)>limit or '\x00' in value:
                                    raise ValueError('Invalid gift details / بيانات الهدية غير صالحة')
                                if key=='recipient' and not re.search('[0-9٠-٩۰-۹]',value):
                                    raise ValueError('Recipient phone required / رقم هاتف المستلم مطلوب')
                                if value.strip():
                                    details.append(f'{title}: {value.strip()}')
                            gift = dict(id=f'{option_id}-{len(lines)}',label=' · '.join(details))
                            lines.append((card,qty,gift,int(option_id)))
                            continue
                        p=c.execute('SELECT * FROM products WHERE id=? AND active=1 AND deleted=0',(pid,)).fetchone()
                        if not p:raise ValueError('Product is unavailable')
                        option=selected_option(p,option_id)
                        if (option['stock'] if option else p['stock'])<qty: raise ValueError('الكمية المطلوبة غير متوفرة، حدّث السلة')
                        available = {o['id']: o['stock'] for o in active_options(p)} if option else {None: p['stock']}
                        for component_id in stock_components(option):
                            key = pid, component_id
                            demand[key] = demand.get(key, 0) + qty
                            if demand[key] > available.get(component_id, 0):
                                raise ValueError('الكمية المطلوبة غير متوفرة، حدّث السلة')
                        p=purchase_costs.priced_product(c,p,option)
                        unit_price=selling_price(p,option,today)
                        lines.append((p,qty,option,unit_price))
                    total=sum(price*q for p,q,option,price in lines); cost=sum(p['cost']*q*len(stock_components(option)) for p,q,option,price in lines)
                    from promo_codes import discount_for,allocate_discount
                    subtotal=total
                    promo_code,discount=discount_for(c,a.get('promo_code',''),subtotal)
                    total=subtotal-discount
                    if path=='/api/promos/quote':return self.send(200,{'subtotal':subtotal,'discount':discount,'total':total,'promo_code':promo_code})
                    allocations=allocate_discount([price*q for p,q,option,price in lines],discount)
                    token=secrets.token_urlsafe(32)
                    oid=next_order_id(c)
                    c.execute('INSERT INTO orders(id,customer,phone,address,total,cost,payment_token) VALUES(?,?,?,?,?,?,?)',
                              (oid,customer,phone,address,total,cost,token))
                    c.execute('UPDATE orders SET delivery_method=?,delivery_fee=?,wilayat=?,subtotal=?,discount=?,promo_code=? WHERE id=?',(delivery,fee,wilayat,subtotal,discount,promo_code,oid))
                    c.execute('UPDATE orders SET cost_known=? WHERE id=?',(int(all(p['cost_known'] for p,q,option,price in lines)),oid))
                    for line_index,(p,q,option,unit_price) in enumerate(lines):
                        option_id=option['id'] if option else None
                        c.execute('INSERT INTO lines(order_id,product_id,name,quantity,price,cost,option_id,option_label,discount) VALUES(?,?,?,?,?,?,?,?,?)',(oid,p['id'],p['name'],q,unit_price,p['cost']*len(stock_components(option)),option_id,option['label'] if option else '',allocations[line_index]))
                        if p['id'] != -1:
                            adjust_stock(c,p['id'],option_id,-q)
                    c.commit()
                    return self.send(201,{'id':oid,'subtotal':subtotal,'discount':discount,'promo_code':promo_code,'total':total,'customer':customer,'phone':phone,'delivery_method':delivery,'wilayat':wilayat,'delivery_fee':fee,'total_due':total+fee,'address':address,'payment_token':token,'payment_settings':payment,'lines':[{'product_id':p['id'],'name':p['name'],'name_en':p['name_en'],'quantity':q,'price':price,'option_id':option['id'] if option else None,'option_label':option['label'] if option else ''} for p,q,option,price in lines]})
                if path == '/api/admin/archive':
                    c.execute('UPDATE products SET active=? WHERE id=? AND deleted=0',(1 if a.get('active') else 0,int(a['id'])))
                elif path == '/api/admin/archive-bulk':
                    ids=a.get('ids',[])
                    if not isinstance(ids,list) or not 1<=len(ids)<=5000:raise ValueError('Select products first / اختر المنتجات أولاً')
                    ids=sorted(set(int(pid) for pid in ids))
                    if any(pid<1 for pid in ids):raise ValueError('Invalid product selection')
                    c.executemany('UPDATE products SET active=? WHERE id=? AND deleted=0',[(1 if a.get('active') else 0,pid) for pid in ids])
                elif path == '/api/admin/delete-bulk':
                    ids=a.get('ids',[])
                    if not isinstance(ids,list) or not 1<=len(ids)<=5000:raise ValueError('Select products first / اختر المنتجات أولاً')
                    ids=sorted(set(int(pid) for pid in ids))
                    if any(pid<1 for pid in ids):raise ValueError('Invalid product selection')
                    # Preserve references and snapshots needed by old orders, purchases and analytics.
                    c.executemany('UPDATE products SET deleted=1,active=0 WHERE id=?',[(pid,) for pid in ids])
                elif path == '/api/admin/adjustment':
                    kind=a.get('kind','expense'); category=a['category']
                    allowed={'expense':('shipping','transfer','packaging','other'),'income':('shipping','other')}
                    if kind not in allowed or category not in allowed[kind]:
                        raise ValueError('Choose a valid cost or income type / اختر نوع التكلفة أو الدخل')
                    amount=money(a['amount'])
                    if amount<=0: raise ValueError('Amount must be greater than zero / أدخل مبلغاً أكبر من صفر')
                    incurred=date.fromisoformat(str(a['incurred_on'])).isoformat()
                    oid=int(a['order_id']) if a.get('order_id') else None
                    if oid and not c.execute('SELECT 1 FROM orders WHERE id=?',(oid,)).fetchone():
                        raise ValueError('Order not found / الطلب غير موجود')
                    values=(kind,category,amount,incurred,str(a.get('note',''))[:1000],oid)
                    if a.get('id'):
                        result=c.execute('UPDATE adjustments SET kind=?,category=?,amount=?,incurred_on=?,note=?,order_id=? WHERE id=? AND voided=0',(*values,int(a['id'])))
                        if not result.rowcount: raise ValueError('Entry not found / السجل غير موجود')
                    else:
                        c.execute('INSERT INTO adjustments(kind,category,amount,incurred_on,note,order_id) VALUES(?,?,?,?,?,?)',values)
                elif path == '/api/admin/void-adjustment':
                    c.execute('UPDATE adjustments SET voided=1 WHERE id=?',(int(a['id']),))
                elif path == '/api/admin/product-prices':
                    pid = int(a['id'])
                    overrides = a['options']
                    if not isinstance(overrides, dict):
                        raise ValueError('Invalid option prices / أسعار الخيارات غير صالحة')
                    c.execute('BEGIN IMMEDIATE')
                    product = c.execute('SELECT * FROM products WHERE id=? AND deleted=0', (pid,)).fetchone()
                    if product is None:
                        raise ValueError('Product was deleted / تم حذف المنتج')
                    options = read_options(product)
                    active_ids = {option['id'] for option in options if option.get('active', True)}
                    if overrides.keys() != active_ids:
                        raise ValueError('Product options changed. Refresh and try again / تغيرت خيارات المنتج. حدّث الصفحة وحاول مجدداً')
                    for option in options:
                        if option['id'] in overrides:
                            value = overrides[option['id']]
                            option['price'] = None if isinstance(value, str) and not value.strip() else money(value)
                    c.execute('UPDATE products SET price=?,options=? WHERE id=?',
                              (money(a['price']), json.dumps(options, ensure_ascii=False), pid))
                    if 'offer_amount' in a:
                        save_offer(c,pid,a,money)
                elif path == '/api/admin/product':
                    c.execute('BEGIN IMMEDIATE')
                    if a.get('id') and not c.execute('SELECT 1 FROM products WHERE id=? AND deleted=0',(int(a['id']),)).fetchone():
                        raise ValueError('Product was deleted / تم حذف المنتج')
                    stock=whole_quantity(a['stock'])
                    if stock<0 or stock>100000: raise ValueError('مخزون غير صالح')
                    if not str(a['name']).strip(): raise ValueError('أدخل اسم المنتج')
                    cost_known=str(a.get('cost','')).strip()!=''
                    ages=normalize_ages(a.get('ages',a.get('age','unspecified')))
                    stored_age=ages[0] if len(ages)==1 else json.dumps(ages,ensure_ascii=False) if ages else 'unspecified'
                    language=a.get('language','العربية')
                    if language not in ('العربية','English'):
                        raise ValueError('Choose Arabic or English / اختر العربية أو الإنجليزية')
                    category=stored_categories(a.get('categories',a.get('category')),language)
                    values=(str(a['name'])[:150],category,stored_age,language,money(a['price']),money(a['cost']) if cost_known else 0,stock,str(a['emoji'])[:20],str(a['description'])[:10000])
                    if a.get('id'): c.execute('UPDATE products SET name=?,category=?,age=?,language=?,price=?,cost=?,stock=?,emoji=?,description=? WHERE id=?',(*values,int(a['id'])))
                    else: a['id']=c.execute('INSERT INTO products(name,category,age,language,price,cost,stock,emoji,description) VALUES(?,?,?,?,?,?,?,?,?)',values).lastrowid
                    if 'offer_amount' in a:
                        save_offer(c,int(a['id']),a,money)
                    c.execute('UPDATE products SET name_en=?,description_en=? WHERE id=?',(str(a.get('name_en',''))[:150],str(a.get('description_en',''))[:10000],int(a['id'])))
                    image=str(a.get('image_url','')).strip()
                    if 'images' in a:
                        images=a['images']
                        if not isinstance(images,list) or len(images)>30 or any(not valid_image_url(url) for url in images):
                            raise ValueError('Use up to 30 valid product photos / اختر حتى ٣٠ صورة صالحة')
                        images=list(dict.fromkeys(images))
                        image=images[0] if images else ''
                    else:
                        previous=c.execute('SELECT images FROM products WHERE id=?',(int(a['id']),)).fetchone()
                        images=json.loads(previous['images']) if previous else []
                        images=([image] if image else [])+[url for url in images if url!=image]
                    if len(images)>30 or any(not valid_image_url(url) for url in images):raise ValueError('Use up to 30 valid HTTPS image links or uploaded photos')
                    c.execute('UPDATE products SET image_url=? WHERE id=?',(image[:2000],int(a['id'])))
                    c.execute('UPDATE products SET images=? WHERE id=?',(json.dumps(images),int(a['id'])))
                    c.execute('UPDATE products SET cost_known=? WHERE id=?',(int(cost_known),int(a['id'])))
                    if 'options' in a:
                        save_options(c,int(a['id']),a['options'],whole_quantity,money)
                    else:
                        current=c.execute('SELECT * FROM products WHERE id=?',(int(a['id']),)).fetchone()
                        if active_options(current):c.execute('UPDATE products SET stock=? WHERE id=?',(physical_stock(active_options(current)),int(a['id'])))
                elif path == '/api/admin/settings':
                    for key in ('whatsapp_template_ar','whatsapp_template_en'):
                        if key not in a:
                            continue
                        template=a[key]
                        if not isinstance(template,str) or len(template)>4000:
                            raise ValueError('WhatsApp messages must be at most 4000 characters / الحد الأقصى لرسالة واتساب هو 4000 حرف')
                        c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(key,template.strip()))
                    if 'whatsapp_number' in a:
                        number=str(a['whatsapp_number']).strip().replace(' ','').lstrip('+')
                        if number and (not number.isascii() or not number.isdigit() or not 8<=len(number)<=15 or number.startswith('0')):
                            raise ValueError('Enter WhatsApp number with country code / أدخل رقم واتساب مع رمز الدولة')
                        a['whatsapp_number']=number
                    for key in ['whatsapp_number','transfer_phone','bank_name','bank_holder','bank_account','bank_iban','bank_swift']:
                        if key in a:
                            c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(key,str(a[key]).strip()[:200]))
                elif path == '/api/admin/purchase':
                    pid=int(a['product_id']); q=whole_quantity(a['quantity'],1); cost=money(a['unit_cost']); supplier=str(a['supplier']).strip()
                    if q<1 or q>100000 or not supplier: raise ValueError('أكمل بيانات الشراء')
                    c.execute('BEGIN IMMEDIATE')
                    p=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
                    if not p: raise ValueError('المنتج غير موجود')
                    option=selected_option(p,str(a.get('option_id') or ''))
                    if option and option.get('components'):
                        raise ValueError('سجّل شراء كل كتاب من المجموعة على حدة')
                    status=a.get('status','received')
                    if status not in ['ordered','received']: raise ValueError('Invalid purchase status')
                    purchase_id=c.execute('INSERT INTO purchases(product_id,supplier,quantity,unit_cost,status,option_id,option_label) VALUES(?,?,?,?,?,?,?)',(pid,supplier,q,cost,status,option['id'] if option else None,option['label'] if option else '')).lastrowid
                    if status=='received':
                        c.execute('UPDATE purchases SET received_at=CURRENT_TIMESTAMP WHERE id=?',(purchase_id,))
                        avg=round((p['stock']*p['cost']+q*cost)/(p['stock']+q))
                        adjust_stock(c,pid,option['id'] if option else None,q)
                        c.execute('UPDATE products SET cost=?,cost_known=? WHERE id=?',(avg,int(p['cost_known'] or p['stock']==0),pid))
                elif path == '/api/admin/receive':
                    c.execute('BEGIN IMMEDIATE')
                    purchase=c.execute("SELECT * FROM purchases WHERE id=? AND status='ordered'",(int(a['id']),)).fetchone()
                    if not purchase: raise ValueError('Purchase already received or missing')
                    p=c.execute('SELECT * FROM products WHERE id=?',(purchase['product_id'],)).fetchone()
                    option=selected_option(p,str(a.get('option_id') or purchase['option_id'] or ''))
                    if option and option.get('components'):
                        raise ValueError('سجّل شراء كل كتاب من المجموعة على حدة')
                    q=purchase['quantity']; cost=purchase['unit_cost']
                    avg=round((p['stock']*p['cost']+q*cost)/(p['stock']+q))
                    adjust_stock(c,p['id'],option['id'] if option else None,q)
                    c.execute('UPDATE products SET cost=?,cost_known=? WHERE id=?',(avg,int(p['cost_known'] or p['stock']==0),p['id']))
                    c.execute("UPDATE purchases SET status='received',received_at=CURRENT_TIMESTAMP,option_id=?,option_label=? WHERE id=?",(option['id'] if option else None,option['label'] if option else '',purchase['id']))
                elif path == '/api/admin/order-edit':
                    edit_order(c,a,whole_quantity)
                    if a.get('quote') is True:
                        order=c.execute('SELECT subtotal,discount,total,promo_code,delivery_fee FROM orders WHERE id=?',(int(a['id']),)).fetchone()
                        c.rollback()
                        return self.send(200,{**dict(order),'total_due':order['total']+(order['delivery_fee'] or 0)})
                elif path == '/api/admin/status':
                    status=a['status']; oid=int(a['id'])
                    if status not in ['new','confirmed','paid','completed','cancelled']: raise ValueError('حالة غير صالحة')
                    c.execute('BEGIN IMMEDIATE')
                    old=c.execute('SELECT status FROM orders WHERE id=?',(oid,)).fetchone()
                    if not old or old['status']=='expired': raise ValueError('الطلب غير موجود')
                    if status=='completed' and old['status'] not in ('paid','completed') and a.get('payment_verified') is not True:
                        raise ValueError('Verify the bank transfer before completing the order / تحقّق من التحويل أولاً')
                    if old['status']=='cancelled' and status!='cancelled': raise ValueError('أنشئ طلباً جديداً بعد الإلغاء')
                    if status=='cancelled' and old['status']!='cancelled':
                        restock_order(c,oid)
                    c.execute('UPDATE orders SET status=?,ever_paid=MAX(ever_paid,?),edit_version=edit_version+1 WHERE id=?',(status,int(status in ('paid','completed')),oid))
                    if status in ('paid','completed') and old['status'] not in ('paid','completed'):
                        c.execute('UPDATE orders SET payment_verified_at=CURRENT_TIMESTAMP WHERE id=?',(oid,))
                    elif status=='completed' and old['status']=='paid':
                        c.execute('UPDATE orders SET payment_verified_at=COALESCE(payment_verified_at,completed_at,created,CURRENT_TIMESTAMP) WHERE id=?',(oid,))
                    if status=='completed' and old['status']!='completed':
                        c.execute('UPDATE orders SET completed_at=COALESCE(completed_at,CURRENT_TIMESTAMP) WHERE id=?',(oid,))
                    saved = c.execute('SELECT id,status,edit_version,ever_paid,payment_verified_at,completed_at FROM orders WHERE id=?',(oid,)).fetchone()
                    c.commit()
                    return self.send(200,dict(saved))
                else: return self.send(404,{'error':'Not found'})
            return self.send(200,{'ok':True})
        except sqlite3.OperationalError as error:
            code = getattr(error, 'sqlite_errorname', 'SQLITE_ERROR')
            logging.getLogger('gunicorn.error').error(
                'SQLite write failed for %s: %s (%s)', self.path.split('?', 1)[0], code, error
            )
            message = 'The database could not save the change / تعذّر حفظ التغيير في قاعدة البيانات'
            if self.path.startswith('/api/admin/'):
                message += f' ({code})'
            return self.send(503, {'error':message})
        except (ValueError,KeyError,TypeError,sqlite3.IntegrityError) as e:
            return self.send(400,{'error':str(e) or 'بيانات غير صالحة'})

if __name__=='__main__':
    init()
    start_order_expiry(db)
    ThreadingHTTPServer((os.environ.get('HOST','127.0.0.1'),int(os.environ.get('PORT','8000'))),Handler).serve_forever()

