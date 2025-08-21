from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from flask import jsonify
import bcrypt
import config


app = Flask(__name__)
app.config.from_object(config)

mysql = MySQL(app)

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        voter_id = request.form['voter_id']
        password = request.form['password']
        mobile = request.form['mobile']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE voter_id=%s AND mobile=%s", (voter_id, mobile))
        user = cur.fetchone()
        cur.close()

        if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
            session['user'] = user
            return redirect(url_for('admin_dashboard' if user['role'] == 'admin' else 'voter_dashboard'))
        flash('Invalid login')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        voter_id = request.form['voter_id']
        mobile = request.form['mobile']
        password = request.form['password']
        address = request.form['address']
        role = request.form['role']

        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM users WHERE voter_id = %s", (voter_id,))
        existing_user = cursor.fetchone()

        if existing_user:
            flash("Voter ID already registered")
            return redirect(url_for('register'))

        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        cursor.execute("INSERT INTO users (name, voter_id, mobile, password, address, role) VALUES (%s, %s, %s, %s, %s, %s)",
                       (name, voter_id, mobile, hashed, address, role))
        mysql.connection.commit()
        cursor.close()

        flash("Registered successfully! Please log in.")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/voter_dashboard')
def voter_dashboard():
    if 'user' not in session or session['user']['role'] != 'voter':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM candidates")
    candidates = cur.fetchall()
    cur.close()
    return render_template('voter_dashboard.html', candidates=candidates, voted=session['user']['has_voted'])

@app.route('/vote/<int:candidate_id>')
def vote(candidate_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    user = session['user']
    if user['has_voted']:
        flash('You have already voted!')
        return redirect(url_for('voter_dashboard'))

    cur = mysql.connection.cursor()
    cur.execute("UPDATE candidates SET votes = votes + 1 WHERE id = %s", (candidate_id,))
    cur.execute("UPDATE users SET has_voted = TRUE WHERE id = %s", (user['id'],))
    mysql.connection.commit()
    cur.close()
    session['user']['has_voted'] = True
    flash('Vote cast successfully!')
    return redirect(url_for('voter_dashboard'))

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'user' not in session or session['user']['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM candidates")
    candidates = cur.fetchall()
    cur.close()
    return render_template('admin_dashboard.html', candidates=candidates)

@app.route('/add_candidate', methods=['GET', 'POST'])
def add_candidate():
    if 'user' not in session or session['user']['role'] != 'admin':
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO candidates (name) VALUES (%s)", (name,))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('admin_dashboard'))
    return render_template('add_candidate.html')

@app.route('/edit_candidate/<int:id>', methods=['POST'])
def edit_candidate(id):
    name = request.form['name']
    cur = mysql.connection.cursor()
    cur.execute("UPDATE candidates SET name=%s WHERE id=%s", (name, id))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/delete_candidate/<int:id>')
def delete_candidate(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM candidates WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/results')
def results():
    cur = mysql.connection.cursor()
    cur.execute("SELECT name, votes FROM candidates")
    results = cur.fetchall()
    cur.close()
    return render_template('results.html', results=results)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)

