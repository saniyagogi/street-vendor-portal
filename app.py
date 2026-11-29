from flask import Flask, render_template, request, redirect, url_for, send_from_directory, session
import os
from werkzeug.utils import secure_filename
import sqlite3

app = Flask(__name__)
app.secret_key = 'super_secret_admin_key_123'

DATABASE = 'vendors.db'
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    # Vendors Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id TEXT NOT NULL,
            name TEXT NOT NULL,
            phone TEXT,
            business TEXT,
            address TEXT,
            photo_url TEXT,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    # Messages Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            date_sent TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

with app.app_context():
    init_db()

app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ================= ROUTES =================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/vendors')
def vendors():
    search_query = request.args.get('search', '').lower()
    conn = get_db_connection()
    if search_query:
        vendors_data = conn.execute(
            "SELECT * FROM vendors WHERE (LOWER(name) LIKE ? OR LOWER(business) LIKE ?) AND status = 'Approved'", 
            ('%' + search_query + '%', '%' + search_query + '%')
        ).fetchall()
    else:
        vendors_data = conn.execute("SELECT * FROM vendors WHERE status = 'Approved' ORDER BY id DESC").fetchall()
    conn.close()
    return render_template('vendors.html', vendors=vendors_data)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        business = request.form.get('business_type')
        address = request.form.get('address')
        
        photo_file = request.files.get('photo')
        if photo_file and photo_file.filename != '':
            filename = secure_filename(photo_file.filename)
            photo_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            photo_url = f"/uploads/{filename}"
        else:
            photo_url = "https://cdn-icons-png.flaticon.com/512/3135/3135715.png"

        conn = get_db_connection()
        
        vendor_id = "VND-001"
        last_vendor = conn.execute('SELECT vendor_id FROM vendors ORDER BY id DESC LIMIT 1').fetchone()
        if last_vendor:
            last_id_str = last_vendor['vendor_id']
            try:
                vendor_id = f"VND-{int(last_id_str.split('-')[1]) + 1:03d}"
            except:
                pass

        conn.execute('INSERT INTO vendors (vendor_id, name, phone, business, address, photo_url, status) VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (vendor_id, name, phone, business, address, photo_url, 'Pending'))
        conn.commit()
        conn.close()
        
        return redirect(url_for('index'))

    return render_template('register.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/vendor/<vendor_id>')
def vendor_profile(vendor_id):
    conn = get_db_connection()
    vendor = conn.execute('SELECT * FROM vendors WHERE vendor_id = ?', (vendor_id,)).fetchone()
    conn.close()
    if vendor is None:
        return "Vendor Not Found", 404
    return render_template('profile.html', vendor=vendor)

@app.route('/schemes')
def schemes():
    return render_template('schemes.html')

# Contact Route (Updated for Messages)
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        
        conn = get_db_connection()
        conn.execute('INSERT INTO messages (name, email, message) VALUES (?, ?, ?)', 
                     (name, email, message))
        conn.commit()
        conn.close()
        
        # Simple success message
        return "<h2 style='text-align:center; margin-top:50px; font-family:sans-serif;'>Message Sent Successfully! <br><br><a href='/contact' style='color: #176B45;'>Go Back</a></h2>"
        
    return render_template('contact.html')

# ================= ADMIN ROUTES =================

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['is_admin'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return render_template('login.html', error="Invalid Credentials!")
            
    return render_template('login.html')

@app.route('/admin')
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))
        
    conn = get_db_connection()
    vendors_data = conn.execute("SELECT * FROM vendors ORDER BY id DESC").fetchall()
    messages_data = conn.execute("SELECT * FROM messages ORDER BY id DESC").fetchall()
    
    total_vendors = len(vendors_data)
    pending_count = sum(1 for v in vendors_data if v['status'] == 'Pending')
    approved_count = sum(1 for v in vendors_data if v['status'] == 'Approved')
    
    conn.close()
    
    return render_template('admin.html', vendors=vendors_data, total=total_vendors, pending=pending_count, approved=approved_count, messages=messages_data)

@app.route('/approve_vendor/<int:id>', methods=['POST'])
def approve_vendor(id):
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    conn = get_db_connection()
    conn.execute("UPDATE vendors SET status = 'Approved' WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/reject_vendor/<int:id>', methods=['POST'])
def reject_vendor(id):
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    conn = get_db_connection()
    conn.execute("UPDATE vendors SET status = 'Rejected' WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/delete_vendor/<int:id>', methods=['POST'])
def delete_vendor(id):
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM vendors WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/logout')
def logout():
    session.pop('is_admin', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)