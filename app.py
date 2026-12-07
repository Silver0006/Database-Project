from flask import Flask, render_template, request, url_for, redirect, session
import pymysql, sys, hashlib, os
from pymysql.constants import CLIENT

app = Flask(__name__)
app.debug = True

def get_connection():
    global conn
    try:
        conn = pymysql.connect(
            user="root",
            password="example",
            host="127.0.0.1",
            port=3306,
            #database="ksu",
            client_flag=CLIENT.MULTI_STATEMENTS,
            cursorclass=pymysql.cursors.DictCursor
        )
    except pymysql.Error as e:
        print(f"Error connecting to MariaDB Platform: {e}")
        sys.exit(1)
    global cur 
    cur = conn.cursor()
    return cur

def database_init():
    global cur
    schema_file = open("schema.sql", "r")
    cur.execute("CREATE DATABASE IF NOT EXISTS ksu;")
    cur.execute("USE ksu;")
    cur.execute(schema_file.read())
    schema_file.close()

get_connection()
database_init()
app.secret_key = os.urandom(32) # This is fine for tests

HOME_PAGE = {'admin': 'adm', 'instructor': 'teacher', 'student': 'student'}

def logged_in_as(*roles):
    return session.get("loggedin") and session.get("role") in roles

# Show summary of database
@app.route('/')
def index():

    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get("loggedin"):
        return redirect(url_for(HOME_PAGE[session['role']]))
    msg = ""
    if request.method == 'POST':
        password = request.form['password'].strip()
        cur.execute("SELECT * FROM account WHERE email = %s;",
                    (request.form['email'].strip(),))
        account = cur.fetchone()
        
        if account:
            salt, hash = account['password'].split(':')
            testHash = hashlib.pbkdf2_hmac("sha512", password.encode(), bytes.fromhex(salt), 600_000)
            if bytes.fromhex(hash) == testHash:
                session.clear()
                session['loggedin'] = True
                session['account_id'] = account['id']
                session['email'] = account['email']
                session['instructor_id'] = account['instructor_id']
                session['student_id'] = account['student_id']
                if account['flags'] == 1:                 # flags = 1 -> administrator
                    session['role'] = 'admin'
                elif account['instructor_id']:
                    session['role'] = 'instructor'
                else:
                    session['role'] = 'student'
                return redirect(url_for(HOME_PAGE[session['role']]))
        msg = "Incorrect email or password"
    return render_template('login.html', msg=msg)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    cur.execute("SELECT DISTINCT name FROM department")
    dept_list = cur.fetchall()
    # Special checks
    cur.execute("SELECT * FROM account WHERE flags & 1 != 0;")
    admin_yet: bool = cur.fetchone() 

    # Handle signup request
    if request.method == 'POST':
        valid: bool = True
        status = []
        email = request.form.get('email')
        password = request.form.get('password')
        

        # Validity checks
        if email is None:
            status.append("No email was entered") 
            valid = False
        else:
            email = email.strip()
        if password is None:
            status.append("No password was entered") 
            valid = False
        else:
            password = password.strip()
        cur.execute("SELECT * FROM account WHERE email = %s;", (email,))
        match = cur.fetchone()
        if match:
            status.append("This email is already in use. Try another")
            valid = False
        

        if admin_yet:
            if dept_list is None:
                status.append("No departments exist. Please contact admin") 
                valid = False


        if valid:
            try:
                salt = os.urandom(16)
                hashed_password = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 600_000)
                storable = salt.hex() + ":" + hashed_password.hex()
                admin = 0 if admin_yet else 1
                cur.execute("INSERT INTO account (email, password, flags) VALUES (%s, %s, %s);",
                            (email, storable, admin))
                status.append("User added succesfully")
            except Exception as e:
                conn.rollback()
                status.append(f"Signup failed {e}")
            else:
                conn.commit()
        return render_template('signup.html', status=status, dept_list=dept_list, admin_yet=admin_yet)
    return render_template('signup.html', dept_list=dept_list, admin_yet=admin_yet)

@app.route('/admin')
def adm():
    if not logged_in_as('admin'):
        return redirect(url_for('login'))
    return render_template('admin/admin_home.html')


@app.route('/student')
def student():
    if not logged_in_as('student'):
        return redirect(url_for('login'))
    return redirect(url_for('schedule_id', id=session['student_id']))

@app.route('/teacher')
def teacher():
    if not logged_in_as('instructor'):
        return redirect(url_for('login'))
    cur.execute("call ins_readClasses(%s);", (session['instructor_id'],))
    classes = cur.fetchall()
    return render_template('teacher.html', classes=classes)


# This adds a student
@app.route('/enroll', methods=['GET', 'POST'])
def enroll():
    cur.execute("SELECT DISTINCT name FROM department")
    dept_list = cur.fetchall()
    if request.method == 'POST':
        stu_id = request.form.get('stu_id').strip()
        stu_name = request.form.get('stu_name').strip()
        stu_dept = request.form.get('stu_dept')
        stu_credit = request.form.get('stu_credit', None)
        print(stu_id, stu_name, stu_dept, stu_credit)
        if stu_credit is None or not stu_credit.isnumeric():
            stu_credit = 0
        try:
            cur.execute("INSERT INTO student VALUES (%s, %s, %s, %s)", (stu_id, stu_name, stu_dept, stu_credit))
        except pymysql.Error:
            conn.rollback()
            return render_template('enroll.html', list = dept_list, status_msg = "Invalid database entry")
        else:
            conn.commit()
            return render_template('enroll.html', list = dept_list, status_msg = f"Student {stu_name} added to the database")

    return render_template('enroll.html', list = dept_list)

# This can schedule a student to a class
@app.route('/schedule/<int:id>', methods=['GET', 'POST'])
def schedule_id(id):
    if id is None:
        return render_template('schedule.html')
    else:
        cur.execute("""
                    SELECT DISTINCT stu.ID, stu.name, tak.course_id, tak.semester, tak.year FROM student stu
                    JOIN takes tak ON stu.ID = tak.ID
                    WHERE stu.ID = %s;
                    """, id)
        year_list = cur.fetchall()
        srt_year = request.form.get('srt_year', 'All')
        if srt_year == "All":
            cur.execute("""
                        SELECT DISTINCT stu.ID, stu.name, tak.course_id, tak.semester, tak.year FROM student stu
                        JOIN takes tak ON stu.ID = tak.ID
                        WHERE stu.ID = %s;
                        """, id)
        else:
            cur.execute("""
                        SELECT DISTINCT stu.ID, stu.name, tak.course_id, tak.semester, tak.year FROM student stu
                        JOIN takes tak ON stu.ID = tak.ID
                        WHERE stu.ID = %s AND tak.year = %s;
                        """, (id, srt_year))
        id_list = cur.fetchall()
        return render_template('schedule.html', id_list = id_list, year_list = year_list, selected=srt_year)

@app.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        query = request.form.get('name_or_id', '').strip()
        if query.isdigit():
            return redirect(url_for('search_id', id=int(query)))
        elif query:
            return redirect(url_for('search_name', id=query))
    return render_template('search.html')

# Search by partial name/id match
# Display ID, Name< dept, total credits
@app.route('/search/<int:id>')
def search_id(id):
    if id is None:
        return render_template('list.html')
    else:
        cur.execute("SELECT DISTINCT ID, name, dept_name, tot_cred FROM student WHERE ID LIKE %s;", f"%{id}%")
        id_list = cur.fetchall()
        return render_template('list.html', list = id_list)

@app.route('/search/<string:id>')
def search_name(id):
    if id is None: 
        return render_template('list.html')
    else:
        cur.execute("SELECT DISTINCT ID, name, dept_name, tot_cred FROM student WHERE name LIKE %s;", f"%{id}%")
        name_list = cur.fetchall()
        print(name_list)

        return render_template('list.html', list = name_list)



if __name__ == '__main__':  


    app.run(port=5000)

#to run with refresh as files are updated, use the --debug flag
#> flask --debug run

