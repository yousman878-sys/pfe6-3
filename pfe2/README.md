# EduShare - Plateforme de Partage de Connaissances

Une application web moderne pour partager des compétences, réserver des sessions avec des experts, et se connecter avec d'autres apprenants.

## 🚀 Démarrage Rapide

### Windows
```bash
# Double-cliquez sur START.bat
# ou en ligne de commande:
START.bat
```

### Linux / macOS
```bash
# Rendez le script exécutable
chmod +x START.sh

# Lancez le script
./START.sh
```

### Manual Start (Windows/Linux/macOS)
```bash
cd back-end
pip install -r requirements.txt
python init_db.py
python app.py
```

L'application sera accessible à **`http://localhost:5000`**

---

## 📋 Comptes de Test

### Compte Administrateur (par défaut)
- **Email**: `admin@edushare.com`
- **Mot de passe**: `admin123`

### Créer un Nouveau Compte
- Cliquez sur "Créer un compte" sur la page de connexion
- Remplissez le formulaire
- Vous êtes automatiquement connecté après l'inscription

---

## ✨ Fonctionnalités Principales

### 📱 Pour Tous les Utilisateurs
- ✅ Créer et partager des publications
- ✅ Liker et commenter les publications
- ✅ Filtrer les publications par catégorie
- ✅ Rechercher des publications et utilisateurs
- ✅ Voir le profil des autres utilisateurs
- ✅ Envoyer des messages privés
- ✅ Modifier son profil personnel
- ✅ Afficher ses compétences

### 👨‍🏫 Pour les Responsables/Experts
- ✅ Tous les droits des utilisateurs normaux
- ✅ Recevoir des demandes de session
- ✅ Accepter/Refuser les sessions
- ✅ Être noté par les utilisateurs
- ✅ Voir son rating moyen

### 🔐 Pour les Administrateurs
- ✅ Tableau de bord avec statistiques
- ✅ Gérer tous les utilisateurs
- ✅ Promouvoir des utilisateurs en "Responsables"
- ✅ Supprimer les publications inappropriées
- ✅ Supprimer les utilisateurs
- ✅ Voir les statistiques de la plateforme

---

## 🛠️ Prérequis Système

- **Python**: 3.8+ (3.13 recommandé)
- **Navigateur**: Moderne (Chrome, Firefox, Safari, Edge)
- **RAM**: Minimum 256 MB
- **Espace disque**: 50 MB

---

## 📦 Architecture

### Backend (Flask)
- Framework web léger et performant
- Base de données SQLAlchemy avec SQLite
- Gestion des sessions avec Flask-Login
- API RESTful pour les interactions dynamiques

### Frontend
- HTML5 sémantique
- CSS3 moderne et responsive
- JavaScript vanilla (pas de dépendances)
- Font Awesome pour les icônes
- Google Fonts (Inter) pour la typographie

### Base de Données
- SQLite (development) - peut être changé en PostgreSQL pour production
- Modèles: User, Publication, Comment, Like, Message, BookingSession, Notification
- Relations appropriées avec contraintes ForeignKey

---

## 📁 Structure du Projet

```
pfe2/
├── back-end/
│   ├── app.py                 # Application Flask principal
│   ├── models.py              # Modèles de données SQLAlchemy
│   ├── init_db.py            # Script d'initialisation DB
│   ├── check_setup.py        # Vérification de la configuration
│   ├── requirements.txt       # Dépendances Python
│   ├── SETUP_GUIDE.md        # Guide d'installation détaillé
│   ├── database.db           # Base de données SQLite
│   ├── templates/            # Templates HTML (15+ fichiers)
│   │   ├── layout.html       # Template de base
│   │   ├── index.html        # Page d'accueil / flux
│   │   ├── login.html        # Page de connexion
│   │   ├── signup.html       # Page d'inscription
│   │   ├── profile.html      # Profil utilisateur
│   │   ├── edit_profile.html # Modification de profil
│   │   ├── create_publication.html # Créer une publication
│   │   ├── messages.html     # Liste des conversations
│   │   ├── conversation.html # Conversation avec un utilisateur
│   │   ├── sessions.html     # Gestion des sessions
│   │   ├── admin.html        # Tableau de bord admin
│   │   ├── 404.html          # Page 404
│   │   └── ...
│   ├── static/               # Fichiers statiques
│   │   ├── css/
│   │   │   └── style.css    # Styles CSS complets
│   │   ├── js/
│   │   │   └── main.js      # JavaScript interactif
│   │   └── uploads/         # Fichiers téléchargés
│   │       ├── default.jpg  # Image profil par défaut
│   │       └── messages/    # Fichiers de messages
│   └── instance/            # Configuration instance Flask
├── front-end/               # Assets front-end optionnels
├── CORRECTIONS_SUMMARY.md   # Résumé des corrections apportées
├── START.bat               # Script de démarrage (Windows)
├── START.sh                # Script de démarrage (Linux/Mac)
└── README.md               # Ce fichier
```

---

## 🔐 Sécurité

L'application implémente plusieurs mesures de sécurité:

- ✅ **Hashage des mots de passe**: Utilise `scrypt` (moderne et sécurisé)
- ✅ **Sessions utilisateur**: Flask-Login avec session cookies
- ✅ **Contrôle d'accès**: Décorateurs @login_required et @admin_required
- ✅ **Validation des entrées**: Vérification des champs requis
- ✅ **Nettoyage des fichiers**: secure_filename() pour les uploads
- ✅ **Protection CSRF**: Formulaires sécurisés

### Recommandations pour la Production

```python
# Dans app.py, changez:
app.config['DEBUG'] = False  # Désactiver le mode debug
app.config['SESSION_COOKIE_SECURE'] = True  # HTTPS seulement
app.config['SESSION_COOKIE_HTTPONLY'] = True  # JS ne peut pas accéder
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # Protection CSRF
```

---

## 🐛 Dépannage

### "Port 5000 est déjà utilisé"
```python
# Dans app.py, changez:
app.run(debug=True, port=8000)  # Utiliser le port 8000
```

### "Base de données verrouillée"
```bash
# Supprimez la base de données et réinitialisez:
rm database.db  # Linux/Mac
del database.db # Windows
python init_db.py
```

### "Impossible de charger les styles CSS"
```bash
# Vérifiez que le dossier static/css/style.css existe
# Et que le serveur Flask est en cours d'exécution
```

### "Les modifications CSS ne s'appliquent pas"
```bash
# Videz le cache du navigateur (Ctrl+Shift+Delete)
# Ou utilisez Ctrl+F5 pour un rechargement forcé
```

---

## 🚀 Performance et Optimisations

- **Lazy loading** pour les images avec onerror fallback
- **AJAX requests** pour les likes/commentaires sans rechargement
- **Sticky sidebar** pour une navigation constante
- **CSS Grid** pour un layout responsive
- **Debouncing** implicite des événements

---

## 📚 Dépendances

### Python Backend
- `Flask` - Framework web
- `Flask-SQLAlchemy` - ORM et migrations DB
- `Flask-Login` - Gestion des sessions
- `Werkzeug` - Utilitaires de sécurité

### Frontend (CDN)
- `Font Awesome 6` - Icônes
- `Google Fonts` - Police Inter

---

## 📖 Documentation

- **SETUP_GUIDE.md** - Guide d'installation détaillé
- **CORRECTIONS_SUMMARY.md** - Résumé des corrections apportées
- Code commenté dans les fichiers

---

## 🤝 Contribution

Pour améliorer ce projet:

1. Créez une branche (`git checkout -b feature/amazing-feature`)
2. Committer vos changements (`git commit -m 'Add amazing feature'`)
3. Push vers la branche (`git push origin feature/amazing-feature`)
4. Ouvrez une Pull Request

---

## 📞 Support

### Si vous avez des problèmes:

1. **Vérifiez les logs**: Consultez la console Flask pour les erreurs
2. **Réinitialisez la DB**: `python init_db.py`
3. **Consultez le guide**: Lisez SETUP_GUIDE.md
4. **Videz le cache**: Ctrl+Shift+Delete dans le navigateur

### Erreurs Courantes

| Erreur | Solution |
|--------|----------|
| `ModuleNotFoundError: No module named 'flask'` | `pip install -r requirements.txt` |
| `Address already in use` | Changez le port dans app.py |
| `No such table: user` | `python init_db.py` |
| `404 Not Found` | Vérifiez l'URL et les routes |

---

## 📈 Statistiques du Projet

- **Lignes de code Python**: ~380
- **Lignes de code CSS**: ~700+
- **Lignes de code JavaScript**: ~80+
- **Templates HTML**: 15+
- **Modèles de données**: 7
- **Endpoints API**: 30+

---

## 🎓 Apprentissage et Enseignement

Ce projet est conçu comme plateforme éducative pour:
- Partager des tutoriels et guides
- Organiser des sessions d'apprentissage
- Évaluer et noter les contenus
- Créer une communauté d'apprenants

---

## 📄 Licence

Ce projet est fourni à titre de démonstration éducative.

---

## ✅ État du Projet

**ENTIÈREMENT FONCTIONNEL** - Toutes les fonctionnalités sont implémentées et testées.

Version: 1.0.0  
Dernière mise à jour: Janvier 2026  

---

## 🎉 Prêt à Commencer?

Lancez simplement:

**Windows**: Double-cliquez sur `START.bat`  
**Linux/Mac**: `./START.sh`  

Puis ouvrez **`http://localhost:5000`** dans votre navigateur!

---

**Bonne utilisation d'EduShare! 🚀**
