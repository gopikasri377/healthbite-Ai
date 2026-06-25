import os
import logging
from datetime import datetime, timezone
import firebase_admin
from firebase_admin import credentials, firestore

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global flag to track if Firestore is active
FIRESTORE_ACTIVE = False
db_fs = None

# Check if credentials file exists in workspace root
CRED_PATH = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'firebase-service-account.json')

if os.path.exists(CRED_PATH):
    try:
        cred = credentials.Certificate(CRED_PATH)
        firebase_admin.initialize_app(cred)
        db_fs = firestore.client()
        FIRESTORE_ACTIVE = True
        logger.info("Firebase Admin successfully initialized. Firestore is active.")
    except Exception as e:
        logger.error(f"Failed to initialize Firebase Admin: {e}")
        FIRESTORE_ACTIVE = False
else:
    logger.warning("firebase-service-account.json not found in root. Falling back to local SQLite DB.")
    FIRESTORE_ACTIVE = False

# Helper function to convert Firestore Timestamp / value to timezone-aware datetime
def to_datetime(val):
    if not val:
        return datetime.now(timezone.utc)
    if isinstance(val, datetime):
        return val
    try:
        return datetime.fromisoformat(str(val))
    except Exception:
        return datetime.now(timezone.utc)

# ── 1. WRAPPER CLASSES FOR DATA COMPATIBILITY ─────────────────────────────────

class FirestoreCartItem:
    def __init__(self, cart_id, user_id, food_id, quantity, total, food):
        self.cart_id = cart_id
        self.user_id = user_id
        self.food_id = food_id
        self.quantity = quantity
        self.total = total
        self.food = food

class FirestoreOrderItem:
    def __init__(self, order_item_id, order_id, food_id, quantity, price, food):
        self.order_item_id = order_item_id
        self.order_id = order_id
        self.food_id = food_id
        self.quantity = quantity
        self.price = price
        self.food = food

class FirestoreOrder:
    def __init__(self, order_id, user_id, user_name, amount, status, created_at, order_items=None, reviews=None):
        self.order_id = order_id
        self.user_id = user_id
        self.user_name = user_name
        self.amount = amount
        self.status = status
        self.created_at = created_at
        self.order_items = order_items or []
        self.reviews = reviews or []

class FirestoreReview:
    def __init__(self, review_id, user_id, user_name, order_id, rating, comment, created_at=None, user=None, order=None):
        self.review_id = review_id
        self.user_id = user_id
        self.user_name = user_name
        self.order_id = order_id
        self.rating = rating
        self.comment = comment
        self.created_at = created_at
        self.user = user or FirestoreUserMock(user_id, user_name)
        self.order = order or FirestoreOrderMock(order_id, created_at)

class FirestoreUserMock:
    def __init__(self, user_id, name, email=""):
        self.user_id = user_id
        self.name = name
        self.email = email or f"user{user_id}@example.com"

class FirestoreOrderMock:
    def __init__(self, order_id, created_at=None):
        self.order_id = order_id
        self.created_at = created_at or datetime.now(timezone.utc)

# ── 2. CART COLLECTION INTERFACES ─────────────────────────────────────────────

def get_cart_items(user_id):
    from models import Food
    if not FIRESTORE_ACTIVE:
        return []
    
    doc_ref = db_fs.collection('carts').document(str(user_id))
    doc = doc_ref.get()
    if not doc.exists:
        return []
    
    data = doc.to_dict()
    items_data = data.get('items', [])
    
    cart_items = []
    for it in items_data:
        food_id = it.get('food_id')
        food = Food.query.get(food_id)
        if not food:
            continue
        
        cart_items.append(FirestoreCartItem(
            cart_id=it.get('cart_id'),
            user_id=user_id,
            food_id=food_id,
            quantity=it.get('quantity', 1),
            total=it.get('total', 0.0),
            food=food
        ))
    return cart_items

def add_to_cart(user_id, food_id, quantity=1):
    from models import Food
    if not FIRESTORE_ACTIVE:
        return False
        
    food = Food.query.get(food_id)
    if not food:
        return False
        
    doc_ref = db_fs.collection('carts').document(str(user_id))
    doc = doc_ref.get()
    
    items = []
    if doc.exists:
        items = doc.to_dict().get('items', [])
        
    existing_item = next((it for it in items if it.get('food_id') == food_id), None)
    if existing_item:
        existing_item['quantity'] += quantity
        existing_item['total'] = existing_item['quantity'] * food.price
    else:
        import time
        cart_id = int(time.time() * 1000)
        items.append({
            'cart_id': cart_id,
            'food_id': food_id,
            'quantity': quantity,
            'total': quantity * food.price
        })
        
    doc_ref.set({
        'user_id': user_id,
        'items': items
    })
    return True

def update_cart(user_id, cart_id, quantity):
    from models import Food
    if not FIRESTORE_ACTIVE:
        return None
        
    doc_ref = db_fs.collection('carts').document(str(user_id))
    doc = doc_ref.get()
    if not doc.exists:
        return None
        
    data = doc.to_dict()
    items = data.get('items', [])
    
    target_item = next((it for it in items if it.get('cart_id') == cart_id), None)
    if not target_item:
        return None
        
    food = Food.query.get(target_item.get('food_id'))
    if not food:
        return None
        
    target_item['quantity'] = quantity
    target_item['total'] = quantity * food.price
    
    doc_ref.set({
        'user_id': user_id,
        'items': items
    })
    return target_item['total']

def remove_cart(user_id, cart_id):
    if not FIRESTORE_ACTIVE:
        return False
        
    doc_ref = db_fs.collection('carts').document(str(user_id))
    doc = doc_ref.get()
    if not doc.exists:
        return False
        
    data = doc.to_dict()
    items = data.get('items', [])
    
    new_items = [it for it in items if it.get('cart_id') != cart_id]
    
    doc_ref.set({
        'user_id': user_id,
        'items': new_items
    })
    return True

def clear_cart(user_id):
    if not FIRESTORE_ACTIVE:
        return
    doc_ref = db_fs.collection('carts').document(str(user_id))
    doc_ref.delete()

# ── 3. ORDERS COLLECTION INTERFACES ───────────────────────────────────────────

def create_order(user_id, amount, cart_items):
    from models import User
    if not FIRESTORE_ACTIVE:
        return None
        
    user = User.query.get(user_id)
    user_name = user.name if user else "User"
    
    import time
    order_id = int(time.time() * 1000)
    
    order_ref = db_fs.collection('orders').document(str(order_id))
    
    items_data = []
    for ci in cart_items:
        items_data.append({
            'food_id': ci.food_id,
            'quantity': ci.quantity,
            'price': ci.food.price
        })
        
    order_ref.set({
        'order_id': order_id,
        'user_id': user_id,
        'user_name': user_name,
        'amount': amount,
        'status': 'Pending',
        'created_at': datetime.utcnow(),
        'items': items_data
    })
    
    clear_cart(user_id)
    return order_id

def update_order_status(order_id, status):
    if not FIRESTORE_ACTIVE:
        return False
    doc_ref = db_fs.collection('orders').document(str(order_id))
    doc = doc_ref.get()
    if not doc.exists:
        return False
    doc_ref.update({'status': status})
    return True

def get_order(order_id):
    from models import Food, User
    if not FIRESTORE_ACTIVE:
        return None
        
    doc_ref = db_fs.collection('orders').document(str(order_id))
    doc = doc_ref.get()
    if not doc.exists:
        return None
        
    data = doc.to_dict()
    user_id = data.get('user_id')
    user = User.query.get(user_id)
    
    order_items = []
    for it in data.get('items', []):
        food = Food.query.get(it.get('food_id'))
        order_items.append(FirestoreOrderItem(
            order_item_id=0,
            order_id=order_id,
            food_id=it.get('food_id'),
            quantity=it.get('quantity'),
            price=it.get('price'),
            food=food
        ))
        
    reviews = []
    reviews_ref = db_fs.collection('reviews').where('order_id', '==', int(order_id)).stream()
    for r_doc in reviews_ref:
        r_data = r_doc.to_dict()
        reviews.append(FirestoreReview(
            review_id=r_doc.id,
            user_id=r_data.get('user_id'),
            user_name=r_data.get('user_name', user.name if user else "User"),
            order_id=order_id,
            rating=r_data.get('rating'),
            comment=r_data.get('comment'),
            created_at=to_datetime(r_data.get('created_at'))
        ))
        
    order = FirestoreOrder(
        order_id=order_id,
        user_id=user_id,
        user_name=data.get('user_name', user.name if user else "User"),
        amount=data.get('amount'),
        status=data.get('status'),
        created_at=to_datetime(data.get('created_at')),
        order_items=order_items,
        reviews=reviews
    )
    return order

def get_user_orders(user_id):
    if not FIRESTORE_ACTIVE:
        return []
        
    docs = db_fs.collection('orders').where('user_id', '==', user_id).stream()
    
    orders_list = []
    for doc in docs:
        o = get_order(int(doc.id))
        if o:
            orders_list.append(o)
            
    orders_list.sort(key=lambda x: x.created_at, reverse=True)
    return orders_list

def get_all_orders():
    if not FIRESTORE_ACTIVE:
        return []
        
    docs = db_fs.collection('orders').stream()
    
    orders_list = []
    for doc in docs:
        o = get_order(int(doc.id))
        if o:
            orders_list.append(o)
            
    orders_list.sort(key=lambda x: x.created_at, reverse=True)
    return orders_list

# ── 4. REVIEWS COLLECTION INTERFACES ──────────────────────────────────────────

def submit_review(user_id, order_id, rating, comment):
    from models import User
    if not FIRESTORE_ACTIVE:
        return False
        
    user = User.query.get(user_id)
    user_name = user.name if user else "User"
    
    review_ref = db_fs.collection('reviews').document(str(order_id))
    review_ref.set({
        'user_id': user_id,
        'user_name': user_name,
        'order_id': order_id,
        'rating': rating,
        'comment': comment,
        'created_at': datetime.utcnow()
    })
    return True

def get_all_reviews():
    from models import User
    if not FIRESTORE_ACTIVE:
        return []
        
    docs = db_fs.collection('reviews').stream()
    
    reviews_list = []
    for doc in docs:
        data = doc.to_dict()
        user_id = data.get('user_id')
        user = User.query.get(user_id)
        
        order_id = data.get('order_id')
        order = FirestoreOrderMock(order_id, to_datetime(data.get('created_at')))
        
        reviews_list.append(FirestoreReview(
            review_id=doc.id,
            user_id=user_id,
            user_name=data.get('user_name', user.name if user else "User"),
            order_id=order_id,
            rating=data.get('rating'),
            comment=data.get('comment'),
            created_at=to_datetime(data.get('created_at')),
            user=user,
            order=order
        ))
        
    reviews_list.sort(key=lambda x: x.created_at or datetime.min, reverse=True)
    return reviews_list

def get_average_rating():
    if not FIRESTORE_ACTIVE:
        return 0.0
        
    docs = db_fs.collection('reviews').stream()
    ratings = [d.to_dict().get('rating', 0) for d in docs]
    if not ratings:
        return 0.0
    return round(sum(ratings) / len(ratings), 1)

def delete_review(review_id):
    if not FIRESTORE_ACTIVE:
        return False
    doc_ref = db_fs.collection('reviews').document(str(review_id))
    doc_ref.delete()
    return True
