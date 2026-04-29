from app import app, db
from sqlalchemy import text

def migrate():
    with app.app_context():
        # Create tables that don't exist according to current models
        db.create_all()
        print("Created missing tables (if any).")

        with db.engine.connect() as conn:
            # Read existing columns once
            user_cols = {
                row[1] for row in conn.execute(text("PRAGMA table_info(user)"))
            }

            alter_statements = []
            if 'availability_start' not in user_cols:
                alter_statements.append("ALTER TABLE user ADD COLUMN availability_start VARCHAR(5)")
            if 'availability_end' not in user_cols:
                alter_statements.append("ALTER TABLE user ADD COLUMN availability_end VARCHAR(5)")
            if 'status' not in user_cols:
                alter_statements.append("ALTER TABLE user ADD COLUMN status VARCHAR(80)")
            if 'interests' not in user_cols:
                alter_statements.append("ALTER TABLE user ADD COLUMN interests VARCHAR(500)")
            if 'onboarding_done' not in user_cols:
                alter_statements.append("ALTER TABLE user ADD COLUMN onboarding_done BOOLEAN DEFAULT 0")
            if 'search_history' not in user_cols:
                alter_statements.append("ALTER TABLE user ADD COLUMN search_history VARCHAR(1000)")

            for stmt in alter_statements:
                conn.execute(text(stmt))
                print(f"Executed: {stmt}")

            # Ensure hashtag tables exist
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS hashtag (
                    id INTEGER PRIMARY KEY,
                    name VARCHAR(100) UNIQUE NOT NULL
                )
            """))

            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS publication_hashtags (
                    publication_id INTEGER NOT NULL,
                    hashtag_id INTEGER NOT NULL,
                    PRIMARY KEY (publication_id, hashtag_id),
                    FOREIGN KEY(publication_id) REFERENCES publication(id),
                    FOREIGN KEY(hashtag_id) REFERENCES hashtag(id)
                )
            """))

            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_hashtag_name ON hashtag (name)"))
            conn.commit()
            print("Migration completed successfully.")

if __name__ == "__main__":
    migrate()
