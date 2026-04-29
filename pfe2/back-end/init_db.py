from app import app
from models import db, User
from werkzeug.security import generate_password_hash

def init_db():
    with app.app_context():
        # Create all tables
        db.create_all()
        print("Base de données créée avec succès !")

        # Check if admin already exists
        admin = User.query.filter_by(role='admin').first()
        if not admin:
            admin_user = User(
                username='admin',
                email='admin@edushare.com',
                password=generate_password_hash('admin123', method='scrypt'),
                role='admin'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Compte administrateur créé par défaut (admin / admin123)")
        else:
            print("L'administrateur existe déjà.")

if __name__ == '__main__':
    init_db()
