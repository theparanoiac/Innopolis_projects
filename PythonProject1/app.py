import sqlite3
import random
import hashlib
import json
from flask import Flask, render_template, request, redirect, url_for, session, g
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Замените на случайную строку

# ---------- Инициализация БД (без использования g) ----------
def init_db():
    conn = sqlite3.connect('diet.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    age INTEGER,
                    gender TEXT,
                    weight REAL,
                    height REAL,
                    activity TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    calories REAL,
                    protein REAL,
                    fat REAL,
                    carbs REAL
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS fridge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    product_id INTEGER,
                    weight REAL,
                    FOREIGN KEY(user_id) REFERENCES users(id),
                    FOREIGN KEY(product_id) REFERENCES products(id)
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS meal_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    date TEXT,
                    total_calories REAL,
                    total_protein REAL,
                    total_fat REAL,
                    total_carbs REAL,
                    details TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )''')
    conn.commit()
    conn.close()

def init_products():
    conn = sqlite3.connect('diet.db')
    c = conn.cursor()
    c.execute('SELECT id FROM products LIMIT 1')
    if c.fetchone() is None:
        products = [
            ("Куриная грудка", 165, 31, 3.6, 0),
            ("Гречка", 343, 13, 3.4, 72),
            ("Рис", 344, 7, 0.6, 78),
            ("Овсянка", 366, 12, 6.9, 67),
            ("Яйца", 155, 13, 11, 1.1),
            ("Молоко 2.5%", 52, 2.8, 2.5, 4.7),
            ("Творог 5%", 121, 17, 5, 1.8),
            ("Банан", 89, 1.1, 0.3, 23),
            ("Яблоко", 52, 0.3, 0.2, 14),
            ("Оливковое масло", 884, 0, 100, 0),
            ("Хлеб ржаной", 250, 8, 1, 48),
            ("Сыр твёрдый", 350, 25, 27, 0),
            ("Картофель", 77, 2, 0.1, 17),
            ("Морковь", 41, 0.9, 0.1, 10),
            ("Рыба (лосось)", 208, 22, 13, 0),
        ]
        c.executemany('INSERT INTO products (name, calories, protein, fat, carbs) VALUES (?,?,?,?,?)', products)
        conn.commit()
    conn.close()

# ---------- Вспомогательные функции для работы с БД в контексте запроса ----------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect('diet.db')
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=()):
    conn = get_db()
    cur = conn.execute(query, args)
    conn.commit()
    return cur.lastrowid

# ---------- Расчёт норм (Миффлин-Сан Жеор) ----------
def calculate_norms(user):
    if user['gender'] == 'male':
        bmr = 10 * user['weight'] + 6.25 * user['height'] - 5 * user['age'] + 5
    else:
        bmr = 10 * user['weight'] + 6.25 * user['height'] - 5 * user['age'] - 161

    activity_mult = {
        'sedentary': 1.2,
        'light': 1.375,
        'moderate': 1.55,
        'active': 1.725,
        'extra': 1.9
    }.get(user['activity'], 1.2)

    calories = bmr * activity_mult
    protein = user['weight'] * 1.8
    fat = calories * 0.25 / 9
    carbs = (calories - protein * 4 - fat * 9) / 4
    return {
        'calories': round(calories, 0),
        'protein': round(protein, 1),
        'fat': round(fat, 1),
        'carbs': round(carbs, 1)
    }

# ---------- Функции для работы с холодильником и рационом ----------
def get_user_fridge(user_id):
    # Исправленный запрос: явно переименовываем p.id в product_id
    rows = query_db('''
        SELECT p.id AS product_id, p.name, p.calories, p.protein, p.fat, p.carbs, f.weight
        FROM fridge f
        JOIN products p ON f.product_id = p.id
        WHERE f.user_id = ?
    ''', [user_id])
    return [dict(row) for row in rows]

def save_fridge(user_id, product_ids_with_weights):
    execute_db('DELETE FROM fridge WHERE user_id = ?', [user_id])
    for item in product_ids_with_weights:
        execute_db('INSERT INTO fridge (user_id, product_id, weight) VALUES (?,?,?)',
                   [user_id, item['product_id'], item['weight']])

def calc_total_from_fridge(fridge_items):
    total = {'calories': 0.0, 'protein': 0.0, 'fat': 0.0, 'carbs': 0.0}
    for item in fridge_items:
        weight_factor = item['weight'] / 100.0
        total['calories'] += item['calories'] * weight_factor
        total['protein'] += item['protein'] * weight_factor
        total['fat'] += item['fat'] * weight_factor
        total['carbs'] += item['carbs'] * weight_factor
    return {k: round(v, 1) for k, v in total.items()}

def generate_meal_plan(fridge_items, target_norms):
    if not fridge_items:
        return [], [], []
    shuffled = fridge_items[:]
    random.shuffle(shuffled)
    n = len(shuffled)
    if n == 0:
        return [], [], []
    if n == 1:
        return shuffled, [], []
    if n == 2:
        return [shuffled[0]], [shuffled[1]], []
    k = n // 3
    breakfast = shuffled[:k]
    lunch = shuffled[k:2 * k]
    dinner = shuffled[2 * k:]
    if n > 2 * k:
        lunch.extend(shuffled[2 * k:])
    return breakfast, lunch, dinner

def get_recommendations(total, user_id):
    user_row = query_db('SELECT * FROM users WHERE id = ?', [user_id], one=True)
    if not user_row:
        return ["Ошибка: пользователь не найден"]
    user = dict(user_row)
    norms = calculate_norms(user)
    deficit = {}
    for key in ['calories', 'protein', 'fat', 'carbs']:
        diff = norms[key] - total[key]
        if diff > 0:
            deficit[key] = diff

    if not deficit:
        return ["Всё в норме, дополнительные продукты не требуются."]

    # Получаем ID продуктов, уже имеющихся в холодильнике
    fridge_product_ids = [row['product_id'] for row in get_user_fridge(user_id)]
    if fridge_product_ids:
        placeholders = ','.join('?' * len(fridge_product_ids))
        available_products = query_db(f'SELECT * FROM products WHERE id NOT IN ({placeholders})', fridge_product_ids)
    else:
        available_products = query_db('SELECT * FROM products')

    recommendations = []
    for nutrient, amount in deficit.items():
        best = None
        best_value = 0
        for p in available_products:
            val = p[nutrient] if nutrient in p.keys() else 0
            if val > best_value:
                best_value = val
                best = p
        if best:
            recommendations.append(
                f"Для восполнения {nutrient} (не хватает {amount:.1f}) купите {best['name']} (содержит {best_value} на 100 г)."
            )
        else:
            recommendations.append(f"Не удалось найти продукт для восполнения {nutrient}.")
    return recommendations

# ---------- Маршруты ----------
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    user = query_db('SELECT * FROM users WHERE id = ?', [user_id], one=True)
    if not user:
        session.clear()
        return redirect(url_for('login'))

    all_products = query_db('SELECT * FROM products')
    fridge_items = get_user_fridge(user_id)
    # Исправлено: ключ теперь 'product_id'
    selected = {item['product_id']: item['weight'] for item in fridge_items}
    return render_template('index.html', products=all_products, selected=selected)

@app.route('/calculate', methods=['POST'])
def calculate():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    user_row = query_db('SELECT * FROM users WHERE id = ?', [user_id], one=True)
    if not user_row:
        session.clear()
        return redirect(url_for('login'))
    user = dict(user_row)

    selected_items = []
    for key, value in request.form.items():
        if key.startswith('product_') and value == 'on':
            product_id = int(key.split('_')[1])
            weight_key = f'weight_{product_id}'
            weight = float(request.form.get(weight_key, 100))
            if weight > 0:
                selected_items.append({'product_id': product_id, 'weight': weight})

    if not selected_items:
        all_products = query_db('SELECT * FROM products')
        return render_template('index.html', products=all_products, selected={}, error='Выберите хотя бы один продукт')

    save_fridge(user_id, selected_items)

    fridge_full = []
    for item in selected_items:
        prod = query_db('SELECT * FROM products WHERE id = ?', [item['product_id']], one=True)
        if prod:
            d = dict(prod)
            d['weight'] = item['weight']
            fridge_full.append(d)

    total = calc_total_from_fridge(fridge_full)
    norms = calculate_norms(user)
    breakfast, lunch, dinner = generate_meal_plan(fridge_full, norms)
    recommendations = get_recommendations(total, user_id)

    # Сохраняем историю
    details = json.dumps([{'name': d['name'], 'weight': d['weight']} for d in fridge_full])
    execute_db('INSERT INTO meal_history (user_id, date, total_calories, total_protein, total_fat, total_carbs, details) VALUES (?,?,?,?,?,?,?)',
               [user_id, datetime.now().isoformat(), total['calories'], total['protein'], total['fat'], total['carbs'], details])

    result = {
        'total': total,
        'norms': norms,
        'deviations': {k: round(total[k] - norms[k], 1) for k in norms},
        'breakfast': breakfast,
        'lunch': lunch,
        'dinner': dinner,
        'recommendations': recommendations,
    }

    all_products = query_db('SELECT * FROM products')
    selected = {item['product_id']: item['weight'] for item in selected_items}
    return render_template('index.html', products=all_products, selected=selected, result=result)

@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    records = query_db('SELECT * FROM meal_history WHERE user_id = ? ORDER BY date DESC', [user_id])
    return render_template('history.html', records=records)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = hashlib.md5(request.form['password'].encode()).hexdigest()
        user = query_db('SELECT * FROM users WHERE username = ? AND password = ?', [username, password], one=True)
        if user:
            session['user_id'] = user['id']
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='Неверные имя пользователя или пароль')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = hashlib.md5(request.form['password'].encode()).hexdigest()
        age = int(request.form['age'])
        gender = request.form['gender']
        weight = float(request.form['weight'])
        height = float(request.form['height'])
        activity = request.form['activity']
        try:
            execute_db('INSERT INTO users (username, password, age, gender, weight, height, activity) VALUES (?,?,?,?,?,?,?)',
                       [username, password, age, gender, weight, height, activity])
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            return render_template('register.html', error='Пользователь с таким именем уже существует')
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ---------- Запуск приложения ----------
if __name__ == '__main__':
    with app.app_context():
        init_db()
        init_products()
    app.run(debug=True)