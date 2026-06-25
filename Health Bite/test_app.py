import unittest
import os
import tempfile
from app import app, db
from models import User, Restaurant, Food, Health, Cart, Order, OrderItem, Review

class SmartBiteTestCase(unittest.TestCase):

    def setUp(self):
        # Configure a temporary SQLite file for testing
        self.db_fd, self.db_name = tempfile.mkstemp()
        app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{self.db_name}'
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        
        self.client = app.test_client()
        
        with app.app_context():
            db.create_all()
            
            # Create seed data for testing
            self.seed_test_data()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()
        os.close(self.db_fd)
        os.unlink(self.db_name)

    def seed_test_data(self):
        # Seed 1 Restaurant
        rest = Restaurant(name="Test Bistro", location="456 Test Way", rating=4.5)
        db.session.add(rest)
        db.session.commit()
        
        # Seed 3 Foods matching the 3 goals
        f1 = Food(
            restaurant_id=rest.restaurant_id,
            food_name="Weight Loss Salad",
            price=10.00,
            calories=200,
            category="Lunch",
            diet_type="Weight Loss",
            image="salad"
        )
        f2 = Food(
            restaurant_id=rest.restaurant_id,
            food_name="Weight Gain Shake",
            price=8.00,
            calories=700,
            category="Snacks",
            diet_type="Weight Gain",
            image="shake"
        )
        f3 = Food(
            restaurant_id=rest.restaurant_id,
            food_name="Fitness Salmon",
            price=15.00,
            calories=450,
            category="Dinner",
            diet_type="Fitness",
            image="salmon"
        )
        db.session.add_all([f1, f2, f3])
        db.session.commit()
        
        self.food_salad_id = f1.food_id
        self.food_shake_id = f2.food_id
        self.food_salmon_id = f3.food_id

    # Helper: Register and Login a Test User
    def register_and_login(self, email="testuser@example.com", name="Test User", password="password123", phone="1234567890"):
        self.client.post('/register', data={
            'name': name,
            'email': email,
            'phone': phone,
            'password': password,
            'reset_pin': '1234'
        }, follow_redirects=True)

    # 1. Test registration and login
    def test_registration_and_login(self):
        # Test registration
        response = self.client.post('/register', data={
            'name': 'Bob Smith',
            'email': 'bob@example.com',
            'phone': '9876543210',
            'password': 'bobspassword',
            'reset_pin': '1234'
        }, follow_redirects=True)
        self.assertIn(b'Bob Smith', response.data)
        
        # Logout
        response = self.client.get('/logout', follow_redirects=True)
        self.assertIn(b'Login', response.data)
        
        # Login with correct credentials
        response = self.client.post('/login', data={
            'email': 'bob@example.com',
            'password': 'bobspassword'
        }, follow_redirects=True)
        self.assertIn(b'Welcome back, Bob Smith!', response.data)

        # Login with incorrect credentials
        response = self.client.post('/login', data={
            'email': 'bob@example.com',
            'password': 'wrongpassword'
        }, follow_redirects=True)
        self.assertIn(b'Invalid email or password.', response.data)

    # 2. Test BMI formula calculation and Goal Filter
    def test_bmi_and_diet_recommendations(self):
        # Register and Login
        self.register_and_login()
        
        # Post physical parameters (Height: 180cm, Weight: 80kg)
        # BMI should be: 80 / (1.8 ^ 2) = 80 / 3.24 = 24.69 -> 24.7 (Normal)
        response = self.client.post('/health/update', data={
            'age': '25',
            'height': '180',
            'weight': '80',
            'goal': 'Weight Loss'
        }, follow_redirects=True)
        
        self.assertIn(b'24.7', response.data)
        self.assertIn(b'Normal', response.data)
        self.assertIn(b'Weight Loss', response.data)
        
        # Verify weight loss salad is in recommendations list
        self.assertIn(b'Weight Loss Salad', response.data)
        # Verify weight gain shake is NOT in recommendation list
        self.assertNotIn(b'Weight Gain Shake', response.data)

    # 3. Test Cart actions (add, update, remove)
    def test_cart_operations(self):
        self.register_and_login()
        
        # 3.1. Add item to cart
        response = self.client.post('/cart/add', json={
            'food_id': self.food_salad_id,
            'quantity': 2
        })
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['cart_count'], 2)
        
        # 3.2. View cart
        response = self.client.get('/cart')
        self.assertIn(b'Weight Loss Salad', response.data)
        self.assertIn(b'2', response.data) # check quantity in HTML
        
        # Get cart item ID
        with app.app_context():
            cart_item = Cart.query.first()
            cart_id = cart_item.cart_id
            
        # 3.3. Update quantity
        response = self.client.post('/cart/update', json={
            'cart_id': cart_id,
            'quantity': 3
        })
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['cart_count'], 3)
        self.assertEqual(data['item_total'], 30.00) # 3 * $10.00
        
        # 3.4. Remove item
        response = self.client.post('/cart/remove', json={
            'cart_id': cart_id
        })
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['cart_count'], 0)

    # 4. Test Checkout and Payment Simulation
    def test_checkout_and_payment(self):
        self.register_and_login()
        
        # Add food to cart
        self.client.post('/cart/add', json={'food_id': self.food_salmon_id, 'quantity': 1})
        
        # Trigger checkout
        response = self.client.post('/checkout', follow_redirects=True)
        # Should redirect to payment page
        self.assertIn(b'Secure Checkout Portal', response.data)
        self.assertIn(b'$20.00', response.data) # $15.00 Salmon + $5.00 Delivery Fee
        
        # Get created order ID
        with app.app_context():
            order = Order.query.first()
            order_id = order.order_id
            
        # Simulate payment success
        response = self.client.post(f'/payment/process/{order_id}', data={
            'payment_status': 'success'
        }, follow_redirects=True)
        
        self.assertIn(b'Payment successful!', response.data)
        self.assertIn(b'Order Confirmed!', response.data)
        
        # Check order status updated
        with app.app_context():
            updated_order = db.session.get(Order, order_id)
            self.assertEqual(updated_order.status, 'Accepted')

    # 5. Test Delivery Tracking Status Loop Simulation
    def test_delivery_status_simulation(self):
        self.register_and_login()
        self.client.post('/cart/add', json={'food_id': self.food_salmon_id, 'quantity': 1})
        self.client.post('/checkout')
        
        with app.app_context():
            order = Order.query.first()
            order_id = order.order_id
            # Set to Accepted simulating successful payment
            order.status = 'Accepted'
            db.session.commit()
            
        # Call simulation endpoint
        # Accepted -> Preparing
        response = self.client.get(f'/order/simulate_step/{order_id}')
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['status'], 'Preparing')
        
        # Track until Delivered
        for expected_status in ['Ready', 'Out for Delivery', 'Delivered']:
            response = self.client.get(f'/order/simulate_step/{order_id}')
            data = response.get_json()
            self.assertEqual(data['status'], expected_status)

    # 6. Test Feedback Reviews System
    def test_feedback_submission(self):
        self.register_and_login()
        
        # Add order that is already delivered
        with app.app_context():
            user = User.query.first()
            ord_record = Order(user_id=user.user_id, amount=15.00, status='Delivered')
            db.session.add(ord_record)
            db.session.commit()
            order_id = ord_record.order_id
            
        # Submit review
        response = self.client.post(f'/feedback/submit/{order_id}', data={
            'rating': '5',
            'comment': 'Awesome protein-rich salmon! Highly recommended.'
        }, follow_redirects=True)
        
        self.assertIn(b'Thank you for your feedback!', response.data)
        self.assertIn(b'Awesome protein-rich salmon!', response.data)

    # 7. Test 404 Error Handler
    def test_404_error_handler(self):
        response = self.client.get('/nonexistent_route')
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'Page Not Found', response.data)

    # 8. Test Forgot Password Flow
    def test_forgot_password_flow(self):
        # Create a test user with known pin
        self.register_and_login(email="forgot@example.com", name="Forgot User", password="oldpassword")
        self.client.get('/logout')
        
        # Step 1: Incorrect PIN
        response = self.client.post('/forgot-password?step=1', data={
            'email': 'forgot@example.com',
            'pin': '9999'
        }, follow_redirects=True)
        self.assertIn(b'Email or PIN does not match', response.data)
        
        # Step 1: Correct PIN
        response = self.client.post('/forgot-password?step=1', data={
            'email': 'forgot@example.com',
            'pin': '1234'
        }, follow_redirects=True)
        # Should proceed to step 2 without error
        self.assertNotIn(b'Email or PIN does not match', response.data)
        
        # Step 2: Update password
        with self.client.session_transaction() as sess:
            # Check if reset_user_id is set
            self.assertIn('reset_user_id', sess)
            
        response = self.client.post('/forgot-password?step=2', data={
            'new_password': 'newpassword123',
            'confirm_password': 'newpassword123'
        }, follow_redirects=True)
        self.assertIn(b'Password reset successfully', response.data)
        
        # Login with new password
        response = self.client.post('/login', data={
            'email': 'forgot@example.com',
            'password': 'newpassword123'
        }, follow_redirects=True)
        self.assertIn(b'Welcome back, Forgot User!', response.data)

    # 9. Test Admin Authentication and Access Control
    def test_admin_access_control(self):
        from werkzeug.security import generate_password_hash
        # Create an admin user
        with app.app_context():
            admin = User(
                name="Admin User",
                email="admin@example.com",
                phone="0000000000",
                password=generate_password_hash("adminpassword", method='scrypt'),
                reset_pin="0000",
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
            
        # Try accessing admin dashboard without login
        response = self.client.get('/admin', follow_redirects=True)
        self.assertIn(b'Admin access required', response.data)
        
        # Try accessing admin dashboard as normal user
        self.register_and_login()
        response = self.client.get('/admin', follow_redirects=True)
        self.assertIn(b'Admin access required', response.data)
        self.client.get('/logout')
        
        # Login as admin
        response = self.client.post('/admin/login', data={
            'email': 'admin@example.com',
            'password': 'adminpassword'
        }, follow_redirects=True)
        self.assertIn(b'Welcome, Admin User!', response.data)

    # 10. Test User Profile Update
    def test_user_profile_update(self):
        self.register_and_login(name="Old Name", phone="1111111111")
        
        # Test GET
        response = self.client.get('/profile')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Old Name', response.data)
        
        # Test POST update
        response = self.client.post('/profile', data={
            'name': 'New Name',
            'email': 'test@example.com',
            'phone': '2222222222',
            'new_password': ''
        }, follow_redirects=True)
        self.assertIn(b'Profile updated successfully', response.data)
        self.assertIn(b'New Name', response.data)
        
        # Verify DB update
        with app.app_context():
            user = User.query.filter_by(email='test@example.com').first()
            self.assertEqual(user.name, 'New Name')
            self.assertEqual(user.phone, '2222222222')

    # 11. Test Budget Based Food Suggestions (Max Price)
    def test_budget_food_filter(self):
        self.register_and_login()
        # Create health profile
        self.client.post('/health/update', data={
            'age': '30',
            'weight': '70',
            'height': '175',
            'goal': 'Fitness'
        }, follow_redirects=True)
        
        # Create some foods with different prices
        with app.app_context():
            r1 = Restaurant(name="Test Rest", location="Loc", rating=5.0)
            db.session.add(r1)
            db.session.commit()
            
            f1 = Food(restaurant_id=r1.restaurant_id, food_name="Cheap Food", price=5.0, calories=300, category="Snacks", diet_type="Fitness")
            f2 = Food(restaurant_id=r1.restaurant_id, food_name="Expensive Food", price=25.0, calories=500, category="Dinner", diet_type="Fitness")
            db.session.add_all([f1, f2])
            db.session.commit()
            
        # Test without filter
        response = self.client.get('/diet-plan')
        self.assertIn(b'Cheap Food', response.data)
        self.assertIn(b'Expensive Food', response.data)
        
        # Test with budget filter
        response = self.client.get('/diet-plan?max_price=10.0')
        self.assertIn(b'Cheap Food', response.data)
        self.assertNotIn(b'Expensive Food', response.data)
        
if __name__ == '__main__':
    unittest.main()
