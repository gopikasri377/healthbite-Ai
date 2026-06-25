import os
from flask import Flask
from werkzeug.security import generate_password_hash
from models import db, User, Restaurant, Food

def create_app_for_seeding():
    app = Flask(__name__)
    db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'smart_bite.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app

def seed_database():
    app = create_app_for_seeding()
    with app.app_context():
        db.drop_all()
        db.create_all()
        print("Database tables created.")

        # Admin User
        admin = User(
            name='Admin',
            email='admin@smartbite.com',
            phone='0000000000',
            password=generate_password_hash('admin123', method='scrypt'),
            reset_pin='0000',
            is_admin=True
        )
        db.session.add(admin)

        # Restaurants with cover images
        restaurants = [
            Restaurant(name="Green Garden Kitchen",   location="123 Health Ave, Diet District",   rating=4.8, image_url="https://images.unsplash.com/photo-1498837167922-41c53b4f0f14?w=800&q=80"),
            Restaurant(name="The Muscle Diner",       location="456 Protein St, Fit Quarter",     rating=4.6, image_url="https://images.unsplash.com/photo-1544025162-d76694265947?w=800&q=80"),
            Restaurant(name="Healthy Balance Cafe",   location="101 Wellness Rd, Green Valley",   rating=4.7, image_url="https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=800&q=80"),
            Restaurant(name="Gourmet Express",        location="789 Flavour Blvd, City Centre",   rating=4.3, image_url="https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=800&q=80"),
            Restaurant(name="Sunrise Breakfast Bar",  location="55 Morning Ln, Sunnyville",       rating=4.9, image_url="https://images.unsplash.com/photo-1533089860892-a7c6f0a88666?w=800&q=80"),
        ]
        db.session.add_all(restaurants)
        db.session.commit()

        # ── Shared image URLs by food type ──────────────────────────────────────
        imgs = {
            'breakfast': "https://images.unsplash.com/photo-1528207776546-3882a1f81d11?w=400&q=80",
            'oats':      "https://images.unsplash.com/photo-1517673132405-a56a62b18caf?w=400&q=80",
            'eggs':      "https://images.unsplash.com/photo-1525351484163-7529414344d8?w=400&q=80",
            'salad':     "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=400&q=80",
            'sandwich':  "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?w=400&q=80",
            'wrap':      "https://images.unsplash.com/photo-1600891964599-f61ba0e24092?w=400&q=80",
            'soup':      "https://images.unsplash.com/photo-1547592166-23ac45744acd?w=400&q=80",
            'steak':     "https://images.unsplash.com/photo-1544025162-d76694265947?w=400&q=80",
            'pasta':     "https://images.unsplash.com/photo-1473093295043-cdd812d0e601?w=400&q=80",
            'pizza':     "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400&q=80",
            'chicken':   "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?w=400&q=80",
            'salmon':    "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=400&q=80",
            'burger':    "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400&q=80",
            'snack':     "https://images.unsplash.com/photo-1576107232684-1279f390859f?w=400&q=80",
            'nuts':      "https://images.unsplash.com/photo-1543362906-acfc16c67564?w=400&q=80",
            'smoothie':  "https://images.unsplash.com/photo-1610970881699-44a5587ce574?w=400&q=80",
            'fruit':     "https://images.unsplash.com/photo-1490474418585-ba9bad8fd0ea?w=400&q=80",
            'yogurt':    "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400&q=80",
        }

        r = restaurants  # alias

        foods = [
            # ── BREAKFAST (10 items) ────────────────────────────────────────────
            Food(restaurant_id=r[4].restaurant_id, food_name="Classic Avocado Toast",        price=9.99,  calories=380,  protein=16.0, carbs=30.0, fat=22.0, category="Breakfast", diet_type="Fitness",     image=imgs['breakfast']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Pancakes with Maple Syrup",   price=11.49, calories=650,  protein=12.0, carbs=110.0,fat=18.0, category="Breakfast", diet_type="Weight Gain", image=imgs['breakfast']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Oatmeal with Fresh Berries",  price=8.99,  calories=310,  protein=8.0,  carbs=60.0, fat=5.0,  category="Breakfast", diet_type="Weight Loss", image=imgs['oats']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Egg White Omelette",          price=10.99, calories=280,  protein=30.0, carbs=5.0,  fat=15.0, category="Breakfast", diet_type="Weight Loss", image=imgs['eggs']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Whole Milk Yogurt Parfait",   price=7.99,  calories=520,  protein=20.0, carbs=55.0, fat=24.0, category="Breakfast", diet_type="Weight Gain", image=imgs['yogurt']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Bacon & Cheese Croissant",    price=8.49,  calories=520,  protein=18.0, carbs=40.0, fat=32.0, category="Breakfast", diet_type="Weight Gain", image=imgs['breakfast']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Whole Wheat Waffles",         price=10.49, calories=450,  protein=15.0, carbs=70.0, fat=14.0, category="Breakfast", diet_type="Fitness",     image=imgs['breakfast']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Breakfast Burrito",           price=13.99, calories=780,  protein=35.0, carbs=65.0, fat=42.0, category="Breakfast", diet_type="Weight Gain", image=imgs['wrap']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Acai Smoothie Bowl",          price=12.99, calories=420,  protein=10.0, carbs=75.0, fat=12.0, category="Breakfast", diet_type="Fitness",     image=imgs['smoothie']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Bulking Oats & Peanut Butter",price=8.49,  calories=750,  protein=25.0, carbs=95.0, fat=30.0, category="Breakfast", diet_type="Weight Gain", image=imgs['oats']),

            # ── LUNCH (10 items) ────────────────────────────────────────────────
            Food(restaurant_id=r[0].restaurant_id, food_name="Avocado Quinoa Salad",        price=12.99, calories=320,  protein=12.5, carbs=35.0, fat=18.0, category="Lunch", diet_type="Weight Loss", image=imgs['salad']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Kale & Cranberry Delight",    price=10.99, calories=250,  protein=8.0,  carbs=40.0, fat=10.0, category="Lunch", diet_type="Weight Loss", image=imgs['salad']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Grilled Chicken Garden Salad",price=14.49, calories=380,  protein=35.0, carbs=15.0, fat=20.0, category="Lunch", diet_type="Weight Loss", image=imgs['salad']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Mediterranean Bean Salad",    price=9.99,  calories=310,  protein=16.0, carbs=45.0, fat=8.0,  category="Lunch", diet_type="Weight Loss", image=imgs['salad']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Tuna Brown Rice Power Bowl",  price=17.49, calories=490,  protein=38.0, carbs=55.0, fat=14.0, category="Lunch", diet_type="Fitness",     image=imgs['salmon']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Lemon Herb Grilled Chicken",  price=15.99, calories=440,  protein=45.0, carbs=35.0, fat=12.0, category="Lunch", diet_type="Fitness",     image=imgs['chicken']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Chicken Club Sandwich",       price=13.99, calories=680,  protein=40.0, carbs=55.0, fat=35.0, category="Lunch", diet_type="Fitness",     image=imgs['sandwich']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Caesar Salad",                price=11.49, calories=420,  protein=12.0, carbs=20.0, fat=35.0, category="Lunch", diet_type="Weight Loss", image=imgs['salad']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Tomato Basil Soup",           price=9.49,  calories=240,  protein=6.0,  carbs=32.0, fat=10.0, category="Lunch", diet_type="Weight Loss", image=imgs['soup']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Veggie Tofu Wrap",            price=11.99, calories=360,  protein=18.0, carbs=42.0, fat=14.0, category="Lunch", diet_type="Fitness",     image=imgs['wrap']),

            # ── DINNER (10 items) ───────────────────────────────────────────────
            Food(restaurant_id=r[1].restaurant_id, food_name="Ribeye Steak & Sweet Potato", price=24.99, calories=890,  protein=65.0, carbs=55.0, fat=48.0, category="Dinner", diet_type="Weight Gain", image=imgs['steak']),
            Food(restaurant_id=r[1].restaurant_id, food_name="BBQ Pulled Pork Platter",     price=19.99, calories=1100, protein=70.0, carbs=80.0, fat=55.0, category="Dinner", diet_type="Weight Gain", image=imgs['steak']),
            Food(restaurant_id=r[1].restaurant_id, food_name="Beef & Cheese Protein Pasta", price=16.99, calories=950,  protein=55.0, carbs=110.0,fat=35.0, category="Dinner", diet_type="Weight Gain", image=imgs['pasta']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Spaghetti Bolognese",         price=15.49, calories=720,  protein=35.0, carbs=85.0, fat=28.0, category="Dinner", diet_type="Weight Gain", image=imgs['pasta']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Margarita Pizza",             price=16.99, calories=850,  protein=35.0, carbs=110.0,fat=30.0, category="Dinner", diet_type="Weight Gain", image=imgs['pizza']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Classic Cheeseburger",        price=12.49, calories=650,  protein=35.0, carbs=45.0, fat=38.0, category="Dinner", diet_type="Weight Gain", image=imgs['burger']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Grilled Salmon & Quinoa",     price=19.99, calories=520,  protein=40.0, carbs=45.0, fat=22.0, category="Dinner", diet_type="Fitness",     image=imgs['salmon']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Lean Turkey Meatballs",       price=14.99, calories=410,  protein=35.0, carbs=25.0, fat=18.0, category="Dinner", diet_type="Fitness",     image=imgs['chicken']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Grilled Fish Tacos",          price=14.99, calories=550,  protein=28.0, carbs=60.0, fat=22.0, category="Dinner", diet_type="Fitness",     image=imgs['salmon']),
            Food(restaurant_id=r[1].restaurant_id, food_name="Loaded Avocado Chicken Burger",price=15.99,calories=820,  protein=48.0, carbs=60.0, fat=45.0, category="Dinner", diet_type="Weight Gain", image=imgs['burger']),

            # ── SNACKS (10 items) ───────────────────────────────────────────────
            Food(restaurant_id=r[1].restaurant_id, food_name="Honey Roasted Mixed Nuts",    price=6.49,  calories=460,  protein=15.0, carbs=25.0, fat=40.0, category="Snacks", diet_type="Weight Gain", image=imgs['nuts']),
            Food(restaurant_id=r[1].restaurant_id, food_name="Triple Meat Pizza Slice",     price=6.99,  calories=650,  protein=35.0, carbs=50.0, fat=38.0, category="Snacks", diet_type="Weight Gain", image=imgs['pizza']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Onion Rings",                 price=5.99,  calories=480,  protein=5.0,  carbs=55.0, fat=28.0, category="Snacks", diet_type="Weight Gain", image=imgs['snack']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Almond Butter Rice Cakes",    price=5.49,  calories=280,  protein=8.0,  carbs=35.0, fat=14.0, category="Snacks", diet_type="Fitness",     image=imgs['snack']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Hummus & Pita Plate",         price=8.99,  calories=410,  protein=12.0, carbs=55.0, fat=18.0, category="Snacks", diet_type="Fitness",     image=imgs['snack']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Baked Sweet Potato Fries",    price=6.49,  calories=250,  protein=3.0,  carbs=45.0, fat=7.0,  category="Snacks", diet_type="Fitness",     image=imgs['snack']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Iced Protein Coffee",         price=6.49,  calories=180,  protein=20.0, carbs=10.0, fat=6.0,  category="Snacks", diet_type="Fitness",     image=imgs['smoothie']),
            Food(restaurant_id=r[4].restaurant_id, food_name="Fresh Orange Juice",          price=4.99,  calories=110,  protein=2.0,  carbs=26.0, fat=0.5,  category="Snacks", diet_type="Weight Loss", image=imgs['fruit']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Cucumber Mint Detox Water",   price=3.99,  calories=30,   protein=0.5,  carbs=7.0,  fat=0.0,  category="Snacks", diet_type="Weight Loss", image=imgs['smoothie']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Chocolate Lava Cake",         price=8.49,  calories=550,  protein=6.0,  carbs=65.0, fat=32.0, category="Snacks", diet_type="Weight Gain", image=imgs['snack']),

            # ── HEALTHY FOODS (10 items) ────────────────────────────────────────
            Food(restaurant_id=r[0].restaurant_id, food_name="Green Detox Smoothie",        price=6.99,  calories=150,  protein=3.0,  carbs=32.0, fat=1.5,  category="Healthy Foods", diet_type="Weight Loss", image=imgs['smoothie']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Berry Citrus Fruit Bowl",     price=8.99,  calories=190,  protein=2.0,  carbs=45.0, fat=0.5,  category="Healthy Foods", diet_type="Weight Loss", image=imgs['fruit']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Lemon Ginger Detox Tea",      price=4.49,  calories=15,   protein=0.1,  carbs=4.0,  fat=0.0,  category="Healthy Foods", diet_type="Weight Loss", image=imgs['smoothie']),
            Food(restaurant_id=r[0].restaurant_id, food_name="Spinach Mushroom Bowl",       price=11.99, calories=280,  protein=14.0, carbs=25.0, fat=15.0, category="Healthy Foods", diet_type="Weight Loss", image=imgs['salad']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Low-Fat Greek Yogurt",        price=4.99,  calories=180,  protein=18.0, carbs=20.0, fat=4.0,  category="Healthy Foods", diet_type="Fitness",     image=imgs['yogurt']),
            Food(restaurant_id=r[2].restaurant_id, food_name="Protein Berry Shake",         price=7.99,  calories=320,  protein=25.0, carbs=35.0, fat=8.0,  category="Healthy Foods", diet_type="Fitness",     image=imgs['smoothie']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Fruit Tart",                  price=6.99,  calories=320,  protein=4.0,  carbs=45.0, fat=14.0, category="Healthy Foods", diet_type="Fitness",     image=imgs['fruit']),
            Food(restaurant_id=r[3].restaurant_id, food_name="Fresh Lemonade",              price=3.99,  calories=150,  protein=0.5,  carbs=40.0, fat=0.0,  category="Healthy Foods", diet_type="Weight Loss", image=imgs['smoothie']),
            Food(restaurant_id=r[1].restaurant_id, food_name="Mass Gainer Chocolate Shake", price=8.99,  calories=1050, protein=60.0, carbs=150.0,fat=25.0, category="Healthy Foods", diet_type="Weight Gain", image=imgs['smoothie']),
            Food(restaurant_id=r[1].restaurant_id, food_name="Double PB Banana Shake",      price=7.49,  calories=680,  protein=30.0, carbs=85.0, fat=28.0, category="Healthy Foods", diet_type="Weight Gain", image=imgs['smoothie']),
        ]

        db.session.add_all(foods)
        db.session.commit()
        print(f"Seeded {len(foods)} food items across 5 categories.")

        # Print category breakdown
        from collections import Counter
        counts = Counter(f.category for f in foods)
        for cat, cnt in sorted(counts.items()):
            print(f"  {cat}: {cnt} items")

        print("Database fully initialized and seeded.")

if __name__ == '__main__':
    seed_database()
