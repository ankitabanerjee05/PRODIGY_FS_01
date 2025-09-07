from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
import bcrypt
import os
import urllib.parse

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_this_in_production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)

    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password.encode('utf-8'))

# Function to initialize database with error handling
def init_db():
    try:
        with app.app_context():
            db.create_all()
            print("Database created successfully!")
    except Exception as e:
        print(f"Error creating database: {e}")
        # Try to repair or recreate the database
        if os.path.exists('users.db'):
            os.remove('users.db')
            print("Removed corrupted database file")
        try:
            with app.app_context():
                db.create_all()
                print("Database recreated successfully!")
        except Exception as e2:
            print(f"Failed to recreate database: {e2}")

# Initialize the database
init_db()

def redirect_with_params(url, message=None, category=None, username=None):
    params = {}
    if message:
        params['message'] = urllib.parse.quote(message)
    if category:
        params['category'] = category
    if username:
        params['username'] = username
        
    if params:
        param_str = '&'.join([f"{k}={v}" for k, v in params.items()])
        return redirect(f"{url}?{param_str}")
    else:
        return redirect(url)

@app.route('/')
def index():
    if 'username' in session:
        return redirect_with_params(url_for('dashboard'), username=session['username'])
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            user = User.query.filter_by(username=username).first()
            
            if user and user.check_password(password):
                session['username'] = user.username
                session['user_id'] = user.id
                return redirect_with_params(url_for('dashboard'), username=user.username)
            else:
                return redirect_with_params(url_for('login'), 
                                           message='Invalid username or password', 
                                           category='error')
        except Exception as e:
            print(f"Database error during login: {e}")
            return redirect_with_params(url_for('login'), 
                                       message='Database error. Please try again.', 
                                       category='error')
    
    # Serve the static HTML file
    return app.send_static_file('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            return redirect_with_params(url_for('register'), 
                                       message='Passwords do not match', 
                                       category='error')
        
        try:
            if User.query.filter_by(username=username).first():
                return redirect_with_params(url_for('register'), 
                                           message='Username already exists', 
                                           category='error')
            
            if User.query.filter_by(email=email).first():
                return redirect_with_params(url_for('register'), 
                                           message='Email already exists', 
                                           category='error')
            
            new_user = User(username=username, email=email, password=password)
            db.session.add(new_user)
            db.session.commit()
            
            return redirect_with_params(url_for('login'), 
                                       message='Registration successful! Please login.', 
                                       category='success')
        except Exception as e:
            db.session.rollback()
            print(f"Database error during registration: {e}")
            return redirect_with_params(url_for('register'), 
                                       message='Database error. Please try again.', 
                                       category='error')
    
    # Serve the static HTML file
    return app.send_static_file('register.html')

@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect_with_params(url_for('login'), 
                                   message='Please login first', 
                                   category='error')
    
    # Serve the static HTML file with username parameter
    return redirect_with_params(url_for('static', filename='dashboard.html'), 
                               username=session['username'])

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    return redirect_with_params(url_for('login'), 
                               message='You have been logged out', 
                               category='success')

if __name__ == '__main__':
    # Create static folder if it doesn't exist
    if not os.path.exists('static'):
        os.makedirs('static')
    
    # Save HTML files to static folder
    with open('static/login.html', 'w') as f:
        f.write('''<!DOCTYPE html>
<html>
<head>
  <title>Login</title>
  <script>
    // Function to get URL parameters
    function getUrlParams() {
      const params = {};
      const queryString = window.location.search;
      const urlParams = new URLSearchParams(queryString);
      
      for (const [key, value] of urlParams) {
        params[key] = value;
      }
      return params;
    }
    
    // Function to show messages from URL parameters
    function showMessages() {
      const params = getUrlParams();
      const messageContainer = document.getElementById('message-container');
      
      if (params.message) {
        const category = params.category || 'info';
        const messageDiv = document.createElement('div');
        messageDiv.textContent = decodeURIComponent(params.message);
        
        if (category === 'error') {
          messageDiv.style.cssText = 'padding:10px; margin-bottom:15px; background:#ffd2d2; color:#d8000c; border-radius:5px;';
        } else {
          messageDiv.style.cssText = 'padding:10px; margin-bottom:15px; background:#dff2bf; color:#4f8a10; border-radius:5px;';
        }
        
        messageContainer.appendChild(messageDiv);
      }
    }
    
    // Run when page loads
    window.onload = function() {
      showMessages();
    };
  </script>
</head>
<body style="margin:0; font-family:Arial; background:#f6e2f3;">
  <div style="display:flex; justify-content:center; align-items:center; height:100vh;">
    <div style="background:#faeef8; padding:50px; border-radius:8px; box-shadow:0 0 10px rgba(75, 16, 47, 0.2); width:500px; text-align:center;">
      <h2 style="margin-bottom:20px; color:#984d7e;">Login</h2>
      
      <div id="message-container"></div>
      
      <form method="POST" action="/login">
        <div style="margin-bottom:10px;">
          <input type="text" name="username" placeholder="Username" required style="width:100%; padding:10px; border:1px solid #f9dff5; border-radius:5px;">
        </div>
        <div style="margin-bottom:15px;">
          <input type="password" name="password" placeholder="Password" required style="width:100%; padding:10px; border:1px solid #f9dff5; border-radius:5px;">
        </div>
        <button type="submit" style="width:100%; padding:10px; background:#984d7e; border:none; border-radius:5px; color:#fff; font-weight:bold;">Login</button>
      </form>
      <p style="margin-top:15px;">Don't have an account? <a href="/register" style="color:#984d7e;">Register</a></p>
    </div>
  </div>
</body>
</html>''')
    
    with open('static/register.html', 'w') as f:
        f.write('''<!DOCTYPE html>
<html>
<head>
  <title>Register</title>
  <script>
    // Function to get URL parameters
    function getUrlParams() {
      const params = {};
      const queryString = window.location.search;
      const urlParams = new URLSearchParams(queryString);
      
      for (const [key, value] of urlParams) {
        params[key] = value;
      }
      return params;
    }
    
    // Function to show messages from URL parameters
    function showMessages() {
      const params = getUrlParams();
      const messageContainer = document.getElementById('message-container');
      
      if (params.message) {
        const category = params.category || 'info';
        const messageDiv = document.createElement('div');
        messageDiv.textContent = decodeURIComponent(params.message);
        
        if (category === 'error') {
          messageDiv.style.cssText = 'padding:10px; margin-bottom:15px; background:#ffd2d2; color:#d8000c; border-radius:5px;';
        } else {
          messageDiv.style.cssText = 'padding:10px; margin-bottom:15px; background:#dff2bf; color:#4f8a10; border-radius:5px;';
        }
        
        messageContainer.appendChild(messageDiv);
      }
    }
    
    // Run when page loads
    window.onload = function() {
      showMessages();
    };
  </script>
</head>
<body style="margin:0; font-family:Arial; background:#f6e2f3;">
  <div style="display:flex; justify-content:center; align-items:center; height:100vh;">
    <div style="background:#faeef8; padding:50px; border-radius:8px; box-shadow:0 0 10px rgba(75, 16, 47, 0.2); width:500px; text-align:center;">
      <h2 style="margin-bottom:20px; color:#984d7e;">Register</h2>
      
      <div id="message-container"></div>
      
      <form method="POST" action="/register">
        <div style="margin-bottom:10px;">
          <input type="text" name="username" placeholder="Username" required style="width:100%; padding:10px; border:1px solid #f9dff5; border-radius:5px;">
        </div>
        <div style="margin-bottom:10px;">
          <input type="email" name="email" placeholder="Email" required style="width:100%; padding:10px; border:1px solid #f9dff5; border-radius:5px;">
        </div>
        <div style="margin-bottom:10px;">
          <input type="password" name="password" placeholder="Password" required style="width:100%; padding:10px; border:1px solid #f9dff5; border-radius:5px;">
        </div>
        <div style="margin-bottom:15px;">
          <input type="password" name="confirm_password" placeholder="Confirm Password" required style="width:100%; padding:10px; border:1px solid #f9dff5; border-radius:5px;">
        </div>
        <button type="submit" style="width:100%; padding:10px; background:#984d7e; border:none; border-radius:5px; color:#fff; font-weight:bold;">Register</button>
      </form>
      <p style="margin-top:15px;">Already have an account? <a href="/login" style="color:#984d7e;">Login</a></p>
    </div>
  </div>
</body>
</html>''')
    
    with open('static/dashboard.html', 'w') as f:
        f.write('''<!DOCTYPE html>
<html>
<head>
  <title>Dashboard</title>
  <script>
    // Function to get URL parameters
    function getUrlParams() {
      const params = {};
      const queryString = window.location.search;
      const urlParams = new URLSearchParams(queryString);
      
      for (const [key, value] of urlParams) {
        params[key] = value;
      }
      return params;
    }
    
    // Function to show messages from URL parameters
    function showMessages() {
      const params = getUrlParams();
      const messageContainer = document.getElementById('message-container');
      
      if (params.message) {
        const category = params.category || 'info';
        const messageDiv = document.createElement('div');
        messageDiv.textContent = decodeURIComponent(params.message);
        
        if (category === 'error') {
          messageDiv.style.cssText = 'padding:10px; margin-bottom:15px; background:#ffd2d2; color:#d8000c; border-radius:5px;';
        } else {
          messageDiv.style.cssText = 'padding:10px; margin-bottom:15px; background:#dff2bf; color:#4f8a10; border-radius:5px;';
        }
        
        messageContainer.appendChild(messageDiv);
      }
    }
    
    // Function to get username from URL or localStorage
    function getUsername() {
      const params = getUrlParams();
      if (params.username) {
        localStorage.setItem('username', params.username);
        return params.username;
      }
      return localStorage.getItem('username') || 'User';
    }
    
    // Run when page loads
    window.onload = function() {
      const username = getUsername();
      document.getElementById('username').textContent = username;
      showMessages();
    };
  </script>
</head>
<body style="margin:0; font-family:Arial; background:#f6e2f3;">
  <div style="display:flex; justify-content:center; align-items:center; height:100vh;">
    <div style="background:#faeef8; padding:50px; border-radius:8px; box-shadow:0 0 10px rgba(75, 16, 47, 0.2); width:500px; text-align:center;">
      <h2 style="margin-bottom:20px; color:#984d7e;">Welcome, <span id="username">User</span>!</h2>
      <p style="margin-bottom:30px; color:#5a5a5a;">You have successfully logged in to your account.</p>
      
      <div id="message-container"></div>
      
      <a href="/logout" style="display:inline-block; padding:10px 20px; background:#984d7e; border:none; border-radius:5px; color:#fff; text-decoration:none; font-weight:bold;">Logout</a>
    </div>
  </div>
</body>
</html>''')
    
    app.run(debug=True)