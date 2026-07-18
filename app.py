"""
School Attendance Dashboard
----------------------------
A Flask app that lets a teacher mark daily attendance, upload student
photos, track good/bad behaviour points, and view a live dashboard with
Pandas-powered stats and Matplotlib charts.
"""

import io
import os
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")  # draw charts without needing a screen
import matplotlib.pyplot as plt
import pandas as pd
from flask import (
    Flask, flash, jsonify, redirect, render_template,
    request, send_file, url_for
)

# ---------------------------------------------------------------------------
# Paths & app setup
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
STUDENTS_CSV = os.path.join(DATA_DIR, "students.csv")
ATTENDANCE_CSV = os.path.join(DATA_DIR, "attendance.csv")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app = Flask(__name__)
app.secret_key = "school-attendance-dashboard-secret"  # only needed for flash messages

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Data helpers (Pandas reads/writes two CSV files that act as our "database")
# ---------------------------------------------------------------------------
def init_data_files():
    if not os.path.exists(STUDENTS_CSV):
        pd.DataFrame(columns=[
            "student_id", "name", "class", "photo", "good_points", "bad_points"
        ]).to_csv(STUDENTS_CSV, index=False)

    if not os.path.exists(ATTENDANCE_CSV):
        pd.DataFrame(columns=[
            "date", "student_id", "name", "class", "status"
        ]).to_csv(ATTENDANCE_CSV, index=False)


def load_students():
    df = pd.read_csv(STUDENTS_CSV, dtype={"student_id": str})
    df["good_points"] = pd.to_numeric(df.get("good_points"), errors="coerce").fillna(0).astype(int)
    df["bad_points"] = pd.to_numeric(df.get("bad_points"), errors="coerce").fillna(0).astype(int)
    df["photo"] = df.get("photo").fillna("")
    return df


def save_students(df):
    df.to_csv(STUDENTS_CSV, index=False)


def load_attendance():
    df = pd.read_csv(ATTENDANCE_CSV, dtype={"student_id": str, "date": str})
    return df


def save_attendance(df):
    df.to_csv(ATTENDANCE_CSV, index=False)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def next_student_id(df):
    if df.empty:
        return "1"
    return str(df["student_id"].astype(int).max() + 1)


# ---------------------------------------------------------------------------
# Stats helpers (Pandas number-crunching used by the dashboard + API)
# ---------------------------------------------------------------------------
def overall_stats(att):
    total_records = len(att)
    total_present = int((att["status"] == "Present").sum())
    pct = round(total_present / total_records * 100, 1) if total_records else 0.0
    return total_records, total_present, pct


def weekly_attendance(att):
    today = datetime.now().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    rows = []
    for d in days:
        ds = d.isoformat()
        day_df = att[att["date"] == ds]
        present = int((day_df["status"] == "Present").sum())
        rows.append({
            "date": ds,
            "day": d.strftime("%a"),
            "present": present,
            "total": len(day_df),
        })
    return rows


def top5_students(att, students):
    if att.empty:
        return []
    grp = att.groupby("student_id")["status"].apply(
        lambda s: (s == "Present").sum() / len(s) * 100
    )
    grp = grp.sort_values(ascending=False).head(5)

    result = []
    for sid, pct in grp.items():
        match = students[students["student_id"] == sid]
        if match.empty:
            continue
        row = match.iloc[0]
        result.append({
            "name": row["name"],
            "class": row["class"],
            "photo": row["photo"],
            "pct": round(pct, 1),
        })
    return result


# ---------------------------------------------------------------------------
# Matplotlib chart helpers -> return PNG bytes in memory (no files saved)
# ---------------------------------------------------------------------------
def fig_to_png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True, bbox_inches="tight", dpi=110)
    plt.close(fig)
    buf.seek(0)
    return buf


def make_pie_chart(att):
    present = int((att["status"] == "Present").sum())
    absent = int((att["status"] == "Absent").sum())

    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    if present == 0 and absent == 0:
        ax.text(0.5, 0.5, "No attendance\ndata yet", ha="center", va="center", fontsize=12)
        ax.axis("off")
    else:
        ax.pie(
            [present, absent],
            labels=["Present", "Absent"],
            autopct="%1.1f%%",
            colors=["#4CAF50", "#F44336"],
            startangle=90,
            textprops={"fontsize": 11},
        )
        ax.axis("equal")
    return fig_to_png(fig)


def make_weekly_bar_chart(att):
    rows = weekly_attendance(att)
    days = [r["day"] for r in rows]
    present = [r["present"] for r in rows]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(days, present, color="#4A90D9")
    ax.set_ylabel("Students Present")
    ax.set_title("Weekly Attendance (last 7 days)")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_png(fig)


def make_class_bar_chart(att):
    fig, ax = plt.subplots(figsize=(6, 4))
    if att.empty:
        ax.text(0.5, 0.5, "No attendance\ndata yet", ha="center", va="center", fontsize=12)
        ax.axis("off")
    else:
        grp = att.groupby("class")["status"].apply(lambda s: (s == "Present").sum() / len(s) * 100)
        ax.bar(grp.index, grp.values, color="#9B59B6")
        ax.set_ylabel("Attendance %")
        ax.set_title("Attendance % by Class")
        ax.set_ylim(0, 100)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    return fig_to_png(fig)


# ---------------------------------------------------------------------------
# Routes: Dashboard
# ---------------------------------------------------------------------------
@app.route("/")
def dashboard():
    att = load_attendance()
    students = load_students()

    total_records, total_present, pct = overall_stats(att)
    today_str = datetime.now().date().isoformat()
    today_records = att[att["date"] == today_str].to_dict("records")

    return render_template(
        "index.html",
        total_records=total_records,
        total_present=total_present,
        attendance_pct=pct,
        total_students=len(students),
        today_str=today_str,
        today_records=today_records,
        weekly=weekly_attendance(att),
        top5=top5_students(att, students),
        cache_bust=int(datetime.now().timestamp()),
    )


@app.route("/api/stats")
def api_stats():
    """Small JSON endpoint the dashboard polls for live-updating numbers."""
    att = load_attendance()
    students = load_students()

    total_records, total_present, pct = overall_stats(att)
    today_str = datetime.now().date().isoformat()
    today_df = att[att["date"] == today_str]

    return jsonify({
        "total_records": total_records,
        "total_present": total_present,
        "attendance_pct": pct,
        "total_students": len(students),
        "today_present": int((today_df["status"] == "Present").sum()),
        "today_total": len(today_df),
        "updated_at": datetime.now().strftime("%H:%M:%S"),
    })


@app.route("/charts/pie.png")
def chart_pie():
    return send_file(make_pie_chart(load_attendance()), mimetype="image/png")


@app.route("/charts/weekly.png")
def chart_weekly():
    return send_file(make_weekly_bar_chart(load_attendance()), mimetype="image/png")


@app.route("/charts/class-bar.png")
def chart_class_bar():
    return send_file(make_class_bar_chart(load_attendance()), mimetype="image/png")


# ---------------------------------------------------------------------------
# Routes: Attendance register (the admin form the teacher fills in)
# ---------------------------------------------------------------------------
@app.route("/attendance", methods=["GET"])
def attendance_form():
    students = load_students()
    classes = sorted(students["class"].dropna().unique().tolist())

    selected_class = request.args.get("class") or (classes[0] if classes else "")
    selected_date = request.args.get("date") or datetime.now().date().isoformat()

    class_students = students[students["class"] == selected_class] if selected_class else students.iloc[0:0]

    att = load_attendance()
    existing = att[(att["date"] == selected_date) & (att["class"] == selected_class)]
    existing_map = dict(zip(existing["student_id"], existing["status"]))

    return render_template(
        "add_attendance.html",
        students=class_students.to_dict("records"),
        classes=classes,
        selected_class=selected_class,
        selected_date=selected_date,
        existing_map=existing_map,
    )


@app.route("/attendance", methods=["POST"])
def attendance_submit():
    selected_class = request.form.get("class", "")
    selected_date = request.form.get("date", datetime.now().date().isoformat())

    students = load_students()
    class_students = students[students["class"] == selected_class]

    att = load_attendance()
    # drop any previous entries for this date+class so re-submitting edits them
    att = att[~((att["date"] == selected_date) & (att["class"] == selected_class))]

    new_rows = []
    for _, s in class_students.iterrows():
        status = request.form.get(f"status_{s['student_id']}", "Absent")
        new_rows.append({
            "date": selected_date,
            "student_id": s["student_id"],
            "name": s["name"],
            "class": selected_class,
            "status": status,
        })

    if new_rows:
        att = pd.concat([att, pd.DataFrame(new_rows)], ignore_index=True)
    save_attendance(att)

    flash(f"Attendance saved for {selected_class} on {selected_date}.")
    return redirect(url_for("attendance_form", **{"class": selected_class, "date": selected_date}))


# ---------------------------------------------------------------------------
# Routes: Students (add students, upload photos, behaviour points)
# ---------------------------------------------------------------------------
@app.route("/students", methods=["GET"])
def students_page():
    students = load_students()
    att = load_attendance()

    records = []
    for _, s in students.iterrows():
        s_att = att[att["student_id"] == s["student_id"]]
        total = len(s_att)
        present = int((s_att["status"] == "Present").sum())
        pct = round(present / total * 100, 1) if total else 0.0
        records.append({
            "student_id": s["student_id"],
            "name": s["name"],
            "class": s["class"],
            "photo": s["photo"],
            "good_points": int(s["good_points"]),
            "bad_points": int(s["bad_points"]),
            "attendance_pct": pct,
        })

    classes = sorted(students["class"].dropna().unique().tolist())
    return render_template("students.html", students=records, classes=classes)


@app.route("/students", methods=["POST"])
def add_student():
    name = request.form.get("name", "").strip()
    class_name = request.form.get("class", "").strip()

    if not name or not class_name:
        flash("Please provide both a name and a class.")
        return redirect(url_for("students_page"))

    students = load_students()
    sid = next_student_id(students)

    photo_filename = ""
    file = request.files.get("photo")
    if file and file.filename and allowed_file(file.filename):
        ext = file.filename.rsplit(".", 1)[1].lower()
        photo_filename = f"{sid}.{ext}"
        file.save(os.path.join(UPLOAD_DIR, photo_filename))

    new_row = pd.DataFrame([{
        "student_id": sid,
        "name": name,
        "class": class_name,
        "photo": photo_filename,
        "good_points": 0,
        "bad_points": 0,
    }])
    students = pd.concat([students, new_row], ignore_index=True)
    save_students(students)

    flash(f"{name} was added to {class_name}.")
    return redirect(url_for("students_page"))


@app.route("/students/<student_id>/points/<kind>", methods=["POST"])
def update_points(student_id, kind):
    if kind not in ("good", "bad"):
        return jsonify({"error": "invalid kind"}), 400

    students = load_students()
    match = students.index[students["student_id"] == student_id]
    if len(match) == 0:
        return jsonify({"error": "student not found"}), 404

    idx = match[0]
    col = "good_points" if kind == "good" else "bad_points"
    students.loc[idx, col] = int(students.loc[idx, col]) + 1
    save_students(students)

    return jsonify({
        "good_points": int(students.loc[idx, "good_points"]),
        "bad_points": int(students.loc[idx, "bad_points"]),
    })


@app.route("/students/<student_id>/delete", methods=["POST"])
def delete_student(student_id):
    students = load_students()
    students = students[students["student_id"] != student_id]
    save_students(students)
    flash("Student removed.")
    return redirect(url_for("students_page"))


# ---------------------------------------------------------------------------
init_data_files()

if __name__ == "__main__":
    app.run(debug=True)
