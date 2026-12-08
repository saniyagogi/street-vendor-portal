from flask import Flask, render_template, request, redirect, url_for, session, flash
import csv
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'super_secret_admin_key_2024' 

CSV_FILE = 'vendors.csv'
UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure CSV has correct headers (Added Status)
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Name', 'Stall Name', 'Location', 'Contact', 'Image', 'Status'])

def read_vendors():
    vendor_list = []
    with open(CSV_FILE, mode='r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            clean_row = {k: (v.strip() if isinstance(v, str) else "") for k, v in row.items() if k}
            vendor_list.append(clean_row)
    return vendor_list

def write_vendors(vendors):
    with open(CSV_FILE, mode='w', newline='') as file:
        fieldnames = ['Name', 'Stall Name', 'Location', 'Contact', 'Image', 'Status']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(vendors)

# --- PUBLIC ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/schemes')
def schemes():
    return render_template('schemes.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        stall_name = request.form.get('stall_name')
        location = request.form.get('location')
        contact = request.form.get('contact')
        
        file = request.files.get('vendor_image')
        filename = "default.jpg"
        
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
        
        # New vendors are 'Pending' by default
        with open(CSV_FILE, mode='a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([name, stall_name, location, contact, filename, 'Pending'])
            
        return redirect(url_for('vendors'))
        
    return render_template('register.html')

@app.route('/vendors')
def vendors():
    # Only show APPROVED vendors to the public
    all_vendors = read_vendors()
    approved_vendors = [v for v in all_vendors if v.get('Status') == 'Approved']
    return render_template('vendors.html', vendors=approved_vendors)

# --- SCHEME DETAIL ROUTES ---
@app.route('/schemes/svanidhi')
def scheme_svanidhi():
    return render_template('scheme_details.html', scheme_name="PM SVANidhi Scheme", description="Micro-loans up to ₹50,000 to help street vendors resume their businesses post-COVID-19.")

@app.route('/schemes/ayushman')
def scheme_ayushman():
    return render_template('scheme_details.html', scheme_name="Ayushman Bharat", description="Health insurance coverage of ₹5 Lakh per family per year for secondary and tertiary care hospitalization.")

@app.route('/schemes/swss')
def scheme_swss():
    return render_template('scheme_details.html', scheme_name="SWSS Scheme 2024", description="Social Welfare Support Scheme providing direct financial aid and digital literacy training to urban vendors.")

# --- ADMIN ROUTES ---
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_logged_in' in session:
        return redirect(url_for('admin_dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == 'admin' and password == 'admin123':
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')
            
    return render_template('admin_login.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        flash('Please log in to access the admin area.', 'error')
        return redirect(url_for('admin_login'))
        
    # Show ALL vendors to admin
    all_vendors = read_vendors()
    return render_template('admin_dashboard.html', vendors=all_vendors)

@app.route('/approve/<int:index>')
def approve_vendor(index):
    if 'admin_logged_in' not in session: return redirect(url_for('admin_login'))
    
    vendors = read_vendors()
    if 0 <= index < len(vendors):
        vendors[index]['Status'] = 'Approved'
        write_vendors(vendors)
        flash('Vendor Approved successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/reject/<int:index>')
def reject_vendor(index):
    if 'admin_logged_in' not in session: return redirect(url_for('admin_login'))
    
    vendors = read_vendors()
    if 0 <= index < len(vendors):
        vendors[index]['Status'] = 'Rejected'
        write_vendors(vendors)
        flash('Vendor Rejected.', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/delete/<int:index>')
def delete_vendor(index):
    if 'admin_logged_in' not in session: return redirect(url_for('admin_login'))
    
    vendors = read_vendors()
    if 0 <= index < len(vendors):
        # Optionally: delete the image file here
        vendors.pop(index)
        write_vendors(vendors)
        flash('Vendor Deleted permanently.', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin_logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)