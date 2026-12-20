"""Private costs per edition. The base product cost is the fallback."""


def setup(c):
    c.execute("""CREATE TABLE IF NOT EXISTS edition_costs(
        product_id INTEGER REFERENCES products(id), option_id TEXT, cost INTEGER NOT NULL,
        PRIMARY KEY(product_id,option_id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS cost_imports(
        batch TEXT PRIMARY KEY, applied TEXT DEFAULT CURRENT_TIMESTAMP)""")


def priced_product(c, product, option):
    if not option:
        return product
    row = c.execute('SELECT cost FROM edition_costs WHERE product_id=? AND option_id=?',
                    (product['id'], option['id'])).fetchone()
    return dict(product, cost=row[0], cost_known=1) if row else product


def apply_invoice(c, batch, entries, fees):
    c.execute('BEGIN IMMEDIATE')
    if c.execute('SELECT 1 FROM cost_imports WHERE batch=?', (batch,)).fetchone():
        return
    for pid, name, oid, amount in entries:
        product = c.execute('SELECT * FROM products WHERE id=? AND active=1 AND deleted=0', (pid,)).fetchone()
        if not product or product['name'] != name:
            raise ValueError('Catalog changed')
        if oid:
            from product_options import selected_option
            selected_option(product, oid)
            c.execute('INSERT OR REPLACE INTO edition_costs VALUES(?,?,?)', (pid, oid, amount))
        else:
            c.execute('UPDATE products SET cost=?, cost_known=1 WHERE id=?', (amount, pid))
    for category, amount, day, note in fees:
        existing = c.execute("""SELECT note FROM adjustments WHERE kind='expense' AND voided=0
            AND incurred_on=? AND amount=? AND category=?""", (day, amount, category)).fetchall()
        if existing:
            if not any(row[0] == note for row in existing):
                raise ValueError('Possible duplicate expense')
            continue
        c.execute("""INSERT INTO adjustments(kind,category,amount,incurred_on,note)
                     VALUES('expense',?,?,?,?)""", (category, amount, day, note))
    c.execute('INSERT INTO cost_imports(batch) VALUES(?)', (batch,))
