"""Low-stock reporting and email alerts for each period below the threshold."""
from collections import defaultdict
from contextlib import closing
from email.message import EmailMessage
from email.utils import getaddresses
import logging
import os
import smtplib
import ssl
from threading import Event, Thread

from product_options import read_options

THRESHOLD = 5
IMPORTANT_ORDERS = 3
ORDER_DAYS = 30
ALERT_INTERVAL = 60


def low_stock(connection):
    products = connection.execute(
        'SELECT id,name,name_en,stock,options,active FROM products WHERE deleted=0'
    ).fetchall()
    items = []
    components = {}
    for product in products:
        pid = product['id']
        options = read_options(product)
        for option in options:
            if option.get('components'):
                components[pid, option['id']] = option['components']
        active = [option for option in options if option.get('active', True)]
        for option in active or [{'id': '', 'label': '', 'stock': product['stock']}]:
            if option['stock'] >= THRESHOLD:
                continue
            items.append({
                'product_id': pid, 'name': product['name'], 'name_en': product['name_en'],
                'active': bool(product['active']), 'option_id': option['id'],
                'option_label': option['label'], 'stock': option['stock'],
            })

    orders = defaultdict(set)
    for row in connection.execute("""
        SELECT DISTINCT l.product_id,l.option_id,l.order_id FROM lines l
        JOIN orders o ON o.id=l.order_id
        WHERE o.status IN ('confirmed','paid','completed')
          AND o.created >= datetime('now', ?)
    """, (f'-{ORDER_DAYS} days',)):
        key = row['product_id'], row['option_id'] or ''
        orders[key].add(row['order_id'])
        for component_id in components.get(key, ()):
            orders[key[0], component_id].add(row['order_id'])

    for item in items:
        count = len(orders[item['product_id'], item['option_id']])
        item.update(recent_orders=count, important=count >= IMPORTANT_ORDERS)
    return sorted(items, key=lambda i: (not i['important'], i['stock'], -i['recent_orders'],
                                        i['name'], i['option_label']))


def email_config():
    settings = {key: os.environ.get('LOW_STOCK_' + key, '').strip() for key in (
        'SMTP_HOST', 'SMTP_PORT', 'SMTP_USER', 'SMTP_PASSWORD', 'EMAIL_FROM', 'EMAIL_TO'
    )}
    return settings if settings['SMTP_HOST'] and settings['EMAIL_FROM'] and settings['EMAIL_TO'] else None


def send_email(settings, items):
    message = EmailMessage()
    message['From'] = settings['EMAIL_FROM']
    message['To'] = settings['EMAIL_TO']
    message['Subject'] = f'Little Marvels low stock ({len(items)} items) / مخزون منخفض'
    lines = []
    for item in items:
        label = item['name']
        if item['option_label']:
            label += f" — {item['option_label']}"
        priority = 'Important / مهم · ' if item['important'] else ''
        visibility = ' · Hidden / مخفي' if not item['active'] else ''
        lines.append(f"{priority}#{item['product_id']} {label}: {item['stock']} left, "
                     f"{item['recent_orders']} orders in {ORDER_DAYS} days{visibility}")
    message.set_content('\n'.join(lines))
    host = settings['SMTP_HOST']
    port = int(settings['SMTP_PORT'] or 587)
    context = ssl.create_default_context()
    client = (smtplib.SMTP_SSL(host, port, timeout=15, context=context) if port == 465
              else smtplib.SMTP(host, port, timeout=15))
    with client:
        if port != 465:
            client.starttls(context=context)
        if settings['SMTP_USER']:
            client.login(settings['SMTP_USER'], settings['SMTP_PASSWORD'])
        recipients = [address for _, address in getaddresses([settings['EMAIL_TO']])]
        if client.send_message(message, to_addrs=recipients):
            raise smtplib.SMTPException('A low-stock recipient was rejected')


def check_alerts(connect, settings, send=send_email):
    with closing(connect()) as connection, connection:
        connection.execute('''CREATE TABLE IF NOT EXISTS low_stock_alerts(
            product_id INTEGER NOT NULL, option_id TEXT NOT NULL,
            PRIMARY KEY(product_id,option_id))''')
        items = {(i['product_id'], i['option_id']): i for i in low_stock(connection)}
        alerted = {tuple(row) for row in connection.execute('SELECT product_id,option_id FROM low_stock_alerts')}
        connection.executemany('DELETE FROM low_stock_alerts WHERE product_id=? AND option_id=?',
                               alerted - items.keys())
    pending = {key: item for key, item in items.items() if key not in alerted}
    if pending:
        send(settings, list(pending.values()))
        with closing(connect()) as connection, connection:
            connection.executemany('INSERT OR IGNORE INTO low_stock_alerts VALUES (?,?)', pending)


def start_alerts(connect):
    settings = email_config()
    if settings is None:
        return

    def worker():
        pause = Event()
        while True:
            try:
                check_alerts(connect, settings)
            except Exception:
                logging.getLogger(__name__).warning('Low-stock email delivery failed; retrying')
            pause.wait(ALERT_INTERVAL)

    Thread(target=worker, name='low-stock-email', daemon=True).start()
