
import sqlite3

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session
)

from werkzeug.security import generate_password_hash, check_password_hash


# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = "docdiet-development-secret-key"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = sqlite3.connect('docdiet.db')

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():

    connection = get_db_connection()

    # ======================================
    # DIET MASTER TABLE
    # ======================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS diet_master (

            diet_id INTEGER PRIMARY KEY AUTOINCREMENT,
            diet_name TEXT NOT NULL,
            diet_category TEXT NOT NULL,
            description TEXT,
            recommended_foods TEXT,
            foods_to_avoid TEXT,
            status TEXT DEFAULT 'Active'

        )
    """)


    # ======================================
    # PATIENT TABLE
    # ======================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patients (

            patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password TEXT NOT NULL,
            approval_status TEXT DEFAULT 'Pending'

        )
    """)


    # ======================================
    # PATIENT HEALTH INFORMATION TABLE
    # ======================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patient_health (

            health_id INTEGER PRIMARY KEY AUTOINCREMENT,

            patient_id INTEGER UNIQUE NOT NULL,

            blood_sugar TEXT,
            blood_pressure TEXT,
            cholesterol TEXT,

            height REAL,
            weight REAL,

            allergies TEXT,
            medical_conditions TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (patient_id)
            REFERENCES patients(patient_id)

        )
    """)
    
    
    # ======================================
    # PATIENT DIET ASSIGNMENT TABLE
    # ======================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patient_diet_assignments (

            assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,

            patient_id INTEGER UNIQUE NOT NULL,

            diet_id INTEGER NOT NULL,

            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (patient_id)
                REFERENCES patients(patient_id),

            FOREIGN KEY (diet_id)
                REFERENCES diet_master(diet_id)

        )
    """)



    connection.commit()

    connection.close()


# ==========================================
# DOCTOR LOGIN
# ==========================================

@app.route('/doctor-login', methods=['GET', 'POST'])
def doctor_login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        # TEMPORARY DEVELOPMENT CREDENTIALS
        if username == 'doctor' and password == 'DocDiet@123':

            session['doctor_logged_in'] = True

            return redirect(url_for('doctor_dashboard'))

        else:

            return render_template(
                'doctor_login.html',
                error="Invalid username or password."
            )

    return render_template('doctor_login.html')


# ==========================================
# DOCTOR DASHBOARD
# ==========================================

@app.route('/doctor-dashboard')
def doctor_dashboard():

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):

        return redirect(url_for('doctor_login'))

    connection = get_db_connection()

    # FETCH ALL REGISTERED PATIENTS
    patients = connection.execute("""
        SELECT
            patient_id,
            full_name,
            email,
            phone,
            approval_status
        FROM patients
        ORDER BY patient_id DESC
    """).fetchall()

    # COUNT TOTAL PATIENTS
    total_patients = connection.execute(
        'SELECT COUNT(*) FROM patients'
    ).fetchone()[0]

    # COUNT PENDING APPROVALS
    pending_patients = connection.execute("""
        SELECT COUNT(*)
        FROM patients
        WHERE approval_status = 'Pending'
    """).fetchone()[0]

    # COUNT TOTAL DIET PLANS
    total_diets = connection.execute(
        'SELECT COUNT(*) FROM diet_master'
    ).fetchone()[0]

    connection.close()

    # SEND DATA TO DOCTOR DASHBOARD
    return render_template(

        'doctor_dashboard.html',

        total_patients=total_patients,

        pending_patients=pending_patients,

        total_diets=total_diets,

        patients=patients

    )



# ==========================================
# UPDATE PATIENT APPROVAL STATUS
# ==========================================

@app.route('/update-patient-status/<int:patient_id>', methods=['POST'])
def update_patient_status(patient_id):

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):
        return redirect(url_for('doctor_login'))

    # GET STATUS FROM HTML FORM
    new_status = request.form.get('status')

    # ALLOW ONLY APPROVED OR REJECTED
    if new_status not in ['Approved', 'Rejected']:
        return "Invalid patient status", 400

    connection = get_db_connection()

    # CHECK WHETHER PATIENT EXISTS
    patient = connection.execute(
        'SELECT patient_id FROM patients WHERE patient_id = ?',
        (patient_id,)
    ).fetchone()

    if patient is None:
        connection.close()
        return "Patient not found", 404

    # UPDATE PATIENT STATUS
    connection.execute("""
        UPDATE patients
        SET approval_status = ?
        WHERE patient_id = ?
    """, (new_status, patient_id))

    connection.commit()
    connection.close()

    # RETURN TO DOCTOR DASHBOARD
    return redirect(url_for('doctor_dashboard'))


# ==========================================
# DOCTOR LOGOUT
# ==========================================

@app.route('/doctor-logout')
def doctor_logout():

    session.pop('doctor_logged_in', None)

    return redirect(url_for('doctor_login'))


# ==========================================
# HOME PAGE
# ==========================================

@app.route('/')
def home():

    return render_template('index.html')


# ==========================================
# ABOUT PAGE
# ==========================================

@app.route('/about')
def about():

    return "This is our DocDiet Application."


# ==========================================
# CONTACT PAGE
# ==========================================

@app.route('/contact')
def contact():

    return "Contact the Administrator."


# ==========================================
# PATIENT MANAGEMENT
# ==========================================


@app.route('/patients')
def patients():

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):
        return redirect(url_for('doctor_login'))

    # CONNECT TO DATABASE
    connection = get_db_connection()

    # FETCH ALL REGISTERED PATIENTS
    patients = connection.execute("""
        SELECT
            patient_id,
            full_name,
            email,
            phone,
            approval_status
        FROM patients
        ORDER BY patient_id DESC
    """).fetchall()

    connection.close()

    # SEND PATIENT RECORDS TO HTML
    return render_template(
        'patients.html',
        patients=patients
    )


# ==========================================
# PATIENT DETAILS AND DIET ASSIGNMENT
# ==========================================

@app.route('/patient-details/<int:patient_id>')
def patient_details(patient_id):

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):
        return redirect(url_for('doctor_login'))

    connection = get_db_connection()

    # FETCH PATIENT DETAILS
    patient = connection.execute("""
        SELECT *
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,)).fetchone()

    if patient is None:
        connection.close()
        return "Patient not found", 404

    # FETCH PATIENT HEALTH INFORMATION
    health = connection.execute("""
        SELECT *
        FROM patient_health
        WHERE patient_id = ?
    """, (patient_id,)).fetchone()

    # FETCH ACTIVE DIET PLANS
    diets = connection.execute("""
        SELECT *
        FROM diet_master
        WHERE status = 'Active'
        ORDER BY diet_name
    """).fetchall()

    # FETCH CURRENTLY ASSIGNED DIET
    assigned_diet = connection.execute("""
        SELECT
            pda.assignment_id,
            pda.assigned_at,
            dm.diet_id,
            dm.diet_name,
            dm.diet_category,
            dm.description,
            dm.recommended_foods,
            dm.foods_to_avoid
        FROM patient_diet_assignments pda
        JOIN diet_master dm
            ON pda.diet_id = dm.diet_id
        WHERE pda.patient_id = ?
    """, (patient_id,)).fetchone()

    connection.close()

    return render_template(
        'patient_details.html',
        patient=patient,
        health=health,
        diets=diets,
        assigned_diet=assigned_diet
    )


# ==========================================
# ASSIGN DIET TO PATIENT
# ==========================================

@app.route('/assign-diet/<int:patient_id>', methods=['POST'])
def assign_diet(patient_id):

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):
        return redirect(url_for('doctor_login'))

    # GET SELECTED DIET ID
    diet_id = request.form.get('diet_id')

    # VALIDATE DIET ID
    try:
        diet_id = int(diet_id)
    except (TypeError, ValueError):
        return "Please select a valid diet plan.", 400

    connection = get_db_connection()

    # CHECK WHETHER PATIENT EXISTS
    patient = connection.execute("""
        SELECT patient_id
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,)).fetchone()

    if patient is None:
        connection.close()
        return "Patient not found.", 404

    # CHECK WHETHER SELECTED DIET IS ACTIVE
    diet = connection.execute("""
        SELECT diet_id
        FROM diet_master
        WHERE diet_id = ?
        AND status = 'Active'
    """, (diet_id,)).fetchone()

    if diet is None:
        connection.close()
        return "Selected diet is not available.", 400

    # INSERT OR UPDATE PATIENT DIET ASSIGNMENT
    connection.execute("""
        INSERT INTO patient_diet_assignments (
            patient_id,
            diet_id
        )
        VALUES (?, ?)

        ON CONFLICT(patient_id)
        DO UPDATE SET
            diet_id = excluded.diet_id,
            assigned_at = CURRENT_TIMESTAMP
    """, (patient_id, diet_id))

    connection.commit()
    connection.close()

    # RETURN TO PATIENT DETAILS PAGE
    return redirect(
        url_for('patient_details', patient_id=patient_id)
    )


# ==========================================
# PATIENT REGISTRATION
# ==========================================

@app.route('/patient-register', methods=['GET', 'POST'])
def patient_register():

    if request.method == 'POST':

        # GET FORM DATA
        full_name = request.form['full_name'].strip()

        email = request.form['email'].strip().lower()

        phone = request.form['phone'].strip()

        password = request.form['password']

        confirm_password = request.form['confirm_password']

        # CHECK PASSWORD MATCH
        if password != confirm_password:

            return render_template(
                'patient_register.html',
                error="Passwords do not match."
            )

        # CHECK PASSWORD LENGTH
        if len(password) < 8:

            return render_template(
                'patient_register.html',
                error="Password must contain at least 8 characters."
            )

        connection = get_db_connection()

        # CHECK EXISTING EMAIL
        existing_patient = connection.execute(
            'SELECT patient_id FROM patients WHERE email = ?',
            (email,)
        ).fetchone()

        if existing_patient:

            connection.close()

            return render_template(
                'patient_register.html',
                error="This email is already registered."
            )

        # HASH PASSWORD
        hashed_password = generate_password_hash(password)

        # INSERT PATIENT DETAILS
        connection.execute("""
            INSERT INTO patients
            (
                full_name,
                email,
                phone,
                password,
                approval_status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (

            full_name,
            email,
            phone,
            hashed_password,
            'Pending'

        ))

        connection.commit()

        connection.close()

        return render_template(
            'patient_register.html',
            success="Registration submitted successfully. Please wait for Doctor approval."
        )

    return render_template('patient_register.html')





# ==========================================
# PATIENT LOGIN
# ==========================================

@app.route('/patient-login', methods=['GET', 'POST'])
def patient_login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        connection = get_db_connection()

        patient = connection.execute("""
            SELECT patient_id, full_name, email, password, approval_status
            FROM patients
            WHERE email = ?
        """, (email,)).fetchone()

        connection.close()

        # CHECK WHETHER PATIENT EXISTS
        if patient is None:
            return render_template(
                'patient_login.html',
                error="Invalid email or password."
            )

        # VERIFY PASSWORD
        if not check_password_hash(patient['password'], password):
            return render_template(
                'patient_login.html',
                error="Invalid email or password."
            )

        # CHECK DOCTOR APPROVAL
        if patient['approval_status'] == 'Pending':
            return render_template(
                'patient_login.html',
                error="Your registration is waiting for doctor approval."
            )

        if patient['approval_status'] != 'Approved':
            return render_template(
                'patient_login.html',
                error="Your account has been disapproved. Please contact the doctor."
            )

        # CREATE PATIENT SESSION
        session.pop('doctor_logged_in', None)

        session['patient_logged_in'] = True
        session['patient_id'] = patient['patient_id']
        session['patient_name'] = patient['full_name']

        return redirect(url_for('patient_dashboard'))

    # DISPLAY LOGIN PAGE AND URL ERROR MESSAGE
    return render_template(
        'patient_login.html',
        error=request.args.get('error')
    )


# ==========================================
# PATIENT DASHBOARD
# ==========================================

@app.route('/patient-dashboard')
def patient_dashboard():

    # CHECK PATIENT LOGIN
    if not session.get('patient_logged_in'):
        return redirect(url_for('patient_login'))

    connection = get_db_connection()

    # FETCH LOGGED-IN PATIENT DETAILS
    patient = connection.execute("""
        SELECT
            patient_id,
            full_name,
            email,
            phone,
            approval_status
        FROM patients
        WHERE patient_id = ?
    """, (session['patient_id'],)).fetchone()

    # CHECK WHETHER PATIENT EXISTS
    if patient is None:
        connection.close()

        session.pop('patient_logged_in', None)
        session.pop('patient_id', None)
        session.pop('patient_name', None)

        return redirect(url_for('patient_login'))

    # CHECK CURRENT APPROVAL STATUS
    if patient['approval_status'] != 'Approved':
        connection.close()

        session.pop('patient_logged_in', None)
        session.pop('patient_id', None)
        session.pop('patient_name', None)

        return redirect(
            url_for(
                'patient_login',
                error="Your account is no longer approved. Please contact the doctor."
            )
        )

    # FETCH DIET ASSIGNED TO THIS PATIENT
    assigned_diet = connection.execute("""
        SELECT
            pda.assigned_at,
            dm.diet_id,
            dm.diet_name,
            dm.diet_category,
            dm.description,
            dm.recommended_foods,
            dm.foods_to_avoid
        FROM patient_diet_assignments pda
        JOIN diet_master dm
            ON pda.diet_id = dm.diet_id
        WHERE pda.patient_id = ?
    """, (session['patient_id'],)).fetchone()

    connection.close()

    # DISPLAY PATIENT DASHBOARD
    return render_template(
        'patient_dashboard.html',
        patient=patient,
        assigned_diet=assigned_diet
    )


# ==========================================
# PATIENT HEALTH INFORMATION
# ==========================================

@app.route('/patient-health', methods=['GET', 'POST'])
def patient_health():

    # CHECK PATIENT LOGIN
    if not session.get('patient_logged_in'):
        return redirect(url_for('patient_login'))

    connection = get_db_connection()

    # VERIFY PATIENT ACCOUNT
    patient = connection.execute("""
        SELECT patient_id, full_name, approval_status
        FROM patients
        WHERE patient_id = ?
    """, (session['patient_id'],)).fetchone()

    if patient is None or patient['approval_status'] != 'Approved':

        connection.close()

        session.pop('patient_logged_in', None)
        session.pop('patient_id', None)
        session.pop('patient_name', None)

        return redirect(url_for('patient_login'))

    # FETCH EXISTING HEALTH INFORMATION
    health = connection.execute("""
        SELECT *
        FROM patient_health
        WHERE patient_id = ?
    """, (session['patient_id'],)).fetchone()

    # SAVE HEALTH INFORMATION
    if request.method == 'POST':

        blood_sugar = request.form.get('blood_sugar', '').strip()
        blood_pressure = request.form.get('blood_pressure', '').strip()
        cholesterol = request.form.get('cholesterol', '').strip()
        height = request.form.get('height') or None
        weight = request.form.get('weight') or None
        allergies = request.form.get('allergies', '').strip()
        medical_conditions = request.form.get('medical_conditions', '').strip()

        try:
            height = float(height) if height else None
            weight = float(weight) if weight else None

            if height is not None and height <= 0:
                raise ValueError

            if weight is not None and weight <= 0:
                raise ValueError

        except ValueError:

            connection.close()

            return render_template(
                'patient_health.html',
                patient=patient,
                health=health,
                error="Please enter valid height and weight values."
            )

        # INSERT OR UPDATE HEALTH RECORD
        connection.execute("""
            INSERT INTO patient_health (
                patient_id,
                blood_sugar,
                blood_pressure,
                cholesterol,
                height,
                weight,
                allergies,
                medical_conditions
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(patient_id)
            DO UPDATE SET
                blood_sugar = excluded.blood_sugar,
                blood_pressure = excluded.blood_pressure,
                cholesterol = excluded.cholesterol,
                height = excluded.height,
                weight = excluded.weight,
                allergies = excluded.allergies,
                medical_conditions = excluded.medical_conditions,
                created_at = CURRENT_TIMESTAMP
        """, (
            session['patient_id'],
            blood_sugar,
            blood_pressure,
            cholesterol,
            height,
            weight,
            allergies,
            medical_conditions
        ))

        connection.commit()

        # FETCH UPDATED RECORD
        health = connection.execute("""
            SELECT *
            FROM patient_health
            WHERE patient_id = ?
        """, (session['patient_id'],)).fetchone()

        connection.close()

        return render_template(
            'patient_health.html',
            patient=patient,
            health=health,
            success="Your health information has been saved successfully."
        )

    connection.close()

    return render_template(
        'patient_health.html',
        patient=patient,
        health=health
    )

# ==========================================
# PATIENT LOGOUT
# ==========================================

@app.route('/patient-logout')
def patient_logout():

    session.pop('patient_logged_in', None)
    session.pop('patient_id', None)
    session.pop('patient_name', None)

    return redirect(url_for('patient_login'))
# ==========================================
# DIET MASTER DATA
# ==========================================

@app.route('/diet-master', methods=['GET', 'POST'])
def diet_master():

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):
        return redirect(url_for('doctor_login'))

    # CHECK FORM SUBMISSION
    if request.method == 'POST':

        diet_name = request.form['diet_name']

        diet_category = request.form['diet_category']

        description = request.form['description']

        recommended_foods = request.form['recommended_foods']

        foods_to_avoid = request.form['foods_to_avoid']

        status = request.form['status']

        connection = get_db_connection()

        connection.execute("""
            INSERT INTO diet_master
            (
                diet_name,
                diet_category,
                description,
                recommended_foods,
                foods_to_avoid,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (

            diet_name,
            diet_category,
            description,
            recommended_foods,
            foods_to_avoid,
            status

        ))

        connection.commit()

        connection.close()

        return redirect(url_for('diet_master'))

    # FETCH ALL DIET RECORDS
    connection = get_db_connection()

    diets = connection.execute(
        'SELECT * FROM diet_master'
    ).fetchall()

    connection.close()

    # DISPLAY DIET MASTER PAGE
    return render_template(
        'diet_master.html',
        diets=diets
    )

# ==========================================
# EDIT DIET
# ==========================================

@app.route('/edit-diet/<int:diet_id>', methods=['GET', 'POST'])
def edit_diet(diet_id):

    # CHECK DOCTOR LOGIN
    if not session.get('doctor_logged_in'):
        return redirect(url_for('doctor_login'))

    connection = get_db_connection()
    if request.method == 'POST':

        diet_name = request.form['diet_name']

        diet_category = request.form['diet_category']

        description = request.form['description']

        recommended_foods = request.form['recommended_foods']

        foods_to_avoid = request.form['foods_to_avoid']

        status = request.form['status']

        connection.execute("""
            UPDATE diet_master

            SET
                diet_name = ?,
                diet_category = ?,
                description = ?,
                recommended_foods = ?,
                foods_to_avoid = ?,
                status = ?

            WHERE diet_id = ?

        """, (

            diet_name,
            diet_category,
            description,
            recommended_foods,
            foods_to_avoid,
            status,
            diet_id

        ))

        connection.commit()

        connection.close()

        return redirect(url_for('diet_master'))

    # FETCH EXISTING DIET
    diet = connection.execute(
        'SELECT * FROM diet_master WHERE diet_id = ?',
        (diet_id,)
    ).fetchone()

    connection.close()

    if diet is None:

        return "Diet record not found", 404

    return render_template(
        'edit_diet.html',
        diet=diet
    )


# ==========================================
# START APPLICATION
# ==========================================

if __name__ == '__main__':

    print("DocDiet application starting...")

    create_tables()

    app.run(debug=True)
