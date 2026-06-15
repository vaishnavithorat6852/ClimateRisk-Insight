import functools
import re
from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify, flash
from models.user import save_user, authenticate_user
from models.assessment import calculate_climate_risk, save_assessment
from extensions import limiter

auth_bp = Blueprint('auth', __name__)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_-]{3,30}$")

def login_required(f):
    @functools.wraps(f)
    def wrap(*args, **kwargs):
        if 'username' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return wrap

@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if 'username' in session:
        return redirect(url_for('main.dashboard'))
        
    if request.method == "POST":
        username_or_email = str(request.form.get("username_or_email", "")).strip()
        password = str(request.form.get("password", ""))
        
        if not username_or_email or not password:
            return jsonify({"success": False, "message": "Username/Email and Password are required."}), 400
            
        user = authenticate_user(username_or_email, password)
        if not user:
            return jsonify({"success": False, "message": "Invalid credentials. Please try again."}), 401
            
        session["username"] = user["username"]
        return jsonify({"success": True, "message": "Login successful!"})
        
    return render_template("login.html")

@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def register():
    if 'username' in session:
        return redirect(url_for('main.dashboard'))
        
    if request.method == "POST":
        username = str(request.form.get("username", "")).strip()
        email = str(request.form.get("email", "")).strip()
        password = str(request.form.get("password", ""))
        
        if not username or not email or not password:
            return jsonify({"success": False, "message": "All fields are required."}), 400
            
        if not USERNAME_REGEX.match(username):
            return jsonify({"success": False, "message": "Username must be 3-30 characters long and contain only letters, numbers, underscores, or dashes."}), 400
            
        if not EMAIL_REGEX.match(email) or len(email) > 100:
            return jsonify({"success": False, "message": "Please enter a valid email address (max 100 characters)."}), 400
            
        if len(password) < 6 or len(password) > 128:
            return jsonify({"success": False, "message": "Password must be between 6 and 128 characters."}), 400
            
        success, message = save_user(username, email, password)
        if success:
            session["username"] = username
            
            # Seed a default assessment so they start with data on their dashboard
            default_assessment = calculate_climate_risk(
                company_name="EcoCorp Industries",
                location="Coastal",
                industry="Manufacturing",
                revenue=12000000.0,
                renewable_energy=45.0
            )
            save_assessment(username, default_assessment)
            return jsonify({"success": True, "message": "Registration successful!"})
            
        return jsonify({"success": False, "message": message}), 400
        
    return render_template("register.html")

@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("username", None)
    flash("You have been logged out.", "info")
    return redirect(url_for('auth.login'))

