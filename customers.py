"""Build customer histories from the orders already saved in the shop database."""
import re
import unicodedata

PAID_STATUSES = frozenset({'paid', 'completed'})


def normalize_phone(value):
    """Group common Oman and international formats, including Arabic digits."""
    text = unicodedata.normalize('NFKC', value or '')
    text = ''.join(str(unicodedata.decimal(char)) if char.isdecimal() else char
                   for char in text if unicodedata.category(char) != 'Cf')
    number = re.sub(r'[\s().\-]', '', text)
    if not re.fullmatch(r'\+?[0-9]+', number):
        return None
    international = number.startswith(('+', '00'))
    if number.startswith('+'):
        number = number[1:]
    elif number.startswith('00'):
        number = number[2:]
    if not 8 <= len(number) <= 15 or international and number.startswith('0'):
        return None
    if not international and len(number) == 8:
        return '+968' + number
    if international or (len(number) == 11 and number.startswith('968')):
        return '+' + number
    return number


def customer_summary(orders):
    customers = {}
    for order in sorted(orders, key=lambda row: row['id'], reverse=True):
        phone = normalize_phone(order['phone'])
        if phone is None:
            continue
        customer = customers.setdefault(phone, {
            'phone': phone, 'name': '', 'order_ids': [], 'paid_orders': 0, 'spent': 0,
        })
        if not customer['name']:
            customer['name'] = (order['customer'] or '').strip()
        customer['order_ids'].append(order['id'])
        if order['status'] in PAID_STATUSES:
            customer['paid_orders'] += 1
            customer['spent'] += order['total']
    return sorted(customers.values(), key=lambda row: (
        -row['spent'], -len(row['order_ids']), -row['order_ids'][0],
    ))
