"""Expire unpaid checkout reservations without recycling order numbers."""
from contextlib import closing
import logging
import sqlite3
from threading import Thread
from time import sleep

from product_options import adjust_stock, read_options, selected_option, stock_components


def init_order_expiry(c):
    if 'ever_paid' not in {row[1] for row in c.execute('PRAGMA table_info(orders)')}:
        c.execute('ALTER TABLE orders ADD COLUMN ever_paid INTEGER NOT NULL DEFAULT 0')
        c.execute("UPDATE orders SET ever_paid=1 WHERE status IN ('paid','completed') OR completed_at IS NOT NULL")
    if 'previous_status' not in {row[1] for row in c.execute('PRAGMA table_info(orders)')}:
        c.execute('ALTER TABLE orders ADD COLUMN previous_status TEXT')
    if 'expiry_restarted_at' not in {row[1] for row in c.execute('PRAGMA table_info(orders)')}:
        c.execute('ALTER TABLE orders ADD COLUMN expiry_restarted_at TEXT')
    c.execute('CREATE TABLE IF NOT EXISTS order_number (id INTEGER PRIMARY KEY CHECK(id=1), last_id INTEGER NOT NULL)')
    c.execute('INSERT OR IGNORE INTO order_number SELECT 1, COALESCE(MAX(id),0) FROM orders')
    c.execute("CREATE INDEX IF NOT EXISTS unpaid_order_expiry ON orders(created) WHERE ever_paid=0 AND status IN ('new','confirmed')")


def next_order_id(c):
    c.execute('UPDATE order_number SET last_id=MAX(last_id,(SELECT COALESCE(MAX(id),0) FROM orders))+1 WHERE id=1')
    return c.execute('SELECT last_id FROM order_number WHERE id=1').fetchone()[0]


def restock_order(c, order_id):
    lines = c.execute('SELECT product_id,option_id,quantity FROM lines WHERE order_id=?',(order_id,)).fetchall()
    for product_id,option_id,quantity in lines:
        if product_id == -1: continue
        product = c.execute('SELECT options FROM products WHERE id=?',(product_id,)).fetchone()
        if product is None:
            logging.getLogger(__name__).warning('Order %s has stock for missing product %s',order_id,product_id)
            continue
        if option_id:
            options = {option['id']:option for option in read_options(product)}
            if option_id not in options or not all(component in options for component in stock_components(options[option_id])):
                # A former option can no longer receive stock. Preserve the return under the product.
                option_id = None
        adjust_stock(c,product_id,option_id,quantity,restock=True)


def archive_order(c, order_id, *, restock):
    if restock:
        restock_order(c,order_id)
    c.execute("""UPDATE orders SET previous_status=status, status='expired',
                 edit_version=edit_version+1 WHERE id=?""", (order_id,))


def expire_unpaid_orders(c):
    query = """SELECT id FROM orders WHERE ever_paid=0 AND status IN ('new','confirmed')
               AND COALESCE(expiry_restarted_at, created) <= datetime('now','-24 hours')"""
    # Avoid taking a write lock on every idle poll. Recheck after acquiring it.
    if not c.execute(query + ' LIMIT 1').fetchone():
        return
    c.execute('BEGIN IMMEDIATE')
    overdue = c.execute(query + ' ORDER BY created').fetchall()
    for (order_id,) in overdue:
        c.execute('SAVEPOINT expire_order')
        try:
            archive_order(c, order_id, restock=True)
        except (ValueError, KeyError, TypeError, sqlite3.IntegrityError):
            c.execute('ROLLBACK TO expire_order')
            logging.getLogger(__name__).exception('Could not expire order %s',order_id)
        finally:
            c.execute('RELEASE expire_order')


def restore_expired_order(c, order_id, version):
    c.execute('BEGIN IMMEDIATE')
    order = c.execute('SELECT status, edit_version, previous_status, ever_paid FROM orders WHERE id=?', (order_id,)).fetchone()
    if not order or order['status'] not in ('expired','cancelled') or order['edit_version'] != version:
        raise ValueError('Order changed. Refresh and try again / تغيّر الطلب. حدّث الصفحة وحاول مجدداً')
    status = order['previous_status'] or 'new'
    # Older cancellations released stock, even if the order had once been paid.
    if order['status']=='cancelled' or status=='cancelled':
        status = 'new'
        reserve_order(c, order_id)
    elif status in ('new', 'confirmed') and not order['ever_paid']:
        reserve_order(c, order_id)
    c.execute('''UPDATE orders SET status=?, previous_status=NULL, expiry_restarted_at=CURRENT_TIMESTAMP,
                 edit_version=edit_version+1 WHERE id=?''', (status, order_id))


def reserve_order(c, order_id):
    lines = c.execute('SELECT product_id, option_id, quantity FROM lines WHERE order_id=?', (order_id,)).fetchall()
    for product_id, option_id, quantity in lines:
        if product_id == -1: continue
        product = c.execute('SELECT * FROM products WHERE id=? AND deleted=0', (product_id,)).fetchone()
        try:
            if not product:
                raise ValueError('Product unavailable')
            selected_option(product, option_id)
            adjust_stock(c, product_id, option_id, -quantity)
        except (ValueError, KeyError) as error:
            raise ValueError(
                f'Cannot reserve stock for item #{product_id} / تعذّر حجز مخزون المنتج #{product_id}'
            ) from error


def start_order_expiry(connect):
    def worker():
        while True:
            try:
                with closing(connect()) as c, c:
                    expire_unpaid_orders(c)
            except sqlite3.Error:
                logging.getLogger(__name__).exception('Could not expire unpaid orders')
            sleep(30)

    Thread(target=worker,name='unpaid-order-expiry',daemon=True).start()
