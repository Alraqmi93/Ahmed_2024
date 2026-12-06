"""Regression test for the owner-authorized one-time test data cleanup."""
import sqlite3
import unittest

from maintenance import clear_owner_test_orders_and_promos


class TestDataCleanup(unittest.TestCase):
    def test_cleans_existing_test_data_once_and_preserves_stock(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE products (stock INTEGER, options TEXT);
            CREATE TABLE orders (id INTEGER PRIMARY KEY, created TEXT);
            CREATE TABLE lines (order_id REFERENCES orders(id));
            CREATE TABLE adjustments (order_id REFERENCES orders(id));
            CREATE TABLE promos (code TEXT PRIMARY KEY);
            INSERT INTO products VALUES (4,'[{"stock":4}]');
            INSERT INTO orders VALUES (1,'2026-12-05 08:00:00'),(2,'2026-12-07 00:00:00');
            INSERT INTO lines VALUES (1),(2);
            INSERT INTO adjustments VALUES (NULL),(1),(2);
            INSERT INTO promos VALUES ('TEST');
        """)
        with db:
            clear_owner_test_orders_and_promos(db)
        self.assertEqual(db.execute('SELECT stock,options FROM products').fetchall(),
                         [(4, '[{"stock":4}]')])
        self.assertEqual(db.execute('SELECT id FROM orders').fetchall(), [(2,)])
        self.assertEqual(db.execute('SELECT * FROM lines').fetchall(), [(2,)])
        self.assertEqual(db.execute('SELECT * FROM adjustments').fetchall(), [(None,), (2,)])
        self.assertEqual(db.execute('SELECT * FROM promos').fetchall(), [])

        with db:
            db.execute("INSERT INTO promos VALUES ('NEW')")
            db.execute("INSERT INTO orders VALUES (3,'2026-12-04 00:00:00')")
            clear_owner_test_orders_and_promos(db)
        self.assertEqual(db.execute('SELECT * FROM promos').fetchall(), [('NEW',)])
        self.assertEqual(db.execute('SELECT id FROM orders ORDER BY id').fetchall(), [(2,), (3,)])
