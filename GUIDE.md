# School Attendance Dashboard — Build Guide

Welcome! This project is a full working **School Attendance Dashboard** built
with everything you've learned so far: HTML, CSS, JavaScript, Flask, Pandas,
and Matplotlib. This guide explains how it all fits together and how to run,
present, and extend it.

## 1. Project structure

```
School Attendance System - Abigail/
├── app.py                 <- the Flask backend (all your Python routes/logic)
├── seed_demo_data.py      <- fills in sample students + attendance so charts aren't empty
├── requirements.txt       <- the Python packages this project needs
├── data/
│   ├── students.csv       <- your "students table" (Pandas reads/writes this)
│   └── attendance.csv     <- your "attendance table"
├── static/
│   ├── css/style.css      <- all styling, fonts, colors, layout
│   ├── js/app.js          <- live updates, background picker, +Good/+Bad buttons
│   └── uploads/           <- uploaded student photos land here
└── templates/
    ├── base.html           <- shared layout (navbar, fonts, settings panel)
    ├── index.html          <- the Dashboard page
    ├── add_attendance.html <- the teacher's "Mark Attendance" register
    └── students.html       <- add students, upload photos, behaviour points
```

## 2. How to run it in VS Code

1. Open the project folder in VS Code (`File → Open Folder…`).
2. Open a terminal (`` Ctrl+` ``).
3. (Optional but recommended) create a virtual environment so packages stay
   isolated to this project:
   ```
   python -m venv venv
   venv\Scripts\activate
   ```
4. Install the requirements:
   ```
   pip install -r requirements.txt
   ```
5. Run the app:
   ```
   python app.py
   ```
6. Open your browser to **http://127.0.0.1:5000** — you'll land on the
   Dashboard.

The app already comes with **6 sample students and 14 days of sample
attendance** (via `seed_demo_data.py`, already run once for you) so you can
see the charts and tables working immediately. To wipe it and start fresh
with your own data, just delete the two files inside `data/` and Flask will
recreate empty ones automatically next time you run it.

## 3. How each concept you learned is used

### HTML Forms
- `templates/students.html` has a form to add a student (name, class, and a
  **file input** for their photo — `enctype="multipart/form-data"` is what
  allows file uploads).
- `templates/add_attendance.html` has the teacher's register: a table of
  radio buttons (Present/Absent) for every student in the selected class.

### Flask
- `app.py` defines **routes** — Python functions that run when a browser
  visits a URL. For example `@app.route("/students")` handles both showing
  the students page (`GET`) and adding a new student (`POST`).
- Flask renders your HTML templates with `render_template(...)`, passing in
  Python data (like `students` or `attendance_pct`) that Jinja (the `{{ }}`
  and `{% %}` syntax in your HTML) turns into real content.
- `send_file()` is used to serve Matplotlib charts as PNG images generated
  on the fly — no chart is ever saved to disk, it's built fresh in memory
  every time the page loads.

### Pandas
- Both "database tables" are just CSV files, read into a `DataFrame` with
  `pd.read_csv()` and written back with `.to_csv()`.
- Look at `overall_stats()`, `weekly_attendance()`, and `top5_students()` in
  `app.py` — these use `groupby`, boolean filtering (`df["status"] ==
  "Present"`), and `.sum()` / `.mean()`-style math to turn raw attendance
  rows into the dashboard numbers.

### Matplotlib
- `make_pie_chart()`, `make_weekly_bar_chart()`, and `make_class_bar_chart()`
  in `app.py` build charts with `plt.subplots()`, then save them into an
  in-memory `BytesIO` buffer instead of a file, which Flask streams straight
  to the `<img>` tag in your HTML.

### Live updating
- `static/js/app.js` has a `startLiveUpdates()` function that calls
  `fetch("/api/stats")` every 5 seconds and updates the numbers on the page
  **without reloading it** — that's the same `/api/stats` route in `app.py`
  returning JSON with `jsonify(...)`.

### Tables
- `templates/index.html` and `add_attendance.html` use plain HTML `<table>`
  elements, filled in with a Jinja `{% for %}` loop over data Flask/Pandas
  prepared.

## 4. Bonus features included

- **Top 5 students** — `top5_students()` in `app.py` groups attendance by
  student, calculates each one's attendance %, sorts, and takes the top 5.
  Shown as cards on the dashboard with medal-style ranks.
- **Good/bad behaviour points** — every student card on the Students page
  has 👍/👎 buttons. Clicking one sends a `fetch(...)` POST request to
  `/students/<id>/points/<good|bad>`, which updates the count in
  `students.csv` and updates the number on the page instantly (no reload).
- **Photo upload** — the "Add a Student" form accepts an image file, Flask
  saves it into `static/uploads/`, and the filename is stored next to that
  student in `students.csv` so it can be displayed anywhere.
- **Customizable background** — click the 🎨 button in the navbar to pick a
  solid color, a gradient preset, or upload your own background image. Your
  choice is saved in the browser's `localStorage`, so it's remembered next
  time you open the app (this is pure JavaScript + CSS variables — see the
  top of `static/js/app.js` and `:root` in `style.css`).
- **Catchy fonts** — the page uses Google Fonts: "Baloo 2" for headings and
  "Poppins" for body text (linked in `templates/base.html`).

## 5. Suggested demo flow for your class presentation

1. Show the **Students** page — add a new student live with a photo.
2. Go to **Mark Attendance**, pick a class and today's date, mark a few
   students present/absent, and save.
3. Go back to **Dashboard** and point out the numbers updating live, plus
   the pie chart, weekly chart, and class chart all reflecting the new data.
4. Click a 👍/👎 button on the Students page to show behaviour points
   updating instantly.
5. Open the 🎨 settings panel and change the background to show off the
   customization feature.

## 6. Ideas if you want to extend it further

- Add a login page so only the "teacher" can mark attendance.
- Add a search/filter box on the Students page.
- Export attendance to a downloadable CSV or PDF report.
- Add a "Bottom 5" (students who need encouragement) next to the Top 5.
- Color-code the weekly table (green rows for great days, red for low
  attendance days) using Jinja conditionals.

Good luck with your presentation — you built a genuinely full-stack app
here: forms, a backend, a data layer, generated charts, and live-updating
JavaScript. That's a lot more than most first data-driven web projects!
