from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'campus-craft-secret-key-2024'

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User:
    def __init__(self, id, email, password, name, is_admin=False):
        self.id = id
        self.email = email
        self.password = password
        self.name = name
        self.is_admin = is_admin
        # Required by Flask-Login
        self.is_active = True
        self.is_authenticated = True
        self.is_anonymous = False

    def get_id(self):
        return str(self.id)

    # Required by Flask-Login
    def is_active(self):
        return True

    def is_authenticated(self):
        return True

    def is_anonymous(self):
        return False

    @staticmethod
    def get(user_id):
        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM users WHERE id = ?', (user_id,)
        ).fetchone()
        conn.close()
        if not user:
            return None
        return User(id=user['id'], email=user['email'], 
                   password=user['password'], name=user['name'],
                   is_admin=user['is_admin'])

    @staticmethod
    def find_by_email(email):
        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM users WHERE email = ?', (email,)
        ).fetchone()
        conn.close()
        if not user:
            return None
        return User(id=user['id'], email=user['email'], 
                   password=user['password'], name=user['name'],
                   is_admin=user['is_admin'])

@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)

# Database connection
def get_db_connection():
    conn = sqlite3.connect('campus_craft.db', check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Initialize the database with required tables and sample data"""
    conn = get_db_connection()
    
    print("🔄 Initializing database...")
    
    # Create tables
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            is_admin BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price DECIMAL(10,2) NOT NULL,
            image_url TEXT,
            category TEXT NOT NULL,
            is_available BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price DECIMAL(10,2) NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    print("✅ Database tables created successfully!")
    
    # Check if admin exists
    admin = conn.execute('SELECT * FROM users WHERE is_admin = 1').fetchone()
    if not admin:
        hashed_password = generate_password_hash('admin123')
        try:
            conn.execute(
                'INSERT INTO users (name, email, password, is_admin) VALUES (?, ?, ?, ?)',
                ('Admin User', 'admin@campuscraft.com', hashed_password, True)
            )
            conn.commit()
            print("✅ Admin user created: admin@campuscraft.com / admin123")
        except sqlite3.IntegrityError:
            print("ℹ️ Admin user already exists")
    
    # Check if products exist
    products = conn.execute('SELECT * FROM products').fetchall()
    if not products:
        sample_products = [
            ('Articulated Dragon', 'Beautiful articulated dragon with movable wings and tail. Perfect for desk decoration.', 450.00, 'Toys', 'https://images.unsplash.com/photo-1587654780291-39c9404d746b?w=300'),
            ('Custom Phone Stand', 'Personalized phone stand with your name or design. Fits all smartphone models.', 199.99, 'Accessories', 'https://images.unsplash.com/photo-1601784551446-66c8e1dab151?w=300'),
            ('Mechanical Keychain', 'Intricate mechanical-style keychain with moving gears. Durable and stylish.', 120.50, 'Accessories', 'https://images.unsplash.com/photo-1589674781759-c21c37960bb9?w=300'),
            ('Flexi Dinosaur', 'Flexible and fun dinosaur toy that can be posed in multiple positions. Great stress reliever!', 280.00, 'Toys', 'https://images.unsplash.com/photo-1517260735937-1a818a8edb5f?w=300'),
            ('Laptop Riser', 'Ergonomic laptop stand that improves posture and provides better airflow.', 350.75, 'Accessories', 'https://images.unsplash.com/photo-1593640408182-31c70c8268f5?w=300'),
            ('Customized Nameplate', 'Personalized nameplate for your desk or room. Choose your favorite font and color.', 180.00, 'Custom', 'https://images.unsplash.com/photo-1581291518857-4e27b48ff24e?w=300'),
        ]
        for product in sample_products:
            try:
                conn.execute(
                    'INSERT INTO products (name, description, price, category, image_url) VALUES (?, ?, ?, ?, ?)',
                    product
                )
            except sqlite3.IntegrityError:
                continue
        conn.commit()
        print(f"✅ {len(sample_products)} sample products added!")
    
    conn.close()
    print("🎉 Database initialization completed!")

# Initialize database when app starts
init_database()

# Email configuration (optional - for contact form)
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_ADDRESS = "shouryav84@gmail.com"
EMAIL_PASSWORD = "your-app-password-here"

def send_email(to_email, subject, message):
    """Send email function - you can configure this later"""
    try:
        # For now, just print the email content
        print(f"📧 Email would be sent to: {to_email}")
        print(f"📧 Subject: {subject}")
        print(f"📧 Message: {message}")
        return True
    except Exception as e:
        print(f"📧 Email error: {e}")
        return False

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/products')
def products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products WHERE is_available = 1').fetchall()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        subject = request.form['subject']
        message = request.form['message']
        
        # Save to database
        conn = get_db_connection()
        conn.execute(
            'INSERT INTO contacts (name, email, subject, message) VALUES (?, ?, ?, ?)',
            (name, email, subject, message)
        )
        conn.commit()
        conn.close()
        
        # Try to send email (optional)
        email_message = f"""
        New Contact Form Submission:
        
        Name: {name}
        Email: {email}
        Subject: {subject}
        Message: {message}
        """
        
        try:
            if send_email(EMAIL_ADDRESS, f"Contact Form: {subject}", email_message):
                flash('Your message has been sent successfully!', 'success')
            else:
                flash('Message saved! We will contact you soon.', 'success')
        except:
            flash('Your message has been saved! We will get back to you soon.', 'success')
        
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.find_by_email(email)
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        try:
            hashed_password = generate_password_hash(password)
            conn.execute(
                'INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
                (name, email, hashed_password)
            )
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already exists!', 'error')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db_connection()
    orders = conn.execute('''
        SELECT o.*, p.name as product_name, p.price 
        FROM orders o 
        JOIN products p ON o.product_id = p.id 
        WHERE o.user_id = ?
        ORDER BY o.created_at DESC
    ''', (current_user.id,)).fetchall()
    conn.close()
    return render_template('dashboard.html', orders=orders)

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    product_id = request.form['product_id']
    quantity = int(request.form['quantity'])
    
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    
    if product:
        total_price = product['price'] * quantity
        
        conn.execute(
            'INSERT INTO orders (user_id, product_id, quantity, total_price) VALUES (?, ?, ?, ?)',
            (current_user.id, product_id, quantity, total_price)
        )
        conn.commit()
        flash('Order placed successfully!', 'success')
    
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    
    # Get statistics
    total_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    total_orders = conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
    pending_orders = conn.execute('SELECT COUNT(*) FROM orders WHERE status = "pending"').fetchone()[0]
    total_products = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    
    # Get recent orders with user info
    orders = conn.execute('''
        SELECT o.*, u.name as user_name, u.email, p.name as product_name 
        FROM orders o 
        JOIN users u ON o.user_id = u.id 
        JOIN products p ON o.product_id = p.id 
        ORDER BY o.created_at DESC 
        LIMIT 10
    ''').fetchall()
    
    users = conn.execute('SELECT * FROM users ORDER BY created_at DESC LIMIT 10').fetchall()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    
    return render_template('admin.html', 
                         total_users=total_users,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         total_products=total_products,
                         orders=orders,
                         users=users,
                         products=products)

@app.route('/admin/update_order_status', methods=['POST'])
@login_required
def update_order_status():
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    order_id = request.form['order_id']
    status = request.form['status']
    
    conn = get_db_connection()
    conn.execute(
        'UPDATE orders SET status = ? WHERE id = ?',
        (status, order_id)
    )
    conn.commit()
    conn.close()
    
    flash('Order status updated successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add_product', methods=['POST'])
@login_required
def add_product():
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    name = request.form['name']
    description = request.form['description']
    price = float(request.form['price'])
    category = request.form['category']
    image_url = request.form.get('image_url', '')
    
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO products (name, description, price, category, image_url) VALUES (?, ?, ?, ?, ?)',
        (name, description, price, category, image_url)
    )
    conn.commit()
    conn.close()
    
    flash('Product added successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_product/<int:product_id>')
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    conn.execute('UPDATE products SET is_available = 0 WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("🚀 Starting Campus Craft application...")
    print("📍 Website: http://localhost:5000")
    print("🔑 Admin login: admin@campuscraft.com / admin123")
    print("👤 You can also register new user accounts")
    print("─" * 50)
    app.run(debug=True)