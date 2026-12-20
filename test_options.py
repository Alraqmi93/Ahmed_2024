import http.cookiejar,json,os,secrets,sqlite3,subprocess,tempfile,time,unittest,urllib.request,urllib.error
from pathlib import Path

class OptionTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.password=secrets.token_urlsafe(24)
  cls.proc=subprocess.Popen(['bash','start-production.sh'],cwd=Path(__file__).parent,env={**os.environ,'DATA_DIR':cls.tmp.name,'PORT':'18093','ADMIN_PASSWORD':cls.password,'COOKIE_SECURE':'0','LOAD_BUNDLED_CATALOG':'0'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  cls.client=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
  for _ in range(60):
   try:cls.call('/api/products');break
   except OSError:time.sleep(.05)
  else:raise RuntimeError('Option test server did not start')
 @classmethod
 def tearDownClass(cls):cls.proc.terminate();cls.proc.wait();cls.tmp.cleanup()
 @classmethod
 def call(cls,path,data=None):
  request=urllib.request.Request('http://127.0.0.1:18093'+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
  with cls.client.open(request) as response:return json.load(response)
 def test_option_inventory_prices_orders_and_purchase_receipts(self):
  self.call('/api/login',{'password':self.password});self.call('/api/admin/settings',{'transfer_phone':'90000000'})
  product=self.call('/api/admin')['products'][-1]
  payload={**product,'price':'4.500','cost':'2.000','language':'العربية','options':[{'label':'Boys','stock':2,'price':''},{'label':'Girls','stock':1,'price':'5.500'}]}
  self.call('/api/admin/product',payload)
  p=next(p for p in self.call('/api/products') if p['id']==product['id']);boys,girls=p['options']
  self.assertEqual(p['stock'],3);self.assertNotIn('archived_options',p)
  def order(items):return self.call('/api/orders',{'customer':'Test','phone':'90000001','address':'Muscat','delivery_method':'home','wilayat':'مسقط','items':items})
  for items in [[{'id':p['id'],'quantity':1}],[{'id':p['id'],'option_id':'forged','quantity':1}],[{'id':p['id'],'option_id':boys['id'],'quantity':3}]]:
   with self.assertRaises(urllib.error.HTTPError):order(items)
  o=order([{'id':p['id'],'option_id':boys['id'],'quantity':2},{'id':p['id'],'option_id':girls['id'],'quantity':1}])
  self.assertEqual(o['total'],14500);self.assertEqual([l['option_label'] for l in o['lines']],['Boys','Girls'])
  self.assertEqual(next(x for x in self.call('/api/products') if x['id']==p['id'])['stock'],0)
  with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/product',{**payload,'options':[]})
  self.call('/api/admin/status',{'id':o['id'],'status':'cancelled'});self.call('/api/admin/status',{'id':o['id'],'status':'cancelled'})
  p=next(x for x in self.call('/api/products') if x['id']==p['id']);self.assertEqual([x['stock'] for x in p['options']],[2,1])
  self.call('/api/admin/archive',{'id':p['id'],'active':False});self.assertNotIn(p['id'],[x['id'] for x in self.call('/api/products')])
  self.call('/api/admin/archive',{'id':p['id'],'active':True});self.assertIn(p['id'],[x['id'] for x in self.call('/api/products')])
  self.call('/api/admin/purchase',{'product_id':p['id'],'option_id':girls['id'],'supplier':'Test','quantity':3,'unit_cost':'2.000','status':'ordered'})
  purchase=self.call('/api/admin')['purchases'][0];self.call('/api/admin/receive',{'id':purchase['id']})
  p=next(x for x in self.call('/api/products') if x['id']==p['id']);self.assertEqual(p['stock'],6);self.assertEqual(p['options'][1]['stock'],4)
  with self.assertRaises(urllib.error.HTTPError):self.call('/api/admin/receive',{'id':purchase['id']})
  self.call('/api/admin/product',{**payload,'options':[{'id':boys['id'],'label':'Boys renamed','stock':2,'price':''}]})
  private=next(x for x in self.call('/api/admin')['products'] if x['id']==p['id'])
  self.assertEqual(len(private['archived_options']),1);self.assertEqual(private['archived_options'][0]['stock'],4)
  old=next(x for x in self.call('/api/admin')['orders'] if x['id']==o['id']);self.assertEqual(old['lines'][0]['option_label'],'Boys')
  self.assertEqual(next(x for x in self.call('/api/products') if x['id']==p['id'])['stock'],2)

 def test_bundle_shares_component_stock_with_individual_orders(self):
  self.call('/api/login',{'password':self.password})
  self.call('/api/admin/settings',{'transfer_phone':'90000000'})
  p=self.call('/api/admin')['products'][0]
  options=[{'id':f'book-{i}','label':f'Book {i}','stock':2,'price':3700}
           for i in range(4)]
  options.append({'id':'collection','label':'Collection','stock':2,'price':14800,
                  'components':[o['id'] for o in options]})
  db_path=Path(self.tmp.name) / 'shop.sqlite3'
  with sqlite3.connect(db_path) as db:
   db.execute('UPDATE products SET options=?,stock=8 WHERE id=?',(json.dumps(options),p['id']))

  def order(items,path='/api/orders'):
   return self.call(path,{'customer':'Test','phone':'90000001','address':'Muscat',
                          'delivery_method':'home','wilayat':'مسقط','items':[
                           {'id':p['id'],'option_id':oid,'quantity':count} for oid,count in items]})

  def stock():
   product=next(row for row in self.call('/api/products') if row['id']==p['id'])
   return product['stock'],[option['stock'] for option in product['options']]

  for path in ('/api/promos/quote','/api/orders'):
   with self.assertRaises(urllib.error.HTTPError) as rejected:
    order([('book-0',2),('collection',1)],path)
   self.assertEqual(rejected.exception.code,400)
  self.assertEqual(stock(),(8,[2,2,2,2,2]))
  placed=order([('collection',1),('book-0',1)])
  self.assertEqual(placed['total'],18500)
  self.assertEqual(stock(),(3,[0,1,1,1,0]))
  with self.assertRaises(urllib.error.HTTPError):
   order([('collection',1)])
  self.call('/api/admin/status',{'id':placed['id'],'status':'cancelled'})
  self.assertEqual(stock(),(8,[2,2,2,2,2]))


 def test_gift_card_amounts(self):
  self.call('/api/login',{'password':self.password})
  self.call('/api/admin/settings',{'transfer_phone':'90000000'})
  def card(value):return {'recipient':'٩٠٠٠٠٠٠١','id':-1,'option_id':value,'quantity':1}
  for value in ['9999','10000.5','-10000',None]:
   with self.assertRaises(urllib.error.HTTPError) as error:
    self.call('/api/promos/quote',{'items':[card(value)]})
   self.assertEqual(error.exception.code,400)
  for bad in [{'recipient':'   '},{'recipient':'abc'},{'recipient':''},{'message':'x'*401},{'recipient':'2'*31}]:
   with self.assertRaises(urllib.error.HTTPError):
    self.call('/api/promos/quote',{'items':[{**card('10000'),**bad}]})
  items=[card('10000'),card('15525'),dict(card('10000'),sender='علي',recipient='+968 90000000',message='عيد سعيد')]
  self.assertEqual(self.call('/api/promos/quote',{'items':items})['total'],35525)
  order=self.call('/api/orders',{'customer':'Test','phone':'90000001','address':'Muscat','delivery_method':'home','wilayat':'مسقط','items':items})
  self.assertEqual([line['price'] for line in order['lines']],[10000,15525,10000])
  self.assertNotEqual(order['lines'][0]['option_id'],order['lines'][2]['option_id'])
  saved=next(o for o in self.call('/api/admin')['orders'] if o['id']==order['id'])
  self.assertTrue(any(all(v in line['option_label'] for v in ('علي','+968 90000000','عيد سعيد')) for line in saved['lines']))
  self.assertEqual(order['total'],35525)
if __name__=='__main__':unittest.main()
