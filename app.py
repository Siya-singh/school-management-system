import json
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_FILE = Path(__file__).parent / "school_data.json"


# ----------------------------------------------------------------------
# Data layer — same JSON file the original script used
# ----------------------------------------------------------------------
def load_data():
    if DATA_FILE.exists():
        content = DATA_FILE.read_text()
        if content.strip():
            return json.loads(content)
    return {"students": [], "teachers": []}


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=4))


# ----------------------------------------------------------------------
# Domain model — ported from the CLI version, methods now take their
# arguments directly instead of calling input()
# ----------------------------------------------------------------------
class Person(ABC):
    @abstractmethod
    def role(self):
        ...

    @staticmethod
    def validate_email(email):
        return "@" in email and "." in email


class StudentManager(Person):
    def role(self):
        return "student"

    def register(self, data, name, age, roll_no, email):
        if not self.validate_email(email):
            return False, "That email address doesn't look valid."
        if any(s["roll_no"] == roll_no for s in data["students"]):
            return False, f"Roll number {roll_no} is already registered."
        data["students"].append(
            {
                "name": name,
                "age": age,
                "email": email,
                "roll_no": roll_no,
                "grade": {},
            }
        )
        save_data(data)
        return True, f"{name} has been registered."

    def add_grade(self, data, roll_no, subject, marks):
        for s in data["students"]:
            if s["roll_no"] == roll_no:
                s["grade"][subject] = marks
                save_data(data)
                return True, f"Recorded {marks:g} for {subject}."
        return False, "No student found with that roll number."

    def find(self, data, roll_no):
        return next((s for s in data["students"] if s["roll_no"] == roll_no), None)


class TeacherManager(Person):
    def role(self):
        return "teacher"

    def register(self, data, name, age, employ_id, subject, email):
        if not self.validate_email(email):
            return False, "That email address doesn't look valid."
        if any(t["employ_id"] == employ_id for t in data["teachers"]):
            return False, f"Employee ID {employ_id} is already registered."
        data["teachers"].append(
            {
                "name": name,
                "age": age,
                "email": email,
                "employ_id": employ_id,
                "subject": subject,
            }
        )
        save_data(data)
        return True, f"{name} has been registered."

    def find(self, data, employ_id):
        return next((t for t in data["teachers"] if t["employ_id"] == employ_id), None)


student_mgr = StudentManager()
teacher_mgr = TeacherManager()


# ----------------------------------------------------------------------
# Page setup + theme
# ----------------------------------------------------------------------
st.set_page_config(page_title="Greenwood Register", page_icon="🏫", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,700&family=Inter:wght@400;500;600&display=swap');

    :root {
        --paper: #F6F1E7;
        --ink: #20222B;
        --maroon: #7A2E2E;
        --gold: #B68D40;
        --muted: #756B5A;
        --line: #D8CFBC;
    }

    html, body, [class*="css"]  { font-family: 'Inter', sans-serif; }

    .stApp { background-color: var(--paper); color: var(--ink); }

    section[data-testid="stSidebar"] {
        background-color: #2A2520;
        border-right: 1px solid var(--line);
    }
    section[data-testid="stSidebar"] * { color: #EDE6D6 !important; }
    section[data-testid="stSidebar"] hr { border-color: #4A4234; }

    h1, h2, h3 {
        font-family: 'Fraunces', serif !important;
        color: var(--ink);
        letter-spacing: 0.2px;
    }

    .ledger-eyebrow {
        font-family: 'Inter', sans-serif;
        text-transform: uppercase;
        letter-spacing: 2px;
        font-size: 0.72rem;
        color: var(--maroon);
        font-weight: 600;
        margin-bottom: -0.6rem;
    }

    hr.ledger-rule {
        border: none;
        border-top: 1px solid var(--line);
        margin: 0.6rem 0 1.4rem 0;
    }

    div[data-testid="stForm"] {
        background: #FBF8F1;
        border: 1px solid var(--line);
        border-radius: 6px;
        padding: 1.6rem 1.8rem;
    }

    .stButton button, .stFormSubmitButton button {
        background-color: var(--maroon);
        color: #FBF8F1;
        border: none;
        border-radius: 4px;
        font-weight: 600;
        letter-spacing: 0.3px;
        padding: 0.5rem 1.4rem;
    }
    .stButton button:hover, .stFormSubmitButton button:hover {
        background-color: #5E2222;
        color: #FBF8F1;
    }

    div[data-testid="stMetric"] {
        background: #FBF8F1;
        border: 1px solid var(--line);
        border-left: 3px solid var(--gold);
        border-radius: 4px;
        padding: 0.8rem 1rem;
    }

    .record-card {
        background: #FBF8F1;
        border: 1px solid var(--line);
        border-radius: 6px;
        padding: 1.6rem 1.9rem;
        position: relative;
        overflow: hidden;
    }
    .record-card::before {
        content: "";
        position: absolute;
        top: 0; left: 0; bottom: 0;
        width: 5px;
        background: var(--gold);
    }
    .record-card .name { font-family: 'Fraunces', serif; font-size: 1.5rem; margin-bottom: 0.1rem; }
    .record-card .meta { color: var(--muted); font-size: 0.92rem; margin-bottom: 1.1rem; }
    .stamp {
        display: inline-block;
        border: 2px solid var(--maroon);
        color: var(--maroon);
        border-radius: 50%;
        width: 64px;
        height: 64px;
        text-align: center;
        line-height: 1.0;
        padding-top: 14px;
        font-family: 'Fraunces', serif;
        font-weight: 700;
        font-size: 1.25rem;
        transform: rotate(-6deg);
        float: right;
    }

    [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 4px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def eyebrow_header(eyebrow, title):
    st.markdown(f"<div class='ledger-eyebrow'>{eyebrow}</div>", unsafe_allow_html=True)
    st.markdown(f"## {title}")
    st.markdown("<hr class='ledger-rule'/>", unsafe_allow_html=True)


# ----------------------------------------------------------------------
# Sidebar navigation
# ----------------------------------------------------------------------
data = load_data()

st.sidebar.markdown(
    "<div style='font-family:Fraunces,serif; font-size:1.4rem; padding-top:0.4rem;'>"
    "Greenwood Register</div>"
    "<div style='font-size:0.78rem; letter-spacing:1px; color:#C8BCA0; "
    "text-transform:uppercase; margin-bottom:1rem;'>Student & Staff Records</div>",
    unsafe_allow_html=True,
)
st.sidebar.markdown("<hr/>", unsafe_allow_html=True)

page = st.sidebar.radio(
    "Navigate",
    [
        "Overview",
        "Register a student",
        "Register a teacher",
        "Record a grade",
        "Student record",
        "Teacher record",
    ],
    label_visibility="collapsed",
)

st.sidebar.markdown("<hr/>", unsafe_allow_html=True)
st.sidebar.markdown(
    f"<div style='font-size:0.82rem; color:#C8BCA0;'>"
    f"{len(data['students'])} students &nbsp;·&nbsp; {len(data['teachers'])} teachers"
    f"</div>",
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------
# Overview
# ----------------------------------------------------------------------
if page == "Overview":
    eyebrow_header("AT A GLANCE", "Overview")

    col1, col2, col3 = st.columns(3)
    col1.metric("Students", len(data["students"]))
    col2.metric("Teachers", len(data["teachers"]))
    graded = [s for s in data["students"] if s["grade"]]
    school_avg = (
        sum(sum(s["grade"].values()) / len(s["grade"]) for s in graded) / len(graded)
        if graded
        else 0
    )
    col3.metric("School average", f"{school_avg:.1f}")

    st.write("")
    left, right = st.columns(2)

    with left:
        st.markdown("**Students**")
        if data["students"]:
            df = pd.DataFrame(
                [
                    {
                        "Roll no.": s["roll_no"],
                        "Name": s["name"],
                        "Age": s["age"],
                        "Subjects graded": len(s["grade"]),
                    }
                    for s in data["students"]
                ]
            )
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            st.caption("No students registered yet.")

    with right:
        st.markdown("**Teachers**")
        if data["teachers"]:
            df = pd.DataFrame(
                [
                    {
                        "Employee ID": t["employ_id"],
                        "Name": t["name"],
                        "Subject": t["subject"],
                    }
                    for t in data["teachers"]
                ]
            )
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            st.caption("No teachers registered yet.")

    if graded:
        st.write("")
        st.markdown("**Class averages**")
        chart_df = pd.DataFrame(
            {
                "Student": [s["name"] for s in graded],
                "Average": [sum(s["grade"].values()) / len(s["grade"]) for s in graded],
            }
        ).set_index("Student")
        st.bar_chart(chart_df, color="#7A2E2E")


# ----------------------------------------------------------------------
# Register a student
# ----------------------------------------------------------------------
elif page == "Register a student":
    eyebrow_header("NEW ENTRY", "Register a student")

    with st.form("register_student", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name")
        age = c2.text_input("Age")
        roll_no = c1.text_input("Roll number")
        email = c2.text_input("Email address")
        submitted = st.form_submit_button("Register student")

    if submitted:
        if not all([name, age, roll_no, email]):
            st.error("Every field is required before this entry can be saved.")
        else:
            ok, msg = student_mgr.register(data, name, age, roll_no, email)
            st.success(msg) if ok else st.error(msg)


# ----------------------------------------------------------------------
# Register a teacher
# ----------------------------------------------------------------------
elif page == "Register a teacher":
    eyebrow_header("NEW ENTRY", "Register a teacher")

    with st.form("register_teacher", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name")
        age = c2.text_input("Age")
        employ_id = c1.text_input("Employee ID")
        subject = c2.text_input("Subject taught")
        email = st.text_input("Email address")
        submitted = st.form_submit_button("Register teacher")

    if submitted:
        if not all([name, age, employ_id, subject, email]):
            st.error("Every field is required before this entry can be saved.")
        else:
            ok, msg = teacher_mgr.register(data, name, age, employ_id, subject, email)
            st.success(msg) if ok else st.error(msg)


# ----------------------------------------------------------------------
# Record a grade
# ----------------------------------------------------------------------
elif page == "Record a grade":
    eyebrow_header("ASSESSMENT", "Record a grade")

    if not data["students"]:
        st.info("Register a student first — there's nothing to grade yet.")
    else:
        options = {f"{s['name']} (Roll {s['roll_no']})": s["roll_no"] for s in data["students"]}
        with st.form("add_grade", clear_on_submit=True):
            label = st.selectbox("Student", list(options.keys()))
            c1, c2 = st.columns(2)
            subject = c1.text_input("Subject")
            marks = c2.number_input("Marks", min_value=0.0, max_value=100.0, step=0.5)
            submitted = st.form_submit_button("Save grade")

        if submitted:
            if not subject:
                st.error("Enter a subject before saving the grade.")
            else:
                ok, msg = student_mgr.add_grade(data, options[label], subject, marks)
                st.success(msg) if ok else st.error(msg)


# ----------------------------------------------------------------------
# Student record
# ----------------------------------------------------------------------
elif page == "Student record":
    eyebrow_header("LOOKUP", "Student record")

    if not data["students"]:
        st.info("No students registered yet.")
    else:
        options = {f"{s['name']} (Roll {s['roll_no']})": s["roll_no"] for s in data["students"]}
        label = st.selectbox("Find a student", list(options.keys()))
        s = student_mgr.find(data, options[label])

        if s:
            grade = s["grade"]
            avg = sum(grade.values()) / len(grade) if grade else 0
            st.markdown(
                f"""
                <div class="record-card">
                    <span class="stamp">{avg:.0f}</span>
                    <div class="name">{s['name']}</div>
                    <div class="meta">Roll no. {s['roll_no']} &nbsp;·&nbsp; Age {s['age']} &nbsp;·&nbsp; {s['email']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
            if grade:
                df = pd.DataFrame(
                    [{"Subject": subj, "Marks": m} for subj, m in grade.items()]
                )
                st.dataframe(df, hide_index=True, use_container_width=True)
            else:
                st.caption("No grades recorded yet.")


# ----------------------------------------------------------------------
# Teacher record
# ----------------------------------------------------------------------
elif page == "Teacher record":
    eyebrow_header("LOOKUP", "Teacher record")

    if not data["teachers"]:
        st.info("No teachers registered yet.")
    else:
        options = {f"{t['name']} ({t['employ_id']})": t["employ_id"] for t in data["teachers"]}
        label = st.selectbox("Find a teacher", list(options.keys()))
        t = teacher_mgr.find(data, options[label])

        if t:
            st.markdown(
                f"""
                <div class="record-card">
                    <div class="name">{t['name']}</div>
                    <div class="meta">Employee ID {t['employ_id']} &nbsp;·&nbsp; Age {t['age']} &nbsp;·&nbsp; {t['email']}</div>
                    <div style="font-weight:600;">Teaches {t['subject']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )