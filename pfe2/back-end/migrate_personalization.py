from app import app
from models import db
import sqlite3


def migrate_personalization_and_hashtags():
    print("Starting personalization + hashtag migration...")
    con = sqlite3.connect('instance/database.db')
    cur = con.cursor()

    # ---- User onboarding columns ----
    cursor = cur.execute("PRAGMA table_info(user)")
    user_columns = [row[1] for row in cursor.fetchall()]

    if 'status' not in user_columns:
        print("Adding user.status...")
        cur.execute("ALTER TABLE user ADD COLUMN status VARCHAR(80)")
    else:
        print("user.status already exists")

    if 'interests' not in user_columns:
        print("Adding user.interests...")
        cur.execute("ALTER TABLE user ADD COLUMN interests VARCHAR(500)")
    else:
        print("user.interests already exists")

    if 'onboarding_done' not in user_columns:
        print("Adding user.onboarding_done...")
        cur.execute("ALTER TABLE user ADD COLUMN onboarding_done BOOLEAN DEFAULT 0")
        # Existing users should not be blocked by onboarding after migration
        cur.execute("UPDATE user SET onboarding_done = 1 WHERE onboarding_done IS NULL")
    else:
        print("user.onboarding_done already exists")
        cur.execute("UPDATE user SET onboarding_done = 1 WHERE onboarding_done IS NULL")

    # ---- Hashtag table ----
    cur.execute('''
        CREATE TABLE IF NOT EXISTS hashtag (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) UNIQUE NOT NULL
        )
    ''')

    cur.execute('CREATE INDEX IF NOT EXISTS ix_hashtag_name ON hashtag (name)')

    # ---- Association table publication_hashtags ----
    cur.execute('''
        CREATE TABLE IF NOT EXISTS publication_hashtags (
            publication_id INTEGER NOT NULL,
            hashtag_id INTEGER NOT NULL,
            PRIMARY KEY (publication_id, hashtag_id),
            FOREIGN KEY (publication_id) REFERENCES publication (id),
            FOREIGN KEY (hashtag_id) REFERENCES hashtag (id)
        )
    ''')

    con.commit()
    con.close()

    # Ensure any missing SQLAlchemy-managed tables are created
    with app.app_context():
        db.create_all()

    print("Migration completed successfully.")


if __name__ == '__main__':
    migrate_personalization_and_hashtags()
