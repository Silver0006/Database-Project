from flask import Flask, render_template, request, url_for, redirect, session
import pymysql, sys, hashlib, os, re
from pymysql.constants import CLIENT
from datetime import date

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

def current_semester():
    today = date.today()
    if today.month <= 5:
        return 'Spring', today.year
    if today.month <= 7:
        return 'Summer', today.year
    return 'Fall', today.year

def term_number(semester, year):
    order = {'Winter': 1, 'Spring': 2, 'Summer': 3, 'Fall': 4}
    return int(year) * 10 + order.get(semester.strip(), 0)

GRADE_POINTS = {'A+': 4.0, 'A': 4.0, 'A-': 3.7, 'B+': 3.3, 'B': 3.0, 'B-': 2.7, 'C+': 2.3,
                'C': 2.0, 'C-': 1.7, 'D+': 1.3, 'D': 1.0, 'D-': 0.7, 'F': 0.0}

MY_CLASSES = """
    SELECT sec.id AS section_id, c.name AS course, c.credits, sec.semester, sec.year, tak.grade,
           CONCAT(b.name, ' ', cl.room_number) AS room
    FROM takes tak
    JOIN section sec ON sec.id = tak.section_id
    JOIN course c ON c.id = sec.course_id
    JOIN classroom cl ON cl.id = sec.classroom_id
    JOIN building b ON b.id = cl.building
    WHERE tak.student_id = %s
"""

@app.route("/student")
def student():
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    semester, year = current_semester()
    cursor = conn.cursor()
    cursor.execute("call stu_read(%s);", [session["student_id"]])
    student = cursor.fetchone()
    cursor.execute(MY_CLASSES + " AND sec.semester = %s AND sec.year = %s;", [session["student_id"], semester, year])
    classes = cursor.fetchall()
    cursor.close()
    return render_template("student/home.html", student=student, classes=classes, semester=semester, year=year)


@app.route("/student/courses", methods=["GET", "POST"])
def student_courses():
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    selected = request.form.get("srt_term", "All")
    cursor = conn.cursor()
    if selected == "All":
        cursor.execute(MY_CLASSES + " ORDER BY sec.year DESC;", [session["student_id"]])
    else:
        semester, year = selected.split()
        cursor.execute(MY_CLASSES + " AND sec.semester = %s AND sec.year = %s;", [session["student_id"], semester, year])
    classes = cursor.fetchall()
    cursor.execute("""SELECT DISTINCT sec.semester, sec.year FROM takes tak
                      JOIN section sec ON sec.id = tak.section_id
                      WHERE tak.student_id = %s ORDER BY sec.year DESC;""", [session["student_id"]])
    term_list = cursor.fetchall()
    cursor.close()
    return render_template("student/courses.html", classes=classes, term_list=term_list, selected=selected)


@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    msg = ""
    stu_id = session["student_id"]
    cursor = conn.cursor()

    if request.method == "POST":
        sec_id = request.form["section_id"]
        if request.form["action"] == "drop":
            cursor.execute("call stu_drop(%s, %s);", [stu_id, sec_id])
            conn.commit()
            msg = "Class dropped!"
        else:
            # prerequisites the student hasn't passed yet
            cursor.execute("""SELECT c.name FROM prereq p
                              JOIN course c ON c.id = p.required_id
                              JOIN section sec ON sec.course_id = p.desired_id
                              WHERE sec.id = %s AND p.required_id NOT IN (
                                  SELECT s.course_id FROM takes t JOIN section s ON s.id = t.section_id
                                  WHERE t.student_id = %s AND t.grade <> 'F');""", [sec_id, stu_id])
            missing = cursor.fetchall()
            # seats left
            cursor.execute("""SELECT cl.capacity - (SELECT COUNT(*) FROM takes WHERE section_id = sec.id) AS seats
                              FROM section sec JOIN classroom cl ON cl.id = sec.classroom_id
                              WHERE sec.id = %s;""", [sec_id])
            seats = cursor.fetchone()["seats"]
            if missing:
                msg = "Missing prerequisite: " + ", ".join(m["name"] for m in missing)
            elif seats <= 0:
                msg = "That section is full!"
            else:
                try:
                    cursor.execute("call stu_enroll(%s, %s, %s);", [sec_id, stu_id, None])
                    conn.commit()
                    msg = "You are registered!"
                except pymysql.Error as e:
                    print(e)
                    conn.rollback()
                    msg = "Registration failed!"

    # sections in this semester and later
    semester, year = current_semester()
    now = year * 10 + ["Winter", "Spring", "Summer", "Fall"].index(semester) + 1
    cursor.execute("""SELECT sec.id AS section_id, c.name AS course, c.credits, sec.semester, sec.year,
                             CONCAT(b.name, ' ', cl.room_number) AS room, cl.capacity,
                             (SELECT COUNT(*) FROM takes t WHERE t.section_id = sec.id) AS enrolled,
                             (SELECT GROUP_CONCAT(CONCAT(i.first_name, ' ', i.last_name)) FROM teaches te
                                JOIN instructor i ON i.id = te.instructor_id WHERE te.section_id = sec.id) AS instructor,
                             EXISTS(SELECT 1 FROM takes t WHERE t.section_id = sec.id AND t.student_id = %s) AS mine
                      FROM section sec
                      JOIN course c ON c.id = sec.course_id
                      JOIN classroom cl ON cl.id = sec.classroom_id
                      JOIN building b ON b.id = cl.building
                      WHERE sec.year * 10 + FIELD(sec.semester, 'Winter', 'Spring', 'Summer', 'Fall') >= %s
                      ORDER BY sec.year, c.name;""", [stu_id, now])
    sections = cursor.fetchall()
    cursor.close()
    return render_template("student/register.html", sections=sections, msg=msg)


@app.route("/student/grades")
def student_grades():
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    cursor = conn.cursor()
    cursor.execute(MY_CLASSES + " AND tak.grade IS NOT NULL ORDER BY sec.year DESC;", [session["student_id"]])
    grades = cursor.fetchall()
    cursor.close()
    # GPA = sum(grade points x credits) / sum(credits)
    points = sum(GRADE_POINTS.get(g["grade"], 0) * float(g["credits"]) for g in grades)
    credits = sum(float(g["credits"]) for g in grades)
    gpa = round(points / credits, 2) if credits else None
    return render_template("student/grades.html", grades=grades, gpa=gpa)


@app.route("/student/section/<int:id>")
def student_section(id):
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    cursor = conn.cursor()
    cursor.execute("""SELECT sec.id AS section_id, c.name AS course, c.credits, sec.semester, sec.year,
                             d.name AS dept_name, CONCAT(b.name, ' ', cl.room_number) AS room, cl.capacity,
                             (SELECT COUNT(*) FROM takes t WHERE t.section_id = sec.id) AS enrolled,
                             (SELECT GROUP_CONCAT(CONCAT(i.first_name, ' ', i.last_name)) FROM teaches te
                                JOIN instructor i ON i.id = te.instructor_id WHERE te.section_id = sec.id) AS instructor,
                             (SELECT GROUP_CONCAT(pc.name) FROM prereq p
                                JOIN course pc ON pc.id = p.required_id WHERE p.desired_id = c.id) AS prereqs
                      FROM section sec
                      JOIN course c ON c.id = sec.course_id
                      JOIN department d ON d.id = c.dept
                      JOIN classroom cl ON cl.id = sec.classroom_id
                      JOIN building b ON b.id = cl.building
                      WHERE sec.id = %s;""", [id])
    section = cursor.fetchone()
    cursor.execute("""SELECT ts.date, ts.start_time, ts.end_time FROM scheduled sc
                      JOIN time_slot ts ON ts.id = sc.time_id
                      WHERE sc.section_id = %s;""", [id])
    times = cursor.fetchall()
    cursor.close()
    if not section:
        return redirect(url_for("student"))
    return render_template("student/section.html", section=section, times=times)


@app.route("/student/advisor")
def student_advisor():
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    cursor = conn.cursor()
    cursor.execute("""SELECT i.id, i.first_name, i.last_name, d.name AS dept_name, a.email FROM advisors ad
                      JOIN instructor i ON i.id = ad.instructor_id
                      JOIN department d ON d.id = i.dept
                      LEFT JOIN account a ON a.instructor_id = i.id
                      WHERE ad.student_id = %s;""", [session["student_id"]])
    advisors = cursor.fetchall()
    cursor.close()
    return render_template("student/advisor.html", advisors=advisors)


@app.route("/student/info", methods=["GET", "POST"])
def student_info():
    if "loggedin" not in session or session["role"] != "student":
        return redirect(url_for("login"))
    msg = ""
    cursor = conn.cursor()
    cursor.execute("call stu_read(%s);", [session["student_id"]])
    student = cursor.fetchone()

    if request.method == "POST":
        first_name = request.form["first_name"].strip()
        last_name = request.form["last_name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            msg = "Invalid email address!"
        else:
            try:
                cursor.execute("call stu_update(%s, %s, %s, %s);",
                               [session["student_id"], first_name, last_name, student["dept"]])
                cursor.execute("UPDATE account SET email = %s WHERE id = %s;", [email, session["account_id"]])
                if password:
                    # same hashing as signup/login
                    salt = os.urandom(16)
                    hashed_password = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 600_000)
                    storable = salt.hex() + ":" + hashed_password.hex()
                    cursor.execute("UPDATE account SET password = %s WHERE id = %s;", [storable, session["account_id"]])
                conn.commit()
                session["email"] = email
                msg = "Your information was updated!"
            except pymysql.Error as e:
                print(e)
                conn.rollback()
                msg = "Update failed! (that email may already be used)"
        cursor.execute("call stu_read(%s);", [session["student_id"]])
        student = cursor.fetchone()
    cursor.close()
    return render_template("student/info.html", student=student, email=session["email"], msg=msg)

def teaches(sec_id):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM teaches WHERE instructor_id = %s AND section_id = %s;",
                   [session["instructor_id"], sec_id])
    found = cursor.fetchone()
    cursor.close()
    return found is not None


@app.route("/teacher", methods=["GET", "POST"])
def teacher():
    if "loggedin" not in session or session["role"] != "instructor":
        return redirect(url_for("login"))
    semester, year = current_semester()
    selected = request.form.get("srt_term", f"{semester} {year}")
    cursor = conn.cursor()
    cursor.execute("call ins_read(%s);", [session["instructor_id"]])
    instructor = cursor.fetchone()
    sql = """SELECT sec.id AS section_id, c.name AS course, c.credits, sec.semester, sec.year,
                    CONCAT(b.name, ' ', cl.room_number) AS room,
                    (SELECT COUNT(*) FROM takes t WHERE t.section_id = sec.id) AS enrolled
             FROM teaches te
             JOIN section sec ON sec.id = te.section_id
             JOIN course c ON c.id = sec.course_id
             JOIN classroom cl ON cl.id = sec.classroom_id
             JOIN building b ON b.id = cl.building
             WHERE te.instructor_id = %s"""
    if selected == "All":
        cursor.execute(sql + " ORDER BY sec.year DESC;", [session["instructor_id"]])
    else:
        term_semester, term_year = selected.split()
        cursor.execute(sql + " AND sec.semester = %s AND sec.year = %s;", [session["instructor_id"], term_semester, term_year])
    sections = cursor.fetchall()
    cursor.execute("""SELECT DISTINCT sec.semester, sec.year FROM teaches te
                      JOIN section sec ON sec.id = te.section_id
                      WHERE te.instructor_id = %s ORDER BY sec.year DESC;""", [session["instructor_id"]])
    term_list = cursor.fetchall()
    cursor.close()
    return render_template("teacher/home.html", instructor=instructor, sections=sections,
                           term_list=term_list, selected=selected)


@app.route("/teacher/section/<int:id>", methods=["GET", "POST"])
def teacher_section(id):
    if "loggedin" not in session or session["role"] != "instructor":
        return redirect(url_for("login"))
    if not teaches(id):
        return redirect(url_for("teacher"))
    msg = ""
    cursor = conn.cursor()

    if request.method == "POST":
        student_id = request.form["student_id"]
        if request.form["action"] == "remove":
            # using stored procedures
            cursor.execute("call stu_drop(%s, %s);", [student_id, id])
            conn.commit()
            msg = "Student removed from the section!"
        else:
            grade = request.form["grade"]
            if grade not in GRADE_POINTS:
                msg = "Please pick a grade!"
            else:
                # using stored procedures
                cursor.execute("call stu_updateGrade(%s, %s, %s);", [student_id, id, grade])
                conn.commit()
                msg = "Grade saved!"

    cursor.execute("""SELECT sec.id AS section_id, c.name AS course, sec.semester, sec.year,
                             CONCAT(b.name, ' ', cl.room_number) AS room
                      FROM section sec
                      JOIN course c ON c.id = sec.course_id
                      JOIN classroom cl ON cl.id = sec.classroom_id
                      JOIN building b ON b.id = cl.building
                      WHERE sec.id = %s;""", [id])
    section = cursor.fetchone()
    cursor.execute("""SELECT stu.id, stu.first_name, stu.last_name, tak.grade FROM takes tak
                      JOIN student stu ON stu.id = tak.student_id
                      WHERE tak.section_id = %s ORDER BY stu.last_name;""", [id])
    roster = cursor.fetchall()
    cursor.close()
    return render_template("teacher/section.html", section=section, roster=roster,
                           grades=list(GRADE_POINTS), msg=msg)


@app.route("/teacher/advisees", methods=["GET", "POST"])
def teacher_advisees():
    if "loggedin" not in session or session["role"] != "instructor":
        return redirect(url_for("login"))
    msg = ""
    cursor = conn.cursor()

    if request.method == "POST":
        student_id = request.form["student_id"]
        try:
            if request.form["action"] == "add":
                cursor.execute("INSERT INTO advisors (instructor_id, student_id) VALUES (%s, %s);",
                               [session["instructor_id"], student_id])
                msg = "Advisee added!"
            else:
                cursor.execute("DELETE FROM advisors WHERE instructor_id = %s AND student_id = %s;",
                               [session["instructor_id"], student_id])
                msg = "Advisee removed!"
            conn.commit()
        except pymysql.Error as e:
            print(e)
            conn.rollback()
            msg = "That didn't work! (you may already advise that student)"

    cursor.execute("""SELECT stu.id, stu.first_name, stu.last_name, d.name AS dept_name FROM advisors ad
                      JOIN student stu ON stu.id = ad.student_id
                      JOIN department d ON d.id = stu.dept
                      WHERE ad.instructor_id = %s ORDER BY stu.last_name;""", [session["instructor_id"]])
    advisees = cursor.fetchall()
    cursor.execute("SELECT id, first_name, last_name FROM student ORDER BY last_name;")
    students = cursor.fetchall()
    cursor.close()
    return render_template("teacher/advisees.html", advisees=advisees, students=students, msg=msg)

@app.route("/teacher/prereqs", methods=["GET", "POST"])
def teacher_prereqs():
    if "loggedin" not in session or session["role"] != "instructor":
        return redirect(url_for("login"))
    msg = ""
    cursor = conn.cursor()
    cursor.execute("call ins_read(%s);", [session["instructor_id"]])
    instructor = cursor.fetchone()

    if request.method == "POST":
        course_id = request.form["course_id"]
        required_id = request.form["required_id"]
        try:
            if request.form["action"] == "add":
                cursor.execute("INSERT INTO prereq (required_id, desired_id) VALUES (%s, %s);", [required_id, course_id])
                msg = "Prerequisite added!"
            else:
                cursor.execute("DELETE FROM prereq WHERE required_id = %s AND desired_id = %s;", [required_id, course_id])
                msg = "Prerequisite removed!"
            conn.commit()
        except pymysql.Error as e:
            print(e)
            conn.rollback()
            msg = "That didn't work! (a course can't require itself or the same course twice)"

    cursor.execute("""SELECT p.desired_id AS course_id, c.name AS course, p.required_id, r.name AS required
                      FROM prereq p
                      JOIN course c ON c.id = p.desired_id
                      JOIN course r ON r.id = p.required_id
                      WHERE c.dept = %s ORDER BY c.name;""", [instructor["dept"]])
    prereqs = cursor.fetchall()
    cursor.execute("SELECT id, name FROM course WHERE dept = %s ORDER BY name;", [instructor["dept"]])
    my_courses = cursor.fetchall()
    cursor.execute("SELECT id, name FROM course ORDER BY name;")
    all_courses = cursor.fetchall()
    cursor.close()
    return render_template("teacher/prereqs.html", prereqs=prereqs, my_courses=my_courses,
                           all_courses=all_courses, msg=msg)


@app.route("/teacher/info", methods=["GET", "POST"])
def teacher_info():
    if "loggedin" not in session or session["role"] != "instructor":
        return redirect(url_for("login"))
    msg = ""
    cursor = conn.cursor()
    cursor.execute("call ins_read(%s);", [session["instructor_id"]])
    instructor = cursor.fetchone()

    if request.method == "POST":
        first_name = request.form["first_name"].strip()
        last_name = request.form["last_name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            msg = "Invalid email address!"
        else:
            try:
                cursor.execute("call ins_update(%s, %s, %s, %s, %s);",
                               [session["instructor_id"], first_name, last_name, instructor["dept"], instructor["salary"]])
                cursor.execute("UPDATE account SET email = %s WHERE id = %s;", [email, session["account_id"]])
                if password:
                    salt = os.urandom(16)
                    hashed_password = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 600_000)
                    storable = salt.hex() + ":" + hashed_password.hex()
                    cursor.execute("UPDATE account SET password = %s WHERE id = %s;", [storable, session["account_id"]])
                conn.commit()
                session["email"] = email
                msg = "Your information was updated!"
            except pymysql.Error as e:
                print(e)
                conn.rollback()
                msg = "Update failed! (that email may already be used)"
        cursor.execute("call ins_read(%s);", [session["instructor_id"]])
        instructor = cursor.fetchone()
    cursor.close()
    return render_template("teacher/info.html", instructor=instructor, email=session["email"], msg=msg)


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

