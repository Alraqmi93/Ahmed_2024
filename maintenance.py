"""Explicit, recorded one-time inventory action requested by the owner."""
import json
from datetime import datetime, timezone

from product_identity import source_identity
from product_options import physical_stock, refresh_bundle_stock

ACTION_ID='owner-stock-five-2026-11-06'
EXPIRES_AT=datetime(2026,11,8,tzinfo=timezone.utc)
CATALOG_RESET_ACTION = 'owner-zero-stock-and-prices-2026-12-05'
DRAGON_SERIES_ACTION = 'owner-group-dragon-series-2026-12-05'
EDUCATION_FIRST_ACTION = 'owner-education-first-options-2026-12-05'
DRAGON_SERIES_EDITIONS = (
    ('81336', 'الإصغاء'),
    ('81337', 'الإعتذار'),
    ('81334', 'الإنتظار'),
    ('81333', 'المساعدة'),
    ('81335', 'المشاركة'),
    ('81339', 'أن يقول: لو سمحت'),
    ('81338', 'أن يقول: مرحبا'),
    ('81332', 'أن يقول: شكرا لك'),
)


def ensure_maintenance_table(connection):
    connection.execute('''CREATE TABLE IF NOT EXISTS maintenance_runs(
        action_id TEXT PRIMARY KEY,status TEXT NOT NULL,products_updated INTEGER NOT NULL,
        options_updated INTEGER NOT NULL,applied_at TEXT DEFAULT CURRENT_TIMESTAMP)''')


def clear_owner_test_orders_and_promos(connection):
    """Apply the authorized cleanup once, without issuing any stock adjustments."""
    ensure_maintenance_table(connection)
    action = 'owner-clear-test-orders-and-promos-2026-12-07'
    # Order timestamps are UTC. Keep any order placed after the cleanup request.
    cutoff = '2026-12-06 20:19:10'
    claimed = connection.execute(
        """INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated)
           VALUES(?,'applied',0,0) ON CONFLICT(action_id) DO NOTHING""",
        (action,),
    )
    if not claimed.rowcount:
        return
    connection.execute(
        """DELETE FROM lines WHERE order_id IN
           (SELECT id FROM orders WHERE created IS NULL OR created<=?)""",
        (cutoff,),
    )
    connection.execute(
        """DELETE FROM adjustments WHERE order_id IN
           (SELECT id FROM orders WHERE created IS NULL OR created<=?)""",
        (cutoff,),
    )
    connection.execute('DELETE FROM orders WHERE created IS NULL OR created<=?', (cutoff,))
    connection.execute('DELETE FROM promos')


def apply_catalog_reset(connection, existing_store):
    """Reset current catalog values once, in the startup transaction."""
    ensure_maintenance_table(connection)
    status = 'applied' if existing_store else 'skipped_new_store'
    claimed = connection.execute(
        '''INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated)
           VALUES(?,?,0,0) ON CONFLICT(action_id) DO NOTHING''',
        (CATALOG_RESET_ACTION, status),
    )
    if not claimed.rowcount or not existing_store:
        return

    products = connection.execute('SELECT id,options FROM products WHERE deleted=0').fetchall()
    options_updated = 0
    for product in products:
        options = json.loads(product['options'])
        for option in options:
            option['stock'] = 0
            if option.get('price') is not None:
                option['price'] = 0
        options_updated += len(options)
        connection.execute(
            'UPDATE products SET stock=0,price=0,cost=0,cost_known=1,options=? WHERE id=?',
            (json.dumps(options, ensure_ascii=False), product['id']),
        )
    connection.execute(
        'UPDATE maintenance_runs SET products_updated=?,options_updated=? WHERE action_id=?',
        (len(products), options_updated, CATALOG_RESET_ACTION),
    )


def apply_requested_stock_reset(connection,existing_store,now=None):
    ensure_maintenance_table(connection)
    if connection.execute('SELECT 1 FROM maintenance_runs WHERE action_id=?',(ACTION_ID,)).fetchone():
        return
    now=now or datetime.now(timezone.utc)
    status='applied';products_updated=options_updated=0
    if not existing_store:
        status='skipped_new_store'
    elif now>=EXPIRES_AT:
        status='skipped_expired'
    else:
        for product in connection.execute('SELECT id,options FROM products WHERE deleted=0').fetchall():
            options=json.loads(product['options'])
            active=[option for option in options if option.get('active',True)]
            for option in active:
                option['stock']=5;options_updated+=1
            stock=5*len(active) if active else 5
            connection.execute('UPDATE products SET stock=?,options=? WHERE id=?',(stock,json.dumps(options,ensure_ascii=False),product['id']))
            products_updated+=1
    connection.execute('INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated) VALUES(?,?,?,?)',(ACTION_ID,status,products_updated,options_updated))


def update_education_first(connection, root):
    """Add the three editions to the existing Numbers listing."""
    ensure_maintenance_table(connection)
    if connection.execute('SELECT 1 FROM maintenance_runs WHERE action_id=?',
                          (EDUCATION_FIRST_ACTION,)).fetchone():
        return
    product = connection.execute(
        "SELECT * FROM products WHERE source_sku='RD29-D' AND deleted=0"
    ).fetchone()
    if product is None:
        return

    update = json.loads((root / 'education-first-options.json').read_text(encoding='utf-8'))
    options = update['options']
    if any(not (root / path.lstrip('/')).is_file() for path in update['images']):
        raise ValueError('Missing Education First gallery photo')
    images = list(dict.fromkeys(
        path for path in [product['image_url'], *json.loads(product['images']), *update['images']]
        if path
    ))
    if len(images) > 30:
        raise ValueError('Education First gallery would exceed 30 photos')
    claimed = connection.execute(
        '''INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated)
           VALUES(?,'applied',1,?) ON CONFLICT(action_id) DO NOTHING''',
        (EDUCATION_FIRST_ACTION, len(options)),
    )
    if claimed.rowcount:
        connection.execute(
            'UPDATE products SET name=?,images=?,options=?,stock=? WHERE id=?',
            (update['name'], json.dumps(images, ensure_ascii=False),
             json.dumps(options, ensure_ascii=False), sum(option['stock'] for option in options),
             product['id']),
        )


def group_dragon_series(connection):
    group_product_editions(
        connection, DRAGON_SERIES_ACTION, 'كيف تعلم تنينك',
        [('daralmaarefpublisher.com:' + sku, 'dragon-' + sku, label)
         for sku, label in DRAGON_SERIES_EDITIONS],
        description='سلسلة قصص للأطفال عن آداب التعامل مع الآخرين. اختر عنوان القصة من الخيارات.',
    )


def group_interactive_book(connection):
    group_product_editions(
        connection, 'owner-group-interactive-book-2026-12-06', 'الكتاب التفاعلي',
        [('RD156-B', 'RD156-B', 'المدينة'), ('RD156-A', 'RD156-A', 'المزرعة')],
    )


def group_i_spy_books(connection):
    group_product_editions(
        connection, 'owner-group-i-spy-books-2026-12-06', 'أنا أبحث',
        [
            ('Z.1713.17054192843031235', 'forest', 'في الغابة'),
            ('Z.1713.17054205297741654', 'baby-animals', 'صغار الحيوانات'),
            ('Z.1713.17054244090357308', 'seas', 'في البحار'),
            ('Z.1713.170541982225504', 'farm', 'في المزرعة'),
        ],
    )


def group_touch_books(connection):
    group_product_editions(
        connection, 'owner-group-touch-books-2026-12-06', 'أتعلم بحاسة اللمس',
        [('81192', 'bear', 'ما الذي تحبه الدبة؟'),
         ('9786144631690', 'duck', 'ما الذي تحبه البطة الصغيرة؟')],
        description='كتابان مصوّران يتيحان للطفل اكتشاف ملمس الأشياء أثناء القراءة. اختر قصة الدبة أو قصة البطة الصغيرة.',
    )


MOM_HUG_EDITIONS = (
    ('darasfarstore.com:A1', 'panda', 'الباندا الصغير'),
    ('Z.1713.1617607183357206', 'rabbit', 'الأرنب'),
    ('Z.1713.16175663898166926', 'cat', 'القطة'),
    ('darasfarstore.com:A3', 'kitten', 'القطة الصغيرة'),
)


def group_mom_hug_books(connection):
    group_product_editions(
        connection, 'owner-group-mom-hug-2026-12-08', 'حضن ماما', MOM_HUG_EDITIONS,
        description='سلسلة «حضن ماما» للأطفال. اختر الباندا الصغير أو الأرنب أو القطة أو القطة الصغيرة.',
    )


FIRST_WORDS_EDITIONS = (
    ('Z.1713.16663554102472737', 'farm', 'المزرعة'),
    ('Z.1713.16663553494728382', 'body', 'جسمي'),
)


def group_first_words_books(connection):
    group_product_editions(
        connection, 'owner-group-first-100-words-2026-12-08', 'أول 100 كلمة',
        FIRST_WORDS_EDITIONS, description='كتابان مصوّران لتعلّم الكلمات الأولى. اختر المزرعة أو جسمي.',
    )


def group_little_touch_books(connection):
    supplier = 'https://daralmaarefpublisher.com/products/'
    group_product_editions(
        connection, 'owner-group-little-touch-books-2026-12-14', 'لمستي وشعوري الصغيران',
        [
            (supplier+'لمستي-وشعوري-الصغيران-الأرقام', 'numbers', 'الأرقام'),
            (supplier+'لمسة-وشعوري-الصغيران-الألوان', 'colors', 'الألوان'),
            (supplier+'لمستي-وشعوري-الصغيران-الحروف-الأبجدية', 'alphabet', 'الحروف الأبجدية'),
        ],
        description='سلسلة كتب لمسية للأطفال. اختر الأرقام أو الألوان أو الحروف الأبجدية.',
        relink_stock=True,
    )


def group_little_explorer(connection):
    action = 'owner-group-little-explorer-2026-12-06'
    ensure_maintenance_table(connection)
    if connection.execute('SELECT 1 FROM maintenance_runs WHERE action_id=?', (action,)).fetchone():
        return

    required = ('6460', '6404', '6405')
    legacy = ('Z.1713.16903943374582112', 'Z.1713.16903944813785493',
              'Z.1713.16903945646927462', 'Z.1713.16903952589636562')
    rows = {}
    for sku in (*required, *legacy):
        matches = connection.execute(
            'SELECT * FROM products WHERE source_sku=? AND deleted=0', (sku,),
        ).fetchall()
        if not matches and sku in legacy:
            continue
        if len(matches) != 1 or json.loads(matches[0]['options']):
            return
        rows[sku] = matches[0]

    parent, nutrition, fruit = (rows[sku] for sku in required)
    book_price = nutrition['price'] or fruit['price'] or 3700
    editions = (
        ('chef', 'الطاهي المحترف', book_price),
        ('nutrition', 'نأكل لننمو', nutrition['price'] or book_price),
        ('fruit', 'الثمار الملونة', fruit['price'] or book_price),
        ('seeds', 'البذور و الزراعة', book_price),
    )
    options = [
        {'id': oid, 'label': label, 'price': price, 'stock': 9, 'active': True}
        for oid, label, price in editions
    ]
    options.append({
        'id': 'complete', 'label': 'المجموعة كاملة',
        'price': sum(option['price'] for option in options), 'active': True,
        'components': [option['id'] for option in options],
    })
    refresh_bundle_stock(options)
    images = list(dict.fromkeys(
        image for row in rows.values()
        for image in [row['image_url'], *json.loads(row['images'])] if image
    ))
    claimed = connection.execute(
        """INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated)
           VALUES(?,'applied',?,?) ON CONFLICT(action_id) DO NOTHING""",
        (action, len(rows), len(options)),
    )
    if not claimed.rowcount:
        return
    connection.execute(
        """UPDATE products SET name=?, price=?, image_url=?, images=?, options=?, stock=?, active=1
           WHERE id=?""",
        ('مجموعة المكتشف الصغير', min(price for _, _, price in editions),
         images[0] if images else '', json.dumps(images, ensure_ascii=False),
         json.dumps(options, ensure_ascii=False), physical_stock(options), parent['id']),
    )
    connection.executemany(
        'UPDATE products SET active=0,stock=0 WHERE id=?',
        [(row['id'],) for sku, row in rows.items() if sku != required[0]],
    )


def group_product_editions(connection, action_id, name, edition_specs, description=None, *, relink_stock=False):
    """Consolidate existing editions while retaining the original product records."""
    ensure_maintenance_table(connection)
    if connection.execute('SELECT 1 FROM maintenance_runs WHERE action_id=?',
                          (action_id,)).fetchone():
        return

    editions = []
    for source, option_id, label in edition_specs:
        if source.startswith('https://'):
            identity = source_identity(source)
            matches = [row for row in connection.execute("SELECT * FROM products WHERE source_url<>'' AND deleted=0")
                       if source_identity(row['source_url']) == identity]
        else:
            matches = connection.execute(
                'SELECT * FROM products WHERE source_sku=? AND deleted=0',
                (source,),
            ).fetchall()
        if len(matches) != 1 or json.loads(matches[0]['options']):
            return
        editions.append((matches[0], option_id, label))

    parent = editions[0][0]
    options = [
        {'id': option_id, 'label': label, 'stock': row['stock'],
         'price': row['price'], 'active': True}
        for row, option_id, label in editions
    ]
    images = list(dict.fromkeys(
        image for row, _, _ in editions
        for image in [row['image_url'], *json.loads(row['images'])] if image
    ))
    claimed = connection.execute(
        '''INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated)
           VALUES(?,'applied',?,?) ON CONFLICT(action_id) DO NOTHING''',
        (action_id, len(editions), len(options)),
    )
    if not claimed.rowcount:
        return
    connection.execute(
        '''UPDATE products SET name=?,name_en=?,description=?,description_en=?,
           image_url=?,images=?,options=?,stock=?,active=1 WHERE id=?''',
        (name, '', parent['description'] if description is None else description,
         '', images[0] if images else '', json.dumps(images, ensure_ascii=False),
         json.dumps(options, ensure_ascii=False), sum(option['stock'] for option in options),
         parent['id']),
    )
    connection.executemany(
        'UPDATE products SET active=0,stock=0 WHERE id=?',
        [(row['id'],) for row, _, _ in editions[1:]],
    )
    if relink_stock:
        for row, option_id, label in editions:
            # A later cancellation or expiry must put reserved units back in the merged option.
            connection.execute(
                """UPDATE lines SET product_id=?,option_id=?
                   WHERE product_id=? AND COALESCE(option_id,'')=''
                     AND order_id IN (SELECT id FROM orders WHERE status<>'cancelled')""",
                (parent['id'], option_id, row['id']),
            )
            connection.execute(
                """UPDATE purchases SET product_id=?,option_id=?,option_label=?
                   WHERE product_id=? AND COALESCE(option_id,'')='' AND status='ordered'""",
                (parent['id'], option_id, label, row['id']),
            )


SUPPLIER_STOCK_ACTION='owner-seven-books-stock-five-2026-11-06'
SUPPLIER_STOCK_SOURCES=('https://daralmaarefpublisher.com/products/%D9%83%D9%8A%D9%81-%D8%AA%D8%B9%D9%84%D9%85-%D8%AA%D9%86%D9%8A%D9%86%D9%83-%D8%A7%D9%86-%D9%8A%D9%82%D9%88%D9%84-%D9%85%D8%B1%D8%AD%D8%A8%D8%A7',
 'https://daralmaarefpublisher.com/products/%D9%83%D9%8A%D9%81-%D8%AA%D8%B9%D9%84%D9%85-%D8%AA%D9%86%D9%8A%D9%86%D9%83-%D8%A7%D9%84%D8%A5%D8%B5%D8%BA%D8%A7%D8%A1',
 'https://daralmaarefpublisher.com/products/%D9%83%D8%AA%D8%A7%D8%A8-%D8%A7%D9%84%D9%85%D8%B4%D8%A7%D8%B9%D8%B1-%D9%85%D8%A7-%D9%87%D9%88-%D9%87%D8%B0%D8%A7-%D8%A7%D9%84%D8%B4%D8%B9%D9%88%D8%B1',
 'https://daralmaarefpublisher.com/ar/products/%D8%AD%D9%8A%D9%86-%D9%8A%D8%AE%D8%AC%D9%84-%D8%A7%D9%84%D8%A7%D8%B3%D8%AF-%D8%A7%D9%86%D8%A7-%D9%88-%D9%85%D8%B4%D8%A7%D8%B9%D8%B1%D9%8A',
 'https://daralmaarefpublisher.com/products/%D8%AD%D9%8A%D9%86-%D8%AA%D8%BA%D8%B6%D8%A8-%D8%A7%D9%84%D8%A8%D8%B1%D9%86%D9%8A%D9%82%D8%A9-%D8%A7%D9%86%D8%A7-%D9%88-%D9%85%D8%B4%D8%A7%D8%B9%D8%B1%D9%8A',
 'https://daralmaarefpublisher.com/products/my-big-touch-and-feel-book',
 'https://daralmaarefpublisher.com/products/lets-get-dressed-baby-montessori')


def apply_seven_books_stock_reset(connection,existing_store,now=None):
    """Adjust only this uploaded batch, once; never change the product default."""
    connection.execute("""CREATE TABLE IF NOT EXISTS maintenance_runs(
        action_id TEXT PRIMARY KEY,status TEXT NOT NULL,products_updated INTEGER NOT NULL,
        options_updated INTEGER NOT NULL,applied_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    if connection.execute('SELECT 1 FROM maintenance_runs WHERE action_id=?',(SUPPLIER_STOCK_ACTION,)).fetchone():return
    status='applied';products_updated=options_updated=0
    if not existing_store:status='skipped_new_store'
    elif (now or datetime.now(timezone.utc))>=EXPIRES_AT:status='skipped_expired'
    else:
        for source in SUPPLIER_STOCK_SOURCES:
            row=connection.execute('SELECT id,options FROM products WHERE source_url=? AND deleted=0',(source,)).fetchone()
            if row is None:continue
            options=json.loads(row['options']);active=[o for o in options if o.get('active',True)]
            for option in active:option['stock']=5;options_updated+=1
            connection.execute('UPDATE products SET stock=?,options=? WHERE id=?',
                (5*len(active) if active else 5,json.dumps(options,ensure_ascii=False),row['id']))
            products_updated+=1
    connection.execute('INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated) VALUES(?,?,?,?)',
        (SUPPLIER_STOCK_ACTION,status,products_updated,options_updated))


def unhide_uploaded_batch_once(connection,root,existing_store,filename='unhide-batch-20261112.json'):
    """One owner-authorized visibility update; later hides remain untouched."""
    from product_identity import existing_product
    path=root/filename
    if not path.exists():return
    manifest=json.loads(path.read_text(encoding='utf-8'));action=manifest['action_id']
    connection.execute("""CREATE TABLE IF NOT EXISTS maintenance_runs(
        action_id TEXT PRIMARY KEY,status TEXT NOT NULL,products_updated INTEGER NOT NULL,
        options_updated INTEGER NOT NULL,applied_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    if connection.execute('SELECT 1 FROM maintenance_runs WHERE action_id=?',(action,)).fetchone():return
    updated=0;status='applied' if existing_store else 'skipped_new_store'
    if existing_store:
        ids={existing_product(connection,p) for p in manifest['products']}-{None}
        for pid in ids:
            updated+=connection.execute('UPDATE products SET active=1 WHERE id=? AND active=0 AND deleted=0',(pid,)).rowcount
    connection.execute('INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated) VALUES(?,?,?,0)',(action,status,updated))


def split_catalog_options(connection):
    """Convert the current catalog once in the startup transaction."""
    ensure_maintenance_table(connection)
    action = 'owner-split-catalog-options-v1'
    claimed = connection.execute(
        """INSERT INTO maintenance_runs(action_id,status,products_updated,options_updated)
           VALUES(?,'applied',0,0) ON CONFLICT(action_id) DO NOTHING""", (action,))
    if not claimed.rowcount:
        return
    connection.execute("""CREATE TABLE IF NOT EXISTS set_members(
        set_id INTEGER REFERENCES products(id), member_id INTEGER REFERENCES products(id),
        PRIMARY KEY(set_id,member_id))""")
    connection.execute("""CREATE TRIGGER IF NOT EXISTS refresh_set_stock
        AFTER UPDATE OF stock,deleted ON products BEGIN
        UPDATE products SET stock=(SELECT MIN(CASE WHEN m.deleted THEN 0 ELSE m.stock END)
            FROM set_members s JOIN products m ON m.id=s.member_id WHERE s.set_id=products.id)
        WHERE id IN (SELECT set_id FROM set_members WHERE member_id=NEW.id);
        END""")
    parents = children = 0
    rows = connection.execute("SELECT * FROM products WHERE deleted=0 AND options!='[]'").fetchall()
    for row in rows:
        product = dict(row)
        options = json.loads(product['options'])
        active = [o for o in options if o.get('active', True)]
        if not active:
            continue
        parents += 1
        archived = [o for o in options if not o.get('active', True)]
        pid = product.pop('id')
        dragon = product.get('source_sku') == 'daralmaarefpublisher.com:81336'
        if dragon:
            active.sort(key=lambda o: o['id'] != 'dragon-81336')
        targets = {}
        for index, option in enumerate(active):
            children += 1
            from purchase_costs import priced_product
            item = dict(priced_product(connection, dict(product,id=pid), option))
            item.pop('id')
            if option.get('components'):
                item['cost'] *= len(option['components'])
            for field in ('name', 'name_en'):
                if item[field]:
                    item[field] += ' — ' + option['label']
            item['stock'] = option['stock']
            if option.get('price') is not None:
                item['price'] = option['price']
            item['options'] = json.dumps(archived if not index else [], ensure_ascii=False)
            target = pid if not index else None
            if dragon:
                item['description'] = item['description'].replace(' اختر عنوان القصة من الخيارات.', '')
                # The previous grouping left the original editions hidden with zero stock.
                if index and option['id'].startswith('dragon-'):
                    original = connection.execute(
                        """SELECT * FROM products WHERE source_sku=? AND active=0
                           AND deleted=0 AND stock=0 AND options='[]' AND id<>?""",
                        ('daralmaarefpublisher.com:' + option['id'][7:], pid)).fetchone()
                    if original:
                        target = original['id']
                        for key in ('source_url','source_sku','source_currency','source_price',
                                    'images','image_url','description','description_en'):
                            item[key] = original[key]
            if target is None:
                item.pop('source_url', None)
                item.pop('source_sku', None)
                columns = ','.join(item)
                placeholders = ','.join('?' for key in item)
                target = connection.execute(
                    f'INSERT INTO products({columns}) VALUES({placeholders})',
                    tuple(item.values())).lastrowid
            else:
                assignments = ','.join(f'{key}=?' for key in item)
                connection.execute(f'UPDATE products SET {assignments} WHERE id=?',
                                   (*item.values(), target))
            targets[option["id"]] = target
            # Preserve historical labels and financial snapshots. Returns and
            # pending receipts now adjust the standalone item's stock.
            for table in ('lines', 'purchases'):
                connection.execute(
                    f'UPDATE {table} SET product_id=?,option_id=NULL WHERE product_id=? AND option_id=?',
                    (target, pid, option['id']))
        for option in active:
            for member in option.get('components', []):
                connection.execute('INSERT INTO set_members VALUES(?,?)',
                                   (targets[option['id']],targets[member]))
    connection.execute(
        'UPDATE maintenance_runs SET products_updated=?,options_updated=? WHERE action_id=?',
        (parents, children, action))
