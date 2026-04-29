#!/usr/bin/env python
"""
Script de migration pour mettre à jour la base de données avec les nouvelles colonnes
"""
import os
import sys
from datetime import datetime

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app, db
from models import User, Skill, Calendar

def migrate():
    """Effectuer la migration"""
    with app.app_context():
        try:
            # Vérifier si la colonne responsible_id existe dans Skill
            inspector = db.inspect(db.engine)
            skill_columns = [col['name'] for col in inspector.get_columns('skill')]
            
            print("📋 Colonnes actuelles dans la table Skill:")
            print(skill_columns)
            
            # Si responsible_id n'existe pas, créer les migrations manuellement
            if 'responsible_id' not in skill_columns:
                print("\n⚠️  Ajout de la colonne responsible_id à Skill...")
                with db.engine.connect() as connection:
                    connection.execute(db.text('ALTER TABLE skill ADD COLUMN responsible_id INTEGER'))
                    connection.execute(db.text('CREATE CONSTRAINT fk_skill_responsible FOREIGN KEY (responsible_id) REFERENCES user(id)'))
                    connection.commit()
                print("✅ Colonne responsible_id ajoutée")
            
            # Vérifier si skill_id existe dans Calendar
            calendar_columns = [col['name'] for col in inspector.get_columns('calendar')]
            print("\n📋 Colonnes actuelles dans la table Calendar:")
            print(calendar_columns)
            
            if 'skill_id' not in calendar_columns:
                print("\n⚠️  Ajout de la colonne skill_id à Calendar...")
                with db.engine.connect() as connection:
                    connection.execute(db.text('ALTER TABLE calendar ADD COLUMN skill_id INTEGER'))
                    connection.execute(db.text('CREATE CONSTRAINT fk_calendar_skill FOREIGN KEY (skill_id) REFERENCES skill(id)'))
                    connection.commit()
                print("✅ Colonne skill_id ajoutée")
            
            print("\n✅ Migration complétée avec succès!")
            
        except Exception as e:
            print(f"\n❌ Erreur lors de la migration: {e}")
            print(f"Type d'erreur: {type(e).__name__}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    print("🚀 Démarrage de la migration...")
    migrate()
