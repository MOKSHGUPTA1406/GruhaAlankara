import os
from app import app
from models import db, User, Design, Furniture, Booking

def init_db():
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("Database tables created successfully.")

        print("\n--- Testing Database CRUD Operations ---")
        
        print("1. Testing Create...")
        test_user = User.query.filter_by(username='testuser').first()
        if not test_user:
            test_user = User(username='testuser', email='test@example.com')
            test_user.set_password('securepassword')
            db.session.add(test_user)
            
        test_furniture = Furniture.query.filter_by(name='Modern Sofa').first()
        if not test_furniture:
            test_furniture = Furniture(name='Modern Sofa', category='Seating', price=499.99)
            db.session.add(test_furniture)
            
        db.session.commit()
        print(f"Created/Verified user: {test_user.username} and furniture: {test_furniture.name}")

        print("2. Testing Read...")
        queried_user = User.query.filter_by(username='testuser').first()
        print(f"Read user: {queried_user.username} (Email: {queried_user.email})")

        print("3. Testing Update...")
        queried_user.email = 'updated_test@example.com'
        db.session.commit()
        updated_user = User.query.filter_by(username='testuser').first()
        print(f"Updated user email to: {updated_user.email}")

        print("4. Testing Delete...")
        db.session.delete(updated_user)
        db.session.delete(test_furniture)
        db.session.commit()
        deleted_user_check = User.query.filter_by(username='testuser').first()
        print(f"Delete verification (should be None): {deleted_user_check}")
        
        print("\n--- Database Validation Complete ---")

if __name__ == '__main__':
    init_db()
