"""Named product options with stable IDs, separate available stock and optional prices."""
import json
import uuid


def read_options(product):
    return json.loads(product['options']) if isinstance(product['options'],str) else product['options']


def active_options(product):
    return [o for o in read_options(product) if o.get('active',True)]


def physical_stock(options):
    return sum(o['stock'] for o in options if o.get('active', True) and not o.get('components'))


def refresh_bundle_stock(options):
    stock = {o['id']: o['stock'] for o in options if o.get('active', True) and not o.get('components')}
    for option in options:
        if option.get('components'):
            option['stock'] = min(stock.get(oid, 0) for oid in option['components'])


def stock_components(option):
    if option is None:
        return [None]
    return option.get('components') or [option['id']]


def save_options(connection,pid,items,quantity,money):
    if not isinstance(items,list) or len(items)>1000:raise ValueError('Invalid product options')
    product=connection.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
    previous={o['id']:o for o in read_options(product)}
    result=[];ids=set();labels=set()
    for item in items:
        label=str(item.get('label','')).strip()
        if not label or len(label)>150 or label.casefold() in labels:
            raise ValueError('Each option needs a unique name / أدخل اسماً مختلفاً لكل خيار')
        labels.add(label.casefold())
        oid=str(item.get('id') or uuid.uuid4().hex)
        if oid in ids or (item.get('id') and oid not in previous):raise ValueError('Invalid option ID')
        ids.add(oid)
        value = item.get('price')
        price = None if value is None or (isinstance(value, str) and not value.strip()) else money(value)
        option = {'id': oid, 'label': label, 'stock': quantity(item.get('stock', 0)), 'price': price, 'active': True}
        if previous.get(oid, {}).get('components'):
            option['components'] = previous[oid]['components']
        result.append(option)
    for oid,o in previous.items():
        if oid not in ids and o.get('active',True) and connection.execute("SELECT 1 FROM lines JOIN orders ON orders.id=lines.order_id WHERE option_id=? AND orders.status IN ('new','confirmed','paid') LIMIT 1",(oid,)).fetchone():
            raise ValueError('Complete or cancel open orders before removing this option / أكمل أو ألغِ الطلبات المفتوحة قبل إزالة الخيار')
    result += [{**o,'active':False} for oid,o in previous.items() if oid not in ids]
    refresh_bundle_stock(result)
    total=physical_stock(result)
    if total>100000:raise ValueError('Total option stock is too large')
    connection.execute('UPDATE products SET options=? WHERE id=?',(json.dumps(result,ensure_ascii=False),pid))
    if items:connection.execute('UPDATE products SET stock=? WHERE id=?',(total,pid))
    elif any(o.get('active',True) for o in previous.values()):
        connection.execute('UPDATE products SET stock=0 WHERE id=?',(pid,))


def selected_option(product,oid):
    options=active_options(product)
    if options:
        selected=next((o for o in options if o['id']==oid),None)
        if not selected:raise ValueError('Choose an available product option / اختر أحد خيارات المنتج')
        return selected
    if oid:raise ValueError('This option is no longer available / هذا الخيار غير متوفر')
    return None


def adjust_stock(connection,pid,oid,delta,restock=False):
    product=connection.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
    options=read_options(product)
    if not oid:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE name='set_members'").fetchone():
            members = connection.execute('SELECT member_id FROM set_members WHERE set_id=?',(pid,)).fetchall()
            if members:
                for member in members:
                    adjust_stock(connection,member[0],None,delta,restock)
                return
        if restock and any(o.get('active',True) for o in options):
            # A legacy unconfigured order cannot be assigned to a color/gender automatically.
            returned=next((o for o in options if o['id']=='unassigned-return'),None)
            if not returned:
                returned={'id':'unassigned-return','label':'Returned stock — assign an option / مرتجع غير محدد','stock':0,'price':None,'active':False}
                options.append(returned)
            returned['stock']+=delta
            connection.execute('UPDATE products SET options=? WHERE id=?',(json.dumps(options,ensure_ascii=False),pid))
            return
        if product['stock']+delta<0:raise ValueError('Insufficient stock')
        connection.execute('UPDATE products SET stock=stock+? WHERE id=?',(delta,pid));return
    option=next((o for o in options if o['id']==oid),None)
    if not option or (not restock and not option.get('active',True)):
        raise ValueError('Option is unavailable')
    by_id = {o['id']: o for o in options}
    components = [by_id[component_id] for component_id in stock_components(option)]
    if any(o['stock'] + delta < 0 or (not restock and not o.get('active', True)) for o in components):
        raise ValueError('Insufficient option stock')
    for component in components:
        component['stock'] += delta
    refresh_bundle_stock(options)
    connection.execute('UPDATE products SET options=? WHERE id=?',(json.dumps(options,ensure_ascii=False),pid))
    if any(o.get('active',True) for o in options):
        connection.execute('UPDATE products SET stock=? WHERE id=?',(physical_stock(options),pid))
