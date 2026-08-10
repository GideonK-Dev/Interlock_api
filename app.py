import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import pymysql

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# --- Gmail SMTP Configuration ---
GMAIL_USER = 'gidyykarbolo@gmail.com'
GMAIL_APP_PASSWORD = 'kpqpotfcqfxlcnzf'  # 16-character Google App Password

# --- Database Config ---
DB_HOST = "mysql-gideonk.alwaysdata.net"
DB_USER = "gideonk"            
DB_PASS = "leyian_2005"  
DB_NAME = "gideonk_interlock"

def get_db():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

# --- Initialize Database Tables ---
def init_db():
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            # Appointments Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS appointments (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    patient_name VARCHAR(100) NOT NULL,
                    phone VARCHAR(20) NOT NULL,
                    email VARCHAR(255),
                    doctor_name VARCHAR(100) NOT NULL,
                    appointment_date DATE NOT NULL,
                    time_slot VARCHAR(50) NOT NULL,
                    ref_code VARCHAR(20) NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Subscribers Table for Newsletter
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS subscribers (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    subscribed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        conn.commit()
        conn.close()
    except Exception as e:
        print("Database Init Error:", e)

init_db()


# --- Direct Email Sending Function ---
def send_confirmation_email(recipient_email, patient_name, doctor_name, date, time_slot, ref_code):
    try:
        msg = MIMEMultipart()
        msg['From'] = f"Interlock Healthcare <{GMAIL_USER}>"
        msg['To'] = recipient_email
        msg['Subject'] = f"Appointment Confirmed - Interlock Healthcare ({ref_code})"

        body = f"""Hello {patient_name},

Thank you for booking an appointment with Interlock Healthcare!

Your booking details have been confirmed:
------------------------------------------
Reference Code: {ref_code}
Doctor / Specialty: {doctor_name}
Date: {date}
Time Slot: {time_slot}
------------------------------------------

If you need to make any changes or have questions, please reach out to our team.

Warm regards,
Interlock Healthcare Team
"""
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, recipient_email, msg.as_string())
        server.quit()

        print(f"✅ Success: Email dispatched to {recipient_email}")
        return True
    except Exception as e:
        print(f"❌ SMTP Email Error: {e}")
        return False


# --- API Routes ---

@app.route("/", methods=["GET"])
@app.route("/api", methods=["GET"])
def home():
    return jsonify({"message": "Interlock Healthcare API is active!"})


# 1. POST /api/appointments
@app.route("/appointments", methods=["POST", "OPTIONS"])
@app.route("/api/appointments", methods=["POST", "OPTIONS"])
def book_appointment():
    if request.method == "OPTIONS":
        return jsonify({"status": "OK"}), 200

    try:
        data = request.json or {}

        patient_name = data.get("fullName") or data.get("name") or data.get("patient_name")
        phone = data.get("phone")
        email = data.get("email")
        doctor_name = data.get("department") or data.get("doctor") or data.get("doctor_name")
        raw_date = data.get("date") or data.get("appointment_date")
        time_slot = data.get("time") or data.get("time_slot")
        ref_code = data.get("refCode") or data.get("ref_code") or f"REF-{random.randint(10000, 99999)}"

        if not all([patient_name, phone, doctor_name, raw_date, time_slot]):
            return jsonify({"success": False, "message": "Missing required fields"}), 400

        formatted_date = raw_date
        if raw_date and "/" in raw_date:
            try:
                formatted_date = datetime.strptime(raw_date, "%m/%d/%Y").strftime("%Y-%m-%d")
            except Exception:
                pass

        conn = get_db()
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO appointments (patient_name, phone, email, doctor_name, appointment_date, time_slot, ref_code)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (patient_name, phone, email, doctor_name, formatted_date, time_slot, ref_code))
        conn.commit()
        conn.close()

        # Send confirmation email
        if email:
            send_confirmation_email(email, patient_name, doctor_name, formatted_date, time_slot, ref_code)

        return jsonify({
            "success": True, 
            "message": "Appointment booked successfully!", 
            "refCode": ref_code
        }), 201

    except Exception as e:
        print("Booking Error:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


    # --- GET /api/doctors (Fetch all doctors for React) ---
@app.route("/doctors", methods=["GET"])
@app.route("/api/doctors", methods=["GET"])
def get_doctors():
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM doctors ORDER BY id ASC")
            doctors = cursor.fetchall()
        conn.close()
        return jsonify({"success": True, "data": doctors}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# --- POST /api/doctors (Add a new doctor dynamically) ---
@app.route("/doctors", methods=["POST", "OPTIONS"])
@app.route("/api/doctors", methods=["POST", "OPTIONS"])
def add_doctor():
    if request.method == "OPTIONS":
        return jsonify({"status": "OK"}), 200

    try:
        data = request.json or {}

        name = data.get("name")
        specialty = data.get("specialty")
        experience = data.get("experience", "5+ Years")
        education = data.get("education", "M.D.")
        hours = data.get("hours", "09:00 AM - 05:00 PM")
        image_url = data.get("image_url", "https://images.unsplash.com/photo-1622253692010-333f2da6031d")
        bio = data.get("bio", "Dedicated healthcare specialist committed to patient care.")

        if not name or not specialty:
            return jsonify({"success": False, "message": "Name and specialty are required"}), 400

        conn = get_db()
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO doctors (name, specialty, experience, education, hours, image_url, bio)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (name, specialty, experience, education, hours, image_url, bio))
        conn.commit()
        conn.close()

        return jsonify({"success": True, "message": f"Doctor {name} added successfully!"}), 201

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# 2. POST /api/subscribe - Newsletter Signup
@app.route("/subscribe", methods=["POST", "OPTIONS"])
@app.route("/api/subscribe", methods=["POST", "OPTIONS"])
def subscribe():
    if request.method == "OPTIONS":
        return jsonify({"status": "OK"}), 200

    try:
        data = request.json or {}
        email = data.get("email")

        if not email or "@" not in email:
            return jsonify({
                "success": False, 
                "message": "A valid email address is required"
            }), 400

        conn = get_db()
        with conn.cursor() as cursor:
            # INSERT IGNORE prevents duplicate error if email already exists
            sql = "INSERT IGNORE INTO subscribers (email) VALUES (%s)"
            cursor.execute(sql, (email,))
        conn.commit()
        conn.close()

        return jsonify({
            "success": True, 
            "message": "Subscribed successfully!"
        }), 200

    except Exception as e:
        print("Subscribe Error:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


# 3. GET /api/subscribers - View Subscribers
@app.route("/subscribers", methods=["GET"])
@app.route("/api/subscribers", methods=["GET"])
def get_subscribers():
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM subscribers ORDER BY id DESC")
            subscribers = cursor.fetchall()
        conn.close()
        return jsonify({"success": True, "data": subscribers}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)