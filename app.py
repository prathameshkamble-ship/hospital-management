from flask import Flask, render_template, request, redirect
import sqlite3

app = Flask(__name__)
DB_NAME = "hospital.db"

# Disease mapping
DISEASE_MAPPING = {
    "Fever": {"department": "General", "medicine": ["Paracetamol", "Cough Syrup"]},
    "Toothache": {"department": "Dentistry", "medicine": ["Painkiller", "Antibiotic"]},
    "Headache": {"department": "Neurology", "medicine": ["Ibuprofen"]},
    "Bone Fracture": {"department": "Orthopedics", "medicine": ["Calcium", "Painkiller"]},
    "Other": {"department": "General", "medicine": ["Multivitamin"]}
}

# Initialize DB
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS patients (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        age INTEGER,
                        gender TEXT,
                        phone TEXT,
                        disease TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS doctors (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        specialty TEXT,
                        department TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS appointments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        patient_id INTEGER,
                        doctor_id INTEGER,
                        date TEXT,
                        time TEXT,
                        status TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS medicines (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        patient_id INTEGER,
                        dosage TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS bills (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        patient_id INTEGER,
                        amount INTEGER,
                        details TEXT
                    )''')
    conn.commit()
    conn.close()

init_db()

# Home
@app.route("/")
def index():
    return render_template("index.html")

# Patients
@app.route("/patients", methods=["GET", "POST"])
def manage_patients():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if request.method == "POST":
        cursor.execute(
            "INSERT INTO patients (name, age, gender, phone, disease) VALUES (?, ?, ?, ?, ?)",
            (request.form["name"], request.form["age"], request.form["gender"],
             request.form["phone"], request.form["disease"])
        )
        conn.commit()
        return redirect("/patients")
    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()
    conn.close()
    return render_template("patients.html", patients=patients)

# Delete patient
@app.route("/delete_patient/<int:id>")
def delete_patient(id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM patients WHERE id=?", (id,))
    cursor.execute("DELETE FROM appointments WHERE patient_id=?", (id,))
    cursor.execute("DELETE FROM medicines WHERE patient_id=?", (id,))
    cursor.execute("DELETE FROM bills WHERE patient_id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/patients")

# Doctors
@app.route("/doctors", methods=["GET", "POST"])
def manage_doctors():
    departments = ["Cardiology", "Orthopedics", "Dentistry", "Neurology", "General"]
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if request.method == "POST":
        cursor.execute(
            "INSERT INTO doctors (name, specialty, department) VALUES (?, ?, ?)",
            (request.form["name"], request.form["specialty"], request.form["department"])
        )
        conn.commit()
        return redirect("/doctors")
    cursor.execute("SELECT * FROM doctors")
    doctors = cursor.fetchall()
    conn.close()
    return render_template("doctors.html", doctors=doctors, departments=departments)

# Delete doctor
@app.route("/delete_doctor/<int:id>")
def delete_doctor(id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM doctors WHERE id=?", (id,))
    cursor.execute("DELETE FROM appointments WHERE doctor_id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/doctors")

# Appointments
@app.route("/appointments", methods=["GET", "POST"])
def manage_appointments():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()
    cursor.execute("SELECT * FROM doctors")
    doctors = cursor.fetchall()

    suggested_doctors = []
    suggested_medicines = []

    if request.method == "POST":
        patient_id = int(request.form.get("patient_id", 0))

        cursor.execute("SELECT disease FROM patients WHERE id=?", (patient_id,))
        disease_result = cursor.fetchone()
        disease = disease_result["disease"] if disease_result else "Other"

        mapping = DISEASE_MAPPING.get(disease, DISEASE_MAPPING["Other"])
        department = mapping["department"]
        suggested_medicines = mapping["medicine"]
        suggested_doctors = [d for d in doctors if d["department"] == department]

        if all(k in request.form for k in ["doctor_id", "date", "time"]):
            cursor.execute(
                "INSERT INTO appointments (patient_id, doctor_id, date, time, status) VALUES (?, ?, ?, ?, ?)",
                (patient_id, request.form["doctor_id"], request.form["date"], request.form["time"], "Booked")
            )
            conn.commit()
            for med in suggested_medicines:
                cursor.execute(
                    "INSERT INTO medicines (name, patient_id, dosage) VALUES (?, ?, ?)",
                    (med, patient_id, "As prescribed")
                )
            conn.commit()
            return redirect("/appointments")

    cursor.execute("SELECT * FROM appointments")
    appointments_raw = cursor.fetchall()
    appointments = []
    for a in appointments_raw:
        cursor.execute("SELECT name FROM patients WHERE id=?", (a["patient_id"],))
        patient_name = cursor.fetchone()["name"]
        cursor.execute("SELECT name, department FROM doctors WHERE id=?", (a["doctor_id"],))
        doctor_row = cursor.fetchone()
        doctor_name = doctor_row["name"]
        doctor_dept = doctor_row["department"]
        appointments.append({
            "id": a["id"],
            "patient": patient_name,
            "doctor": f"{doctor_name} ({doctor_dept})",
            "date": a["date"],
            "time": a["time"],
            "status": a["status"]
        })

    conn.close()
    return render_template("appointments.html",
                           patients=patients,
                           doctors=doctors,
                           appointments=appointments,
                           suggested_doctors=suggested_doctors,
                           suggested_medicines=suggested_medicines)

# Medicines
@app.route("/medicines", methods=["GET", "POST"])
def manage_medicines():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if request.method == "POST":
        cursor.execute(
            "INSERT INTO medicines (name, patient_id, dosage) VALUES (?, ?, ?)",
            (request.form["name"], request.form["patient_id"], request.form["dosage"])
        )
        conn.commit()
        return redirect("/medicines")
    cursor.execute("SELECT * FROM medicines")
    medicines_raw = cursor.fetchall()
    medicines = []
    for m in medicines_raw:
        cursor.execute("SELECT name FROM patients WHERE id=?", (m["patient_id"],))
        patient_name = cursor.fetchone()["name"]
        medicines.append({
            "id": m["id"],
            "name": m["name"],
            "patient": patient_name,
            "dosage": m["dosage"]
        })
    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()
    conn.close()
    return render_template("medicines.html", medicines=medicines, patients=patients)

# Billing
@app.route("/billing", methods=["GET", "POST"])
def manage_billing():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if request.method == "POST":
        cursor.execute(
            "INSERT INTO bills (patient_id, amount, details) VALUES (?, ?, ?)",
            (request.form["patient_id"], request.form["amount"], request.form["details"])
        )
        conn.commit()
        return redirect("/billing")
    cursor.execute("SELECT * FROM bills")
    bills_raw = cursor.fetchall()
    bills = []
    for b in bills_raw:
        cursor.execute("SELECT name FROM patients WHERE id=?", (b["patient_id"],))
        patient_name = cursor.fetchone()["name"]
        bills.append({
            "id": b["id"],
            "patient": patient_name,
            "amount": b["amount"],
            "details": b["details"]
        })
    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()
    conn.close()
    return render_template("billing.html", bills=bills, patients=patients)

# Reports
@app.route("/reports")
def reports():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM patients")
    total_patients = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM doctors")
    total_doctors = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM appointments")
    total_appointments = cursor.fetchone()[0]
    cursor.execute("SELECT SUM(amount) FROM bills")
    total_revenue = cursor.fetchone()[0] or 0
    conn.close()
    return render_template("reports.html", total_patients=total_patients,
                           total_doctors=total_doctors,
                           total_appointments=total_appointments,
                           total_revenue=total_revenue)

if __name__ == "__main__":
    app.run(debug=True)