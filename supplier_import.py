"""Idempotent additions from owner-supplied product exports."""
import json
import re
from product_identity import existing_product
from product_categories import stored_categories
from gallery_import import merge_uploaded_galleries


def apply_supplier_catalog(connection,root):
    for filename in ('supplier-catalog.json','asfar-catalog.json','supplier-batch-20261106-02.json','moon-catalog.json','supplier-batch-20261106-03.json','digital-future-catalog.json'):
        apply_supplier_file(connection,root,filename)
    # Explicit owner request to reload the latest ZIP batch once.
    apply_supplier_file(connection,root,'supplier-batch-20261106-03.json',import_version='owner-refresh-latest-uploads-20261116-v1')
    apply_supplier_file(connection,root,'digital-future-little-muslim.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-02.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-03.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-04.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-05.json')
    apply_supplier_file(connection,root,'dawr-wa-aktashif.json')
    apply_supplier_file(connection,root,'touch-smell-discover.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-06.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-07.json')
    apply_supplier_file(connection,root,'biha-ibdai-ya-ommi.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-08.json')
    apply_supplier_file(connection,root,'lets-learn-and-play.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-09.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-10.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-11.json')
    apply_supplier_file(connection,root,'match-and-play.json')
    apply_supplier_file(connection,root,'big-puzzle-small-hands.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-12.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-13.json')
    apply_supplier_file(connection,root,'beginners-encyclopedia.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-14.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-15.json')
    apply_supplier_file(connection,root,'supplier-batch-20261205-16.json')
    apply_supplier_file(connection,root,'owner-books-20261205.json')
    apply_supplier_file(connection,root,'owner-pet-stories.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-02.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-03.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-04.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-05.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-06.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-07.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-08.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-09.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-10.json')
    apply_supplier_file(connection,root,'supplier-batch-20261206-11.json')
    apply_supplier_file(connection,root,'supplier-batch-20261208.json')
    apply_supplier_file(connection,root,'supplier-batch-20261214.json')
    apply_supplier_file(connection,root,'supplier-batch-20261216.json')
    apply_supplier_file(connection,root,'supplier-batch-20261219.json')
    apply_supplier_file(connection,root,'owner-what-color-mom.json')
    apply_supplier_file(connection,root,'owner-cushi-boxes.json')
    apply_supplier_file(connection,root,'supplier-batch-20261229.json')
    cushi_gallery=root/'owner-cushi-galleries.json'
    if cushi_gallery.exists():
        merge_uploaded_galleries(connection,root,json.loads(cushi_gallery.read_text(encoding='utf-8')))
    gallery=root/'gallery-updates-20261106.json'
    if gallery.exists():merge_uploaded_galleries(connection,root,json.loads(gallery.read_text(encoding='utf-8')))


def apply_supplier_file(connection,root,filename,import_version=None):
    path=root/filename
    if not path.exists():return
    manifest=json.loads(path.read_text(encoding='utf-8'))
    if import_version:manifest={**manifest,'version':import_version}
    connection.execute('CREATE TABLE IF NOT EXISTS catalog_imports(version TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)')
    merge_uploaded_galleries(connection,root,manifest)
    if connection.execute('SELECT 1 FROM catalog_imports WHERE version=?',(manifest['version'],)).fetchone():return
    for product in manifest['products']:
        owner_supplied = not product['source_url'] and product['source_sku'].startswith('owner:')
        if not owner_supplied and not product['source_url'].startswith((
            'https://daralmaarefpublisher.com/', 'https://darasfarstore.com/',
            'https://moon-edu.com/', 'https://digital-future.sa/', 'https://darrabieshop.com/',
            'https://www.bookxcess.com/', 'https://priddybooks.com/',
            'https://www.digital-future.net/', 'https://hiber.om/', 'https://marfabooks.com/',
            'https://lmind.sa/', 'https://iqraabookshop.com/',
            'https://ktateeb.ae/', 'https://dar-alkitab.com/', 'https://www.aseeralkotb.com/',
            'https://sam-books.com/', 'https://qasaqis.store/', 'https://royabooks.com/',
            'https://fjr-book.com/', 'https://brainy-bookstore.com/', 'https://norelelm.com/',
            'https://withmetoys.com/', 'https://daralhuda.net/', 'https://alburagh.com/', 'https://darafkar.com/',
            'https://criandos.cl/', 'https://daralhayat-jo.com/', 'https://ajyaal.net/', 'https://booksgardenstore.com/', 'https://maktabetalarab.com/',
            'https://hekaya.eu/', 'https://sherinebooks.com/', 'https://www.mazribookstore.com/',
            'https://millystationery.com/', 'https://www.kykbs.com/',
        )):raise ValueError('Unexpected supplier source')
        if not isinstance(product['price'],int) or product['price']<0:raise ValueError('Invalid converted price')
        images = product['images']
        if not (0 if owner_supplied else 1) <= len(images) <= 30:
            raise ValueError('Invalid gallery size')
        for image in images:
            if not re.fullmatch(r'/catalog-images/[a-f0-9]{24}\.webp',image) or not (root/image.lstrip('/')).is_file():raise ValueError('Invalid or missing supplier image')
        existing_id=existing_product(connection,product)
        if existing_id is not None:
            if manifest.get('unhide_and_zero_stock') is True:
                existing=connection.execute('SELECT options FROM products WHERE id=? AND deleted=0',(existing_id,)).fetchone()
                if existing is not None:
                    options=json.loads(existing['options'])
                    for option in options:
                        option['stock']=0
                    connection.execute('UPDATE products SET active=1,stock=0,options=? WHERE id=?',
                                       (json.dumps(options,ensure_ascii=False),existing_id))
            continue
        initial_stock=product.get('initial_stock',0)
        if type(initial_stock) is not int or not 0<=initial_stock<=100000:raise ValueError('Invalid batch stock')
        options = product.get('initial_options', [])
        if any(type(option['stock']) is not int or option['stock'] < 0 for option in options):
            raise ValueError('Invalid option stock')
        if options and sum(option['stock'] for option in options) != initial_stock:
            raise ValueError('Batch stock must match option stock')
        connection.execute('''INSERT INTO products
            (name,category,age,language,price,cost,stock,emoji,description,active,
             name_en,description_en,image_url,images,cost_known,source_url,source_price,source_currency,source_sku,options)
            VALUES(?,?,'unspecified',?,?,0,?,'📚',?,1,?,?,?,?,0,?,?,?,?,?)''',
            (product['name'],stored_categories(product.get('categories',['books']),product['language']),product['language'],product['price'],initial_stock,product['description'],
             product.get('name_en',product['name'] if product['language']=='English' else ''),
             product.get('description_en',product['description'] if product['language']=='English' else ''),
             images[0] if images else '',json.dumps(images),product['source_url'],
             product['source_price'],product['source_currency'],product['source_sku'],json.dumps(options,ensure_ascii=False)))
    connection.execute('INSERT INTO catalog_imports(version) VALUES(?)',(manifest['version'],))
