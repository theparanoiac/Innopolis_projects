import sqlite3
import random
import hashlib
import json
from flask import Flask, render_template, request, redirect, url_for, session, g, jsonify
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Замените на свою секретную строку


# ---------- Инициализация БД ----------
def init_db():
    conn = sqlite3.connect('diet.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     username
                     TEXT
                     UNIQUE,
                     password
                     TEXT,
                     age
                     INTEGER,
                     gender
                     TEXT,
                     weight
                     REAL,
                     height
                     REAL,
                     activity
                     TEXT
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     name
                     TEXT,
                     calories
                     REAL,
                     protein
                     REAL,
                     fat
                     REAL,
                     carbs
                     REAL
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS fridge
    (
        id
        INTEGER
        PRIMARY
        KEY
        AUTOINCREMENT,
        user_id
        INTEGER,
        product_id
        INTEGER,
        quantity
        REAL,
        FOREIGN
        KEY
                 (
        user_id
                 ) REFERENCES users
                 (
                     id
                 ),
        FOREIGN KEY
                 (
                     product_id
                 ) REFERENCES products
                 (
                     id
                 )
        )''')
    c.execute('''CREATE TABLE IF NOT EXISTS meal_history
    (
        id
        INTEGER
        PRIMARY
        KEY
        AUTOINCREMENT,
        user_id
        INTEGER,
        date
        TEXT,
        total_calories
        REAL,
        total_protein
        REAL,
        total_fat
        REAL,
        total_carbs
        REAL,
        details
        TEXT,
        FOREIGN
        KEY
                 (
        user_id
                 ) REFERENCES users
                 (
                     id
                 )
        )''')
    c.execute('''CREATE TABLE IF NOT EXISTS recipes
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     name
                     TEXT,
                     category
                     TEXT,
                     description
                     TEXT
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS recipe_ingredients
    (
        id
        INTEGER
        PRIMARY
        KEY
        AUTOINCREMENT,
        recipe_id
        INTEGER,
        product_id
        INTEGER,
        amount_grams
        REAL,
        FOREIGN
        KEY
                 (
        recipe_id
                 ) REFERENCES recipes
                 (
                     id
                 ),
        FOREIGN KEY
                 (
                     product_id
                 ) REFERENCES products
                 (
                     id
                 )
        )''')
    conn.commit()
    conn.close()


def init_products_and_recipes():
    """Заполняет начальными данными, если таблицы пусты."""
    conn = sqlite3.connect('diet.db')
    c = conn.cursor()

    # Продукты (расширенный список)
    c.execute('SELECT COUNT(*) FROM products')
    if c.fetchone()[0] == 0:
        products = [
            ("Куриная грудка", 165, 31, 3.6, 0),
            ("Куриное бедро", 180, 26, 8, 0),
            ("Говядина", 250, 26, 17, 0),
            ("Свинина", 275, 25, 20, 0),
            ("Баранина", 285, 25, 21, 0),
            ("Индейка", 135, 29, 1.5, 0),
            ("Кролик", 156, 21, 8, 0),
            ("Утка", 308, 16, 28, 0),
            ("Перепелка", 134, 21, 5, 0),
            ("Лосось", 208, 22, 13, 0),
            ("Тунец", 130, 28, 1, 0),
            ("Треска", 82, 18, 0.7, 0),
            ("Минтай", 72, 16, 1, 0),
            ("Скумбрия", 205, 18, 15, 0),
            ("Креветки", 99, 24, 0.3, 0),
            ("Кальмары", 92, 18, 0.3, 2),
            ("Сардина", 208, 24, 11, 0),
            ("Сельдь", 248, 17, 20, 0),
            ("Гречка", 343, 13, 3.4, 72),
            ("Рис белый", 344, 7, 0.6, 78),
            ("Рис бурый", 370, 7.5, 2.5, 77),
            ("Овсянка", 366, 12, 6.9, 67),
            ("Перловка", 324, 9, 1.1, 73),
            ("Пшено", 348, 11, 3.3, 69),
            ("Ячневая крупа", 324, 10, 1.3, 71),
            ("Киноа", 368, 14, 6, 64),
            ("Макароны из твёрдых сортов", 371, 13, 1.5, 75),
            ("Вермишель", 371, 11, 1, 75),
            ("Кукурузная крупа", 337, 8, 1.2, 75),
            ("Манная крупа", 328, 10, 1, 70),
            ("Молоко 2.5%", 52, 2.8, 2.5, 4.7),
            ("Молоко 3.2%", 60, 3, 3.2, 4.8),
            ("Кефир 2.5%", 53, 2.8, 2.5, 4.1),
            ("Творог 5%", 121, 17, 5, 1.8),
            ("Творог 9%", 159, 16, 9, 2),
            ("Сметана 15%", 158, 2.6, 15, 3.1),
            ("Сметана 20%", 206, 2.5, 20, 3),
            ("Сыр твердый", 350, 25, 27, 0),
            ("Сыр плавленый", 280, 20, 21, 2),
            ("Масло сливочное", 748, 0.5, 82.5, 0.8),
            ("Йогурт натуральный", 68, 5, 3.5, 4),
            ("Ряженка", 54, 2.8, 3.2, 4.2),
            ("Картофель", 77, 2, 0.1, 17),
            ("Морковь", 41, 0.9, 0.1, 10),
            ("Свекла", 43, 1.6, 0.1, 9.6),
            ("Лук репчатый", 40, 1.1, 0.1, 9.3),
            ("Чеснок", 149, 6.4, 0.5, 33),
            ("Капуста белокочанная", 25, 1.3, 0.1, 5.8),
            ("Капуста краснокочанная", 26, 1.3, 0.1, 6),
            ("Брокколи", 34, 2.8, 0.4, 6.6),
            ("Цветная капуста", 25, 1.9, 0.3, 5),
            ("Томаты", 18, 0.9, 0.2, 3.9),
            ("Огурцы", 15, 0.8, 0.1, 3),
            ("Перец сладкий", 27, 1.3, 0.3, 5.3),
            ("Кабачок", 17, 1.2, 0.3, 3.4),
            ("Баклажан", 24, 1.2, 0.1, 5.5),
            ("Спаржа", 20, 2.2, 0.1, 3.9),
            ("Зелёный горошек", 81, 5, 0.4, 14),
            ("Шпинат", 23, 2.9, 0.4, 3.6),
            ("Укроп", 38, 2.5, 0.5, 6.3),
            ("Петрушка", 36, 3, 0.4, 6),
            ("Яблоко", 52, 0.3, 0.2, 14),
            ("Банан", 89, 1.1, 0.3, 23),
            ("Апельсин", 47, 0.9, 0.2, 11.8),
            ("Груша", 57, 0.4, 0.3, 15),
            ("Персик", 39, 0.9, 0.1, 9.5),
            ("Виноград", 69, 0.7, 0.2, 18),
            ("Арбуз", 30, 0.6, 0.1, 7.6),
            ("Дыня", 35, 0.8, 0.1, 8.3),
            ("Клубника", 32, 0.8, 0.4, 7.7),
            ("Малина", 52, 1.2, 0.6, 11.9),
            ("Черника", 44, 0.7, 0.3, 11.3),
            ("Лимон", 29, 0.9, 0.1, 3),
            ("Ананас", 50, 0.5, 0.1, 13),
            ("Грейпфрут", 42, 0.8, 0.1, 10),
            ("Фасоль красная", 337, 21, 1.5, 61),
            ("Фасоль белая", 333, 23, 0.7, 60),
            ("Нут", 364, 19, 6, 61),
            ("Чечевица", 352, 24, 1.5, 60),
            ("Горох", 298, 20, 1.2, 53),
            ("Соя", 446, 36, 20, 30),
            ("Грецкий орех", 654, 15, 65, 14),
            ("Миндаль", 609, 21, 53, 22),
            ("Фундук", 628, 15, 61, 17),
            ("Кешью", 553, 18, 44, 30),
            ("Арахис", 567, 26, 49, 16),
            ("Семена подсолнечника", 584, 20, 51, 20),
            ("Льняное семя", 534, 18, 42, 29),
            ("Кунжут", 573, 18, 49, 23),
            ("Оливковое масло", 884, 0, 100, 0),
            ("Подсолнечное масло", 884, 0, 100, 0),
            ("Льняное масло", 884, 0, 100, 0),
            ("Кунжутное масло", 884, 0, 100, 0),
            ("Топленое масло", 900, 0, 99, 0),
            ("Хлеб ржаной", 250, 8, 1, 48),
            ("Хлеб пшеничный", 265, 8, 1.5, 50),
            ("Хлеб цельнозерновой", 280, 10, 3, 52),
            ("Лаваш", 277, 9, 1.2, 56),
            ("Батон", 268, 7.5, 2, 52),
            ("Яйца", 155, 13, 11, 1.1),
            ("Яичный белок", 52, 11, 0, 0),
            ("Яичный желток", 322, 16, 26, 3.6),
            ("Тушенка", 220, 15, 18, 0),
            ("Рыбные консервы (тунец)", 150, 20, 8, 0),
            ("Оливки", 145, 1, 15, 0),
            ("Маслины", 115, 0.8, 10, 6),
            ("Зеленый чай", 1, 0, 0, 0),
            ("Кофе черный", 1, 0, 0, 0),
            ("Какао порошок", 380, 24, 14, 58),
        ]
        c.executemany('INSERT INTO products (name, calories, protein, fat, carbs) VALUES (?,?,?,?,?)', products)

    # Рецепты
    c.execute('SELECT COUNT(*) FROM recipes')
    if c.fetchone()[0] == 0:
        def get_product_id(name):
            c.execute('SELECT id FROM products WHERE name = ?', (name,))
            row = c.fetchone()
            return row[0] if row else None

        recipes_data = [
            ("Овсяная каша", "завтрак", "Овсянка на молоке с маслом"),
            ("Яичница с помидорами", "завтрак", "Яичница с томатами и зеленью"),
            ("Омлет с сыром", "завтрак", "Омлет с твёрдым сыром"),
            ("Каша гречневая с молоком", "завтрак", "Гречка с молоком и маслом"),
            ("Творог с ягодами", "завтрак", "Творог с клубникой или малиной"),
            ("Бутерброд с маслом", "завтрак", "Хлеб с маслом и чай"),
            ("Рисовая каша на молоке", "завтрак", "Рис с молоком и сахаром"),
            ("Запеканка творожная", "завтрак", "Творожная запеканка с изюмом"),
            ("Гречка с курицей", "обед", "Гречневая каша с куриной грудкой"),
            ("Рис с овощами", "обед", "Рис с морковью и луком, заправленный маслом"),
            ("Картофельное пюре с котлетой", "обед", "Пюре с куриной котлетой"),
            ("Паста с соусом болоньезе", "обед", "Макароны с мясным соусом из говядины"),
            ("Рис с рыбой", "обед", "Рис с лососем и зеленью"),
            ("Гречка с грибами", "обед", "Гречка с шампиньонами и луком"),
            ("Плов с курицей", "обед", "Рис с курицей и морковью"),
            ("Картошка тушеная с мясом", "обед", "Картофель с говядиной и луком"),
            ("Картофельное пюре с котлетой", "ужин", "Пюре с куриной котлетой"),
            ("Запеченная рыба с овощами", "ужин", "Лосось с брокколи и морковью"),
            ("Гречка с печенью", "ужин", "Гречка с говяжьей печенью"),
            ("Овощное рагу", "ужин", "Кабачок, баклажан, перец, томаты"),
            ("Творожная запеканка", "ужин", "Творожная запеканка с фруктами"),
            ("Куриное филе с рисом", "ужин", "Куриная грудка с рисом и соевым соусом"),
            ("Салат с тунцом", "ужин", "Салат с тунцом, яйцом, огурцом и зеленью"),
            ("Омлет с овощами", "ужин", "Омлет с помидорами, луком и перцем"),
            ("Овощной суп", "суп", "Лёгкий суп с картофелем, морковью, луком и капустой"),
            ("Борщ", "суп", "Борщ со свеклой, капустой, картофелем и томатами"),
            ("Куриный суп", "суп", "Суп с курицей, картофелем и вермишелью"),
            ("Суп-пюре из тыквы", "суп", "Крем-суп из тыквы со сливками"),
            ("Грибной суп", "суп", "Суп с шампиньонами, картофелем и зеленью"),
            ("Солянка", "суп", "Солянка с мясными продуктами (говядина, колбаса)"),
            ("Суп с фасолью", "суп", "Суп с красной фасолью и копченостями"),
        ]

        for name, cat, desc in recipes_data:
            c.execute('INSERT INTO recipes (name, category, description) VALUES (?,?,?)', (name, cat, desc))
            recipe_id = c.lastrowid
            if name == "Овсяная каша":
                ing = [("Овсянка", 50), ("Молоко 2.5%", 150), ("Масло сливочное", 10)]
            elif name == "Яичница с помидорами":
                ing = [("Яйца", 2), ("Томаты", 100), ("Масло сливочное", 5)]
            elif name == "Омлет с сыром":
                ing = [("Яйца", 3), ("Сыр твердый", 30), ("Масло сливочное", 5)]
            elif name == "Каша гречневая с молоком":
                ing = [("Гречка", 60), ("Молоко 2.5%", 150), ("Масло сливочное", 10)]
            elif name == "Творог с ягодами":
                ing = [("Творог 5%", 200), ("Клубника", 50), ("Малина", 50)]
            elif name == "Бутерброд с маслом":
                ing = [("Хлеб ржаной", 50), ("Масло сливочное", 10)]
            elif name == "Рисовая каша на молоке":
                ing = [("Рис белый", 50), ("Молоко 2.5%", 150), ("Масло сливочное", 10)]
            elif name == "Запеканка творожная":
                ing = [("Творог 5%", 200), ("Яйца", 1), ("Молоко 2.5%", 30), ("Изюм", 20)]
            elif name == "Гречка с курицей":
                ing = [("Гречка", 80), ("Куриная грудка", 150), ("Масло сливочное", 10)]
            elif name == "Рис с овощами":
                ing = [("Рис белый", 80), ("Морковь", 50), ("Лук репчатый", 30), ("Масло сливочное", 10)]
            elif name == "Картофельное пюре с котлетой":
                ing = [("Картофель", 200), ("Молоко 2.5%", 50), ("Масло сливочное", 10), ("Куриная грудка", 100)]
            elif name == "Паста с соусом болоньезе":
                ing = [("Макароны из твёрдых сортов", 100), ("Говядина", 100), ("Томаты", 80), ("Лук репчатый", 30)]
            elif name == "Рис с рыбой":
                ing = [("Рис белый", 80), ("Лосось", 150), ("Масло сливочное", 5)]
            elif name == "Гречка с грибами":
                ing = [("Гречка", 80), ("Шампиньоны", 100), ("Лук репчатый", 30), ("Масло сливочное", 10)]
            elif name == "Плов с курицей":
                ing = [("Рис белый", 80), ("Куриная грудка", 120), ("Морковь", 50), ("Лук репчатый", 30),
                       ("Масло сливочное", 10)]
            elif name == "Картошка тушеная с мясом":
                ing = [("Картофель", 200), ("Говядина", 120), ("Лук репчатый", 30), ("Масло сливочное", 10)]
            elif name == "Запеченная рыба с овощами":
                ing = [("Лосось", 150), ("Брокколи", 100), ("Морковь", 50), ("Масло сливочное", 5)]
            elif name == "Гречка с печенью":
                ing = [("Гречка", 80), ("Говяжья печень", 100), ("Лук репчатый", 30), ("Масло сливочное", 10)]
            elif name == "Овощное рагу":
                ing = [("Кабачок", 100), ("Баклажан", 100), ("Перец сладкий", 80), ("Томаты", 80), ("Лук репчатый", 30),
                       ("Масло сливочное", 10)]
            elif name == "Творожная запеканка":
                ing = [("Творог 5%", 200), ("Яйца", 1), ("Молоко 2.5%", 30), ("Изюм", 20)]
            elif name == "Куриное филе с рисом":
                ing = [("Куриная грудка", 150), ("Рис белый", 80), ("Масло сливочное", 5)]
            elif name == "Салат с тунцом":
                ing = [("Тунец консервированный", 100), ("Яйца", 1), ("Огурцы", 80), ("Сметана 15%", 30)]
            elif name == "Омлет с овощами":
                ing = [("Яйца", 3), ("Томаты", 80), ("Перец сладкий", 50), ("Лук репчатый", 20), ("Масло сливочное", 5)]
            elif name == "Овощной суп":
                ing = [("Картофель", 100), ("Морковь", 50), ("Лук репчатый", 30), ("Капуста белокочанная", 100),
                       ("Масло сливочное", 5)]
            elif name == "Борщ":
                ing = [("Свекла", 80), ("Капуста белокочанная", 80), ("Картофель", 80), ("Морковь", 40),
                       ("Лук репчатый", 30), ("Томаты", 50)]
            elif name == "Куриный суп":
                ing = [("Куриная грудка", 100), ("Картофель", 80), ("Морковь", 40), ("Лук репчатый", 30)]
            elif name == "Суп-пюре из тыквы":
                ing = [("Тыква", 150), ("Молоко 2.5%", 100), ("Масло сливочное", 5)]
            elif name == "Грибной суп":
                ing = [("Шампиньоны", 100), ("Картофель", 80), ("Лук репчатый", 30), ("Масло сливочное", 5)]
            elif name == "Солянка":
                ing = [("Говядина", 80), ("Колбаса вареная", 60), ("Огурцы соленые", 50), ("Томаты", 40),
                       ("Лук репчатый", 30)]
            elif name == "Суп с фасолью":
                ing = [("Фасоль красная", 60), ("Картофель", 80), ("Морковь", 40), ("Лук репчатый", 30)]
            else:
                ing = []
            for prod_name, amount in ing:
                prod_id = get_product_id(prod_name)
                if prod_id:
                    c.execute('INSERT INTO recipe_ingredients (recipe_id, product_id, amount_grams) VALUES (?,?,?)',
                              (recipe_id, prod_id, amount))
                else:
                    print(f"Продукт '{prod_name}' не найден, рецепт '{name}' пропускает ингредиент.")

    conn.commit()
    conn.close()


# ---------- Вспомогательные функции ----------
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


# ---------- Холодильник ----------
def get_user_fridge(user_id):
    rows = query_db('''
                    SELECT p.id AS product_id, p.name, p.calories, p.protein, p.fat, p.carbs, f.quantity
                    FROM fridge f
                             JOIN products p ON f.product_id = p.id
                    WHERE f.user_id = ?
                    ''', [user_id])
    return [dict(row) for row in rows]


def update_fridge_quantity(user_id, product_id, new_quantity):
    if new_quantity <= 0:
        execute_db('DELETE FROM fridge WHERE user_id = ? AND product_id = ?', [user_id, product_id])
    else:
        row = query_db('SELECT id FROM fridge WHERE user_id = ? AND product_id = ?', [user_id, product_id], one=True)
        if row:
            execute_db('UPDATE fridge SET quantity = ? WHERE user_id = ? AND product_id = ?',
                       [new_quantity, user_id, product_id])
        else:
            execute_db('INSERT INTO fridge (user_id, product_id, quantity) VALUES (?,?,?)',
                       [user_id, product_id, new_quantity])


def add_product_to_fridge(user_id, product_id, quantity):
    row = query_db('SELECT quantity FROM fridge WHERE user_id = ? AND product_id = ?', [user_id, product_id], one=True)
    if row:
        new_q = row['quantity'] + quantity
        update_fridge_quantity(user_id, product_id, new_q)
    else:
        update_fridge_quantity(user_id, product_id, quantity)


def consume_products(user_id, consumed):
    for pid, amount in consumed.items():
        row = query_db('SELECT quantity FROM fridge WHERE user_id = ? AND product_id = ?', [user_id, pid], one=True)
        if not row or row['quantity'] < amount:
            return False
    for pid, amount in consumed.items():
        row = query_db('SELECT quantity FROM fridge WHERE user_id = ? AND product_id = ?', [user_id, pid], one=True)
        new_q = row['quantity'] - amount
        update_fridge_quantity(user_id, pid, new_q)
    return True


# ---------- Рецепты ----------
def get_all_recipes():
    rows = query_db('SELECT * FROM recipes')
    return [dict(row) for row in rows]


def get_recipe_ingredients(recipe_id):
    rows = query_db('''
                    SELECT ri.amount_grams, p.id AS product_id, p.name, p.calories, p.protein, p.fat, p.carbs
                    FROM recipe_ingredients ri
                             JOIN products p ON ri.product_id = p.id
                    WHERE ri.recipe_id = ?
                    ''', [recipe_id])
    return [dict(row) for row in rows]


def get_recipe_by_id(recipe_id):
    row = query_db('SELECT * FROM recipes WHERE id = ?', [recipe_id], one=True)
    return dict(row) if row else None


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
    all_products = [dict(row) for row in all_products]
    product_names = [p['name'] for p in all_products]

    recipes = get_all_recipes()
    for r in recipes:
        r['ingredients'] = get_recipe_ingredients(r['id'])

    return render_template('index.html',
                           products=all_products,
                           product_names=product_names,
                           recipes=recipes,
                           selected={})


@app.route('/products', methods=['GET', 'POST'])
def products():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']

    if request.method == 'POST':
        is_json = request.is_json
        if is_json:
            data = request.get_json()
            action = data.get('action')
            product_name = data.get('product_name', '').strip()
            try:
                quantity = float(data.get('quantity', 0))
            except (TypeError, ValueError):
                quantity = 0
        else:
            action = request.form.get('action')
            product_name = request.form.get('product_name', '').strip()
            try:
                quantity = float(request.form.get('quantity', 0))
            except (TypeError, ValueError):
                quantity = 0

        # Вспомогательная функция для ответа
        def make_response(success=True, message=None, error=None, redirect_url=None):
            if is_json:
                if error:
                    return jsonify({'error': error}), 400
                return jsonify({'success': success, 'message': message})
            else:
                if error:
                    flash(error, 'error')
                elif message:
                    flash(message, 'success')
                return redirect(redirect_url or url_for('products'))

        if action == 'add':
            if product_name and quantity > 0:
                product = query_db('SELECT id FROM products WHERE LOWER(name) = LOWER(?)', (product_name,), one=True)
                if product:
                    add_product_to_fridge(user_id, product['id'], quantity)
                    return make_response(success=True, message='Продукт добавлен')
                else:
                    return make_response(error='Продукт не найден в базе.')
            else:
                return make_response(error='Введите корректное название и количество.')

        elif action == 'update':
            product_id = data.get('product_id') if is_json else request.form.get('product_id')
            if not product_id and product_name:
                prod = query_db('SELECT id FROM products WHERE LOWER(name) = LOWER(?)', (product_name,), one=True)
                if prod:
                    product_id = prod['id']
            if product_id:
                update_fridge_quantity(user_id, int(product_id), quantity)
                return make_response(success=True, message='Количество обновлено')
            else:
                return make_response(error='Продукт не найден')

        elif action == 'delete':
            product_id = data.get('product_id') if is_json else request.form.get('product_id')
            if not product_id and product_name:
                prod = query_db('SELECT id FROM products WHERE LOWER(name) = LOWER(?)', (product_name,), one=True)
                if prod:
                    product_id = prod['id']
            if product_id:
                update_fridge_quantity(user_id, int(product_id), 0)
                return make_response(success=True, message='Продукт удалён')
            else:
                return make_response(error='Продукт не найден')

        else:
            return make_response(error='Неизвестное действие')

    # GET – показываем страницу
    products_db = query_db('SELECT * FROM products')
    products_db = [dict(row) for row in products_db]
    fridge_items = get_user_fridge(user_id)

    # Формируем all_products в нужном формате
    all_products = []
    for item in fridge_items:
        all_products.append({
            'product_name': item['name'],
            'quantity': item['quantity']
        })

    product_names = [p['name'] for p in products_db]

    # Если запрос от фронтенда ожидает JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.args.get('format') == 'json':
        return jsonify(all_products)

    return render_template('products.html',
                           products=products_db,
                           all_products=all_products,
                           product_names=product_names)
@app.route('/login', methods=['GET', 'POST'])
def login():
    # Если пользователь уже авторизован – перенаправляем на страницу продуктов (или главную)
    if 'user_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            return render_template('login.html', error='Заполните все поля')

        hashed_password = hashlib.md5(password.encode()).hexdigest()

        user = query_db(
            'SELECT id, username FROM users WHERE username = ? AND password = ?',
            [username, hashed_password],
            one=True
        )

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('products'))
        else:
            return render_template('login.html', error='Неверный логин или пароль')

    return render_template("login.html")


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        age = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()
        weight = request.form.get('weight', '').strip()
        height = request.form.get('height', '').strip()
        activity = request.form.get('activity', '').strip()

        if not all([username, password, age, gender, weight, height, activity]):
            return render_template('register.html', error='Заполните все поля')

        try:
            age = int(age)
            weight = float(weight)
            height = float(height)
        except ValueError:
            return render_template('register.html', error='Неверный формат числовых полей')

        hashed_password = hashlib.md5(password.encode()).hexdigest()

        # Проверка существования пользователя
        existing_user = query_db('SELECT id FROM users WHERE username = ?', [username], one=True)
        if existing_user:
            return render_template('register.html', error='Пользователь с таким именем уже существует')

        try:
            execute_db(
                '''INSERT INTO users
                       (username, password, age, gender, weight, height, activity)
                   VALUES (?, ?, ?, ?, ?, ?, ?)''',
                [username, hashed_password, age, gender, weight, height, activity]
            )
        except sqlite3.IntegrityError:
            return render_template('register.html', error='Ошибка при создании пользователя')

        return redirect(url_for('login'))

    return render_template("register.html")


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    records = query_db('SELECT * FROM meal_history WHERE user_id = ? ORDER BY date DESC', [user_id])
    return render_template('history.html', records=records)


# ---------- AJAX-эндпоинты (для планирования) ----------
@app.route('/add_fridge_product', methods=['POST'])
def add_fridge_product():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    data = request.get_json()
    product_id = data.get('product_id')
    quantity = data.get('quantity', 0)
    if not product_id or quantity <= 0:
        return jsonify({'error': 'Неверные данные'}), 400
    add_product_to_fridge(session['user_id'], product_id, quantity)
    return jsonify({'success': True})


@app.route('/set_fridge_product', methods=['POST'])
def set_fridge_product():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    data = request.get_json()
    product_id = data.get('product_id')
    quantity = data.get('quantity', 0)
    if not product_id:
        return jsonify({'error': 'Неверные данные'}), 400
    update_fridge_quantity(session['user_id'], product_id, quantity)
    return jsonify({'success': True})


@app.route('/get_recipe_ingredients/<int:recipe_id>')
def get_recipe_ingredients_ajax(recipe_id):
    ingredients = get_recipe_ingredients(recipe_id)
    return jsonify(ingredients)

@app.route('/plan_day', methods=['POST'])
def plan_day():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    data = request.get_json()
    recipe_ids = data.get('recipes', [])
    if not recipe_ids:
        return jsonify({'error': 'Выберите хотя бы одно блюдо'}), 400

    user_id = session['user_id']
    user_row = query_db('SELECT * FROM users WHERE id = ?', [user_id], one=True)
    if not user_row:
        return jsonify({'error': 'Пользователь не найден'}), 404
    user = dict(user_row)
    norms = calculate_norms(user)

    needed = {}
    menu = []
    total_nutrients = {'calories': 0.0, 'protein': 0.0, 'fat': 0.0, 'carbs': 0.0}

    for rid in recipe_ids:
        recipe = get_recipe_by_id(rid)
        if not recipe:
            continue
        ingredients = get_recipe_ingredients(rid)
        menu.append({
            'id': recipe['id'],
            'name': recipe['name'],
            'category': recipe['category'],
            'ingredients': ingredients
        })
        for ing in ingredients:
            needed[ing['product_id']] = needed.get(ing['product_id'], 0) + ing['amount_grams']
            factor = ing['amount_grams'] / 100.0
            total_nutrients['calories'] += ing['calories'] * factor
            total_nutrients['protein'] += ing['protein'] * factor
            total_nutrients['fat'] += ing['fat'] * factor
            total_nutrients['carbs'] += ing['carbs'] * factor

    total_nutrients = {k: round(v, 1) for k, v in total_nutrients.items()}

    fridge_items = get_user_fridge(user_id)
    fridge_dict = {item['product_id']: item['quantity'] for item in fridge_items}
    missing = {}
    for pid, amount in needed.items():
        if fridge_dict.get(pid, 0) < amount:
            missing[pid] = amount - fridge_dict.get(pid, 0)

    if missing:
        missing_names = []
        for pid, deficit in missing.items():
            prod = query_db('SELECT name FROM products WHERE id = ?', [pid], one=True)
            if prod:
                missing_names.append(f"{prod['name']} (не хватает {deficit} г)")
        return jsonify({'error': 'Недостаточно продуктов', 'missing': missing_names}), 400

    deviations = {}
    for key in ['calories', 'protein', 'fat', 'carbs']:
        deviations[key] = round(total_nutrients[key] - norms[key], 1)

    recommendations = []
    for key, diff in deviations.items():
        if diff < -10:
            recommendations.append(f"Не хватает {key}: добавьте в рацион продукты, богатые {key}.")
        elif diff > 10:
            recommendations.append(f"Избыток {key}: уменьшите порции или замените часть продуктов.")
    if not recommendations:
        recommendations = ["Отличный баланс! Продолжайте в том же духе."]

    return jsonify({
        'menu': menu,
        'needed': needed,
        'total_nutrients': total_nutrients,
        'norms': norms,
        'deviations': deviations,
        'recommendations': recommendations,
        'fridge_current': fridge_dict
    })


@app.route('/confirm_day', methods=['POST'])
def confirm_day():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    data = request.get_json()
    recipe_ids = data.get('recipes', [])
    if not recipe_ids:
        return jsonify({'error': 'Нет блюд'}), 400

    user_id = session['user_id']
    needed = {}
    total_nutrients = {'calories': 0.0, 'protein': 0.0, 'fat': 0.0, 'carbs': 0.0}
    for rid in recipe_ids:
        ingredients = get_recipe_ingredients(rid)
        for ing in ingredients:
            needed[ing['product_id']] = needed.get(ing['product_id'], 0) + ing['amount_grams']
            factor = ing['amount_grams'] / 100.0
            total_nutrients['calories'] += ing['calories'] * factor
            total_nutrients['protein'] += ing['protein'] * factor
            total_nutrients['fat'] += ing['fat'] * factor
            total_nutrients['carbs'] += ing['carbs'] * factor

    if not consume_products(user_id, needed):
        return jsonify({'error': 'Недостаточно продуктов для списания'}), 400

    total_nutrients = {k: round(v, 1) for k, v in total_nutrients.items()}
    details = json.dumps(recipe_ids)
    execute_db(
        'INSERT INTO meal_history (user_id, date, total_calories, total_protein, total_fat, total_carbs, details) VALUES (?,?,?,?,?,?,?)',
        [user_id, datetime.now().isoformat(), total_nutrients['calories'], total_nutrients['protein'],
                total_nutrients['fat'], total_nutrients['carbs'], details])
    return jsonify({'success': True, 'total': total_nutrients})

if __name__ == '__main__':
    with app.app_context():
        init_db()
        init_products_and_recipes()
    app.run(debug=True)