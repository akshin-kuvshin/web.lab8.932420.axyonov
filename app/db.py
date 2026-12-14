# author: Danila "akshin_" Axyonov

from flask import current_app, g
import sqlite3
from pathlib import Path

QUERY_PRAGMA = 'PRAGMA foreign_keys = ON'

def init_db(app):
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(app.config['DATABASE'])

    query = '''\
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER NOT NULL,
    description TEXT,
    FOREIGN KEY (category_id) REFERENCES categories(id)
);
'''

    try:
        db.execute(QUERY_PRAGMA)
        db.executescript(query)
        db.commit()
    finally:
        db.close()

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row # allows indexing by field-name
        g.db.execute(QUERY_PRAGMA)
    return g.db

def close_db(exception=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def add_category(name):
    db = get_db()
    query = 'INSERT INTO categories (name) VALUES (?)'
    params = (name,)

    cursor = db.execute(query, params)
    db.commit()

    return cursor.lastrowid # id of added record

def get_categories():
    db = get_db()
    query = 'SELECT id, name FROM categories'

    rows = db.execute(query).fetchall()
    return [dict(row) for row in rows]

def get_category(category_id):
    db = get_db()
    query = 'SELECT id, name FROM categories WHERE category_id = ?'
    params = (category_id,)

    row = db.execute(query, params).fetchone()
    return dict(row) if row is not None else None

def add_product(category_id, name, price, stock, description):
    db = get_db()
    query = '''\
INSERT INTO products (category_id, name, price, stock, description)
VALUES (?, ?, ?, ?, ?)
'''
    params = (category_id, name, price, stock, description)

    cursor = db.execute(query, params)
    db.commit()

    return cursor.lastrowid # id of added record

def _build_filter(**filters):
    allowed_filters = {'category_id', 'name', 'min_price', 'max_price'}
    if not filters.keys() <= allowed_filters:
        raise ValueError('Invalid products filter')

    conditions = []
    params = []
    if filters.get('category_id') is not None:
        conditions.append('category_id = ?')
        params.append(filters['category_id'])
    if filters.get('name'):
        conditions.append('name LIKE ?')
        name = filters['name']
        params.append(f'%{name}%')
    if filters.get('min_price') is not None:
        conditions.append('price >= ?')
        params.append(filters['min_price'])
    if filters.get('max_price') is not None:
        conditions.append('price <= ?')
        params.append(filters['max_price'])

    where = ' WHERE ' + ' AND '.join(conditions) if conditions else ''
    return where, params

def get_products(limit=20, offset=0, **filters):
    db = get_db()
    where, params = _build_filter(**filters)
    query = '''\
SELECT id, category_id, name, price, stock, description
FROM products
''' + where + '''\
ORDER BY id DESC -- to show the newest products first
LIMIT ? OFFSET ?
'''
    params.extend([limit, offset])

    rows = db.execute(query, params).fetchall()
    return [dict(row) for row in rows]

# for pagination
def get_products_count(**filters):
    db = get_db()
    where, params = _build_filter(**filters)
    query = 'SELECT COUNT(*) FROM products' + where

    return db.execute(query, params).fetchone()[0]

def get_product(product_id):
    db = get_db()
    query = '''\
SELECT id, category_id, name, price, stock, description
FROM products
WHERE id = ?
'''
    params = (product_id,)

    row = db.execute(query, params).fetchone()
    return dict(row) if row is not None else None

def update_product(product_id, **fields):
    if not fields:
        return False

    allowed_fields = {'category_id', 'name', 'price', 'stock', 'description'}
    if not fields.keys() <= allowed_fields:
        raise ValueError('Invalid product field to update')

    db = get_db()
    assignments = ', '.join(f'{field} = ?' for field in fields)
    query = f'UPDATE products SET {assignments} WHERE id = ?'
    params = [*fields.values(), product_id]

    cursor = db.execute(query, params)
    db.commit()

    return cursor.rowcount == 1 # exactly 1 record was modified (> 1 is impossible, btw)

def delete_product(product_id):
    db = get_db()
    query = 'DELETE FROM products WHERE id = ?'
    params = (product_id,)

    cursor = db.execute(query, params)
    db.commit()

    return cursor.rowcount == 1 # exactly 1 record was deleted (again, > 1 is impossible because of id)
