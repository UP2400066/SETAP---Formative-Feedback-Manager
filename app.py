from flask import Flask, render_template, request, redirect, url_for
from database import create_tables, get_db_connection

app = Flask(__name__)
print("FLASK APP LOCATION:", app.root_path)
print("TEMPLATE FOLDER:", app.template_folder)

create_tables()

@app.route("/")
def home():
    conn = get_db_connection()
    assessments = conn.execute(
        "SELECT * FROM assessments ORDER BY id DESC"
    ).fetchall()
    conn.close()

    return render_template("dashboard.html", assessments=assessments)


@app.route("/assessments")
def assessments_page():
    conn = get_db_connection()

    assessments = conn.execute(
        "SELECT * FROM assessments ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template("assessments.html", assessments=assessments)

@app.route("/assessments/new", methods=["GET", "POST"])
def new_assessment():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        deadline = request.form["deadline"]

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO assessments (title, description, deadline) VALUES (?, ?, ?)",
            (title, description, deadline)
        )
        conn.commit()
        conn.close()

        return redirect(url_for("home"))

    return render_template("assessment_form.html")


if __name__ == "__main__":
    app.run(debug=True)
