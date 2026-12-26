"""Regression tests for private label settings and order-data mapping."""
import json
import sqlite3
import unittest
import shipping_labels as labels

class ShippingLabelsTest(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:')
        self.c.row_factory=sqlite3.Row
        labels.init(self.c)
        self.c.executescript("""
          CREATE TABLE orders(id INTEGER PRIMARY KEY,customer TEXT,phone TEXT,wilayat TEXT,address TEXT,
          delivery_method TEXT,status TEXT,total INTEGER,delivery_fee INTEGER,payment_token TEXT);
          INSERT INTO orders VALUES(123,'Sample','90000000','مسقط','Test','office','paid',5000,1000,'private');
          INSERT INTO orders VALUES(124,'Sample 2','90000001','صحار','Test','home','new',5000,2000,'private');
          INSERT INTO orders VALUES(125,'Cancelled','','','','office','cancelled',5000,1000,'private');
        """)
    def tearDown(self):
        self.c.close()
    def test_defaults_and_save(self):
        config=labels.read(self.c)
        self.assertEqual((config['width'],config['height']),(100,150))
        self.assertEqual(config['sender'],'')
        config['sender']='+968 90000000'
        config['sections'].reverse()
        config['sections'].append({'source':'custom','title':'ملاحظات','text':'قابل للكسر'})
        self.assertEqual(labels.save(self.c,config),config)
        self.assertEqual(labels.read(self.c),config)
        self.assertEqual(labels.read(self.c)['sections'][-1]['text'],'قابل للكسر')
    def test_print_data_fresh_and_minimal(self):
        result=labels.print_data(self.c,{'ids':[124,123,124]})
        self.assertEqual([o['id'] for o in result['orders']],[124,123])
        self.assertEqual([o['delivery_method'] for o in result['orders']],['home','office'])
        self.assertEqual([o['status'] for o in result['orders']],['new','paid'])
        self.assertTrue(all('payment_token' not in o for o in result['orders']))
        self.c.execute("UPDATE orders SET status='paid' WHERE id=124")
        self.assertEqual(labels.print_data(self.c,{'ids':[124]})['orders'][0]['status'],'paid')
    def test_missing_and_cancelled_orders_rejected(self):
        for ids in ([1],[125],[],[True],['123'],[123,125]):
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                labels.print_data(self.c,{'ids':ids})
    def test_invalid_settings_rejected(self):
        for changes in ({'width':0},{'height':float('nan')},{'font_size':100},{'show_logo':'yes'},
                        {'logo':'https://other.invalid/logo.png'},{'sections':[]},
                        {'sections':[{'source':'payment_token'}]},{'sender': 'x'*41}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                labels.validate({**labels.defaults(),**changes})
        self.assertEqual(labels.read(self.c),labels.defaults())
    def test_independent_from_public_settings(self):
        self.c.execute('CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)')
        config=labels.defaults();config['sender']='90000000'
        labels.save(self.c,config)
        self.assertEqual(self.c.execute('SELECT * FROM settings').fetchall(),[])

if __name__=='__main__': unittest.main()
