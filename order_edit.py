"""Atomic amendments of saved customer orders and their stock reservations."""
from delivery import STANDARD_DELIVERY_FEES, delivery_fee
from product_options import adjust_stock, selected_option, stock_components
from product_offers import oman_today, unit_price
from promo_codes import allocate_discount, discount_for


def edit_order(c, data, quantity):
    c.execute('BEGIN IMMEDIATE')
    order_id = int(data['id'])
    order = c.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if order is None or order['status'] in ('cancelled', 'expired'):
        raise ValueError('لا يمكن تعديل هذا الطلب / This order cannot be edited')
    if (order['edit_version'], order['status']) != (data['version'], data['status']):
        raise ValueError('تغيّر الطلب. حدّث الصفحة وحاول مجدداً / Order changed. Refresh and try again')
    customer, phone = (str(data[key]).strip() for key in ('customer', 'phone'))
    address = str(data.get('address') or '').strip()
    contact = (customer, phone, address)
    delivery = data['delivery_method']
    if (not customer or not phone or (delivery != 'office' and not address)
            or max(map(len, contact)) > 1000 or delivery not in ('home', 'office', '')):
        raise ValueError('أكمل بيانات العميل والتوصيل / Complete the customer and delivery details')
    wilayat = data.get('wilayat', order['wilayat'])
    if wilayat or order['wilayat']:
        fee = delivery_fee(wilayat, delivery)
    else:
        fee = STANDARD_DELIVERY_FEES.get(delivery, 0) if order['delivery_fee'] is not None else None
    items = data['items']
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError('أبقِ صنفاً واحداً على الأقل أو ألغِ الطلب بالكامل / Keep at least one item or cancel the whole order')

    old = {(line['product_id'], line['option_id'] or ''): dict(line)
           for line in c.execute('SELECT rowid AS line_id,* FROM lines WHERE order_id=? ORDER BY rowid', (order_id,))}
    requested = {}
    for item in items:
        key = int(item['id']), str(item.get('option_id') or '')
        if key in requested:
            raise ValueError('أدخل كل صنف مرة واحدة / Enter each item once')
        requested[key] = quantity(item['quantity'], 1, 100)
    promo_request = str(data.get('promo_code', order['promo_code']) or '').strip().upper()
    promo_changed = promo_request != order['promo_code']
    c.execute('UPDATE orders SET customer=?,phone=?,address=?,delivery_method=?,delivery_fee=?,wilayat=?,edit_version=edit_version+1 WHERE id=?',
              (*contact, delivery, fee, wilayat, order_id))
    if requested == {key: line['quantity'] for key, line in old.items()}:
        total = order['total']
        if promo_changed:
            amounts = [line['price']*line['quantity'] for line in old.values()]
            subtotal = sum(amounts)
            promo, discount = discount_for(c, promo_request, subtotal)
            total = subtotal-discount
            c.execute('UPDATE orders SET subtotal=?,discount=?,total=?,promo_code=? WHERE id=?',
                      (subtotal, discount, total, promo, order_id))
            c.executemany('UPDATE lines SET discount=? WHERE rowid=?',
                          [(value, line['line_id']) for line,value in zip(old.values(),allocate_discount(amounts,discount))])
        if (fee != order['delivery_fee'] or total != order['total']) and order['status'] in ('paid', 'completed'):
            c.execute("UPDATE orders SET status='confirmed',completed_at=NULL WHERE id=?", (order_id,))
        return

    # Return reductions first so bundle components can be reserved by additions.
    for (pid, option_id), line in old.items():
        reduction = line['quantity'] - requested.get((pid, option_id), 0)
        if reduction > 0 and pid != -1:
            adjust_stock(c, pid, option_id or None, reduction, restock=True)

    lines = []
    cost_known = True
    today = oman_today()
    for (pid, option_id), qty in requested.items():
        previous = old.get((pid, option_id))
        increase = qty - (previous['quantity'] if previous else 0)
        if increase > 0 and not (pid == -1 and previous):
            product = c.execute('SELECT * FROM products WHERE id=? AND active=1 AND deleted=0', (pid,)).fetchone()
            if product is None:
                raise ValueError('الصنف غير متاح للإضافة / Item is unavailable to add')
            option = selected_option(product, option_id)
            adjust_stock(c, pid, option_id or None, -increase)
        if previous:
            line = {**previous, 'quantity': qty}
            cost_known = cost_known and bool(order['cost_known'])
        else:
            from purchase_costs import priced_product
            product = priced_product(c,product,option)
            line = dict(product_id=pid, option_id=option_id or None,
                        option_label=option['label'] if option else '', name=product['name'],
                        quantity=qty, price=unit_price(product, option, today),
                        cost=product['cost']*len(stock_components(option)))
            cost_known = cost_known and bool(product['cost_known'])
        lines.append(line)

    amounts = [line['price']*line['quantity'] for line in lines]
    subtotal = sum(amounts)
    try:
        promo, discount = discount_for(c, promo_request, subtotal)
    except ValueError:
        if promo_changed:
            raise
        promo, discount = '', 0
    status = 'confirmed' if order['status'] in ('paid', 'completed') else order['status']
    c.execute('''UPDATE orders SET subtotal=?,discount=?,total=?,cost=?,cost_known=?,promo_code=?,
                 status=?,completed_at=NULL WHERE id=?''',
              (subtotal, discount, subtotal-discount, sum(line['cost']*line['quantity'] for line in lines),
               int(cost_known), promo, status, order_id))
    c.execute('DELETE FROM lines WHERE order_id=?', (order_id,))
    fields = ('product_id','name','quantity','price','cost','option_id','option_label')
    c.executemany('''INSERT INTO lines(order_id,product_id,name,quantity,price,cost,option_id,option_label,discount)
                     VALUES(?,?,?,?,?,?,?,?,?)''',
                  [(order_id, *(line[key] for key in fields), discount)
                   for line,discount in zip(lines,allocate_discount(amounts,discount))])
