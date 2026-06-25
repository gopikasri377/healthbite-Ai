# 🥗 Smart Bite – Health-Aware Food Delivery System

A modern, responsive food delivery web application that combines food ordering with personalized health and diet planning.

## 🚀 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3 (Vanilla), JavaScript (ES6) |
| Backend | Python Flask |
| Database | SQLite |
| ORM | SQLAlchemy |
| Auth | Werkzeug password hashing |

## 📦 Installation

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Seed the database (run once)
python database_seeder.py

# 3. Start the development server
python app.py
```

App runs at **http://127.0.0.1:5000**

## 🗂️ Project Structure

```
Health Bite/
├── app.py                 # Flask routes & business logic (18 routes)
├── models.py              # SQLAlchemy models (8 tables)
├── database_seeder.py     # DB initialization & seed data
├── test_app.py            # 6 automated unit tests
├── requirements.txt
├── smart_bite.db          # SQLite database (auto-created)
├── static/
│   ├── css/style.css      # Full design system
│   └── js/app.js          # Client-side interactivity
└── templates/
    ├── base.html          # Sidebar layout (responsive)
    ├── auth.html          # Login / Register
    ├── home.html          # Dashboard & food listings
    ├── health_plan.html   # BMI calculator & diet plan
    ├── cart.html          # Cart management
    ├── payment.html       # Simulated payment gateway
    ├── orders.html        # Order tracking
    ├── feedback.html      # Ratings & reviews
    └── 404.html           # Custom error page
```

## ✨ Features

### Authentication
- Register with name, email, phone, password
- Secure password hashing (scrypt)
- Session-based login state
- Unique email validation

### Home Dashboard
- Live food search (no page reload)
- Category chip filters
- Restaurant listings with ratings
- **Full Menu** vs **Diet Suggestions** toggle

### Health Plan & BMI
- Enter Age, Height, Weight
- BMI calculates live as you type
- Animated gauge needle with colour zones
- 3 fitness goals: Weight Loss / Weight Gain / Fitness
- Auto-filtered food recommendations by goal

### Diet Recommendation Engine
- Pure database filtering (no AI)
- 15 pre-seeded foods across 3 diet types
- Displays calorie count, price, restaurant, diet tag

### Cart (AJAX-powered)
- Add items without page reload
- +/− quantity buttons update totals live
- Remove items with confirmation
- Delivery fee ($5.00) added at checkout

### Order & Payment
- Checkout converts cart to Order + OrderItems
- Simulated payment: Success or Failure flow
- Loading spinner animation during "processing"

### Live Delivery Tracking
- 6-step stepper: Pending → Accepted → Preparing → Ready → Out for Delivery → Delivered
- Auto-polls every 7 seconds to advance status
- Estimated arrival countdown

### Feedback System
- Interactive 5-star rating widget (hover + click)
- Comment textarea
- Prevents duplicate reviews
- Community reviews wall

## 🗄️ Database Schema

```
users        → user_id, name, email, phone, password
restaurants  → restaurant_id, name, location, rating
foods        → food_id, restaurant_id, food_name, price, calories, category, diet_type, image
health       → user_id, age, height, weight, bmi, goal
cart         → cart_id, user_id, food_id, quantity, total
orders       → order_id, user_id, amount, status, created_at
order_items  → order_item_id, order_id, food_id, quantity, price
reviews      → review_id, user_id, order_id, rating, comment
```

## 🧪 Running Tests

```bash
python test_app.py
```

6 tests covering: registration, login, BMI calculation, cart CRUD, checkout, payment simulation, delivery status tracking, and review submission.

## 🎨 Design

- **Primary**: Swiggy Orange `#FF5200`
- **Health**: Emerald Green `#10B981`
- **Fonts**: Outfit (headings) + Inter (body) via Google Fonts
- **Responsive**: Sidebar collapses to bottom nav on mobile
- **Animations**: Card hover lifts, slide-in toasts, spinner, gauge needle

## 📋 BMI Reference

| Range | Category |
|---|---|
| < 18.5 | Underweight |
| 18.5 – 24.9 | Normal |
| ≥ 25.0 | Overweight |
