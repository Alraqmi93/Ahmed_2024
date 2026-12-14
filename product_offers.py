"""Offer validation and checkout pricing for products and their options."""
from datetime import date, datetime
from shop_stats import OMAN


def oman_today():
    return datetime.now(OMAN).date().isoformat()


def active_offer(product, today):
    return product['offer_price'] if not product['offer_until'] or product['offer_until'] >= today else None


def unit_price(product, option, today):
    regular = option['price'] if option and option['price'] is not None else product['price']
    offered = active_offer(product, today)
    return regular if offered is None else min(regular, offered)


def save_offer(connection, product_id, data, money):
    value = str(data['offer_amount']).strip()
    if not value:
        connection.execute("UPDATE products SET offer_price=NULL, offer_until='' WHERE id=?", (product_id,))
        return
    offer = money(value)
    regular = connection.execute('SELECT price FROM products WHERE id=?', (product_id,)).fetchone()['price']
    if not 0 < offer < regular:
        raise ValueError('Offer price must be lower than the selling price / يجب أن يكون سعر العرض أقل من سعر البيع')
    until = str(data.get('offer_until', '')).strip()
    if until:
        try:
            if date.fromisoformat(until).isoformat() != until:
                raise ValueError
        except ValueError:
            raise ValueError('Enter a valid offer end date / أدخل تاريخ انتهاء العرض بشكل صحيح') from None
    connection.execute('UPDATE products SET offer_price=?, offer_until=? WHERE id=?', (offer, until, product_id))
