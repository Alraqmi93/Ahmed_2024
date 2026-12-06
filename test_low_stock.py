"""Regression checks for the low-stock report and email alert transitions."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from low_stock import check_alerts, low_stock


class LowStockTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'stock.sqlite3'
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE products(id, name, name_en, stock, options, active, deleted);
                CREATE TABLE orders(id, status, created);
                CREATE TABLE lines(product_id, option_id, order_id);
                INSERT INTO products VALUES (1,'Zero','',0,'[]',1,0),
                    (2,'Five','',5,'[]',1,0), (3,'Hidden','',4,'[]',0,0),
                    (4,'Deleted','',0,'[]',0,1);
                INSERT INTO orders VALUES (1,'completed',datetime('now')),
                    (2,'paid',datetime('now')), (3,'confirmed',datetime('now')),
                    (4,'new',datetime('now')), (5,'cancelled',datetime('now')),
                    (6,'completed',datetime('now','-31 days'));
                INSERT INTO lines VALUES (5,'book',1),(5,'book',1),(5,'bundle',2),
                    (5,'book',3),(5,'book',4),(5,'book',5),(5,'book',6);
            """)
            options = [
                {'id': 'book', 'label': 'Book', 'stock': 4},
                {'id': 'other', 'label': 'Other', 'stock': 6},
                {'id': 'bundle', 'label': 'Bundle', 'stock': 4, 'components': ['book', 'other']},
                {'id': 'old', 'label': 'Old option', 'stock': 0, 'active': False},
            ]
            db.execute("INSERT INTO products VALUES (5,'Collection','',10,?,1,0)",
                       (json.dumps(options),))

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def test_report_uses_distinct_eligible_orders_and_component_stock(self):
        with closing(self.connect()) as db:
            items = low_stock(db)
        self.assertEqual([(i['product_id'], i['option_id']) for i in items],
                         [(5, 'book'), (1, ''), (5, 'bundle'), (3, '')])
        self.assertEqual([(i['recent_orders'], i['important']) for i in items],
                         [(3, True), (0, False), (1, False), (0, False)])
        self.assertFalse(items[-1]['active'])

    def test_alert_retries_and_rearms_after_recovery(self):
        sent = []

        def send(settings, items):
            sent.append([(i['product_id'], i['option_id']) for i in items])

        def fail(settings, items):
            raise OSError('Mail provider unavailable')

        with self.assertRaises(OSError):
            check_alerts(self.connect, {}, fail)
        check_alerts(self.connect, {}, send)
        check_alerts(self.connect, {}, send)
        self.assertEqual(len(sent), 1)
        self.assertEqual(len(sent[0]), 4)
        with closing(self.connect()) as db, db:
            db.execute('UPDATE products SET stock=5 WHERE id=1')
        check_alerts(self.connect, {}, send)
        with closing(self.connect()) as db, db:
            db.execute('UPDATE products SET stock=4 WHERE id=1')
        check_alerts(self.connect, {}, send)
        self.assertEqual(sent[1:], [[(1, '')]])
