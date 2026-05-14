from flask import Flask, render_template, request, redirect, url_for, jsonify
import mysql.connector
import pytesseract
from werkzeug.utils import secure_filename
import os
import tempfile
import logging
from io import BytesIO
from PIL import Image
from datetime import datetime
import re
import nltk
from nltk.tokenize import word_tokenize, sent_tokenize
import base64

# Set the NLTK data path
nltk.data.path.append('C:\\nltk_data')

# Download NLTK data files (only need to run once)
nltk.download('punkt_tab', download_dir='C:\\nltk_data')

app = Flask(__name__)

# Specify the path to the Tesseract executable
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Make sure the password is correct
    'database': 'visitordb'  # Your database name in phpMyAdmin
}

# Set allowed extensions for file uploads
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    """Check if the uploaded file is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_db_connection():
    """Create a database connection."""
    try:
        connection = mysql.connector.connect(**db_config)
        if connection.is_connected():
            logging.info("Successfully connected to the database.")
        return connection
    except mysql.connector.Error as err:
        logging.error(f"Error: {err}")
        return None

def extract_fields_from_ocr(ocr_result):
    # Tokenize the OCR result into sentences
    sentences = sent_tokenize(ocr_result)

    # Define keywords for identifying fields
    name_keywords = ['name', 'full name']
    address_keywords = ['address', 'residence']
    contact_keywords = ['contact', 'phone', 'mobile', 'tel']

    # Initialize variables to store extracted fields
    name = None
    address = None
    contact = None

    # Iterate through sentences to find fields
    for sentence in sentences:
        words = word_tokenize(sentence.lower())
        if any(keyword in words for keyword in name_keywords):
            name = sentence
        elif any(keyword in words for keyword in address_keywords):
            address = sentence
        elif any(keyword in words for keyword in contact_keywords):
            contact = sentence

    return {
        "name": name,
        "address": address,
        "contact": contact
    }

@app.route('/')
def home():
    """Render the home page."""
    return render_template('home.html')

@app.route('/verify_login', methods=['GET', 'POST'])
def records_login():
    """Handle user login for record access."""
    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']
        if name == "admin" and password == "password123":
            return redirect(url_for('record'))
        else:
            error = "Invalid name or password. Please try again."
            return render_template('records_login.html', error=error)
    return render_template('records_login.html')

@app.route('/record')
def record():
    """Render the record service page."""
    return render_template('record.html')

@app.route('/registration', methods=['GET', 'POST'])
def registration():
    """Render the registration page and handle form submission."""
    if request.method == 'POST':
        visitorName = request.form['visitorName']
        age = request.form['age']
        email = request.form['email']
        purpose = request.form['purpose']

        # Insert the data into the database
        try:
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                cursor.execute(
                    "INSERT INTO visitors (name, age, email, purpose, mode_of_registration) VALUES (%s, %s, %s, %s, %s)",
                    (visitorName, age, email, purpose, 'registration')
                )
                connection.commit()
                cursor.close()
                connection.close()

                print("Data inserted successfully!")  # Debug message
                return redirect(url_for('home'))
            else:
                return "Database connection error"
        except Exception as e:
            print(f"Error: {e}")  # Print any error that occurs
            return "There was an error inserting the data."

    return render_template('registration.html')

@app.route('/hardcopy', methods=['GET', 'POST'])
def hardcopy():
    extracted_details = ""
    purpose = ""

    if request.method == 'POST':
        purpose = request.form.get('purpose')
        try:
            # Here you can add any logic to handle the purpose of the visit
            # For now, we just set the extracted_details to a placeholder value
            extracted_details = "Details extracted from the hardcopy."

            # Insert the extracted details and purpose into the database
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                cursor.execute(
                    "INSERT INTO visitors (name, purpose, mode_of_registration) VALUES (%s, %s, %s)",
                    (extracted_details, purpose, 'hardcopy')
                )
                connection.commit()
                cursor.close()
                connection.close()

                return render_template('hardcopy.html', extracted_details=extracted_details, purpose=purpose)
            else:
                return jsonify({'status': 'error', 'message': 'Database connection failed.'})

        except Exception as e:
            print(f"Error: {e}")
            return jsonify({'status': 'error', 'message': 'An error occurred while processing the request.'})

    return render_template('hardcopy.html', extracted_details=extracted_details, purpose=purpose)  # Serve the page for GET requests

@app.route('/hardcopy_record')
def hardcopy_record():
    """Retrieve and display hardcopy records."""
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT id, name, purpose, mode_of_registration, checkin_time, checkout_time FROM visitors WHERE mode_of_registration = 'hardcopy'")
            records = cursor.fetchall()
            cursor.close()
            connection.close()
        else:
            records = []
    except Exception as e:
        print(f"Error retrieving data: {e}")
        records = []

    return render_template('hardcopy_record.html', records=records)

@app.route('/softcopy', methods=['GET', 'POST'])
def softcopy():
    """Render the softcopy page and handle image uploads or camera capture."""
    extracted_details = ""
    purpose = ""

    # Ensure the uploads directory exists
    if not os.path.exists('uploads'):
        os.makedirs('uploads')

    if request.method == 'POST':
        purpose = request.form.get('purpose')
        if 'file' in request.files:
            file = request.files['file']
            if file and allowed_file(file.filename):
                # Handle file upload
                file_path = os.path.join('uploads', secure_filename(file.filename))
                file.save(file_path)

                # Perform OCR on the uploaded file
                ocr_result = pytesseract.image_to_string(file_path)

                # Extract specific fields from the OCR result
                extracted_details = ocr_result

                # Insert the extracted details into the database
                connection = get_db_connection()
                if connection:
                    cursor = connection.cursor()
                    cursor.execute(
                        "INSERT INTO visitors (name, purpose, mode_of_registration) VALUES (%s, %s, %s)",
                        (extracted_details, purpose, 'softcopy')
                    )
                    connection.commit()
                    cursor.close()
                    connection.close()

                return render_template('softcopy.html', extracted_details=extracted_details, purpose=purpose)

    return render_template('softcopy.html', extracted_details=extracted_details, purpose=purpose)

@app.route('/registration_record')
def registration_record():
    """Retrieve and display registration records."""
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT id, name, purpose, mode_of_registration, checkin_time, checkout_time FROM visitors WHERE mode_of_registration = 'registration'")
            records = cursor.fetchall()
            cursor.close()
            connection.close()
        else:
            records = []
    except Exception as e:
        print(f"Error retrieving data: {e}")
        records = []

    return render_template('registration_record.html', visitors=records)

@app.route('/softcopy_record')
def softcopy_record():
    """Retrieve and display softcopy records."""
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT id, name, purpose, mode_of_registration, checkin_time, checkout_time FROM visitors WHERE mode_of_registration = 'softcopy'")
            records = cursor.fetchall()
            cursor.close()
            connection.close()
        else:
            records = []
    except Exception as e:
        print(f"Error retrieving data: {e}")
        records = []

    return render_template('softcopy_record.html', records=records)

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    """Render the feedback page and handle form submission."""
    if request.method == 'POST':
        email = request.form['email']
        message = request.form['message']
        
        # Logic to handle the feedback submission
        try:
            # You can send the feedback via email, store it in a database, etc.
            print(f"Feedback received from {email}: {message}")
            # For this example, we just print it to the console

            # Redirect to a thank you page or back to the home page after submission
            return redirect(url_for('home'))
        except Exception as e:
            print(f"Error: {e}")  # Print any error that occurs
            return "There was an error submitting your feedback."

    return render_template('feedback.html')

@app.route('/checkin')
def checkin():
    """Render the check-in page."""
    return render_template('checkin.html')

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    """Render the checkout page and handle check-out actions."""
    if request.method == 'POST':
        visitor_id = request.form.get('visitor_id')
        action = request.form.get('action')

        if action == 'check_out':
            # Update the check-out time for the visitor
            try:
                connection = get_db_connection()
                if connection:
                    cursor = connection.cursor()
                    cursor.execute(
                        "UPDATE visitors SET checkout_time = %s WHERE id = %s",
                        (datetime.now(), visitor_id)
                    )
                    connection.commit()
                    cursor.close()
                    connection.close()
            except Exception as e:
                print(f"Error: {e}")
                return "There was an error updating the check-out time."

        elif action == 'edit':
            # Redirect to the edit page
            return redirect(url_for('edit_visitor', visitor_id=visitor_id))

    # Fetch the visitor details from the database
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT id, name, purpose, mode_of_registration, checkin_time, checkout_time FROM visitors")
            visitors = cursor.fetchall()
            cursor.close()
            connection.close()
        else:
            visitors = []
    except Exception as e:
        print(f"Error retrieving data: {e}")
        visitors = []

    return render_template('checkout.html', visitors=visitors)

@app.route('/edit_visitor/<int:visitor_id>', methods=['GET', 'POST'])
def edit_visitor(visitor_id):
    """Render the edit visitor page and handle form submission."""
    if request.method == 'POST':
        name = request.form['name']
        purpose = request.form['purpose']
        mode_of_registration = request.form['mode_of_registration']
        checkout_time = request.form.get('checkout_time', None)

        # Update the visitor details in the database
        try:
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                if checkout_time:
                    cursor.execute(
                        "UPDATE visitors SET name = %s, purpose = %s, mode_of_registration = %s, checkout_time = %s WHERE id = %s",
                        (name, purpose, mode_of_registration, datetime.now(), visitor_id)
                    )
                else:
                    cursor.execute(
                        "UPDATE visitors SET name = %s, purpose = %s, mode_of_registration = %s WHERE id = %s",
                        (name, purpose, mode_of_registration, visitor_id)
                    )
                connection.commit()
                cursor.close()
                connection.close()

                return redirect(url_for('checkout'))
            else:
                return "Database connection error"
        except Exception as e:
            print(f"Error: {e}")
            return "There was an error updating the data."

    # Fetch the visitor details from the database
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM visitors WHERE id = %s", (visitor_id,))
            visitor = cursor.fetchone()
            cursor.close()
            connection.close()
        else:
            visitor = None
    except Exception as e:
        print(f"Error retrieving data: {e}")
        visitor = None

    return render_template('edit_visitor.html', visitor=visitor)

@app.errorhandler(404)
def page_not_found(e):
    """Render a custom 404 page.""" 
    return render_template('404.html'), 404  # Make sure to create a 404.html template

if __name__ == '__main__':
    app.run(debug=True)
