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
