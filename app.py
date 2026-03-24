from flask import Flask, request, redirect, url_for, render_template
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
DB_PATH = Path("job_tracker.db")

STATUSES = [
    "Applied",
    "Interview",
    "Assessment",
    "Offer",
    "Rejected",
    "Ghosted",
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL,
            date_applied TEXT,
            job_link TEXT,
            follow_up_date TEXT,
            notes TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def get_summary(conn):
    def count_for(status):
        row = conn.execute("SELECT COUNT(*) AS count FROM jobs WHERE status = ?", (status,)).fetchone()
        return row["count"]

    total = conn.execute("SELECT COUNT(*) AS count FROM jobs").fetchone()["count"]
    return {
        "total": total,
        "applied": count_for("Applied"),
        "interview": count_for("Interview"),
        "offer": count_for("Offer"),
        "rejected": count_for("Rejected"),
    }


@app.route("/")
def home():
    selected_status = request.args.get("status", "")
    conn = get_connection()

    if selected_status:
        jobs = conn.execute(
            "SELECT * FROM jobs WHERE status = ? ORDER BY COALESCE(date_applied, created_at) DESC, id DESC",
            (selected_status,),
        ).fetchall()
    else:
        jobs = conn.execute(
            "SELECT * FROM jobs ORDER BY COALESCE(date_applied, created_at) DESC, id DESC"
        ).fetchall()

    summary = get_summary(conn)
    conn.close()

    return render_template(
        "index.html",
        jobs=jobs,
        statuses=STATUSES,
        selected_status=selected_status,
        summary=summary,
        edit_job=None,
    )


@app.route("/save", methods=["POST"])
@app.route("/save/<int:job_id>", methods=["POST"])
def save_job(job_id=None):
    data = {
        "company": request.form.get("company", "").strip(),
        "role": request.form.get("role", "").strip(),
        "status": request.form.get("status", "Applied").strip(),
        "date_applied": request.form.get("date_applied", "").strip(),
        "job_link": request.form.get("job_link", "").strip(),
        "follow_up_date": request.form.get("follow_up_date", "").strip(),
        "notes": request.form.get("notes", "").strip(),
    }

    conn = get_connection()
    if job_id is None:
        conn.execute(
            """
            INSERT INTO jobs (company, role, status, date_applied, job_link, follow_up_date, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["company"],
                data["role"],
                data["status"],
                data["date_applied"],
                data["job_link"],
                data["follow_up_date"],
                data["notes"],
                datetime.utcnow().isoformat(timespec="seconds"),
            ),
        )
    else:
        conn.execute(
            """
            UPDATE jobs
            SET company = ?, role = ?, status = ?, date_applied = ?, job_link = ?, follow_up_date = ?, notes = ?
            WHERE id = ?
            """,
            (
                data["company"],
                data["role"],
                data["status"],
                data["date_applied"],
                data["job_link"],
                data["follow_up_date"],
                data["notes"],
                job_id,
            ),
        )
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


@app.route("/edit/<int:job_id>")
def edit_job(job_id):
    selected_status = request.args.get("status", "")
    conn = get_connection()
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()

    if selected_status:
        jobs = conn.execute(
            "SELECT * FROM jobs WHERE status = ? ORDER BY COALESCE(date_applied, created_at) DESC, id DESC",
            (selected_status,),
        ).fetchall()
    else:
        jobs = conn.execute(
            "SELECT * FROM jobs ORDER BY COALESCE(date_applied, created_at) DESC, id DESC"
        ).fetchall()

    summary = get_summary(conn)
    conn.close()

    return render_template(
        "index.html",
        jobs=jobs,
        statuses=STATUSES,
        selected_status=selected_status,
        summary=summary,
        edit_job=job,
    )


@app.route("/delete/<int:job_id>")
def delete_job(job_id):
    conn = get_connection()
    conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)