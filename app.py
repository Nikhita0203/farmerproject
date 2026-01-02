from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import json
from datetime import datetime, timedelta
import uuid

app = Flask(__name__)
app.secret_key = 'dummy_secret_key'
app.config['SESSION_COOKIE_SECURE'] = False  # Allow http in development
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Server-side session store
server_sessions = {}

# Dummy data
farmers = [
    {'id': 1, 'name': 'Farmer A', 'location': 'Village X', 'username': 'farmer1', 'password': 'pass', 'role': 'farmer'},
    {'id': 2, 'name': 'Farmer B', 'location': 'Village Y', 'username': 'farmer2', 'password': 'pass', 'role': 'farmer'},
]

customers = [
    {'id': 1, 'name': 'Customer A', 'username': 'customer1', 'password': 'pass', 'role': 'customer'},
    {'id': 2, 'name': 'Fertilizer Co', 'username': 'fert1', 'password': 'pass', 'role': 'customer'},
]

admins = [
    {'id': 1, 'username': 'admin1', 'password': 'pass', 'role': 'admin'},
]

crops = [
    {'id': 1, 'farmer_id': 1, 'name': 'Wheat', 'quantity': 100, 'price': 20, 'harvest_date': '2025-12-01'},
    {'id': 2, 'farmer_id': 1, 'name': 'Rice', 'quantity': 50, 'price': 30, 'harvest_date': '2025-11-15'},
    {'id': 3, 'farmer_id': 2, 'name': 'Corn', 'quantity': 80, 'price': 25, 'harvest_date': '2025-10-20'},
]

orders = [
    {'id': 1, 'customer_id': 1, 'farmer_id': 1, 'crop_id': 1, 'quantity': 10, 'status': 'delivered'},
    {'id': 2, 'customer_id': 2, 'farmer_id': 1, 'crop_id': 2, 'quantity': 5, 'status': 'pending'},
]

waste_reports = [
    {'id': 1, 'farmer_id': 1, 'crop_type': 'Wheat', 'quantity': 5, 'period': 'today', 'date': '2025-12-22'},
]

# Waste becomes products
waste_products = [
    {'id': 1, 'farmer_id': 1, 'name': 'Organic Waste - Wheat', 'quantity': 5, 'price': 5, 'type': 'waste'},
]

def get_user_from_session(sid):
    """Get user from server-side session"""
    if not sid or sid not in server_sessions:
        return None
    return server_sessions[sid]

@app.route("/")
def login():
    return render_template("login.html")

@app.route("/login", methods=['POST'])
def do_login():
    username = request.form['username']
    password = request.form['password']
    role = request.form['role']
    
    print(f"Login attempt - Username: {username}, Role: {role}")
    
    user = None
    if role == 'farmer':
        user = next((f for f in farmers if f['username'] == username and f['password'] == password), None)
    elif role == 'customer':
        user = next((c for c in customers if c['username'] == username and c['password'] == password), None)
    elif role == 'admin':
        user = next((a for a in admins if a['username'] == username and a['password'] == password), None)
    
    if user:
        print(f"User found: {user}")
        # Create a server-side session
        session_id = str(uuid.uuid4())
        server_sessions[session_id] = user
        print(f"Server session created: {session_id}")
        
        if role == 'farmer':
            return redirect(url_for('farmer_dashboard', sid=session_id))
        elif role == 'customer':
            return redirect(url_for('customer_browse', sid=session_id))
        elif role == 'admin':
            return redirect(url_for('admin_analytics', sid=session_id))
    else:
        print(f"User not found for username: {username}")
    return redirect(url_for('login'))

@app.route("/logout")
def logout():
    sid = request.args.get('sid')
    if sid and sid in server_sessions:
        del server_sessions[sid]
        print(f"Session {sid} deleted")
    return redirect(url_for('login'))

@app.route("/farmer")
def farmer_dashboard():
    sid = request.args.get('sid')
    farmer = get_user_from_session(sid)
    if not farmer or farmer['role'] != 'farmer':
        return redirect(url_for('login'))
    
    farmer_crops = [c for c in crops if c['farmer_id'] == farmer['id']]
    farmer_orders = [o for o in orders if o['farmer_id'] == farmer['id']]
    # Dummy visualizations data
    crop_sales = {'Wheat': 200, 'Rice': 150, 'Corn': 100}
    monthly_income = {'Jan': 500, 'Feb': 600, 'Mar': 700}
    profit_per_crop = {'Wheat': 50, 'Rice': 75, 'Corn': 60}
    return render_template("farmer/dashboard.html", farmer=farmer, crops=farmer_crops, orders=farmer_orders, crop_sales=crop_sales, monthly_income=monthly_income, profit_per_crop=profit_per_crop, sid=sid)

@app.route("/farmer/add-crop", methods=['GET', 'POST'])
def add_crop():
    sid = request.args.get('sid') if request.method == 'GET' else request.form.get('sid')
    farmer = get_user_from_session(sid)
    if not farmer or farmer['role'] != 'farmer':
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        quantity = int(request.form['quantity'])
        price = float(request.form['price'])
        new_crop = {'id': len(crops)+1, 'farmer_id': farmer['id'], 'name': name, 'quantity': quantity, 'price': price, 'harvest_date': datetime.now().strftime('%Y-%m-%d')}
        crops.append(new_crop)
        return redirect(url_for('farmer_dashboard', sid=sid))
    return render_template("farmer/add_crop.html", sid=sid)

@app.route("/farmer/waste-alert", methods=['GET', 'POST'])
def waste_alert():
    sid = request.args.get('sid') if request.method == 'GET' else request.form.get('sid')
    farmer = get_user_from_session(sid)
    if not farmer or farmer['role'] != 'farmer':
        return redirect(url_for('login'))
    if request.method == 'POST':
        crop_type = request.form['crop_type']
        quantity = int(request.form['quantity'])
        period = request.form['period']
        new_waste = {'id': len(waste_reports)+1, 'farmer_id': farmer['id'], 'crop_type': crop_type, 'quantity': quantity, 'period': period, 'date': datetime.now().strftime('%Y-%m-%d')}
        waste_reports.append(new_waste)
        # Add to waste products
        waste_products.append({'id': len(waste_products)+1, 'farmer_id': farmer['id'], 'name': f'Organic Waste - {crop_type}', 'quantity': quantity, 'price': 5, 'type': 'waste'})
        return redirect(url_for('farmer_dashboard', sid=sid))
    return render_template("farmer/waste_alert.html", sid=sid)

@app.route("/customer")
def customer_browse():
    sid = request.args.get('sid')
    customer = get_user_from_session(sid)
    if not customer or customer['role'] != 'customer':
        return redirect(url_for('login'))
    all_crops = crops + waste_products
    return render_template("customer/browse.html", crops=all_crops, farmers=farmers, sid=sid)

@app.route("/customer/farmer_profile/<int:farmer_id>")
def farmer_profile(farmer_id):
    sid = request.args.get('sid')
    customer = get_user_from_session(sid)
    if not customer or customer['role'] != 'customer':
        return redirect(url_for('login'))
    farmer = next((f for f in farmers if f['id'] == farmer_id), None)
    if not farmer:
        return "Farmer not found"
    farmer_crops = [c for c in crops if c['farmer_id'] == farmer_id]
    farmer_orders = [o for o in orders if o['farmer_id'] == farmer_id]
    total_sales = sum(o['quantity'] * next((c['price'] for c in crops if c['id'] == o['crop_id']), 0) for o in farmer_orders if o['status'] == 'delivered')
    completion_rate = len([o for o in farmer_orders if o['status'] == 'delivered']) / len(farmer_orders) * 100 if farmer_orders else 0
    trust_indicator = 'High' if completion_rate > 80 else 'Medium' if completion_rate > 50 else 'Low'
    return render_template("customer/farmer_profile.html", farmer=farmer, crops=farmer_crops, total_sales=total_sales, completion_rate=completion_rate, trust_indicator=trust_indicator, sid=sid)

@app.route("/customer/order/<int:crop_id>", methods=['POST'])
def place_order(crop_id):
    sid = request.form.get('sid')
    customer = get_user_from_session(sid)
    if not customer or customer['role'] != 'customer':
        return redirect(url_for('login'))
    quantity = int(request.form['quantity'])
    crop = next((c for c in crops + waste_products if c['id'] == crop_id), None)
    if crop:
        new_order = {'id': len(orders)+1, 'customer_id': customer['id'], 'farmer_id': crop['farmer_id'], 'crop_id': crop_id, 'quantity': quantity, 'status': 'pending'}
        orders.append(new_order)
    return redirect(url_for('customer_browse', sid=sid))

@app.route("/admin")
def admin_analytics():
    sid = request.args.get('sid')
    admin = get_user_from_session(sid)
    if not admin or admin['role'] != 'admin':
        return redirect(url_for('login'))
    # Dummy data for charts
    price_transparency = {'farmer_price': [20, 30, 25], 'market_price': [22, 32, 27]}
    sales_trends = {'months': ['Jan', 'Feb', 'Mar'], 'sales': [100, 150, 200]}
    farmer_income = {'farmers': ['A', 'B'], 'income': [1200, 800]}
    waste_trends = {'months': ['Jan', 'Feb', 'Mar'], 'waste': [10, 15, 20]}
    sustainability = {'compost_generated': 50, 'waste_reduction': 30}
    return render_template("admin/analytics.html", price_transparency=price_transparency, sales_trends=sales_trends, farmer_income=farmer_income, waste_trends=waste_trends, sustainability=sustainability, sid=sid)

if __name__ == "__main__":
    app.run(debug=True)
