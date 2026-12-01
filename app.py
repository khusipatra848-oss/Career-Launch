import os
from flask import Flask, render_template, request, redirect, session
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from db_config import db_config

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "development-only-key")


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form["full_name"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]
        qualification = request.form["qualification"]

        hashed_password = generate_password_hash(password)

        try:
            connection = mysql.connector.connect(**db_config)
            cursor = connection.cursor()

            query = """
            INSERT INTO users
            (full_name, email, password, phone, qualification)
            VALUES (%s, %s, %s, %s, %s)
            """

            values = (
                full_name,
                email,
                hashed_password,
                phone,
                qualification
            )

            cursor.execute(query, values)
            connection.commit()

            cursor.close()
            connection.close()

            return "Registration Successful! Welcome to CareerLaunch."

        except mysql.connector.Error as error:
            return f"Registration Failed: {error}"

    return render_template("register.html")
# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        try:
            connection = mysql.connector.connect(**db_config)
            cursor = connection.cursor(dictionary=True)

            query = "SELECT * FROM users WHERE email = %s"
            cursor.execute(query, (email,))

            user = cursor.fetchone()

            cursor.close()
            connection.close()

            if user and check_password_hash(user["password"], password):

                session["user_id"] = user["id"]
                session["user_name"] = user["full_name"]
                session["role"] = user["role"]

                return redirect("/dashboard")

            else:
                return "Invalid Email or Password."

        except mysql.connector.Error as error:
            return f"Login Failed: {error}"

    return render_template("login.html")

# DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    return render_template(
        "dashboard.html",
        name=session["user_name"]
    )
# ADMIN DASHBOARD
@app.route("/admin")
def admin_dashboard():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access Denied! Admin Only."

    return render_template("admin.html")
# ADMIN APPLICATIONS
@app.route("/admin/applications")
def admin_applications():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access Denied! Admin Only."

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor(dictionary=True)

        query = """
        SELECT
            applications.job_title,
            applications.company,
            applications.application_date,
            applications.status,
            users.full_name,
            users.email
        FROM applications
        JOIN users
        ON applications.user_id = users.id
        ORDER BY applications.application_date DESC
        """

        cursor.execute(query)
        applications = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template(
            "admin_applications.html",
            applications=applications
        )

    except mysql.connector.Error as error:
        return f"Admin Applications Error: {error}"

    
# ADMIN USER MANAGEMENT
@app.route("/admin/users")
def admin_users():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access Denied! Admin Only."

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor(dictionary=True)

        query = """
        SELECT id, full_name, email, phone, qualification, role
        FROM users
        ORDER BY id DESC
        """

        cursor.execute(query)
        users = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template("admin_users.html", users=users)

    except mysql.connector.Error as error:
        return f"Admin Users Error: {error}"
# ADD NEW JOB
@app.route("/admin/add-job", methods=["GET", "POST"])
def add_job():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access Denied! Admin Only."

    if request.method == "POST":

        job_title = request.form.get("job_title")
        company = request.form.get("company")
        location = request.form.get("location")
        salary = request.form.get("salary")
        job_type = request.form.get("job_type")
        description = request.form.get("description")

        try:
            connection = mysql.connector.connect(**db_config)
            cursor = connection.cursor()

            query = """
            INSERT INTO jobs
            (job_title, company, location, salary, job_type, description)
            VALUES (%s, %s, %s, %s, %s, %s)
            """

            values = (
                job_title, company, location,
                salary, job_type, description
            )

            cursor.execute(query, values)
            connection.commit()

            cursor.close()
            connection.close()

            return "Job Added Successfully!"

        except mysql.connector.Error as error:
            return f"Add Job Error: {error}"

    return render_template("add_job.html")
# MY PROFILE
@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect("/login")

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor(dictionary=True)

        query = """
        SELECT full_name, email, phone, qualification
        FROM users
        WHERE id = %s
        """

        cursor.execute(query, (session["user_id"],))
        user = cursor.fetchone()

        cursor.close()
        connection.close()

        return render_template("profile.html", user=user)

    except mysql.connector.Error as error:
        return f"Profile Error: {error}"
# LOGOUT
@app.route("/logout")
def logout():

    session.clear()
    return redirect("/login")
# FIND JOBS
@app.route("/jobs")
def jobs():
    if "user_id" not in session:
        return redirect("/login")

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, job_title, company, location, salary, job_type, description
            FROM jobs
            ORDER BY created_at DESC
        """)

        jobs = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template("jobs.html", jobs=jobs)

    except mysql.connector.Error as error:
        return f"Jobs Error: {error}"
  # APPLY FOR JOB
@app.route("/apply", methods=["POST"])
def apply_job():

    if "user_id" not in session:
        return redirect("/login")

    job_title = request.form.get("job_title")
    company = request.form.get("company")

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor()

        query = """
        INSERT INTO applications (user_id, job_title, company)
        VALUES (%s, %s, %s)
        """

        values = (session["user_id"], job_title, company)

        cursor.execute(query, values)
        connection.commit()

        cursor.close()
        connection.close()

        return redirect("/application-success")

    except mysql.connector.Error as error:
        return f"Application Failed: {error}"


# APPLICATION SUCCESS PAGE
@app.route("/application-success")
def application_success():
    if "user_id" not in session:
        return redirect("/login")

    return """
    <h1>Application Submitted Successfully!</h1>
    <a href="/jobs">Back to Jobs</a>
    """
def application_success():
    if "user_id" not in session:
        return redirect("/login")

    return """
    <h1>Application Submitted Successfully!</h1>
    <a href="/jobs">Back to Jobs</a>
    """
  # MY APPLICATIONS
@app.route("/my-applications")
def my_applications():

    if "user_id" not in session:
        return redirect("/login")

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor(dictionary=True)

        query = """
        SELECT job_title, company, application_date, status
        FROM applications
        WHERE user_id = %s
        ORDER BY application_date DESC
        """

        cursor.execute(query, (session["user_id"],))
        applications = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template(
            "my_applications.html",
            applications=applications
        )

    except mysql.connector.Error as error:
        return f"Error: {error}"      
# RUN APPLICATION

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
