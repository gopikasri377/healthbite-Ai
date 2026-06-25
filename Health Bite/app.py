import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func
from models import db, User, Restaurant, Food, Health, Cart, Order, OrderItem, Review
import firebase_service

app = Flask(__name__)

db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'smart_bite.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'smart_bite_ultra_secure_secret_key_987654321'

db.init_app(app)

# ── Decorators ───────────────────────────────────────────────────────────────

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('auth'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Admin access required.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

@app.context_processor
def inject_globals():
    return dict(active_page=None, cart_count_global=session.get('cart_count', 0))

@app.route('/favicon.ico')
def favicon():
    return '', 204

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# ── Helpers ──────────────────────────────────────────────────────────────────

def get_food_icon(image):
    icons = {
        'salad': 'fa-leaf', 'salad2': 'fa-leaf',
        'oats': 'fa-bowl-food', 'yogurt': 'fa-bowl-food',
        'smoothie': 'fa-glass-water', 'shake': 'fa-glass-water', 'shake2': 'fa-glass-water',
        'steak': 'fa-drumstick-bite', 'pasta': 'fa-plate-wheat',
        'salmon': 'fa-fish', 'chicken': 'fa-drumstick-bite',
        'toast': 'fa-bread-slice', 'nuts': 'fa-seedling',
        'fruits': 'fa-apple-whole', 'burger': 'fa-burger',
    }
    return icons.get(image, 'fa-utensils')

app.jinja_env.globals['get_food_icon'] = get_food_icon

def bmi_category(bmi):
    if bmi < 18.5: return 'Underweight'
    if bmi >= 25.0: return 'Overweight'
    return 'Normal'

# ── 1. HOME ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    restaurants = Restaurant.query.all()
    user_health = None
    category_label = None
    show_diet_only = False

    if 'user_id' in session:
        user_health = Health.query.filter_by(user_id=session['user_id']).first()
        if user_health:
            session['user_goal'] = user_health.goal
            category_label = bmi_category(user_health.bmi)
            show_diet_only = request.args.get('filter', 'diet') == 'diet'
        else:
            session.pop('user_goal', None)

    # The 5 valid homepage categories (match DB exactly)
    VALID_CATEGORIES = {'Breakfast', 'Lunch', 'Dinner', 'Snacks', 'Healthy Foods'}
    selected_category = request.args.get('category', '').strip()

    if selected_category and selected_category in VALID_CATEGORIES:
        foods = Food.query.filter_by(category=selected_category).all()
        show_diet_only = False
    elif show_diet_only and user_health:
        foods = Food.query.filter_by(diet_type=user_health.goal).all()
    else:
        foods = Food.query.all()

    # Popular foods: top 6 by order frequency
    popular_ids = (
        db.session.query(OrderItem.food_id, func.sum(OrderItem.quantity).label('total_ordered'))
        .group_by(OrderItem.food_id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(6)
        .all()
    )
    popular_food_ids = [row[0] for row in popular_ids]
    popular_foods = Food.query.filter(Food.food_id.in_(popular_food_ids)).all() if popular_food_ids else []
    # Fallback: show 6 random foods if no orders yet
    if not popular_foods:
        popular_foods = Food.query.limit(6).all()

    return render_template('home.html',
                           active_page='home',
                           restaurants=restaurants,
                           foods=foods,
                           popular_foods=popular_foods,
                           user_health=user_health,
                           bmi_category=category_label,
                           show_diet_only=show_diet_only,
                           selected_category=selected_category)

# ── 2. AUTH ──────────────────────────────────────────────────────────────────

@app.route('/auth')
def auth():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('auth.html')

@app.route('/register', methods=['POST'])
def register():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    phone = request.form.get('phone', '').strip()
    password = request.form.get('password', '')
    reset_pin = request.form.get('reset_pin', '').strip()

    if not all([name, email, phone, password, reset_pin]):
        flash('Please fill in all registration fields including the PIN.', 'error')
        return redirect(url_for('auth', action='register'))

    if len(reset_pin) != 4 or not reset_pin.isdigit():
        flash('Reset PIN must be exactly 4 digits.', 'error')
        return redirect(url_for('auth', action='register'))

    if User.query.filter_by(email=email).first():
        flash('An account with this email already exists.', 'error')
        return redirect(url_for('auth', action='register'))

    user = User(
        name=name, email=email, phone=phone,
        password=generate_password_hash(password, method='scrypt'),
        reset_pin=reset_pin, is_admin=False
    )
    db.session.add(user)
    db.session.commit()

    session['user_id'] = user.user_id
    session['user_name'] = user.name
    session['cart_count'] = 0
    flash(f'Welcome to Smart Bite, {user.name}!', 'success')
    return redirect(url_for('index'))

@app.route('/login', methods=['POST'])
def login():
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')

    if not email or not password:
        flash('Please enter both email and password.', 'error')
        return redirect(url_for('auth'))

    user = User.query.filter_by(email=email, is_admin=False).first()
    if not user or not check_password_hash(user.password, password):
        flash('Invalid email or password.', 'error')
        return redirect(url_for('auth'))

    session['user_id'] = user.user_id
    session['user_name'] = user.name
    user_health = Health.query.filter_by(user_id=user.user_id).first()
    session['user_goal'] = user_health.goal if user_health else None
    if firebase_service.FIRESTORE_ACTIVE:
        cart_items = firebase_service.get_cart_items(user.user_id)
    else:
        cart_items = Cart.query.filter_by(user_id=user.user_id).all()
    session['cart_count'] = sum(i.quantity for i in cart_items)

    flash(f'Welcome back, {user.name}!', 'success')
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))

# ── 3. FORGOT PASSWORD ────────────────────────────────────────────────────────

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    step = request.args.get('step', '1')
    if request.method == 'POST':
        if step == '1':
            email = request.form.get('email', '').strip()
            pin = request.form.get('pin', '').strip()
            user = User.query.filter_by(email=email, is_admin=False).first()
            if not user or user.reset_pin != pin:
                flash('Email or PIN does not match our records.', 'error')
                return redirect(url_for('forgot_password'))
            session['reset_user_id'] = user.user_id
            return redirect(url_for('forgot_password', step='2'))

        elif step == '2':
            if 'reset_user_id' not in session:
                return redirect(url_for('forgot_password'))
            new_pass = request.form.get('new_password', '')
            confirm = request.form.get('confirm_password', '')
            if new_pass != confirm:
                flash('Passwords do not match.', 'error')
                return redirect(url_for('forgot_password', step='2'))
            if len(new_pass) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return redirect(url_for('forgot_password', step='2'))
            user = db.session.get(User, session.pop('reset_user_id'))
            user.password = generate_password_hash(new_pass, method='scrypt')
            db.session.commit()
            flash('Password reset successfully! Please log in.', 'success')
            return redirect(url_for('auth'))

    return render_template('forgot_password.html', step=step)

# ── USER PROFILE ────────────────────────────────────────────────────────────

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = db.session.get(User, session['user_id'])
    if request.method == 'POST':
        user.name = request.form.get('name', '').strip()
        user.email = request.form.get('email', '').strip()
        user.phone = request.form.get('phone', '').strip()
        new_pass = request.form.get('new_password', '')
        if new_pass:
            user.password = generate_password_hash(new_pass, method='scrypt')
        db.session.commit()
        session['user_name'] = user.name
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', active_page='profile', current_user=user)

# ── 4. RESTAURANTS ───────────────────────────────────────────────────────────

@app.route('/restaurants')
def restaurants():
    q = request.args.get('q', '').strip()
    if q:
        all_restaurants = Restaurant.query.filter(Restaurant.name.ilike(f'%{q}%')).all()
    else:
        all_restaurants = Restaurant.query.all()
    return render_template('restaurants.html', active_page='restaurants',
                           restaurants=all_restaurants, query=q)

@app.route('/restaurant/<int:restaurant_id>')
def restaurant_detail(restaurant_id):
    rest = Restaurant.query.get_or_404(restaurant_id)
    foods = Food.query.filter_by(restaurant_id=restaurant_id).all()
    categories = list({f.category for f in foods})
    return render_template('restaurant_detail.html', active_page='restaurants',
                           restaurant=rest, foods=foods, categories=categories)

# ── 5. HEALTH PLAN ────────────────────────────────────────────────────────────

@app.route('/health')
@login_required
def health_plan():
    user_health = Health.query.filter_by(user_id=session['user_id']).first()
    recommended = []
    cat = None
    if user_health:
        recommended = Food.query.filter_by(diet_type=user_health.goal).all()
        cat = bmi_category(user_health.bmi)
    return render_template('health_plan.html', active_page='health',
                           user_health=user_health, recommended_foods=recommended, bmi_category=cat)

@app.route('/health/update', methods=['POST'])
@login_required
def update_health():
    age    = request.form.get('age', type=int)
    height = request.form.get('height', type=float)
    weight = request.form.get('weight', type=float)
    goal   = request.form.get('goal')

    if not all([age, height, weight, goal]):
        flash('Please fill in all health parameters.', 'error')
        return redirect(url_for('health_plan'))

    bmi = round(weight / ((height / 100) ** 2), 1)
    h = Health.query.filter_by(user_id=session['user_id']).first()
    if h:
        h.age, h.height, h.weight, h.bmi, h.goal = age, height, weight, bmi, goal
    else:
        h = Health(user_id=session['user_id'], age=age, height=height,
                   weight=weight, bmi=bmi, goal=goal)
        db.session.add(h)
    db.session.commit()
    session['user_goal'] = goal
    flash(f'Health profile saved! BMI: {bmi}', 'success')
    return redirect(url_for('diet_plan'))

@app.route('/diet-plan')
@login_required
def diet_plan():
    user_health = Health.query.filter_by(user_id=session['user_id']).first()
    if not user_health:
        flash('Please complete your health profile first.', 'error')
        return redirect(url_for('health_plan'))

    active_goal = request.args.get('goal')  # optional filter override
    query = Food.query
    if active_goal:
        query = query.filter_by(diet_type=active_goal)
    else:
        query = query.filter_by(diet_type=user_health.goal)
        active_goal = None

    max_price = request.args.get('max_price', type=float)
    if max_price is not None:
        query = query.filter(Food.price <= max_price)
        
    foods = query.all()

    counts = {
        'loss': Food.query.filter_by(diet_type='Weight Loss').count(),
        'gain': Food.query.filter_by(diet_type='Weight Gain').count(),
        'fit':  Food.query.filter_by(diet_type='Fitness').count(),
    }
    cat = bmi_category(user_health.bmi)
    return render_template('diet_plan.html', active_page='health',
                           user_health=user_health, foods=foods,
                           active_goal=active_goal, counts=counts,
                           bmi_category=cat)

# ── 6. CART ───────────────────────────────────────────────────────────────────

@app.route('/cart')
@login_required
def cart():
    if firebase_service.FIRESTORE_ACTIVE:
        items = firebase_service.get_cart_items(session['user_id'])
    else:
        items = Cart.query.filter_by(user_id=session['user_id']).all()
    total = sum(i.total for i in items)
    return render_template('cart.html', active_page='cart', cart_items=items, cart_total=total)

@app.route('/cart/add', methods=['POST'])
def add_to_cart():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in.', 'redirect': url_for('auth')})
    data = request.get_json()
    food = db.session.get(Food, data.get('food_id'))
    if not food:
        return jsonify({'success': False, 'message': 'Food not found.'})
    
    if firebase_service.FIRESTORE_ACTIVE:
        firebase_service.add_to_cart(session['user_id'], food.food_id, data.get('quantity', 1))
        all_items = firebase_service.get_cart_items(session['user_id'])
    else:
        item = Cart.query.filter_by(user_id=session['user_id'], food_id=food.food_id).first()
        if item:
            item.quantity += data.get('quantity', 1)
            item.total = item.quantity * food.price
        else:
            qty = data.get('quantity', 1)
            item = Cart(user_id=session['user_id'], food_id=food.food_id, quantity=qty, total=qty * food.price)
            db.session.add(item)
        db.session.commit()
        all_items = Cart.query.filter_by(user_id=session['user_id']).all()
        
    session['cart_count'] = sum(i.quantity for i in all_items)
    return jsonify({'success': True, 'message': f'{food.food_name} added!', 'cart_count': session['cart_count']})

@app.route('/cart/update', methods=['POST'])
@login_required
def update_cart():
    data = request.get_json()
    cart_id = data.get('cart_id')
    quantity = data.get('quantity', 1)
    
    if firebase_service.FIRESTORE_ACTIVE:
        new_total = firebase_service.update_cart(session['user_id'], cart_id, quantity)
        if new_total is None:
            return jsonify({'success': False, 'message': 'Item not found.'})
        all_items = firebase_service.get_cart_items(session['user_id'])
        session['cart_count'] = sum(i.quantity for i in all_items)
        return jsonify({'success': True, 'item_total': new_total,
                        'cart_total': sum(i.total for i in all_items), 'cart_count': session['cart_count']})
    else:
        item = Cart.query.filter_by(cart_id=cart_id, user_id=session['user_id']).first()
        if not item: return jsonify({'success': False, 'message': 'Item not found.'})
        item.quantity = quantity
        item.total = item.quantity * item.food.price
        db.session.commit()
        all_items = Cart.query.filter_by(user_id=session['user_id']).all()
        session['cart_count'] = sum(i.quantity for i in all_items)
        return jsonify({'success': True, 'item_total': item.total,
                        'cart_total': sum(i.total for i in all_items), 'cart_count': session['cart_count']})

@app.route('/cart/remove', methods=['POST'])
@login_required
def remove_cart():
    data = request.get_json()
    cart_id = data.get('cart_id')
    
    if firebase_service.FIRESTORE_ACTIVE:
        success = firebase_service.remove_cart(session['user_id'], cart_id)
        if not success:
            return jsonify({'success': False, 'message': 'Item not found.'})
        all_items = firebase_service.get_cart_items(session['user_id'])
        session['cart_count'] = sum(i.quantity for i in all_items)
        return jsonify({'success': True, 'cart_total': sum(i.total for i in all_items), 'cart_count': session['cart_count']})
    else:
        item = Cart.query.filter_by(cart_id=cart_id, user_id=session['user_id']).first()
        if not item: return jsonify({'success': False, 'message': 'Item not found.'})
        db.session.delete(item)
        db.session.commit()
        all_items = Cart.query.filter_by(user_id=session['user_id']).all()
        session['cart_count'] = sum(i.quantity for i in all_items)
        return jsonify({'success': True, 'cart_total': sum(i.total for i in all_items), 'cart_count': session['cart_count']})

# ── 7. CHECKOUT & PAYMENT ─────────────────────────────────────────────────────

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    if firebase_service.FIRESTORE_ACTIVE:
        items = firebase_service.get_cart_items(session['user_id'])
        if not items:
            flash('Your cart is empty.', 'error')
            return redirect(url_for('cart'))
        total = sum(i.total for i in items) + 5.0
        order_id = firebase_service.create_order(session['user_id'], total, items)
        session['cart_count'] = 0
        return redirect(url_for('payment_portal', order_id=order_id))
    else:
        items = Cart.query.filter_by(user_id=session['user_id']).all()
        if not items:
            flash('Your cart is empty.', 'error')
            return redirect(url_for('cart'))
        total = sum(i.total for i in items) + 5.0
        order = Order(user_id=session['user_id'], amount=total, status='Pending')
        db.session.add(order)
        db.session.commit()
        for ci in items:
            db.session.add(OrderItem(order_id=order.order_id, food_id=ci.food_id,
                                     quantity=ci.quantity, price=ci.food.price))
            db.session.delete(ci)
        db.session.commit()
        session['cart_count'] = 0
        return redirect(url_for('payment_portal', order_id=order.order_id))

@app.route('/payment/<int:order_id>')
@login_required
def payment_portal(order_id):
    if firebase_service.FIRESTORE_ACTIVE:
        order = firebase_service.get_order(order_id)
        if not order or order.user_id != session['user_id']:
            abort(404)
    else:
        order = Order.query.filter_by(order_id=order_id, user_id=session['user_id']).first_or_404()
    if order.status != 'Pending':
        return redirect(url_for('orders'))
    return render_template('payment.html', order=order, error=request.args.get('error'))

@app.route('/payment/process/<int:order_id>', methods=['POST'])
@login_required
def process_payment(order_id):
    if firebase_service.FIRESTORE_ACTIVE:
        order = firebase_service.get_order(order_id)
        if not order or order.user_id != session['user_id']:
            abort(404)
        if request.form.get('payment_status') == 'success':
            firebase_service.update_order_status(order_id, 'Accepted')
            flash('Payment successful!', 'success')
            return redirect(url_for('order_confirmation', order_id=order_id))
    else:
        order = Order.query.filter_by(order_id=order_id, user_id=session['user_id']).first_or_404()
        if request.form.get('payment_status') == 'success':
            order.status = 'Accepted'
            db.session.commit()
            flash('Payment successful!', 'success')
            return redirect(url_for('order_confirmation', order_id=order_id))
    return redirect(url_for('payment_portal', order_id=order_id,
                            error='Transaction declined. Please try again.'))

@app.route('/order/confirmation/<int:order_id>')
@login_required
def order_confirmation(order_id):
    if firebase_service.FIRESTORE_ACTIVE:
        order = firebase_service.get_order(order_id)
        if not order or order.user_id != session['user_id']:
            abort(404)
    else:
        order = Order.query.filter_by(order_id=order_id, user_id=session['user_id']).first_or_404()
    return render_template('order_confirmation.html', order=order)

# ── 8. ORDERS & TRACKING ──────────────────────────────────────────────────────

@app.route('/orders')
@login_required
def orders():
    if firebase_service.FIRESTORE_ACTIVE:
        all_orders = firebase_service.get_user_orders(session['user_id'])
    else:
        all_orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.created_at.desc()).all()
    active_order = next((o for o in all_orders
                         if o.status not in ['Delivered', 'Pending']), None)
    return render_template('orders.html', active_page='orders',
                           orders=all_orders, active_order=active_order)

@app.route('/order/simulate_step/<int:order_id>')
@login_required
def simulate_order_step(order_id):
    if firebase_service.FIRESTORE_ACTIVE:
        order = firebase_service.get_order(order_id)
        if not order or order.user_id != session['user_id']:
            return jsonify({'success': False, 'message': 'Order not found.'})
        steps = ['Pending', 'Accepted', 'Preparing', 'Ready', 'Out for Delivery', 'Delivered']
        idx = steps.index(order.status) if order.status in steps else 0
        if idx < len(steps) - 1:
            new_status = steps[idx + 1]
            firebase_service.update_order_status(order_id, new_status)
            return jsonify({'success': True, 'status': new_status})
        return jsonify({'success': False, 'status': order.status})
    else:
        order = Order.query.filter_by(order_id=order_id, user_id=session['user_id']).first()
        if not order:
            return jsonify({'success': False, 'message': 'Order not found.'})
        steps = ['Pending', 'Accepted', 'Preparing', 'Ready', 'Out for Delivery', 'Delivered']
        idx = steps.index(order.status) if order.status in steps else 0
        if idx < len(steps) - 1:
            order.status = steps[idx + 1]
            db.session.commit()
            return jsonify({'success': True, 'status': order.status})
        return jsonify({'success': False, 'status': order.status})

# ── 9. FEEDBACK ───────────────────────────────────────────────────────────────

@app.route('/feedback')
def feedback():
    order_id = request.args.get('order_id', type=int)
    target_order = None
    unreviewed = []
    
    if firebase_service.FIRESTORE_ACTIVE:
        if order_id and 'user_id' in session:
            target_order = firebase_service.get_order(order_id)
            if target_order and (target_order.user_id != session['user_id'] or target_order.status != 'Delivered'):
                target_order = None
            elif target_order and target_order.reviews:
                flash('Already reviewed.', 'error')
                target_order = None
        if 'user_id' in session:
            delivered = [o for o in firebase_service.get_user_orders(session['user_id']) if o.status == 'Delivered']
            unreviewed = [o for o in delivered if not o.reviews]
        all_reviews = firebase_service.get_all_reviews()
    else:
        if order_id and 'user_id' in session:
            target_order = Order.query.filter_by(order_id=order_id,
                                                 user_id=session['user_id'],
                                                 status='Delivered').first()
            if target_order and target_order.reviews:
                flash('Already reviewed.', 'error')
                target_order = None
        if 'user_id' in session:
            delivered = Order.query.filter_by(user_id=session['user_id'], status='Delivered').all()
            unreviewed = [o for o in delivered if not o.reviews]
        all_reviews = Review.query.order_by(Review.review_id.desc()).all()
        
    return render_template('feedback.html', active_page='feedback',
                           target_order=target_order, all_reviews=all_reviews,
                           unreviewed_orders=unreviewed)

@app.route('/feedback/submit/<int:order_id>', methods=['POST'])
@login_required
def submit_review(order_id):
    if firebase_service.FIRESTORE_ACTIVE:
        order = firebase_service.get_order(order_id)
        if not order or order.user_id != session['user_id'] or order.status != 'Delivered':
            abort(404)
        if order.reviews:
            flash('Already reviewed.', 'error')
            return redirect(url_for('feedback'))
        rating = request.form.get('rating', type=int)
        if not rating or not (1 <= rating <= 5):
            flash('Please select a rating.', 'error')
            return redirect(url_for('feedback', order_id=order_id))
        firebase_service.submit_review(session['user_id'], order_id, rating, request.form.get('comment'))
    else:
        order = Order.query.filter_by(order_id=order_id, user_id=session['user_id'],
                                      status='Delivered').first_or_404()
        if order.reviews:
            flash('Already reviewed.', 'error')
            return redirect(url_for('feedback'))
        rating = request.form.get('rating', type=int)
        if not rating or not (1 <= rating <= 5):
            flash('Please select a rating.', 'error')
            return redirect(url_for('feedback', order_id=order_id))
        db.session.add(Review(user_id=session['user_id'], order_id=order_id,
                              rating=rating, comment=request.form.get('comment')))
        db.session.commit()
    flash('Thank you for your feedback!', 'success')
    return redirect(url_for('feedback'))

# ── 10. ADMIN AUTH ────────────────────────────────────────────────────────────

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email, is_admin=True).first()
        if not user or not check_password_hash(user.password, password):
            flash('Invalid admin credentials.', 'error')
            return redirect(url_for('admin_login'))
        session['admin_id'] = user.user_id
        session['admin_name'] = user.name
        flash(f'Welcome, {user.name}!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_name', None)
    flash('Admin logged out.', 'success')
    return redirect(url_for('admin_login'))

# ── 11. ADMIN DASHBOARD ───────────────────────────────────────────────────────

@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = {
        'users': User.query.filter_by(is_admin=False).count(),
        'restaurants': Restaurant.query.count(),
        'foods': Food.query.count(),
        'orders': Order.query.count(),
        'revenue': db.session.query(func.sum(Order.amount)).filter(Order.status == 'Delivered').scalar() or 0,
        'reviews': Review.query.count(),
        'pending_orders': Order.query.filter_by(status='Pending').count(),
        'delivered_orders': Order.query.filter_by(status='Delivered').count(),
    }
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    return render_template('admin/dashboard.html', stats=stats, recent_orders=recent_orders)

# ── 12. ADMIN: USERS ──────────────────────────────────────────────────────────

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.filter_by(is_admin=False).all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    user = db.session.get(User, user_id)
    if user and not user.is_admin:
        db.session.delete(user)
        db.session.commit()
        flash('User deleted.', 'success')
    return redirect(url_for('admin_users'))

# ── 13. ADMIN: RESTAURANTS ────────────────────────────────────────────────────

@app.route('/admin/restaurants', methods=['GET', 'POST'])
@admin_required
def admin_restaurants():
    if request.method == 'POST':
        r = Restaurant(
            name=request.form.get('name'),
            location=request.form.get('location'),
            rating=float(request.form.get('rating', 4.0))
        )
        db.session.add(r)
        db.session.commit()
        flash('Restaurant added.', 'success')
        return redirect(url_for('admin_restaurants'))
    return render_template('admin/restaurants.html', restaurants=Restaurant.query.all())

@app.route('/admin/restaurant/edit/<int:rid>', methods=['GET', 'POST'])
@admin_required
def admin_edit_restaurant(rid):
    r = db.session.get(Restaurant, rid)
    if request.method == 'POST':
        r.name = request.form.get('name')
        r.location = request.form.get('location')
        r.rating = float(request.form.get('rating', r.rating))
        db.session.commit()
        flash('Restaurant updated.', 'success')
        return redirect(url_for('admin_restaurants'))
    return render_template('admin/edit_restaurant.html', restaurant=r)

@app.route('/admin/restaurant/delete/<int:rid>', methods=['POST'])
@admin_required
def admin_delete_restaurant(rid):
    r = db.session.get(Restaurant, rid)
    if r:
        db.session.delete(r)
        db.session.commit()
        flash('Restaurant deleted.', 'success')
    return redirect(url_for('admin_restaurants'))

# ── 14. ADMIN: FOODS ──────────────────────────────────────────────────────────

@app.route('/admin/foods', methods=['GET', 'POST'])
@admin_required
def admin_foods():
    if request.method == 'POST':
        f = Food(
            restaurant_id=int(request.form.get('restaurant_id')),
            food_name=request.form.get('food_name'),
            price=float(request.form.get('price', 0)),
            calories=int(request.form.get('calories', 0)),
            protein=float(request.form.get('protein', 0.0)),
            carbs=float(request.form.get('carbs', 0.0)),
            fat=float(request.form.get('fat', 0.0)),
            category=request.form.get('category'),
            diet_type=request.form.get('diet_type'),
            image=request.form.get('image', 'default')
        )
        db.session.add(f)
        db.session.commit()
        flash('Food item added.', 'success')
        return redirect(url_for('admin_foods'))
    return render_template('admin/foods.html',
                           foods=Food.query.all(),
                           restaurants=Restaurant.query.all())

@app.route('/admin/food/edit/<int:fid>', methods=['GET', 'POST'])
@admin_required
def admin_edit_food(fid):
    f = db.session.get(Food, fid)
    if request.method == 'POST':
        f.food_name   = request.form.get('food_name')
        f.price       = float(request.form.get('price', f.price))
        f.calories    = int(request.form.get('calories', f.calories))
        f.protein     = float(request.form.get('protein', f.protein))
        f.carbs       = float(request.form.get('carbs', f.carbs))
        f.fat         = float(request.form.get('fat', f.fat))
        f.category    = request.form.get('category')
        f.diet_type   = request.form.get('diet_type')
        f.restaurant_id = int(request.form.get('restaurant_id'))
        f.image       = request.form.get('image', f.image)
        db.session.commit()
        flash('Food updated.', 'success')
        return redirect(url_for('admin_foods'))
    return render_template('admin/edit_food.html', food=f, restaurants=Restaurant.query.all())

@app.route('/admin/food/delete/<int:fid>', methods=['POST'])
@admin_required
def admin_delete_food(fid):
    f = db.session.get(Food, fid)
    if f:
        db.session.delete(f)
        db.session.commit()
        flash('Food deleted.', 'success')
    return redirect(url_for('admin_foods'))

# ── 15. ADMIN: ORDERS ─────────────────────────────────────────────────────────

@app.route('/admin/orders')
@admin_required
def admin_orders():
    if firebase_service.FIRESTORE_ACTIVE:
        all_orders = firebase_service.get_all_orders()
    else:
        all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=all_orders)

@app.route('/admin/order/status/<int:order_id>', methods=['POST'])
@admin_required
def admin_update_order_status(order_id):
    status = request.form.get('status')
    if firebase_service.FIRESTORE_ACTIVE:
        success = firebase_service.update_order_status(order_id, status)
        if success:
            flash('Order status updated.', 'success')
    else:
        order = db.session.get(Order, order_id)
        if order:
            order.status = status or order.status
            db.session.commit()
            flash('Order status updated.', 'success')
    return redirect(url_for('admin_orders'))

# ── 16. ADMIN: FEEDBACK ───────────────────────────────────────────────────────

@app.route('/admin/feedback')
@admin_required
def admin_feedback():
    if firebase_service.FIRESTORE_ACTIVE:
        reviews = firebase_service.get_all_reviews()
        avg = firebase_service.get_average_rating()
    else:
        reviews = Review.query.order_by(Review.review_id.desc()).all()
        avg = db.session.query(func.avg(Review.rating)).scalar() or 0
    return render_template('admin/feedback.html', reviews=reviews, avg_rating=round(avg, 1))

@app.route('/admin/feedback/delete/<int:rid>', methods=['POST'])
@admin_required
def admin_delete_review(rid):
    if firebase_service.FIRESTORE_ACTIVE:
        firebase_service.delete_review(rid)
        flash('Review deleted.', 'success')
    else:
        r = db.session.get(Review, rid)
        if r:
            db.session.delete(r)
            db.session.commit()
            flash('Review deleted.', 'success')
    return redirect(url_for('admin_feedback'))

# ── MAIN ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
