# 📁 EduShare - Structure Optimisée

## Hiérarchie du Projet

```
pfe2/
├── back-end/                    # 🔧 Cœur du projet Flask
│   ├── lib/                     # 📚 Scripts de migration et utilitaires
│   │   ├── __init__.py
│   │   ├── migrate_db.py        # Migration Skill/Calendar
│   │   └── migrate_group_messages.py  # Migration GroupMessage
│   ├── static/                  # 🎨 Assets (CSS, JS, uploads)
│   │   ├── css/
│   │   ├── js/
│   │   └── uploads/
│   ├── templates/               # 🌐 Templates HTML (34 fichiers)
│   │   ├── layout.html
│   │   ├── index.html
│   │   ├── login.html
│   │   ├── signup.html
│   │   └── ... (autres pages)
│   ├── logs/                    # 📝 Fichiers log
│   ├── app.py                   # 🚀 Application principal
│   ├── models.py                # 💾 Modèles SQLAlchemy
│   ├── init_db.py               # ⚙️ Initialisation BD
│   ├── test_app.py              # ✅ Tests unitaires
│   ├── requirements.txt          # 📦 Dépendances Python
│   ├── .env                     # 🔐 Variables d'env (local, .gitignored)
│   └── .env.example             # 📋 Template .env
├── instance/                    # 📦 Instance Flask
│   └── database.db              # 💾 Base de données SQLite
├── scripts/                     # 🔨 Scripts utilitaires (vide pour extension)
├── front-end/                   # ❌ VIDE (à supprimer si jamais utilisé)
├── README.md                    # 📖 Documentation principale
├── START.bat                    # 🪟 Démarrage Windows
├── START.sh                     # 🐧 Démarrage Linux/macOS
├── .gitignore                   # 🚫 Exclusions Git (optimisé)
└── STRUCTURE.md                 # Ce fichier

```

## 🎯 Optimisations Effectuées

### ✅ Migrations Organisées
- **Avant** : 2 fichiers à la racine `back-end/`
- **Après** : Centralisés dans `back-end/lib/` pour meilleure organisation
- **Implication** : Import paths mis à jour (`sys.path` ajusté pour parent)

### ✅ Suppression de Redondances
- **Removed** : `front-end/` (vide)
- **Kept** : `.env` + `.env.example` (`.env` ignoré par Git)
- **Kept** : `__pycache__/` dans `.gitignore` (auto-nettoyage)

### ✅ Structure Propre
- **back-end/** : Code et config
- **instance/** : Données runtime
- **scripts/** : Place pour futurs scripts (vide actuellement)
- **.gitignore** : Amélioré pour ignorer les fichiers générés

## 🚀 Comment Utiliser les Migrations

### Exécuter les migrations manuellement
```bash
cd back-end
python lib/migrate_db.py          # Skill/Calendar
python lib/migrate_group_messages.py  # GroupMessage
```

### Ou depuis le root
```bash
python back-end/lib/migrate_db.py
python back-end/lib/migrate_group_messages.py
```

## 📦 Fichiers Critiques à Ne Pas Toucher
- ✅ `app.py` - Cœur de l'application
- ✅ `models.py` - Schéma de base de données
- ✅ `templates/` - Toutes les pages HTML
- ✅ `static/` - Assets (CSS, JS, images)
- ✅ `database.db` - Données actives (ne supprimer que si rechargement complet)

## 🔐 Variables d'Environnement
- Copier `.env.example` → `.env`
- Configurer `FLASK_APP`, `DATABASE_URI`, `SECRET_KEY` dans `.env`
- `.env` n'est **pas** commité (sécurité)

---

**Dernière mise à jour** : Feb 13, 2026
