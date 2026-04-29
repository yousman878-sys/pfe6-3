"""Tests backend pour EduShare (compatibles avec l'architecture actuelle)."""

import os
import tempfile

import pytest
from werkzeug.security import generate_password_hash

from app import app as flask_app
from models import db, User, Publication, Skill


@pytest.fixture
def app():
    temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    temp_db.close()

    flask_app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{temp_db.name}",
        WTF_CSRF_ENABLED=False,
    )

    with flask_app.app_context():
        db.session.remove()
        db.drop_all()
        db.create_all()

    yield flask_app

    with flask_app.app_context():
        db.session.remove()
        db.drop_all()

    if os.path.exists(temp_db.name):
        os.unlink(temp_db.name)


@pytest.fixture
def client(app):
    return app.test_client()


def create_user(username='testuser', email='test@example.com', password='password123', role='user'):
    user = User(
        username=username,
        email=email,
        password=generate_password_hash(password, method='scrypt'),
        role=role,
    )
    db.session.add(user)
    db.session.commit()
    return user


class TestAuth:
    def test_login_page_accessible(self, client):
        response = client.get('/login')
        assert response.status_code == 200
        assert b'Connexion' in response.data

    def test_signup_page_accessible(self, client):
        response = client.get('/signup')
        assert response.status_code == 200
        assert 'Créer un compte'.encode('utf-8') in response.data

    def test_signup_valid_creates_user(self, client, app):
        response = client.post(
            '/signup',
            data={
                'username': 'newuser',
                'email': 'new@example.com',
                'password': 'password123',
            },
            follow_redirects=True,
        )
        assert response.status_code == 200

        with app.app_context():
            user = User.query.filter_by(email='new@example.com').first()
            assert user is not None
            assert user.username == 'newuser'

    def test_signup_duplicate_email(self, client, app):
        with app.app_context():
            create_user(username='existing', email='existing@example.com')

        response = client.post(
            '/signup',
            data={
                'username': 'another',
                'email': 'existing@example.com',
                'password': 'password123',
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert b'dej' in response.data.lower() or b'utilis' in response.data.lower()

    def test_login_valid(self, client, app):
        with app.app_context():
            create_user()

        response = client.post(
            '/login',
            data={'email': 'test@example.com', 'password': 'password123'},
            follow_redirects=True,
        )
        assert response.status_code == 200


class TestPublications:
    def test_create_publication_requires_login(self, client):
        response = client.get('/create_publication')
        assert response.status_code == 302
        assert '/login' in response.location

    def test_create_publication_valid(self, client, app):
        with app.app_context():
            create_user()

        client.post('/login', data={'email': 'test@example.com', 'password': 'password123'})

        response = client.post(
            '/create_publication',
            data={
                'title': 'Publication de test',
                'content': 'Contenu de test avec plus de dix caracteres.',
                'category': 'General',
            },
            follow_redirects=True,
        )

        assert response.status_code == 200

        with app.app_context():
            publication = Publication.query.filter_by(title='Publication de test').first()
            assert publication is not None
            assert publication.user_id is not None


class TestSkills:
    def test_add_skill_requires_login(self, client):
        response = client.get('/skills')
        assert response.status_code == 302
        assert '/login' in response.location

    def test_add_skill_valid(self, client, app):
        with app.app_context():
            create_user()

        client.post('/login', data={'email': 'test@example.com', 'password': 'password123'})

        response = client.post(
            '/skills',
            data={
                'action': 'add',
                'skill': 'Python Programming',
                'description': 'Advanced Python programming skills',
            },
            follow_redirects=True,
        )

        assert response.status_code == 200

        with app.app_context():
            skill = Skill.query.filter_by(name='Python Programming').first()
            assert skill is not None
            assert skill.approval_status == 'pending'


class TestAdmin:
    def test_admin_requires_admin_role(self, client, app):
        with app.app_context():
            create_user(username='regular', email='regular@example.com', role='user')

        client.post('/login', data={'email': 'regular@example.com', 'password': 'password123'})
        response = client.get('/admin', follow_redirects=False)

        assert response.status_code == 302


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
