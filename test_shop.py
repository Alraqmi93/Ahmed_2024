import unittest, tempfile, subprocess, os, secrets, time, json, urllib.request, urllib.error, http.cookiejar
from pathlib import Path

class ShopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.password=secrets.token_urlsafe(24)
        command=['bash','start-production.sh'] if os.environ.get('TEST_PRODUCTION') else ['python3','server.py']
        cls.proc=subprocess.Popen(command,cwd=Path(__file__).parent,env={**os.environ,'DATA_DIR':cls.tmp.name,'PORT':'18080','ADMIN_PASSWORD':cls.password,'COOKIE_SECURE':'0','LOAD_BUNDLED_CATALOG':'0'},stdout=subprocess.DEVNULL)
        cls.client=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        for _ in range(60):
            try: cls.call('/api/products'); break
            except OSError: time.sleep(.05)
        else: raise RuntimeError('Server failed to start')
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.proc.wait(); cls.tmp.cleanup()
    @classmethod
    def call(cls,path,data=None):
        req=urllib.request.Request('http://127.0.0.1:18080'+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
        with cls.client.open(req) as r:return json.load(r)
    def test_whatsapp_checkout_saves_before_the_handoff(self):
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        original=self.call('/api/settings').get('whatsapp_number','')
        product=self.call('/api/products')[0]
        customer=dict(customer='WhatsApp checkout',phone='90000000',address='Test',wilayat='مسقط',
                      delivery_method='home',via_whatsapp=True,items=[{'id':product['id'],'quantity':1}])
        before={order['id'] for order in self.call('/api/admin')['orders']}
        try:
            self.call('/api/admin/settings',{'whatsapp_number':''})
            with self.assertRaises(urllib.error.HTTPError) as failure:
                self.call('/api/orders',customer)
            self.assertEqual(failure.exception.code,400)
            self.assertEqual({order['id'] for order in self.call('/api/admin')['orders']},before)
            self.call('/api/admin/settings',{'whatsapp_number':'96890000000'})
            order=self.call('/api/orders',customer)
            saved=next(row for row in self.call('/api/admin')['orders'] if row['id']==order['id'])
            self.assertEqual((saved['customer'],saved['status']),('WhatsApp checkout','new'))
            self.assertIsNone(saved['whatsapp_opened_at'])
            self.call('/api/orders/whatsapp',{'id':order['id'],'token':order['payment_token']})
            tracked=next(row for row in self.call('/api/admin')['orders'] if row['id']==order['id'])
            self.assertTrue(tracked['whatsapp_opened_at'])
            self.assertEqual(order['payment_settings']['whatsapp_number'],'96890000000')
            self.call('/api/admin/status',{'id':order['id'],'status':'cancelled'})
        finally:
            self.call('/api/admin/settings',{'whatsapp_number':original})

    def test_wilayat_delivery(self):
        settings=self.call('/api/settings')
        names=[ar for _, _, group in settings['governorates'] for ar, _ in group]
        self.assertEqual(len(set(names)),63)
        self.assertEqual(set(names),set(settings['wilayat_fees']))
        restricted={
            'خصب':3000,'الجازر':3000,'مصيرة':3000,'الدقم':3000,'محوت':3000,
            'شليم وجزر الحلانيات':3000,'الجبل الأخضر':3000,'دباء':3000,
            'هيماء':2000,'ثمريت':2000,'المزيونة':2000,
        }
        self.assertEqual({name:fees['home'] for name,fees in settings['wilayat_fees'].items()
                          if 'office' not in fees},restricted)
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        product=self.call('/api/products')[0]
        base={'customer':'Test','phone':'90000000','address':'Test',
              'items':[{'id':product['id'],'quantity':1}]}
        for wilayat in ['', 'Unknown', *restricted]:
            with self.subTest(wilayat=wilayat), self.assertRaises(urllib.error.HTTPError) as failure:
                self.call('/api/orders',{**base,'wilayat':wilayat,'delivery_method':'office'})
            self.assertEqual(failure.exception.code,400)
        for wilayat,method,fee in [('مسقط','office',1000),('مسقط','home',2000),
                                   ('دباء','home',3000),('هيماء','home',2000)]:
            with self.subTest(wilayat=wilayat,method=method):
                order=self.call('/api/orders',{**base,'wilayat':wilayat,'delivery_method':method,'delivery_fee':1})
                self.assertEqual((order['wilayat'],order['delivery_fee'],order['total_due']),
                                 (wilayat,fee,order['total']+fee))
                saved=next(row for row in self.call('/api/admin')['orders'] if row['id']==order['id'])
                self.assertEqual((saved['wilayat'],saved['delivery_fee']),(wilayat,fee))
                if method=='office':
                    self.call('/api/admin/order-edit',{**base,'id':order['id'],'wilayat':wilayat,
                        'delivery_method':'office','address':'','version':saved['edit_version'],'status':saved['status']})
                    updated=next(row for row in self.call('/api/admin')['orders'] if row['id']==order['id'])
                    self.assertEqual(updated['address'],'')
                self.call('/api/admin/status',{'id':order['id'],'status':'cancelled'})
        with self.assertRaises(urllib.error.HTTPError) as failure:
            self.call('/api/orders',{**base,'wilayat':'مسقط','delivery_method':'home','address':''})
        self.assertEqual(failure.exception.code,400)
        base.pop('address')
        pickup=self.call('/api/orders',{**base,'wilayat':'مسقط','delivery_method':'office'})
        self.assertEqual(pickup['address'],'')
        self.call('/api/admin/status',{'id':pickup['id'],'status':'cancelled'})

    def test_product_offer_price_and_expiry(self):
        from product_offers import oman_today
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        product=self.call('/api/products')[0]
        payload={'id':product['id'],'price':'10','offer_amount':'7.500','options':{}}
        def public():
            return next(row for row in self.call('/api/products') if row['id']==product['id'])
        def checkout(expected):
            order=self.call('/api/orders',{'customer':'Offer test','phone':'90000000','address':'Test',
                'wilayat':'مسقط','delivery_method':'office','items':[{'id':product['id'],'quantity':1,'price':1}]})
            self.assertEqual((order['lines'][0]['price'],order['total_due']),(expected,expected+1000))
            self.call('/api/admin/status',{'id':order['id'],'status':'cancelled'})
        try:
            for end in ('',oman_today(),'2000-01-01'):
                self.call('/api/admin/product-prices',{**payload,'offer_until':end})
                active=end!='2000-01-01'
                self.assertEqual((public()['price'],public()['offer_price']),(10000,7500 if active else None))
                checkout(7500 if active else 10000)
            with self.assertRaises(urllib.error.HTTPError):
                self.call('/api/admin/product-prices',{**payload,'offer_amount':'12'})
            self.call('/api/admin/product-prices',{**payload,'offer_amount':''})
            self.assertIsNone(public()['offer_price'])
        finally:
            self.call('/api/admin/product-prices',{**payload,'price':str(product['price']/1000),'offer_amount':''})

    def test_business_flow(self):
        products=self.call('/api/products'); self.assertEqual(len(products),6); self.assertNotIn('cost',products[0])
        self.assertEqual(products[0]['ages'],['3–5'])
        self.assertEqual(products[1]['ages'],['0–1','1–2'])
        self.assertEqual(products[4]['ages'],['5–8'])
        with self.assertRaises(urllib.error.HTTPError) as e:self.call('/api/admin')
        self.assertEqual(e.exception.code,401)
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/delete-bulk',{'ids':[products[0]['id']]})
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/stats?period=all')
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/insights?period=all')
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000','bank_name':'TEST ONLY','bank_holder':'TEST ONLY','bank_account':''})
        self.call('/api/admin/settings',{'bank_swift':'TESTSWIFT','bank_iban':'TESTIBAN'})
        settings=self.call('/api/settings')
        self.assertEqual(settings['transfer_phone'],'90000000')
        self.assertEqual(settings['bank_swift'],'TESTSWIFT')
        self.assertEqual(settings['bank_iban'],'TESTIBAN')
        self.call('/api/admin/settings',{'whatsapp_number':'+968 90000000'})
        self.assertEqual(self.call('/api/settings')['whatsapp_number'],'96890000000')
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/settings',{'whatsapp_number':'https://invalid.example'})
        self.call('/api/admin/settings',{'bank_iban':''})
        p=products[0]
        order=self.call('/api/orders',{'customer':'Test','phone':'90000000','address':'Test address','delivery_method':'home','wilayat':'مسقط','items':[{'id':p['id'],'quantity':2}]})
        self.assertEqual(order['delivery_method'],'home')
        self.assertEqual((order['customer'],order['phone']),('Test','90000000'))
        self.assertEqual(order['lines'][0]['product_id'],p['id'])
        self.assertEqual(order['lines'][0]['quantity'],2)
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/orders/whatsapp',{'id':order['id'],'token':'wrong'})
        self.call('/api/orders/whatsapp',{'id':order['id'],'token':order['payment_token']})
        saved=self.call('/api/admin')['orders'][0]
        self.assertEqual(saved['delivery_method'],'home')
        self.assertTrue(saved['whatsapp_opened_at'])
        self.assertNotIn('payment_token',saved)
        self.assertEqual(saved['status'],'new')
        self.assertEqual(order['total'],p['price']*2)
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock']-2)
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/status',{'id':order['id'],'status':'completed'})
        self.call('/api/admin/status',{'id':order['id'],'status':'paid'})
        verified=self.call('/api/admin')['orders'][0]['payment_verified_at']
        self.assertTrue(verified)
        self.assertEqual(self.call('/api/admin/stats?period=all')['delivery_collected'],2000)
        self.call('/api/admin/status',{'id':order['id'],'status':'completed'})
        self.assertEqual(self.call('/api/admin')['orders'][0]['payment_verified_at'],verified)
        o=self.call('/api/admin')['orders'][0]; self.assertEqual(o['status'],'completed'); self.assertGreater(o['total']-o['cost'],0)
        self.assertTrue(o['completed_at'])
        insight=self.call('/api/admin/insights?period=all')
        self.assertEqual((insight['bestsellers'][0]['product_id'],insight['bestsellers'][0]['units']),(p['id'],2))
        stats=self.call('/api/admin/stats?period=all')
        self.assertEqual((stats['sales'],stats['product_cost'],stats['gross_profit']),(o['total'],o['cost'],o['total']-o['cost']))
        self.call('/api/admin/adjustment',{'kind':'expense','category':'shipping','amount':'1.000','incurred_on':'2026-11-05','order_id':o['id'],'note':'Shipping test'})
        self.call('/api/admin/adjustment',{'kind':'income','category':'shipping','amount':'0.500','incurred_on':'2026-11-05'})
        financial=self.call('/api/admin/stats?period=all')
        self.assertEqual(financial['net_profit'],financial['gross_profit']-1000)
        self.assertEqual(financial['delivery_collected'],2000)
        adjustment=self.call('/api/admin')['adjustments'][-1]
        self.call('/api/admin/adjustment',{**adjustment,'amount':'1.500'})
        self.assertEqual(self.call('/api/admin/stats?period=all')['additional_costs'],1500)
        self.call('/api/admin/void-adjustment',{'id':adjustment['id']})
        self.assertEqual(self.call('/api/admin/stats?period=all')['additional_costs'],0)
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/adjustment',{'kind':'expense','category':'invalid','amount':'1','incurred_on':'2026-11-05'})
        self.assertEqual(self.call('/api/admin/stats?period=day&date=2000-01-01')['sales'],0)
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/stats?period=invalid')
        self.call('/api/admin/status',{'id':order['id'],'status':'cancelled'})
        self.call('/api/admin/status',{'id':order['id'],'status':'cancelled'})
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock'])
        self.assertEqual(self.call('/api/admin/stats?period=all')['sales'],0)
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/orders',{'customer':'Test','phone':'90000000','address':'Test','delivery_method':'office','wilayat':'مسقط','items':[{'id':p['id'],'quantity':100}]})
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock'])
        self.call('/api/admin/purchase',{'product_id':p['id'],'supplier':'Test supplier','quantity':3,'unit_cost':'2.5'})
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock']+3)
        self.call('/api/admin/purchase',{'product_id':p['id'],'supplier':'Pending supplier','quantity':4,'unit_cost':'2','status':'ordered'})
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock']+3)
        purchase=self.call('/api/admin')['purchases'][0]
        self.call('/api/admin/receive',{'id':purchase['id']})
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock']+7)
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/receive',{'id':purchase['id']})
        self.assertEqual(self.call('/api/products')[0]['stock'],p['stock']+7)
        self.call('/api/admin/product',{'name':'عربي','name_en':'English title','description':'وصف','description_en':'Description','category':'books','age':'3–5','price':'1.500','cost':'0.500','stock':2,'emoji':'📚'})
        self.assertEqual(self.call('/api/admin')['products'][0]['name_en'],'English title')
        created=self.call('/api/admin')['products'][0]
        self.assertEqual(created['language'],'العربية')
        hidden_ids=[created['id'],products[1]['id']]
        self.call('/api/admin/archive-bulk',{'ids':hidden_ids,'active':False})
        self.assertFalse(set(hidden_ids)&{p['id'] for p in self.call('/api/products')})
        self.assertTrue(set(hidden_ids)<={p['id'] for p in self.call('/api/admin')['products']})
        self.call('/api/admin/archive-bulk',{'ids':hidden_ids,'active':True})
        self.assertTrue(set(hidden_ids)<={p['id'] for p in self.call('/api/products')})
        gallery=['https://example.com/one.png','https://example.com/two.png']
        self.call('/api/admin/product',{**created,'price':'1.5','cost':'0.5','images':gallery})
        self.assertEqual(self.call('/api/admin')['products'][0]['images'],gallery)
        self.assertEqual(self.call('/api/admin')['products'][0]['image_url'],gallery[0])
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/product',{**created,'price':'1.5','cost':'0.5','images':['javascript:alert(1)']})
        for invalid in ({'stock':2.5},{'language':'unsupported'}):
            with self.assertRaises(urllib.error.HTTPError):
                self.call('/api/admin/product',{**created,'price':'1.5','cost':'0.5',**invalid})
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/purchase',{'product_id':created['id'],'quantity':1.5,'unit_cost':'1','supplier':'Test'})
        new=self.call('/api/admin')['products'][0]
        self.call('/api/admin/product',{**new,'price':'1.5','cost':'0.5','ages':['6–8','0–2','6–8']})
        multi=next(p for p in self.call('/api/products') if p['id']==new['id'])
        self.assertEqual(multi['ages'],['0–1','1–2','5–8'])
        self.assertEqual(self.call('/api/admin')['products'][0]['ages'],['0–1','1–2','5–8'])
        self.call('/api/admin/product',{**new,'price':'1.5','cost':'0.5','ages':['2-3','3-5']})
        self.assertEqual(self.call('/api/admin')['products'][0]['ages'],['2–3','3–5'])
        self.call('/api/admin/archive',{'id':new['id'],'active':False})
        self.assertNotIn(new['id'],[x['id'] for x in self.call('/api/products')])
        self.call('/api/admin/archive',{'id':new['id'],'active':True})
        self.assertIn(new['id'],[x['id'] for x in self.call('/api/products')])
        self.call('/api/admin/product',{**new,'price':'1.5','cost':'','stock':1})
        unknown=self.call('/api/orders',{'customer':'Unknown cost','phone':'90000000','address':'Test','delivery_method':'office','wilayat':'مسقط','items':[{'id':new['id'],'quantity':1}]})
        self.call('/api/admin/status',{'id':unknown['id'],'status':'completed','payment_verified':True})
        self.assertEqual(self.call('/api/admin')['orders'][0]['cost_known'],0)
        self.assertEqual(self.call('/api/admin')['orders'][0]['delivery_method'],'office')
        self.call('/api/admin/product',{**new,'price':'1.5','cost':'','ages':[]})
        self.assertEqual(self.call('/api/admin')['products'][0]['ages'],[])
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/product',{**new,'price':'1.5','cost':'','ages':['invalid']})
        self.assertEqual(self.call('/api/admin')['products'][0]['ages'],[])
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/orders',{'customer':'Missing preference','phone':'90000000','address':'Test','items':[{'id':p['id'],'quantity':1}]})
        before=self.call('/api/admin/stats?period=all')
        history=self.call('/api/admin')
        deleted_ids=[new['id'],products[0]['id']]
        self.call('/api/admin/delete-bulk',{'ids':deleted_ids})
        self.assertFalse(set(deleted_ids)&{p['id'] for p in self.call('/api/products')})
        after=self.call('/api/admin')
        self.assertFalse(set(deleted_ids)&{p['id'] for p in after['products']})
        self.assertEqual(len(after['orders']),len(history['orders']))
        self.assertEqual(len(after['purchases']),len(history['purchases']))
        self.assertTrue(after['purchases'][0]['product_name'])
        self.assertEqual(self.call('/api/admin/stats?period=all'),before)
        self.call('/api/admin/archive-bulk',{'ids':deleted_ids,'active':True})
        self.assertFalse(set(deleted_ids)&{p['id'] for p in self.call('/api/products')})
        self.call('/api/logout',{})
        with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin')


    def test_unpaid_order_expiry_returns_stock_and_keeps_order_numbers(self):
        from contextlib import closing
        import sqlite3
        from order_expiry import expire_unpaid_orders, next_order_id
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        product=max(self.call('/api/products'),key=lambda row:row['stock'])
        customer=dict(customer='Expiry test',phone='90000001',address='Test',
                      delivery_method='home',wilayat='مسقط',items=[{'id':product['id'],'quantity':1}])
        ids=[self.call('/api/orders',customer)['id'] for _ in range(6)]
        fresh,paid,cancelled,reopened,confirmed,new=ids
        for oid,status in [(paid,'paid'),(cancelled,'cancelled'),(reopened,'paid'),
                           (reopened,'confirmed'),(confirmed,'confirmed')]:
            self.call('/api/admin/status',{'id':oid,'status':status})
        def stock():
            return next(row for row in self.call('/api/products') if row['id']==product['id'])['stock']
        before=stock()
        with closing(sqlite3.connect(Path(self.tmp.name)/'shop.sqlite3')) as db:
            db.row_factory=sqlite3.Row
            db.execute('PRAGMA foreign_keys=ON')
            with db:
                db.executemany("UPDATE orders SET created=datetime('now','-25 hours') WHERE id=?",
                               [(oid,) for oid in ids[1:]])
                db.execute("INSERT INTO adjustments(kind,category,amount,incurred_on,order_id) VALUES('expense','test',1,date('now'),?)",(new,))
            with db:
                expire_unpaid_orders(db)
            with db:
                expire_unpaid_orders(db)
            self.assertEqual(db.execute('SELECT count(*) FROM lines WHERE order_id IN (?,?)',(confirmed,new)).fetchone()[0],2)
            self.assertEqual(db.execute("SELECT order_id FROM adjustments WHERE category='test' AND amount=1").fetchone()[0],new)
            with db:
                db.execute('DELETE FROM adjustments WHERE category=? AND amount=1',('test',))
                self.assertGreater(next_order_id(db),new)
        orders={row['id']:row for row in self.call('/api/admin')['orders']}
        self.assertTrue({fresh,paid,cancelled,reopened}<=orders.keys())
        self.assertEqual([orders[oid]['status'] for oid in (confirmed,new)],['expired','expired'])
        self.assertEqual(stock(),before+2)
        self.call('/api/admin/order-restore',{'id':new,'version':orders[new]['edit_version']})
        with closing(sqlite3.connect(Path(self.tmp.name)/'shop.sqlite3')) as db, db:
            db.row_factory=sqlite3.Row
            expire_unpaid_orders(db)
            self.assertEqual(db.execute('SELECT status FROM orders WHERE id=?',(new,)).fetchone()[0],'new')
        self.assertEqual(stock(),before+1)
        self.call('/api/admin/status',{'id':new,'status':'cancelled'})
        for oid in (fresh,paid,reopened):
            self.call('/api/admin/status',{'id':oid,'status':'cancelled'})

    def test_order_bulk_cancel_and_delete_handles_stale_orders_and_legacy_options(self):
        import sqlite3
        from contextlib import closing
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        self.call('/api/admin/product',{'name':'Bulk order test','category':'books','age':'3–5',
                  'language':'العربية','price':'4','cost':'1','stock':7,'emoji':'📚','description':''})
        product=next(row for row in self.call('/api/products') if row['name']=='Bulk order test')
        self.addCleanup(self.call,'/api/admin/archive',{'id':product['id'],'active':False})
        customer={'customer':'Bulk test','phone':'90000000','address':'Test','wilayat':'مسقط',
                  'delivery_method':'home','items':[{'id':product['id'],'quantity':1}]}
        first,second,paid=[self.call('/api/orders',customer)['id'] for _ in range(3)]
        self.call('/api/admin/status',{'id':paid,'status':'paid'})
        with closing(sqlite3.connect(Path(self.tmp.name)/'shop.sqlite3')) as db, db:
            db.execute("UPDATE lines SET option_id='retired-option' WHERE order_id=?",(first,))
        def stock():
            return next(row for row in self.call('/api/products') if row['id']==product['id'])['stock']
        def orders():
            return {row['id']:row for row in self.call('/api/admin')['orders']}
        def bulk(action, *ids):
            saved=orders()
            return self.call('/api/admin/order-bulk',{'action':action,'orders':[
                {'id':oid,'version':saved[oid]['edit_version']} for oid in ids]})
        self.assertEqual(stock(),4)
        cancelled=bulk('cancel',first,second)
        self.assertEqual(cancelled,{'changed':[first,second],'skipped':[]})
        self.assertEqual(stock(),6)
        self.assertEqual(orders()[first]['status'],'cancelled')
        self.assertEqual(bulk('cancel',first,second),{'changed':[],'skipped':[first,second]})
        self.assertEqual(stock(),6)
        deleted=self.call('/api/admin/order-bulk',{'action':'delete','orders':[
            {'id':first,'version':1},{'id':second,'version':0},{'id':paid,'version':1}]})
        self.assertEqual(deleted,{'changed':[first,paid],'skipped':[second]})
        self.assertEqual(bulk('delete',second),{'changed':[second],'skipped':[]})
        self.assertEqual([orders()[i]['status'] for i in (first,second,paid)],['expired']*3)
        self.assertEqual(bulk('cancel',first),{'changed':[],'skipped':[first]})
        self.call('/api/admin/order-restore',{'id':paid,'version':orders()[paid]['edit_version']})
        self.assertEqual(orders()[paid]['status'],'paid')
        self.assertEqual(stock(),6)

    def test_delete_orders_in_any_status_with_correct_stock(self):
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        self.call('/api/admin/product',{'name':'Order deletion test','category':'books','age':'3–5',
                  'language':'العربية','price':'4','cost':'1','stock':6,'emoji':'📚','description':''})
        product=next(row for row in self.call('/api/products') if row['name']=='Order deletion test')
        def stock():
            return next(row for row in self.call('/api/products') if row['id']==product['id'])['stock']
        def orders():
            return {row['id']:row for row in self.call('/api/admin')['orders']}
        for status,returned in [('new',1),('confirmed',1),('cancelled',0),('paid',0),('completed',0)]:
            with self.subTest(status=status):
                order=self.call('/api/orders',{'customer':'Delete test','phone':'90000000','address':'Test',
                                'wilayat':'مسقط','delivery_method':'home','items':[{'id':product['id'],'quantity':1}]})
                oid=order['id']
                if status!='new':
                    self.call('/api/admin/status',{'id':oid,'status':status,'payment_verified':True})
                version=orders()[oid]['edit_version']
                before=stock()
                with self.assertRaises(urllib.error.HTTPError) as stale:
                    self.call('/api/admin/order-delete',{'id':oid,'version':version+1})
                self.assertEqual(stale.exception.code,409)
                self.assertEqual(stock(),before)
                self.call('/api/admin/order-delete',{'id':oid,'version':version})
                self.assertEqual(orders()[oid]['status'],'expired')
                self.assertEqual(stock(),before+returned)
                with self.assertRaises(urllib.error.HTTPError) as missing:
                    self.call('/api/admin/order-delete',{'id':oid,'version':version})
                self.assertEqual(missing.exception.code,404)
                self.assertEqual(stock(),before+returned)

                restore={'id':oid,'version':orders()[oid]['edit_version']}
                self.call('/api/admin/order-restore',restore)
                self.assertEqual(orders()[oid]['status'],'new' if status=='cancelled' else status)
                with self.assertRaises(urllib.error.HTTPError):
                    self.call('/api/admin/order-restore',restore)
                self.assertEqual(stock(),before-int(status=='cancelled'))

    def test_cancel_restore_and_busy_retry(self):
        import sqlite3, threading
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        product=next(p for p in self.call('/api/products') if p['stock'] and not p.get('options'))
        oid=self.call('/api/orders',dict(customer='Lock test',phone='90000000',address='Test',
            wilayat='مسقط',delivery_method='home',items=[dict(id=product['id'],quantity=1)]))['id']
        self.call('/api/admin/status',dict(id=oid,status='cancelled'))
        self.call('/api/admin/order-restore',dict(id=oid,version=1))
        def hold_lock():
            with sqlite3.connect(Path(self.tmp.name)/'shop.sqlite3') as db:
                db.execute('BEGIN IMMEDIATE')
                ready.set()
                time.sleep(2)
        ready=threading.Event()
        thread=threading.Thread(target=hold_lock)
        thread.start()
        self.assertTrue(ready.wait(3))
        result=self.call('/api/admin/order-bulk',dict(action='delete',orders=[dict(id=oid,version=2)]))
        thread.join()
        self.assertEqual(result['changed'],[oid])
        self.assertEqual(next(p['stock'] for p in self.call('/api/products') if p['id']==product['id']),product['stock'])

    def test_order_edit_previews_applies_and_removes_promo(self):
        self.call('/api/login',{'password':self.password})
        self.call('/api/admin/settings',{'transfer_phone':'90000000'})
        self.call('/api/admin/promo',{'code':'EDIT500','kind':'fixed','value':'0.500'})
        product=self.call('/api/products')[0]
        items=[{'id':product['id'],'quantity':1}]
        customer=dict(customer='Promo edit test',phone='90000001',address='Test',
                      delivery_method='home',wilayat='مسقط')
        created=self.call('/api/orders',{**customer,'items':items})
        order_id=created['id']
        def saved():
            return next(row for row in self.call('/api/admin')['orders'] if row['id']==order_id)
        def stock():
            return next(row for row in self.call('/api/products') if row['id']==product['id'])['stock']
        def patch():
            current=saved()
            return {**customer,'id':order_id,'version':current['edit_version'],'status':current['status'],'items':items}
        try:
            self.call('/api/admin/status',{'id':order_id,'status':'completed','payment_verified':True})
            version=saved()['edit_version']
            reserved_stock=stock()
            change={**patch(),'promo_code':'edit500'}
            preview=self.call('/api/admin/order-edit',{**change,'quote':True,'items':[{'id':product['id'],'quantity':2}]})
            self.assertEqual((preview['promo_code'],preview['discount'],preview['total_due']),
                             ('EDIT500',500,created['total']*2-500+2000))
            self.assertEqual((saved()['promo_code'],saved()['edit_version'],stock()),('',version,reserved_stock))
            with self.assertRaises(urllib.error.HTTPError):
                self.call('/api/admin/order-edit',{**change,'promo_code':'UNKNOWN',
                          'items':[{'id':product['id'],'quantity':2}]})
            self.assertEqual((saved()['edit_version'],stock()),(version,reserved_stock))
            self.call('/api/admin/order-edit',change)
            updated=saved()
            self.assertEqual((updated['promo_code'],updated['discount'],updated['total'],updated['status']),
                             ('EDIT500',500,created['total']-500,'confirmed'))
            self.assertEqual(updated['lines'][0]['discount'],500)
            self.assertEqual(stock(),reserved_stock)
            self.call('/api/admin/order-edit',{**patch(),'promo_code':''})
            updated=saved()
            self.assertEqual((updated['promo_code'],updated['total'],updated['lines'][0]['discount']),
                             ('',created['total'],0))
        finally:
            self.call('/api/admin/status',{'id':order_id,'status':'cancelled'})

    def test_order_edit_rebalances_stock_and_checks_stale_requests(self):
        self.call('/api/login', {'password':self.password})
        self.call('/api/admin/settings', {'transfer_phone':'90000000'})
        products=self.call('/api/products')
        first,second=products[:2]
        customer=dict(customer='Order editor', phone='90000001', address='Muscat', delivery_method='home', wilayat='مسقط')
        created=self.call('/api/orders', {**customer,'items':[{'id':first['id'],'quantity':2}]})
        order_id=created['id']
        self.call('/api/admin/status', {'id':order_id,'status':'paid'})
        order=next(o for o in self.call('/api/admin')['orders'] if o['id']==order_id)
        amendment={**customer,'id':order_id,'version':order['edit_version'],'status':'paid','address':'New address',
                   'items':[{'id':first['id'],'quantity':1},{'id':second['id'],'quantity':2}]}
        def stock():
            return {p['id']:p['stock'] for p in self.call('/api/products')}
        before=stock()
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/order-edit',{**amendment,'items':[{'id':second['id'],'quantity':100}]})
        self.assertEqual(stock(),before)
        self.call('/api/admin/order-edit',amendment)
        updated=next(o for o in self.call('/api/admin')['orders'] if o['id']==order_id)
        self.assertEqual((updated['status'],updated['address'],updated['total']),
                         ('confirmed','New address',first['price']+2*second['price']))
        self.assertEqual((stock()[first['id']],stock()[second['id']]),(first['stock']-1,second['stock']-2))
        with self.assertRaises(urllib.error.HTTPError):
            self.call('/api/admin/order-edit',amendment)
        self.call('/api/admin/status', {'id':order_id,'status':'cancelled'})
        self.assertEqual((stock()[first['id']],stock()[second['id']]),(first['stock'],second['stock']))

if __name__=='__main__':unittest.main()
