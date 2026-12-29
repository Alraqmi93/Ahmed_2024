import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from catalog_import import apply_catalog
from maintenance import DRAGON_SERIES_EDITIONS, MOM_HUG_EDITIONS, FIRST_WORDS_EDITIONS


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.environment = patch.dict(os.environ, {'DATA_DIR':self.directory.name, 'LOAD_BUNDLED_CATALOG':'1'})
        self.environment.start()
        spec = importlib.util.spec_from_file_location('catalog_test_server', Path(__file__).with_name('server.py'))
        self.server = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.server)

    def tearDown(self):
        self.environment.stop()
        self.directory.cleanup()

    @patch("maintenance.split_catalog_options", new=lambda c: None)  # Verify raw import before splitting.
    def test_import_prices_assets_and_repeatability(self):
        self.server.init()
        expected=json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf-8'))['products']
        expected+=json.loads(Path(__file__).with_name('supplier-catalog.json').read_text(encoding='utf-8'))['products']
        expected+=json.loads(Path(__file__).with_name('asfar-catalog.json').read_text(encoding='utf-8'))['products']
        expected+=json.loads(Path(__file__).with_name('supplier-batch-20261106-02.json').read_text(encoding='utf-8'))['products']
        expected+=json.loads(Path(__file__).with_name('moon-catalog.json').read_text(encoding='utf-8'))['products']
        latest=json.loads(Path(__file__).with_name('supplier-batch-20261106-03.json').read_text(encoding='utf-8'))
        expected += [p for p in latest['products'] if p['name'] in latest['new_product_titles']]
        expected += json.loads(Path(__file__).with_name('digital-future-catalog.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('digital-future-little-muslim.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-02.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-03.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-04.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-05.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('dawr-wa-aktashif.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('touch-smell-discover.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-06.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-07.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('biha-ibdai-ya-ommi.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-08.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('lets-learn-and-play.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-09.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-10.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-11.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('match-and-play.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('big-puzzle-small-hands.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-12.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-13.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('beginners-encyclopedia.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-14.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-15.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261205-16.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('owner-books-20261205.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('owner-pet-stories.json').read_text(encoding='utf-8'))['products']
        cushi_boxes=json.loads(Path(__file__).with_name('owner-cushi-boxes.json').read_text(encoding='utf-8'))['products']
        cushi_galleries=json.loads(Path(__file__).with_name('owner-cushi-galleries.json').read_text(encoding='utf-8'))['products']
        cushi_images={gallery['source_sku']:gallery['images'] for gallery in cushi_galleries}
        expected += [{**box,'images':cushi_images[box['source_sku']]} for box in cushi_boxes]
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-02.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-03.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-04.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-05.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-06.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-07.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('owner-what-color-mom.json').read_text(encoding='utf-8'))['products']
        uploaded_books=json.loads(Path(__file__).with_name('supplier-batch-20261206-08.json').read_text(encoding='utf-8'))['products']
        expected.append(uploaded_books[-1])
        weaning_images={p['name']:p['images'] for p in uploaded_books[:-1]}
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-09.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-10.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261206-11.json').read_text(encoding='utf-8'))['products']
        expected += json.loads(Path(__file__).with_name('supplier-batch-20261208.json').read_text(encoding='utf-8'))['products']
        by_sku={product['source_sku']:product for product in expected}
        dragon_books=[by_sku['daralmaarefpublisher.com:'+sku] for sku, _ in DRAGON_SERIES_EDITIONS]
        i_spy_skus=('Z.1713.17054192843031235','Z.1713.17054205297741654',
                     'Z.1713.17054244090357308','Z.1713.170541982225504')
        with self.server.db() as c:
            rows=c.execute("SELECT * FROM products WHERE source_url<>'' OR source_sku LIKE 'owner:%'").fetchall()
            self.assertEqual(len(rows),len(expected))
            self.assertEqual(c.execute('SELECT count(*) FROM products WHERE active=1').fetchone()[0],len(expected)-22)
            for row in rows:
                product=next(p for p in expected if p['source_url']==row['source_url'] and p['source_sku']==row['source_sku'])
                self.assertEqual(row['price'],3700 if product['source_sku']=='6460' else product['price'])
                self.assertEqual(row['source_currency'],product['source_currency'])
                images=product.get('images')
                stock=product.get('initial_stock',0)
                if product['name'] in weaning_images:
                    images=list(dict.fromkeys([product['image_url'],*weaning_images[product['name']]]))
                elif product == dragon_books[0]:
                    self.assertEqual(row['name'],'كيف تعلم تنينك')
                    self.assertEqual(row['active'],1)
                    images=list(dict.fromkeys(image for book in dragon_books for image in book['images']))
                    options=json.loads(row['options'])
                    self.assertEqual([o['label'] for o in options],[label for _, label in DRAGON_SERIES_EDITIONS])
                    self.assertEqual([o['stock'] for o in options],[book.get('initial_stock',0) for book in dragon_books])
                    self.assertEqual([o['price'] for o in options],[book['price'] for book in dragon_books])
                    stock=sum(o['stock'] for o in options)
                elif product in dragon_books:
                    self.assertEqual(row['active'],0)
                    stock=0
                elif product['source_sku']==FIRST_WORDS_EDITIONS[0][0]:
                    self.assertEqual((row['name'],row['active']),('أول 100 كلمة',1))
                    editions=[by_sku[sku] for sku,_,_ in FIRST_WORDS_EDITIONS]
                    images=list(dict.fromkeys(edition['image_url'] for edition in editions))
                    options=json.loads(row['options'])
                    self.assertEqual([(o['id'],o['label'],o['price'],o['stock']) for o in options],
                                     [(oid,label,edition['price'],edition.get('initial_stock',0))
                                      for (_,oid,label),edition in zip(FIRST_WORDS_EDITIONS,editions)])
                    stock=sum(o['stock'] for o in options)
                elif product['source_sku']==FIRST_WORDS_EDITIONS[1][0]:
                    self.assertEqual(row['active'],0)
                    stock=0
                elif product['source_sku']==MOM_HUG_EDITIONS[0][0]:
                    self.assertEqual((row['name'],row['active']),('حضن ماما',1))
                    editions=[by_sku[sku] for sku,_,_ in MOM_HUG_EDITIONS]
                    images=list(dict.fromkeys(image for edition in editions
                        for image in [edition.get('image_url'),*edition.get('images',[])] if image))
                    options=json.loads(row['options'])
                    self.assertEqual([(o['id'],o['label'],o['price'],o['stock']) for o in options],
                                     [(oid,label,edition['price'],edition.get('initial_stock',0))
                                      for (_,oid,label),edition in zip(MOM_HUG_EDITIONS,editions)])
                    stock=sum(o['stock'] for o in options)
                elif product['source_sku'] in {sku for sku,_,_ in MOM_HUG_EDITIONS[1:]}:
                    self.assertEqual(row['active'],0)
                    stock=0
                elif product['source_sku']=='RD156-B':
                    farm=by_sku['RD156-A']
                    self.assertEqual((row['name'],row['active']),('الكتاب التفاعلي',1))
                    images=list(dict.fromkeys(product['images']+farm['images']))
                    options=json.loads(row['options'])
                    self.assertEqual([(o['id'],o['label'],o['price'],o['stock']) for o in options],
                                     [('RD156-B','المدينة',product['price'],0),
                                      ('RD156-A','المزرعة',farm['price'],0)])
                elif product['source_sku']=='RD156-A':
                    self.assertEqual((row['active'],row['stock']),(0,0))
                elif product['source_sku']==i_spy_skus[0]:
                    self.assertEqual((row['name'],row['active']),('أنا أبحث',1))
                    images=[by_sku[sku]['image_url'] for sku in i_spy_skus]
                    options=json.loads(row['options'])
                    self.assertEqual([o['label'] for o in options],
                                     ['في الغابة','صغار الحيوانات','في البحار','في المزرعة'])
                    self.assertEqual([o['stock'] for o in options],[0]*4)
                    self.assertEqual([o['price'] for o in options],[by_sku[sku]['price'] for sku in i_spy_skus])
                elif product['source_sku'] in i_spy_skus:
                    self.assertEqual((row['active'],row['stock']),(0,0))
                elif product['source_sku']=='81192':
                    duck=by_sku['9786144631690']
                    self.assertEqual((row['name'],row['active']),('أتعلم بحاسة اللمس',1))
                    images=list(dict.fromkeys(product['images']+duck['images']))
                    options=json.loads(row['options'])
                    self.assertEqual([(o['label'],o['price'],o['stock']) for o in options],
                                     [('ما الذي تحبه الدبة؟',product['price'],0),
                                      ('ما الذي تحبه البطة الصغيرة؟',duck['price'],0)])
                elif product['source_sku']=='9786144631690':
                    self.assertEqual((row['active'],row['stock']),(0,0))
                elif product['source_sku']=='6460':
                    self.assertEqual((row['name'],row['active']),('مجموعة المكتشف الصغير',1))
                    editions=[by_sku[sku] for sku in (
                        '6404','6405','Z.1713.16903943374582112','Z.1713.16903944813785493',
                        'Z.1713.16903945646927462','Z.1713.16903952589636562')]
                    images=list(dict.fromkeys(
                        image for edition in [product,*editions]
                        for image in [edition.get('image_url'),*edition.get('images',[])] if image
                    ))
                    options=json.loads(row['options'])
                    self.assertEqual([o['label'] for o in options],
                                     ['الطاهي المحترف','نأكل لننمو','الثمار الملونة',
                                      'البذور و الزراعة','المجموعة كاملة'])
                    self.assertEqual([o['stock'] for o in options],[9]*5)
                    self.assertEqual(options[-1]['components'],[o['id'] for o in options[:-1]])
                    self.assertEqual(options[-1]['price'],14800)
                    stock=36
                elif product['source_sku'] in (
                    '6404','6405','Z.1713.16903943374582112','Z.1713.16903944813785493',
                    'Z.1713.16903945646927462','Z.1713.16903952589636562',
                ):
                    self.assertEqual(row['active'],0)
                    stock=0
                elif product['source_sku']=='RD29-D':
                    update=json.loads(Path(__file__).with_name('education-first-options.json').read_text(encoding='utf-8'))
                    self.assertEqual(row['name'],update['name'])
                    self.assertEqual(json.loads(row['options']),update['options'])
                    images=list(dict.fromkeys([product['images'][0], *product['images'], *update['images']]))
                    stock=sum(option['stock'] for option in update['options'])
                if images is not None:
                    self.assertEqual(json.loads(row['images']),images)
                    for image in images:self.assertTrue((Path(__file__).parent/image.lstrip('/')).is_file())
                self.assertEqual(row['stock'],stock)
                if 'initial_options' in product:
                    self.assertEqual(json.loads(row['options']),product['initial_options'])
                self.assertEqual(row['cost_known'],0)
                if images == []:
                    self.assertEqual(row['image_url'],'')
                else:
                    self.assertTrue((Path(__file__).parent/row['image_url'].lstrip('/')).is_file())
            first=rows[0]['id']
            c.execute('UPDATE products SET price=1234,stock=9,active=0 WHERE id=?',(first,))
            c.execute("INSERT INTO settings VALUES('whatsapp_number','96890000000')")
        self.server.init()
        with self.server.db() as c:
            row=c.execute('SELECT * FROM products WHERE id=?',(first,)).fetchone()
            self.assertEqual((row['price'],row['stock'],row['active']),(1234,9,0))
            self.assertEqual(c.execute("SELECT count(*) FROM products WHERE source_url<>'' OR source_sku LIKE 'owner:%'").fetchone()[0],len(expected))
            self.assertEqual(c.execute("SELECT value FROM settings WHERE key='whatsapp_number'").fetchone()[0],'96890000000')

    def test_asfar_batch_stock_galleries_and_repeat_upload(self):
        from supplier_import import apply_supplier_file
        self.server.init()
        root=Path(__file__).parent
        with self.server.db() as c:
            rows=c.execute("SELECT * FROM products WHERE source_url LIKE 'https://darasfarstore.com/%'").fetchall()
            self.assertEqual(len(rows),27)
            self.assertEqual(sum(len(json.loads(r['images'])) for r in rows),177)
            self.assertEqual(max(len(json.loads(r['images'])) for r in rows),15)
            self.assertTrue(all(r['stock']==5 for r in rows))
            first,second=rows[0]['id'],rows[1]['id']
            c.execute('UPDATE products SET stock=2,price=1111,active=0 WHERE id=?',(first,))
            c.execute('UPDATE products SET deleted=1,active=0 WHERE id=?',(second,))
        with tempfile.TemporaryDirectory() as directory:
            temp=Path(directory)
            (temp/'catalog-images').symlink_to(root/'catalog-images',target_is_directory=True)
            manifest=json.loads((root/'asfar-catalog.json').read_text(encoding='utf-8'))
            manifest['version']='repeat-asfar-upload-test'
            (temp/'asfar-catalog.json').write_text(json.dumps(manifest),encoding='utf-8')
            with self.server.db() as c:apply_supplier_file(c,temp,'asfar-catalog.json')
        self.server.init()
        with self.server.db() as c:
            self.assertEqual(c.execute('SELECT stock,price,active FROM products WHERE id=?',(first,)).fetchone()[:],(2,1111,0))
            self.assertEqual(c.execute('SELECT deleted FROM products WHERE id=?',(second,)).fetchone()[0],1)
            self.assertEqual(c.execute("SELECT count(*) FROM products WHERE source_url LIKE 'https://darasfarstore.com/%'").fetchone()[0],27)

    @patch("maintenance.split_catalog_options", new=lambda c: None)  # Verify raw import before splitting.
    def test_second_supplier_batch_quantities_conversion_and_restart(self):
        from decimal import Decimal,ROUND_HALF_UP
        manifest=json.loads(Path(__file__).with_name('supplier-batch-20261106-02.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['products']),17)
        self.assertEqual(len(manifest['skipped_existing_titles']),30)
        self.server.init()
        total_photos=0
        with self.server.db() as c:
            dragon=c.execute("SELECT options FROM products WHERE name='كيف تعلم تنينك'").fetchone()
            dragon_options={option['id']:option for option in json.loads(dragon['options'])}
            for product in manifest['products']:
                row=c.execute('SELECT * FROM products WHERE source_url=?',(product['source_url'],)).fetchone()
                self.assertIsNotNone(row)
                option=dragon_options.get('dragon-'+product['source_sku'].rsplit(':',1)[-1])
                if option is None:
                    self.assertEqual(row['stock'],5)
                else:
                    self.assertEqual((row['stock'],row['active'],option['stock']),(0,0,5))
                expected=int((Decimal(product['source_price'])*Decimal('0.3845')*1000).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
                self.assertEqual(row['price'],expected)
                total_photos+=len(json.loads(row['images']))
            self.assertEqual(total_photos,31)
            pid=row['id'];c.execute('UPDATE products SET stock=1,price=999,active=0 WHERE id=?',(pid,))
            count=c.execute('SELECT count(*) FROM products').fetchone()[0]
        self.server.init()
        with self.server.db() as c:
            self.assertEqual(c.execute('SELECT stock,price,active FROM products WHERE id=?',(pid,)).fetchone()[:],(1,999,0))
            self.assertEqual(c.execute('SELECT count(*) FROM products').fetchone()[0],count)

    def test_photo_backfill_runs_even_when_product_batch_was_imported(self):
        self.server.init()
        with self.server.db() as c:
            row=c.execute("SELECT * FROM products WHERE source_url LIKE 'https://darasfarstore.com/%' LIMIT 1").fetchone()
            pid=row['id'];expected=json.loads(row['images'])
            c.execute("UPDATE products SET images='[]',stock=2,price=777,active=0,description='Owner details' WHERE id=?",(pid,))
            c.execute('DROP TABLE gallery_imports')
        self.server.init()
        with self.server.db() as c:
            row=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
            self.assertEqual(json.loads(row['images']),expected)
            self.assertEqual((row['stock'],row['price'],row['active'],row['description']),(2,777,0,'Owner details'))
            c.execute('UPDATE products SET images=? WHERE id=?',(json.dumps([row['image_url']]),pid))
        self.server.init()
        with self.server.db() as c:
            row=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
            self.assertEqual(json.loads(row['images']),[row['image_url']])

    def test_ten_part_upload_adds_three_and_preserves_existing_stock(self):
        from supplier_import import apply_supplier_file
        root=Path(__file__).parent
        latest=json.loads((root/'supplier-batch-20261106-03.json').read_text(encoding='utf-8'))
        self.assertEqual(len(latest['products']),93)
        self.assertEqual(len(latest['new_product_titles']),3)
        self.assertEqual(len(latest['existing_product_titles']),90)
        # Simulate the live store before this batch was deployed.
        os.environ['LOAD_BUNDLED_CATALOG']='0'
        self.server.init()
        from catalog_import import apply_catalog
        with self.server.db() as c:
            apply_catalog(c,root)
            for file in ('supplier-catalog.json','asfar-catalog.json','supplier-batch-20261106-02.json','moon-catalog.json'):
                apply_supplier_file(c,root,file)
            pid=c.execute("SELECT id FROM products WHERE source_url LIKE 'https://moon-edu.com/%' LIMIT 1").fetchone()[0]
            c.execute("UPDATE products SET stock=2,price=777,description='Owner details',active=0 WHERE id=?",(pid,))
            before=c.execute('SELECT count(*) FROM products').fetchone()[0]
            apply_supplier_file(c,root,'supplier-batch-20261106-03.json')
            self.assertEqual(c.execute('SELECT count(*) FROM products').fetchone()[0],before+3)
            self.assertEqual(c.execute('SELECT stock,price,description,active FROM products WHERE id=?',(pid,)).fetchone()[:],(2,777,'Owner details',0))
            photos=0
            for product in latest['products']:
                if product['name'] not in latest['new_product_titles']:continue
                row=c.execute('SELECT * FROM products WHERE source_url=?',(product['source_url'],)).fetchone()
                self.assertEqual((row['stock'],row['price']),(5,7690));photos+=len(json.loads(row['images']))
            self.assertEqual(photos,6)
            apply_supplier_file(c,root,'supplier-batch-20261106-03.json')
            self.assertEqual(c.execute('SELECT count(*) FROM products').fetchone()[0],before+3)

    def test_explicit_latest_upload_refresh_merges_photos_once(self):
        from supplier_import import apply_supplier_file
        self.server.init()
        root=Path(__file__).parent
        manifest=json.loads((root/'supplier-batch-20261106-03.json').read_text(encoding='utf-8'))
        with self.server.db() as c:
            version=c.execute("SELECT 1 FROM catalog_imports WHERE version='owner-refresh-latest-uploads-20261116-v1'").fetchone()
            self.assertIsNotNone(version)
            product=next(p for p in manifest['products'] if p['source_url'].startswith('https://moon-edu.com/'))
            row=c.execute('SELECT * FROM products WHERE source_url=?',(product['source_url'],)).fetchone()
            pid=row['id'];count=c.execute('SELECT count(*) FROM products').fetchone()[0]
            c.execute("UPDATE products SET images='[]',stock=2,price=777,active=0,description='Owner details' WHERE id=?",(pid,))
            apply_supplier_file(c,root,'supplier-batch-20261106-03.json',import_version='another-explicit-owner-refresh-test')
            row=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
            self.assertEqual(json.loads(row['images']),product['images'])
            self.assertEqual((row['stock'],row['price'],row['active'],row['description']),(2,777,0,'Owner details'))
            c.execute('UPDATE products SET images=? WHERE id=?',(json.dumps([row['image_url']]),pid))
            apply_supplier_file(c,root,'supplier-batch-20261106-03.json',import_version='another-explicit-owner-refresh-test')
            row=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
            self.assertEqual(json.loads(row['images']),[row['image_url']])
            self.assertEqual(c.execute('SELECT count(*) FROM products').fetchone()[0],count)

    def test_modified_demo_is_preserved(self):
        os.environ['LOAD_BUNDLED_CATALOG']='0'
        self.server.init()
        with self.server.db() as c:c.execute('UPDATE products SET price=9999 WHERE id=1')
        os.environ['LOAD_BUNDLED_CATALOG']='1'
        self.server.init()
        with self.server.db() as c:
            self.assertEqual(c.execute('SELECT active,price FROM products WHERE id=1').fetchone()[:],(1,9999))
            self.assertEqual(c.execute('SELECT active FROM products WHERE id=2').fetchone()[0],0)

    def test_deleted_catalog_products_stay_deleted_after_imports(self):
        self.server.init()
        root=Path(__file__).parent
        with self.server.db() as c:
            pid=c.execute("SELECT id FROM products WHERE source_sku<>'' LIMIT 1").fetchone()[0]
            c.execute('UPDATE products SET deleted=1,active=0 WHERE id=?',(pid,))
            count=c.execute('SELECT count(*) FROM products').fetchone()[0]
        with tempfile.TemporaryDirectory() as directory:
            temporary=Path(directory)
            (temporary/'catalog-images').symlink_to(root/'catalog-images',target_is_directory=True)
            manifest=json.loads((root/'catalog.json').read_text(encoding='utf-8'))
            manifest['version']='future-import-test'
            (temporary/'catalog.json').write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf-8')
            with self.server.db() as c:apply_catalog(c,temporary)
        self.server.init()
        with self.server.db() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM products').fetchone()[0],count)
            self.assertEqual(c.execute('SELECT deleted,active FROM products WHERE id=?',(pid,)).fetchone()[:],(1,0))

    def test_incremental_upgrade_preserves_edits_visibility_and_orders(self):
        os.environ['LOAD_BUNDLED_CATALOG']='0'
        self.server.init()
        root=Path(__file__).parent
        manifest=json.loads((root/'catalog.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as old_root:
            old_root=Path(old_root)
            (old_root/'catalog-images').symlink_to(root/'catalog-images',target_is_directory=True)
            previous={**manifest,'version':'previous-17-product-export','products':manifest['products'][:17]}
            (old_root/'catalog.json').write_text(json.dumps(previous,ensure_ascii=False),encoding='utf-8')
            with self.server.db() as c:
                apply_catalog(c,old_root)
                sku=previous['products'][0]['source_sku']
                pid=c.execute('SELECT id FROM products WHERE source_sku=?',(sku,)).fetchone()[0]
                c.execute("UPDATE products SET price=1234,stock=7,active=0,source_url='https://darheba.com/ar-om/products/old-alias' WHERE id=?",(pid,))
                c.execute('UPDATE products SET active=1 WHERE id=2')
                oid=c.execute("INSERT INTO orders(customer,phone,address,total,cost) VALUES('Test','90000000','Test',1234,0)").lastrowid
                c.execute("INSERT INTO lines(order_id,product_id,name,quantity,price,cost) VALUES(?,?,'Test',1,1234,0)",(oid,pid))
            with self.server.db() as c:apply_catalog(c,root)
            with self.server.db() as c:
                self.assertEqual(c.execute("SELECT count(*) FROM products WHERE source_sku<>''").fetchone()[0],len(manifest['products']))
                self.assertEqual(c.execute('SELECT price,stock,active FROM products WHERE id=?',(pid,)).fetchone()[:],(1234,7,0))
                self.assertEqual(c.execute('SELECT active FROM products WHERE id=2').fetchone()[0],1)
                self.assertEqual(c.execute('SELECT total FROM orders WHERE id=?',(oid,)).fetchone()[0],1234)
                self.assertEqual(c.execute('SELECT quantity FROM lines WHERE order_id=?',(oid,)).fetchone()[0],1)


if __name__=='__main__':unittest.main()
