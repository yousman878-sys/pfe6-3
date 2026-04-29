#!/usr/bin/env python
"""
Script de migration pour ajouter la colonne image à la table Publication
"""
import os
import sys

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app, db

def migrate():
    """Effectuer la migration"""
    with app.app_context():
        try:
            inspector = db.inspect(db.engine)
            pub_columns = [col['name'] for col in inspector.get_columns('publication')]
            
            print("📋 Colonnes actuelles dans la table Publication:")
            print(pub_columns)
            
            if 'image' not in pub_columns:
                print("\n⚠️  Ajout de la colonne image à Publication...")
                with db.engine.connect() as connection:
                    connection.execute(db.text('ALTER TABLE publication ADD COLUMN image VARCHAR(300)'))
                    connection.commit()
                print("✅ Colonne image ajoutée")
            else:
                print("\n✅ La colonne image existe déjà")
            
            print("\n✅ Migration complétée avec succès!")
            
        except Exception as e:
            print(f"\n❌ Erreur lors de la migration: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    migrate()