from app import app
from models import db
import sqlite3

def add_column():
    print("Migrating database...")
    con = sqlite3.connect('instance/database.db')
    cur = con.cursor()
    
    # Check if column exists
    cursor = cur.execute("PRAGMA table_info(publication)")
    columns = [row[1] for row in cursor.fetchall()]
    
    if 'video_url' not in columns:
        print("Adding video_url column to publication table...")
        cur.execute("ALTER TABLE publication ADD COLUMN video_url TEXT")
        con.commit()
    else:
        print("Column video_url already exists.")
        
    con.close()
    print("Migration complete.")

if __name__ == '__main__':
    add_column()
