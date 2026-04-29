#!/usr/bin/env python
"""
Script de migration pour créer la table GroupMessage
"""
import os
import sys

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app, db
from models import GroupMessage

def migrate():
    """Effectuer la migration"""
    with app.app_context():
        try:
            print("🔍 Vérification des tables existantes...")
            inspector = db.inspect(db.engine)
            tables = inspector.get_table_names()
            
            print(f"Tables actuelles: {tables}")
            
            # Créer les tables si elles n'existent pas
            if 'group_message' not in tables:
                print("\n📝 Création de la table group_message...")
                db.create_all()
                print("✅ Table group_message créée avec succès!")
            else:
                print("✅ Table group_message existe déjà")
            
            # Vérifier les colonnes
            if 'group_message' in tables:
                columns = [col['name'] for col in inspector.get_columns('group_message')]
                print(f"\n📋 Colonnes de group_message: {columns}")
            
            print("\n✅ Migration complétée avec succès!")
            
        except Exception as e:
            print(f"❌ Erreur lors de la migration: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == '__main__':
    migrate()
