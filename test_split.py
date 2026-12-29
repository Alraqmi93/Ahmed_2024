import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

import server
from product_options import adjust_stock


class SplitTest(unittest.TestCase):
    def test_existing_options(self):
        with TemporaryDirectory() as directory, patch.object(server, 'DATA', Path(directory)), \
                patch.dict('os.environ', LOAD_BUNDLED_CATALOG='0'):
            server.init()
            with server.db() as c:
                c.execute("DELETE FROM maintenance_runs WHERE action_id='owner-split-catalog-options-v1'")
                options = [{'id':'a','label':'Numbers','stock':2,'price':None},
                           {'id':'b','label':'Opposites','stock':0,'price':3500},
                           {'id':'c','label':'Old','stock':1,'active':False}]
                c.execute("UPDATE products SET name='Book',options=?,stock=2,price=3900 WHERE id=1",
                          (json.dumps(options),))
                c.execute("INSERT INTO orders(customer,phone,address,total,cost) VALUES('X','1','X',3500,0)")
                c.execute("INSERT INTO lines(order_id,product_id,quantity,option_id) VALUES(1,1,1,'b')")
                c.execute("""INSERT INTO purchases(product_id,supplier,quantity,unit_cost,option_id,status)
                             VALUES(1,'X',2,1000,'b','ordered')""")
            server.init()
            server.init()
            with server.db() as c:
                items = c.execute("SELECT * FROM products WHERE name LIKE 'Book — %' ORDER BY id").fetchall()
                self.assertEqual([(r['name'],r['stock'],r['price']) for r in items],
                                 [('Book — Numbers',2,3900),('Book — Opposites',0,3500)])
                self.assertEqual(json.loads(items[0]['options']),options[2:])
                for table in ('lines','purchases'):
                    link = c.execute(f'SELECT product_id,option_id FROM {table}').fetchone()
                    self.assertEqual(tuple(link),(items[1]['id'],None))
                adjust_stock(c,*link,1,restock=True)
                self.assertEqual(c.execute('SELECT stock FROM products WHERE id=?',(link[0],)).fetchone()[0],1)

    def test_full_catalog_and_shared_set_stock(self):
        with TemporaryDirectory() as directory, patch.object(server, 'DATA', Path(directory)), \
                patch.dict('os.environ', LOAD_BUNDLED_CATALOG='1'):
            server.init()
            with server.db() as c:
                self.assertFalse(c.execute("SELECT 1 FROM products WHERE deleted=0 AND options!='[]'").fetchone())
                sid, mid = c.execute('SELECT * FROM set_members LIMIT 1').fetchone()
                c.execute('UPDATE products SET stock=5 WHERE id IN (SELECT member_id FROM set_members WHERE set_id=?)',(sid,))
                def stock(pid):
                    return c.execute('SELECT stock FROM products WHERE id=?',(pid,)).fetchone()[0]
                adjust_stock(c,sid,None,-1)
                self.assertEqual((stock(sid),stock(mid)),(4,4))
                adjust_stock(c,sid,None,1,True)
                adjust_stock(c,mid,None,-2)
                self.assertEqual((stock(sid),stock(mid)),(3,3))
