from flask import Flask, render_template, session, jsonify

app = Flask(__name__)
app.secret_key = 'super_secret_clicker_key'


def get_upgrade_stats(level):
    """
    Расчет характеристик апгрейда по геометрической прогрессии.
    Шаг силы клика: 5, 10, 20, 40, 80, 160... (умножаем на 2 каждый уровень, начиная с 5)
    Цена: ровно в 10 раз больше, чем даваемая сила клика.
    """
    if level == 0:
        power_gain = 5
    else:
        power_gain = 5 * (2 ** level)

    cost = power_gain * 10
    return power_gain, cost


def init_session():
    if 'clicks' not in session:
        session['clicks'] = 0
    if 'high_score' not in session:
        session['high_score'] = 0
    if 'click_power' not in session:
        session['click_power'] = 1
    if 'upgrade_level' not in session:
        session['upgrade_level'] = 0


@app.route('/')
def index():
    init_session()
    power_gain, upgrade_cost = get_upgrade_stats(session['upgrade_level'])
    return render_template('index1.html',
                           clicks=session['clicks'],
                           high_score=session['high_score'],
                           click_power=session['click_power'],
                           power_gain=power_gain,
                           upgrade_cost=upgrade_cost)


@app.route('/click', methods=['POST'])
def click():
    init_session()
    session['clicks'] += session['click_power']

    if session['clicks'] > session['high_score']:
        session['high_score'] = session['clicks']

    session.modified = True
    return jsonify(clicks=session['clicks'], high_score=session['high_score'])


@app.route('/upgrade', methods=['POST'])
def upgrade():
    init_session()
    power_gain, upgrade_cost = get_upgrade_stats(session['upgrade_level'])

    if session['clicks'] >= upgrade_cost:
        session['clicks'] -= upgrade_cost
        session['click_power'] += power_gain
        session['upgrade_level'] += 1

        # Считаем параметры для СЛЕДУЮЩЕГО улучшения
        next_power_gain, next_upgrade_cost = get_upgrade_stats(session['upgrade_level'])
        session.modified = True

        return jsonify({
            'success': True,
            'clicks': session['clicks'],
            'click_power': session['click_power'],
            'next_power_gain': next_power_gain,
            'next_upgrade_cost': next_upgrade_cost
        })

    return jsonify({'success': False, 'message': 'Недостаточно кликов для покупки!'})


@app.route('/reset', methods=['POST'])
def reset():
    init_session()
    session['clicks'] = 0
    session['click_power'] = 1
    session['upgrade_level'] = 0
    session.modified = True

    next_power_gain, next_upgrade_cost = get_upgrade_stats(0)
    return jsonify({
        'clicks': 0,
        'high_score': session['high_score'],
        'click_power': 1,
        'next_power_gain': next_power_gain,
        'next_upgrade_cost': next_upgrade_cost
    })


if __name__ == '__main__':
    app.run(debug=True)
