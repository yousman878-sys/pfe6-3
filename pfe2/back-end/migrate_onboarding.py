#!/usr/bin/env python3
"""
Migration script for adding onboarding + hashtag features to EduShare.
This script safely adds new columns and tables without losing existing data.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import User, Publication, Hashtag, Follow

def migrate():
    """Run the migration."""
    with app.app_context():
        print("🔄 Starting migration for onboarding + hashtag features...")
        
        # Create all new tables (will not overwrite existing ones)
        print("  ✓ Creating tables (if not exist)...")
        db.create_all()
        
        # Add new columns to User table if they don't exist
        print("  ✓ Checking User table columns...")
        with db.engine.connect() as conn:
            # Check User columns
            inspector = db.inspect(db.engine)
            user_columns = [col['name'] for col in inspector.get_columns('user')]
            
            if 'status' not in user_columns:
                print("    - Adding 'status' column to User...")
                conn.execute(db.text('ALTER TABLE user ADD COLUMN status VARCHAR(80);'))
                conn.commit()
            
            if 'interests' not in user_columns:
                print("    - Adding 'interests' column to User...")
                conn.execute(db.text('ALTER TABLE user ADD COLUMN interests VARCHAR(500);'))
                conn.commit()

            if 'level' not in user_columns:
                print("    - Adding 'level' column to User...")
                conn.execute(db.text('ALTER TABLE user ADD COLUMN level VARCHAR(40);'))
                conn.commit()

            if 'objective' not in user_columns:
                print("    - Adding 'objective' column to User...")
                conn.execute(db.text('ALTER TABLE user ADD COLUMN objective VARCHAR(80);'))
                conn.commit()

            if 'preferred_format' not in user_columns:
                print("    - Adding 'preferred_format' column to User...")
                conn.execute(db.text('ALTER TABLE user ADD COLUMN preferred_format VARCHAR(200);'))
                conn.commit()
            
            if 'onboarding_done' not in user_columns:
                print("    - Adding 'onboarding_done' column to User...")
                conn.execute(db.text('ALTER TABLE user ADD COLUMN onboarding_done BOOLEAN DEFAULT 0;'))
                conn.commit()
            
            # Check if Hashtag table exists
            if 'hashtag' not in inspector.get_table_names():
                print("    - Hashtag table not found, creating via db.create_all()...")
            else:
                print("    ✓ Hashtag table already exists")
            
            # Check if publication_hashtags table exists
            if 'publication_hashtags' not in inspector.get_table_names():
                print("    - publication_hashtags table not found, creating via db.create_all()...")
            else:
                print("    ✓ publication_hashtags association table already exists")

            if 'follow' not in inspector.get_table_names():
                print("    - follow table not found, creating via db.create_all()...")
            else:
                print("    ✓ follow table already exists")
        
        print("\n✅ Migration completed successfully!")
        print("\n📋 Changes made:")
        print("  • User.status (VARCHAR 80) - for onboarding status selection")
        print("  • User.interests (VARCHAR 500) - comma-separated interests")
        print("  • User.level (VARCHAR 40) - onboarding level")
        print("  • User.objective (VARCHAR 80) - onboarding objective")
        print("  • User.preferred_format (VARCHAR 200) - preferred content formats")
        print("  • User.onboarding_done (BOOLEAN) - tracks if user completed onboarding")
        print("  • Hashtag table - stores hashtags")
        print("  • publication_hashtags table - many-to-many relationship")
        print("  • Follow table - follower/followed relationships")
        
        # Count existing users
        user_count = User.query.count()
        print(f"\n👥 Total users in database: {user_count}")
        if user_count > 0:
            done_count = User.query.filter_by(onboarding_done=True).count()
            print(f"   • Onboarding completed: {done_count}")
            print(f"   • Needs onboarding: {user_count - done_count}")

if __name__ == '__main__':
    try:
        migrate()
    except Exception as e:
        print(f"\n❌ Migration failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
