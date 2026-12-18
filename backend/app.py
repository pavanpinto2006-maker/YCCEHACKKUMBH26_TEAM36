
from pathlib import Path
from datetime import date, timedelta
from functools import wraps
import sqlite3
import os
import re

from flask import (
    Flask,
    abort,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from flask_socketio import (
    SocketIO,
    join_room,
    leave_room,
    emit
)


# =========================================
# PROJECT CONFIGURATION
# =========================================

BASE_DIR = Path(__file__).resolve().parent.parent

INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE = INSTANCE_DIR / "med04.db"

socketio = SocketIO()


# =========================================
# DATABASE CONNECTION
# =========================================

def get_db():

    conn = sqlite3.connect(str(DATABASE))
    conn.row_factory = sqlite3.Row

    return conn


# =========================================
# DATABASE INITIALIZATION
# =========================================

def initialize_database():

    conn = get_db()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                email TEXT NOT NULL UNIQUE,

                phone TEXT NOT NULL,

                role TEXT NOT NULL
                    CHECK(role IN ('doctor', 'patient')),

                registration_number TEXT,

                password TEXT NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        conn.commit()

        conn.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES users(id),
                FOREIGN KEY (doctor_id) REFERENCES users(id)
            )
        """)


        # VIDEO CONSULTATION DATABASE

        conn.execute("""
            CREATE TABLE IF NOT EXISTS consultations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id TEXT NOT NULL UNIQUE,
                doctor_id INTEGER NOT NULL,
                patient_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Waiting',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (doctor_id) REFERENCES users(id),
                FOREIGN KEY (patient_id) REFERENCES users(id)
            )
        """)

        conn.commit()


    finally:
        conn.close()

import secrets


# =========================================
# LOGIN REQUIRED
# =========================================

def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if not session.get("user_id"):
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


# =========================================
# ROLE REQUIRED
# =========================================

def role_required(*allowed_roles):

    def decorator(view):

        @wraps(view)
        def wrapped(*args, **kwargs):

            if not session.get("user_id"):
                return redirect(url_for("login"))

            if session.get("role") not in allowed_roles:
                return "Access Denied", 403

            return view(*args, **kwargs)

        return wrapped

    return decorator


# =========================================
# CREATE APPLICATION
# =========================================

def create_app(test_config=None):

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static")
    )

    app.config.update(

        SECRET_KEY=os.environ.get(
            "MED04_SECRET_KEY",
            "CHANGE-THIS-DEVELOPMENT-SECRET"
        ),

        TESTING=False,

        SESSION_COOKIE_HTTPONLY=True,

        SESSION_COOKIE_SAMESITE="Lax",

        SESSION_COOKIE_SECURE=False,

        PERMANENT_SESSION_LIFETIME=timedelta(days=7)

    )

    if test_config:
        app.config.update(test_config)

    # Initialize Socket.IO
    socketio.init_app(
        app,
        async_mode="threading"
    )

    # Initialize database
    initialize_database()

    # =====================================
    # HOME PAGE
    # =====================================

    @app.route("/")
    def home():

        if session.get("role") == "doctor":
            return redirect(url_for("doctor_dashboard"))

        if session.get("role") == "patient":
            return redirect(url_for("patient_dashboard"))

        return render_template("index.html")

    # =====================================
    # LOGIN
    # =====================================

    @app.route("/login", methods=["GET", "POST"])
    def login():

        if session.get("user_id"):
            return redirect(url_for("home"))

        error = None

        if request.method == "POST":

            email = request.form.get(
                "email", ""
            ).strip().lower()

            password = request.form.get(
                "password", ""
            )

            role = request.form.get(
                "role", ""
            ).strip().lower()

            if not email or not password:

                error = "Please enter your email and password."

            elif role not in ("doctor", "patient"):

                error = "Please select a valid role."

            else:

                conn = get_db()

                try:
                    user = conn.execute("""
                        SELECT *
                        FROM users
                        WHERE email = ? AND role = ?
                    """, (email, role)).fetchone()

                finally:
                    conn.close()

                if user and check_password_hash(
                    user["password"], password
                ):

                    session.clear()

                    session["user_id"] = user["id"]
                    session["name"] = user["name"]
                    session["email"] = user["email"]
                    session["role"] = user["role"]

                    if request.form.get("remember"):
                        session.permanent = True

                    return redirect(url_for("home"))

                error = "Invalid email, password or selected role."

        return render_template(
            "login.html",
            error=error
        )

    @app.route("/patient/book-appointment", methods=["GET", "POST"])
    @role_required("patient")
    def book_appointment():

        conn = get_db()

        doctors = conn.execute("""
            SELECT id, name, email
            FROM users
            WHERE role = 'doctor'
            ORDER BY name
        """).fetchall()

        if request.method == "POST":

            doctor_id = request.form.get("doctor_id")
            appointment_date = request.form.get("appointment_date")
            appointment_time = request.form.get("appointment_time")
            reason = request.form.get("reason", "").strip()

            try:
                selected_date = date.fromisoformat(appointment_date)
                valid_date = selected_date >= date.today()
            except (ValueError, TypeError):
                valid_date = False

            doctor = conn.execute("""
                SELECT id FROM users
                WHERE id = ? AND role = 'doctor'
            """, (doctor_id,)).fetchone()

            if not doctor:
                conn.close()
                return render_template(
                    "book_appointment.html",
                    doctors=doctors,
                    today=date.today().isoformat(),
                    error="Please select a valid doctor."
                )

            if not valid_date or not appointment_time or not reason:
                conn.close()
                return render_template(
                    "book_appointment.html",
                    doctors=doctors,
                    today=date.today().isoformat(),
                    error="Please enter valid appointment details."
                )

            conn.execute("""
                INSERT INTO appointments
                (patient_id, doctor_id, appointment_date,
                appointment_time, reason)
                VALUES (?, ?, ?, ?, ?)
            """, (
                session["user_id"],
                doctor_id,
                appointment_date,
                appointment_time,
                reason
            ))

            conn.commit()
            conn.close()

            return redirect(url_for("patient_dashboard"))

        conn.close()

        return render_template(
            "book_appointment.html",
            doctors=doctors,
            today=date.today().isoformat()
        )

    @app.route("/doctor/appointments")
    @role_required("doctor")
    def doctor_appointments():

        conn = get_db()

        appointments = conn.execute("""
            SELECT
                appointments.id,
                appointments.appointment_date,
                appointments.appointment_time,
                appointments.reason,
                appointments.status,
                users.name AS patient_name,
                users.email AS patient_email
            FROM appointments
            JOIN users
                ON appointments.patient_id = users.id
            WHERE appointments.doctor_id = ?
            ORDER BY appointments.appointment_date,
                    appointments.appointment_time
        """, (session["user_id"],)).fetchall()

        conn.close()

        return render_template(
            "doctor_appointments.html",
            appointments=appointments
        )

    @app.route("/patient/appointments")
    @role_required("patient")
    def patient_appointments():

        conn = get_db()

        appointments = conn.execute("""
            SELECT
                appointments.id,
                appointments.appointment_date,
                appointments.appointment_time,
                appointments.reason,
                appointments.status,
                users.name AS doctor_name
            FROM appointments
            JOIN users
                ON appointments.doctor_id = users.id
            WHERE appointments.patient_id = ?
            ORDER BY appointments.appointment_date DESC,
                    appointments.appointment_time DESC
        """, (session["user_id"],)).fetchall()

        conn.close()

        return render_template(
            "patient_appointments.html",
            appointments=appointments
        )

    

    @app.route("/doctor/appointment/<int:appointment_id>/<action>",
           methods=["POST"])
    @role_required("doctor")
    def update_appointment(appointment_id, action):

        if action not in ("approve", "reject"):
            abort(400)

        status = "Approved" if action == "approve" else "Rejected"

        conn = get_db()

        result = conn.execute("""
            UPDATE appointments
            SET status = ?
            WHERE id = ? AND doctor_id = ?
            AND status = 'Pending'
        """, (status, appointment_id, session["user_id"]))

        conn.commit()
        conn.close()

        if result.rowcount == 0:
            abort(404)

        return redirect(url_for("doctor_appointments"))

    # =====================================
    # REGISTRATION
    # =====================================

    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            name = request.form.get(
                "name", ""
            ).strip()

            email = request.form.get(
                "email", ""
            ).strip().lower()

            phone = request.form.get(
                "phone", ""
            ).strip()

            role = request.form.get(
                "role", ""
            ).strip().lower()

            registration_number = request.form.get(
                "registration_number", ""
            ).strip()

            password = request.form.get(
                "password", ""
            )

            confirm_password = request.form.get(
                "confirm_password", ""
            )

            if not all([
                name,
                email,
                phone,
                role,
                password
            ]):

                return render_template(
                    "register.html",
                    error="Please complete all required fields."
                )

            if role not in ("doctor", "patient"):

                return render_template(
                    "register.html",
                    error="Please select a valid account type."
                )

            if not re.fullmatch(r"[0-9]{10}", phone):

                return render_template(
                    "register.html",
                    error="Enter a valid 10-digit mobile number."
                )

            if len(password) < 8:

                return render_template(
                    "register.html",
                    error="Password must contain at least 8 characters."
                )

            if password != confirm_password:

                return render_template(
                    "register.html",
                    error="Passwords do not match."
                )

            if role == "doctor" and not registration_number:

                return render_template(
                    "register.html",
                    error="Medical registration number is required."
                )

            password_hash = generate_password_hash(password)

            conn = get_db()

            try:

                conn.execute("""
                    INSERT INTO users
                    (
                        name,
                        email,
                        phone,
                        role,
                        registration_number,
                        password
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    name,
                    email,
                    phone,
                    role,
                    registration_number if role == "doctor" else None,
                    password_hash
                ))

                conn.commit()

                return redirect(url_for("login"))

            except sqlite3.IntegrityError:

                return render_template(
                    "register.html",
                    error="This email address is already registered."
                )

            finally:
                conn.close()

        return render_template("register.html")

    # =====================================
    # DOCTOR DASHBOARD
    # =====================================

    @app.route("/doctor/dashboard")
    @role_required("doctor")
    def doctor_dashboard():

        return render_template(
            "doctor_dashboard.html",
            user_name=session.get("name"),
            user_email=session.get("email")
        )

    # =====================================
    # PATIENT DASHBOARD
    # =====================================
    @app.route("/patient/dashboard")
    @role_required("patient")
    def patient_dashboard():

        conn = get_db()

        incoming_consultations = conn.execute("""
            SELECT
                consultations.id,
                consultations.room_id,
                consultations.created_at,
                users.name AS doctor_name
            FROM consultations
            JOIN users
                ON consultations.doctor_id = users.id
            WHERE consultations.patient_id = ?
            AND consultations.status = 'Waiting'
            ORDER BY consultations.created_at DESC
        """, (session["user_id"],)).fetchall()

        conn.close()

        return render_template(
            "patient_dashboard.html",
            user_name=session.get("name"),
            user_email=session.get("email"),
            incoming_consultations=incoming_consultations
        )
    # =====================================
    # SHARED VIDEO CONSULTATION PAGE
    # =====================================
    @app.route("/consultation")
    @role_required("doctor", "patient")
    def consultation():

        room_id = request.args.get("room", "")

        return render_template(
            "consultation.html",
            user_name=session.get("name"),
            user_email=session.get("email"),
            user_role=session.get("role"),
            room_id=room_id
        )
    # =====================================
    # LOGOUT
    # =====================================

    @app.route("/logout")
    @login_required
    def logout():

        session.clear()

        return redirect(url_for("login"))

    # =====================================
    # HEALTH CHECK API
    # =====================================

    @app.route("/api/health")
    def health():

        return jsonify({

            "project": "MED-04",

            "name": "Two-Way Indian Sign Language Telehealth Bridge",

            "status": "running",

            "version": "0.1.0"

        })

    # =====================================
    # CONSULTATION DEMONSTRATION API
    # =====================================

    @app.route("/api/consultation", methods=["POST"])
    @login_required
    def consultation_api():

        data = request.get_json(silent=True)

        if not isinstance(data, dict):

            return jsonify({
                "success": False,
                "message": "Invalid JSON request."
            }), 400

        message = data.get("message", "")

        if not isinstance(message, str) or not message.strip():

            return jsonify({
                "success": False,
                "message": "Please enter a valid message."
            }), 400

        return jsonify({

            "success": True,

            "received_message": message.strip(),

            "mode": "demonstration",

            "note": "This is not an actual ISL translation."

        })

    
# =====================================
# DOCTOR: ADD PRESCRIPTION
# =====================================

    @app.route("/doctor/add-prescription", methods=["GET", "POST"])
    @role_required("doctor")
    def add_prescription():

        conn = get_db()

        patients = conn.execute("""
            SELECT id, name, email
            FROM users
            WHERE role = 'patient'
            ORDER BY name
        """).fetchall()

        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            medicine_name = request.form.get("medicine_name", "").strip()
            strength = request.form.get("strength", "").strip()
            dosage = request.form.get("dosage", "").strip()
            route = request.form.get("route", "").strip()
            frequency = request.form.get("frequency", "").strip()
            duration = request.form.get("duration", "").strip()
            instructions = request.form.get("instructions", "").strip()

            patient = conn.execute("""
                SELECT id FROM users
                WHERE id = ? AND role = 'patient'
            """, (patient_id,)).fetchone()

            if not patient or not all([
                medicine_name, dosage, frequency, duration
            ]):
                conn.close()
                return render_template(
                    "add_prescription.html",
                    patients=patients,
                    error="Please complete all required fields."
                )

            conn.execute("""
                INSERT INTO prescriptions (
                    doctor_id, patient_id, medicine_name,
                    strength, dosage, route, frequency,
                    duration, instructions
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session["user_id"], patient_id,
                medicine_name, strength, dosage,
                route, frequency, duration, instructions
            ))

            conn.commit()
            conn.close()

            return redirect(url_for("doctor_dashboard"))

        conn.close()

        return render_template(
            "add_prescription.html",
            patients=patients
        )


    # =====================================
    # PATIENT: VIEW MEDICATIONS
    # =====================================

    @app.route("/patient/medications")
    @role_required("patient")
    def my_medications():

        conn = get_db()

        medications = conn.execute("""
            SELECT
                prescriptions.*,
                users.name AS doctor_name
            FROM prescriptions
            JOIN users
                ON prescriptions.doctor_id = users.id
            WHERE prescriptions.patient_id = ?
            ORDER BY prescriptions.created_at DESC
        """, (session["user_id"],)).fetchall()

        conn.close()

        return render_template(
            "my_medications.html",
            medications=medications
        )

    # =====================================
# DOCTOR: QUICK START CONSULTATION
# =====================================

    @app.route("/doctor/start-consultation", methods=["GET", "POST"])
    @role_required("doctor")
    def start_consultation():

        conn = get_db()

        patients = conn.execute("""
            SELECT id, name, email
            FROM users
            WHERE role = 'patient'
            ORDER BY name
        """).fetchall()

        if request.method == "POST":

            patient_id = request.form.get("patient_id")

            patient = conn.execute("""
                SELECT id
                FROM users
                WHERE id = ? AND role = 'patient'
            """, (patient_id,)).fetchone()

            if not patient:
                conn.close()
                return render_template(
                    "start_consultation.html",
                    patients=patients,
                    error="Please select a valid patient."
                )

            room_id = "MED04-" + secrets.token_hex(4).upper()

            conn.execute("""
                INSERT INTO consultations
                (room_id, doctor_id, patient_id, status)
                VALUES (?, ?, ?, 'Waiting')
            """, (
                room_id,
                session["user_id"],
                patient_id
            ))

            conn.commit()
            conn.close()

            return redirect(url_for(
                "consultation",
                room=room_id
            ))

        conn.close()

        return render_template(
            "start_consultation.html",
            patients=patients
        )

    # =====================================
# PATIENT: JOIN WAITING CONSULTATION
# =====================================

    @app.route("/patient/join-consultation/<int:consultation_id>")
    @role_required("patient")
    def join_patient_consultation(consultation_id):

        conn = get_db()

        consultation = conn.execute("""
            SELECT room_id
            FROM consultations
            WHERE id = ?
            AND patient_id = ?
            AND status = 'Waiting'
        """, (
            consultation_id,
            session["user_id"]
        )).fetchone()

        if not consultation:
            conn.close()
            abort(404)

        room_id = consultation["room_id"]

        conn.execute("""
            UPDATE consultations
            SET status = 'Ongoing'
            WHERE id = ?
            AND patient_id = ?
            AND status = 'Waiting'
        """, (
            consultation_id,
            session["user_id"]
        ))

        conn.commit()
        conn.close()

        return redirect(url_for(
            "consultation",
            room=room_id
        ))



    return app

# =========================================
# SOCKET.IO: JOIN CONSULTATION ROOM
# =========================================

@socketio.on("join-room")
def handle_join_room(data):

    if not session.get("user_id"):

        emit("call-error", {
            "message": "Please sign in first."
        })

        return

    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()

    if not room or len(room) > 100:

        emit("call-error", {
            "message": "Invalid consultation room ID."
        })

        return

    role = session.get("role")

    if role not in ("doctor", "patient"):
        return

    join_room(room)

    emit("room-joined", {

        "room": room,

        "role": role,

        "message": "Successfully joined consultation room."

    })

    emit("peer-joined", {

        "role": role,

        "message": role + " joined the consultation."

    }, to=room, include_self=False)


# =========================================
# SOCKET.IO: WEBRTC OFFER
# =========================================

@socketio.on("offer")
def handle_offer(data):

    if not session.get("user_id"):
        return

    if session.get("role") != "doctor":
        return

    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()

    offer = data.get("offer")

    if room and len(room) <= 100 and offer:

        emit("receive-offer", {

            "offer": offer

        }, to=room, include_self=False)


# =========================================
# SOCKET.IO: WEBRTC ANSWER
# =========================================

@socketio.on("answer")
def handle_answer(data):

    if not session.get("user_id"):
        return

    if session.get("role") != "patient":
        return

    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()

    answer = data.get("answer")

    if room and len(room) <= 100 and answer:

        emit("receive-answer", {

            "answer": answer

        }, to=room, include_self=False)


# =========================================
# SOCKET.IO: ICE CANDIDATES
# =========================================

@socketio.on("ice-candidate")
def handle_ice_candidate(data):

    if not session.get("user_id"):
        return

    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()

    candidate = data.get("candidate")

    if room and len(room) <= 100 and candidate:

        emit("receive-ice-candidate", {

            "candidate": candidate

        }, to=room, include_self=False)


# =========================================
# SOCKET.IO: LEAVE ROOM
# =========================================

@socketio.on("leave-room")
def handle_leave_room(data):

    if not session.get("user_id"):
        return

    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()

    if room and len(room) <= 100:

        leave_room(room)

        emit("peer-left", {

            "message": "A participant has left the consultation."

        }, to=room)


# =========================================
# SOCKET.IO: DISCONNECT
# =========================================

@socketio.on("disconnect")
def handle_disconnect(reason=None):

    print(
        "MED04 participant disconnected:",
        request.sid
    )


# =========================================
# APPLICATION START
# =========================================

app = create_app()


if __name__ == "__main__":

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=True
    )
