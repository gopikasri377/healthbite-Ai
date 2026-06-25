from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    reset_pin = db.Column(db.String(10), nullable=True)        # 4-digit PIN for forgot password
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    
    # Relationships
    health = db.relationship('Health', backref='user', uselist=False, cascade="all, delete-orphan")
    cart_items = db.relationship('Cart', backref='user', cascade="all, delete-orphan")
    orders = db.relationship('Order', backref='user', cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='user', cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<User {self.email}>"

class Restaurant(db.Model):
    __tablename__ = 'restaurants'
    
    restaurant_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    image_url = db.Column(db.String(500), nullable=True)
    rating = db.Column(db.Float, default=0.0)
    
    # Relationships
    foods = db.relationship('Food', backref='restaurant', cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Restaurant {self.name}>"

class Food(db.Model):
    __tablename__ = 'foods'
    
    food_id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.restaurant_id'), nullable=False)
    food_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    calories = db.Column(db.Integer, nullable=False)
    protein = db.Column(db.Float, nullable=True, default=0.0)
    carbs = db.Column(db.Float, nullable=True, default=0.0)
    fat = db.Column(db.Float, nullable=True, default=0.0)
    category = db.Column(db.String(50), nullable=False)  # e.g., Salad, Main Course, Drinks, etc.
    diet_type = db.Column(db.String(50), nullable=False) # Weight Loss, Weight Gain, Fitness, or Regular/Standard
    image = db.Column(db.String(500), nullable=True)     # SVG name or image URL
    
    # Relationships
    cart_items = db.relationship('Cart', backref='food', cascade="all, delete-orphan")
    order_items = db.relationship('OrderItem', backref='food', cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Food {self.food_name}>"

class Health(db.Model):
    __tablename__ = 'health'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), primary_key=True)
    age = db.Column(db.Integer, nullable=False)
    height = db.Column(db.Float, nullable=False) # In cm
    weight = db.Column(db.Float, nullable=False) # In kg
    bmi = db.Column(db.Float, nullable=False)
    goal = db.Column(db.String(50), nullable=False) # Weight Loss, Weight Gain, Fitness

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Health User:{self.user_id} BMI:{self.bmi}>"

class Cart(db.Model):
    __tablename__ = 'cart'
    
    cart_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    food_id = db.Column(db.Integer, db.ForeignKey('foods.food_id'), nullable=False)
    quantity = db.Column(db.Integer, default=1, nullable=False)
    total = db.Column(db.Float, nullable=False) # quantity * food.price

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Cart User:{self.user_id} Food:{self.food_id} Qty:{self.quantity}>"

class Order(db.Model):
    __tablename__ = 'orders'
    
    order_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='Pending', nullable=False) # Pending -> Accepted -> Preparing -> Ready -> Out for Delivery -> Delivered
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='order', cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='order', cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Order {self.order_id} Status:{self.status}>"

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    
    order_item_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    food_id = db.Column(db.Integer, db.ForeignKey('foods.food_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False) # Unit price at purchase time

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<OrderItem Order:{self.order_id} Food:{self.food_id} Qty:{self.quantity}>"

class Review(db.Model):
    __tablename__ = 'reviews'
    
    review_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False) # 1 to 5
    comment = db.Column(db.Text, nullable=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Review {self.review_id} Rating:{self.rating}>"
