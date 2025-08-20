from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
import hashlib
import MySQLdb.cursors
from MySQLdb.cursors import DictCursor


app = Flask(__name__)
app.secret_key = 'shirisha5377'

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'shirisha_1804'
app.config['MYSQL_DB'] = 'pythonlogin'

mysql = MySQL(app)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

@app.route('/')
def index():
    if session.get('student_logged_in') or session.get('company_loggedin'):
        return redirect(url_for('home'))
    return render_template('index.html')

@app.route('/home', methods=['GET', 'POST'])
def home():
    if session.get('student_logged_in') and session.get('user_type') == 'student':
        recommendations = []

        # Fetch student's username
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT username FROM accounts WHERE email = %s", (session['student_email'],))
        student_data = cursor.fetchone()
        cursor.close()

        if student_data:
            session['student_username'] = student_data['username']

        # Fetch IT internships
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('''
            SELECT i.*, c.username AS company_name
            FROM internships i
            JOIN companies c ON i.company_email = c.email
            WHERE i.category = 'IT'
        ''')
        it_internships = cursor.fetchall()

        # Fetch Non-IT internships
        cursor.execute('''
            SELECT i.*, c.username AS company_name
            FROM internships i
            JOIN companies c ON i.company_email = c.email
            WHERE i.category = 'Non-IT'
        ''')
        nonit_internships = cursor.fetchall()

        # Fetch all internships (for recommendations)
        cursor.execute('''
            SELECT i.*, c.username AS company_name
            FROM internships i
            JOIN companies c ON i.company_email = c.email
        ''')
        all_internships = cursor.fetchall()
        cursor.close()

        # Process recommendations (optional search form)
        if request.method == 'POST':
            skills = request.form['skills'].lower()
            interests = request.form['interested'].lower()

            for i in all_internships:
                match_data = f"{i['title']} {i['description']} {i['location']}".lower()
                if any(keyword.strip() in match_data for keyword in skills.split(',')) or \
                   any(keyword.strip() in match_data for keyword in interests.split(',')):
                    recommendations.append(i)

        return render_template('home.html', user=session,
                               recommendations=recommendations,
                               it_internships=it_internships,
                               nonit_internships=nonit_internships)

    return redirect(url_for('student_login'))


# Student login
@app.route('/student_login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        hashed_password = hash_password(password)  # use your hash_password func for consistency

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM accounts WHERE email = %s AND password = %s", (email, hashed_password))
        account = cursor.fetchone()
        cursor.close()

        if account:
            session['student_logged_in'] = True
            session['student_email'] = account['email']
            session['student_username'] = account['username']
            session['user_type'] = 'student'   # add this!
            return redirect(url_for('home'))
        else:
            error = 'Invalid email or password.'
            return render_template('student_login.html', error=error)

    return render_template('student_login.html')

# Company login
@app.route('/company_login', methods=['GET', 'POST'])
def company_login():
    msg = ''
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        hashed_password = hash_password(password)  # hash the input password

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM companies WHERE email = %s', (email,))
        account = cursor.fetchone()

        if account and hashed_password == account['password']:
            session['company_loggedin'] = True
            session['company_email'] = account['email']
            session['company_username'] = account['username']
            return redirect(url_for('company_dashboard'))
        else:
            msg = 'Incorrect email/password!'

    return render_template('company_login.html', msg=msg)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# Register routes (student and company)
@app.route('/student_register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        username = request.form['username']  # changed from 'name' to 'username'
        email = request.form['email']
        password = request.form['password']
        hashed_password = hash_password(password)  # Hash password here
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('INSERT INTO accounts (username, email, password) VALUES (%s, %s, %s)', (username, email, hashed_password))
        mysql.connection.commit()
        return redirect(url_for('student_login'))
    return render_template('student_register.html')

@app.route('/company_register', methods=['GET', 'POST'])
def company_register():
    msg = ''
    if request.method == 'POST':
        print("Form keys received:", request.form.keys())
        print("Form data received:", request.form)

        try:
            username = request.form['username']
            email = request.form['email']
            password = request.form['password']

            # hash the password
            hashed_password = hash_password(password)

            cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
            cursor.execute('SELECT * FROM companies WHERE email = %s', (email,))
            account = cursor.fetchone()

            if account:
                msg = 'Account already exists!'
            else:
                cursor.execute('INSERT INTO companies (username, email, password) VALUES (%s, %s, %s)', 
                               (username, email, hashed_password))
                mysql.connection.commit()
                msg = 'You have successfully registered!'
                return redirect(url_for('company_login'))

        except Exception as e:
            print("Error in company_register POST:", e)
            msg = 'Registration failed. Please check your input and try again.'

    return render_template('company_register.html', msg=msg)

@app.route('/company_dashboard')
def company_dashboard():
    if 'company_loggedin' not in session:
        return redirect(url_for('company_login'))

    company_email = session['company_email']

    cursor = mysql.connection.cursor(DictCursor)  # <-- Use DictCursor here

    cursor.execute("""
        SELECT id, title, location, duration, description
        FROM internships
        WHERE company_email = %s
    """, (company_email,))
    internships = cursor.fetchall()

    cursor.execute("""
          SELECT applications.id, internships.id AS internship_id, internships.title, applications.name, applications.email, applications.applied_at
          FROM applications
          JOIN internships ON applications.internship_id = internships.id
          WHERE internships.company_email = %s
          ORDER BY applications.applied_at DESC
     """, (company_email,))
    applications = cursor.fetchall()

    application_counts = {}
    for app in applications:
        internship_id = app['internship_id']
        application_counts[internship_id] = application_counts.get(internship_id, 0) + 1

    return render_template('company_dashboard.html',
                           internships=internships,
                           applications=applications,
                           application_counts=application_counts)
# Post new internship
@app.route('/post_internship', methods=['GET', 'POST'])
def post_internship():
    if 'company_email' not in session:
        return redirect(url_for('company_login'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        location = request.form['location']
        duration = request.form['duration']
        company_email = session['company_email']

        full_text = (title + " " + description).lower()

        # IT keywords
        it_keywords = [
            'developer', 'software', 'web', 'data', 'tech', 'it',
            'programmer', 'engineer', 'ai', 'ml', 'cloud', 'python',
            'java', 'android', 'ios', 'sql', 'c++', 'fullstack',
            'frontend', 'backend', 'cybersecurity', 'devops', 'testing'
        ]

        # Non-IT keywords
        non_it_keywords = [
            'marketing', 'sales', 'finance', 'hr', 'human resources', 'business',
            'management', 'operations', 'content', 'writing', 'journalism',
            'design', 'graphic', 'fashion', 'psychology', 'law', 'education',
            'teaching', 'recruitment', 'advertising', 'economics', 'sociology'
        ]

        # Detect category
        if any(word in full_text for word in it_keywords):
            category = 'IT'
        elif any(word in full_text for word in non_it_keywords):
            category = 'Non-IT'
        else:
            category = 'Non-IT'  # Default fallback if no keyword matches

        # Insert into DB
        cursor = mysql.connection.cursor()
        cursor.execute(
            "INSERT INTO internships (title, description, location, duration, company_email, category) VALUES (%s, %s, %s, %s, %s, %s)",
            (title, description, location, duration, company_email, category)
        )
        mysql.connection.commit()
        cursor.close()

        return redirect(url_for('company_dashboard'))

    return render_template('post_internship.html')


@app.route('/update_internship/<int:id>', methods=['GET', 'POST'])
def update_internship(id):
    if 'company_email' not in session:
        return redirect(url_for('company_login'))

    company_email = session['company_email']
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute("SELECT * FROM internships WHERE id = %s AND company_email = %s", (id, company_email))
    internship = cursor.fetchone()

    if not internship:
        cursor.close()
        flash('Internship not found or unauthorized.')
        return redirect(url_for('company_dashboard'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        location = request.form['location']
        duration = request.form['duration']

        cursor.execute("""
            UPDATE internships
            SET title=%s, description=%s, location=%s, duration=%s
            WHERE id=%s AND company_email=%s
        """, (title, description, location, duration, id, company_email))
        mysql.connection.commit()
        cursor.close()

        flash('Internship updated successfully.')
        return redirect(url_for('company_dashboard'))

    cursor.close()
    return render_template('update_internship.html', internship=internship)

@app.route('/delete_internship/<int:id>', methods=['POST'])
def delete_internship(id):
    if 'company_email' not in session:
        return redirect(url_for('company_login'))

    company_email = session['company_email']
    cursor = mysql.connection.cursor()

    cursor.execute("DELETE FROM internships WHERE id=%s AND company_email=%s", (id, company_email))
    mysql.connection.commit()
    cursor.close()

    flash('Internship deleted successfully.')
    return redirect(url_for('company_dashboard'))
@app.route('/internship/<int:internship_id>/apply', methods=['GET', 'POST'])
def apply_internship(internship_id):
    if 'student_email' not in session:
        return redirect(url_for('student_login'))

    message = None

    if request.method == 'POST':
        name = request.form['name']
        roll_no = request.form['college_roll_no']
        college = request.form['college_name']
        email = request.form['email']
        student_email = session['student_email']

        cursor = mysql.connection.cursor()
        cursor.execute('''
            INSERT INTO applications (internship_id, student_email, name, college_roll_no, college_name, email)
            VALUES (%s, %s, %s, %s, %s, %s)
        ''', (internship_id, student_email, name, roll_no, college, email))
        mysql.connection.commit()
        cursor.close()

        message = 'Applied successfully!'

    return render_template('apply_internship.html', message=message)

@app.route('/internship/<int:internship_id>')
def view_internship_details(internship_id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT i.*, c.username AS company_name FROM internships i LEFT JOIN companies c ON i.company_email = c.email WHERE i.id = %s", (internship_id,))
    internship = cursor.fetchone()
    cursor.close()

    if not internship:
        return "Internship not found", 404

    return render_template('internship_details.html', internship=internship)
@app.route('/applications/<int:internship_id>')
def view_applications(internship_id):
    if 'company_loggedin' not in session:
        return redirect(url_for('company_login'))

    cursor = mysql.connection.cursor(DictCursor)
    # Get internship title
    cursor.execute("SELECT title FROM internships WHERE id = %s", (internship_id,))
    internship = cursor.fetchone()
    if not internship:
        flash("Internship not found.")
        return redirect(url_for('company_dashboard'))

    title = internship['title']

    # Get applications
    cursor.execute("""
        SELECT name, email, college_roll_no, college_name, applied_at
        FROM applications
        WHERE internship_id = %s
        ORDER BY applied_at DESC
    """, (internship_id,))
    applications = cursor.fetchall()
    cursor.close()

    return render_template("applications.html", title=title, applications=applications)
@app.route('/search')
def search():
    query = request.args.get('query', '').lower()
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('''
        SELECT i.*, c.username AS company_name
        FROM internships i
        JOIN companies c ON i.company_email = c.email
        WHERE LOWER(i.title) LIKE %s
           OR LOWER(i.description) LIKE %s
           OR LOWER(i.location) LIKE %s
    ''', (f'%{query}%', f'%{query}%', f'%{query}%'))

    results = cursor.fetchall()
    cursor.close()

    return render_template('search_results.html', query=query, results=results)

@app.before_request
def log_request_info():
    if request.path == '/login.html':
        print(f"Request for /login.html from referrer: {request.referrer}")

if __name__ == '__main__':
    app.run(debug=True)






    
