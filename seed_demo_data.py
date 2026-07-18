"""
Optional helper: fills data/students.csv and data/attendance.csv with a
couple of weeks of realistic-looking sample data, so the dashboard has
something to show the first time you run the app.

Run it once with:  python seed_demo_data.py
It will NOT overwrite your data if you've already started using the app
unless you pass --force.
"""

import os
import sys
import random
from datetime import datetime, timedelta

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
STUDENTS_CSV = os.path.join(DATA_DIR, "students.csv")
ATTENDANCE_CSV = os.path.join(DATA_DIR, "attendance.csv")

os.makedirs(DATA_DIR, exist_ok=True)

FORCE = "--force" in sys.argv

if not FORCE and os.path.exists(STUDENTS_CSV):
    existing = pd.read_csv(STUDENTS_CSV)
    if not existing.empty:
        print("students.csv already has data. Run with --force to overwrite it.")
        sys.exit(0)

NAMES = [
    ("Ada Lovelace", "Grade 8 - Blue"),
    ("Grace Hopper", "Grade 8 - Blue"),
    ("Alan Turing", "Grade 8 - Blue"),
    ("Katherine Johnson", "Grade 8 - Red"),
    ("Tim Berners-Lee", "Grade 8 - Red"),
    ("Margaret Hamilton", "Grade 8 - Red"),
]

random.seed(42)

students_rows = []
for i, (name, cls) in enumerate(NAMES, start=1):
    students_rows.append({
        "student_id": str(i),
        "name": name,
        "class": cls,
        "photo": "",
        "good_points": random.randint(0, 5),
        "bad_points": random.randint(0, 2),
    })

students_df = pd.DataFrame(students_rows)
students_df.to_csv(STUDENTS_CSV, index=False)

attendance_rows = []
today = datetime.now().date()
for day_offset in range(13, -1, -1):  # last 14 days
    date = today - timedelta(days=day_offset)
    for s in students_rows:
        # each student has their own attendance "tendency" for realism
        base_chance = 0.7 + (int(s["student_id"]) % 3) * 0.1
        status = "Present" if random.random() < base_chance else "Absent"
        attendance_rows.append({
            "date": date.isoformat(),
            "student_id": s["student_id"],
            "name": s["name"],
            "class": s["class"],
            "status": status,
        })

attendance_df = pd.DataFrame(attendance_rows)
attendance_df.to_csv(ATTENDANCE_CSV, index=False)

print(f"Seeded {len(students_rows)} students and {len(attendance_rows)} attendance records.")
