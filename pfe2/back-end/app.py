"""
================================================================================
APPLICATION FLASK - EDUSHARE
================================================================================
Point d'entrée principal de l'application web EDUSHARE.

Ce fichier contient:
- Configuration de l'application Flask
- Routes (pages et API)
- Logique métier (contrôleurs)
- Filtres Jinja2 personnalisés
- Middleware (before_request, after_request)

Auteur: Équipe PFE
Description: Plateforme éducative collaborative - Backend Flask
================================================================================
"""

# =============================================================================
# IMPORTS
# =============================================================================
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Publication, Comment, Like, Message, BookingSession, Notification, SessionTab, Skill, SkillRequest, Group, GroupMember, Calendar, SessionRequest, GroupMessage, Report, Hashtag, Follow
from sqlalchemy import or_
import os
import re
import uuid
from datetime import datetime, timezone
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from markupsafe import Markup, escape



# =============================================================================
# CONFIGURATION FLASK
# =============================================================================
app = Flask(__name__)

# -------------------------------------------------------------------------
# Clé secrète pour les sessions et tokens CSRF
# -------------------------------------------------------------------------
app.config['SECRET_KEY'] = 'pfe_key_2026'

# -------------------------------------------------------------------------
# Configuration de la base de données SQLite
# -------------------------------------------------------------------------
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

# -------------------------------------------------------------------------
# Dossier pour les fichiers uploadés (images, avatars)
# -------------------------------------------------------------------------
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'static', 'uploads')

# -------------------------------------------------------------------------
# Configuration des cookies de session (sécurité)
# -------------------------------------------------------------------------
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # Protection CSRF
app.config['SESSION_COOKIE_HTTPONLY'] = True   # Empêche JS d'accéder au cookie
app.config['SESSION_COOKIE_SECURE'] = False    # True en production (HTTPS)
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 heure
app.config['SESSION_REFRESH_EACH_REQUEST'] = True  # Rafraîchit le cookie à chaque requête

# Initialisation de SQLAlchemy avec l'app Flask
db.init_app(app)

# =============================================================================
# FILTRES JINJA2 PERSONNALISÉS
# =============================================================================
# Les filtres Jinja permettent de transformer les données dans les templates.
# Utilisation dans les templates: {{ texte | hashtag_links }}
# =============================================================================

@app.template_filter('hashtag_links')
def hashtag_links_filter(text):
    """
    Filtre qui convertit les #hashtags en liens cliquables.
    
    Exemple: "J'aime le #Python" → "J'aime le <a href='/hashtag/python'>@python</a>"
    
    Args:
        text: Texte contenant des hashtags
    Returns:
        Markup: HTML avec les liens (sécurisé contre XSS)
    """
    import re as _re
    safe_text = escape(str(text))  # Échappe le HTML pour éviter XSS
    def _repl(m):
        return f'<a href="/hashtag/{m.group(1).lower()}" class="hashtag-link">#{m.group(1)}</a>'
    return Markup(_re.sub(r'#([\w\u00C0-\u024F]+)', _repl, str(safe_text)))


# =============================================================================
# GESTIONNAIRE D'AUTHENTIFICATION (Flask-Login)
# =============================================================================
# Flask-Login gère la session utilisateur automatiquement.
# =============================================================================

login_manager = LoginManager()
login_manager.login_view = 'login'  # Page de redirection si non connecté
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    """
    Callback appelé à chaque requête pour charger l'utilisateur depuis la session.
    
    Args:
        user_id: ID de l'utilisateur stocké dans le cookie de session
    Returns:
        User: L'objet utilisateur ou None si non trouvé
    """
    try:
        return db.session.get(User, int(user_id))
    except:
        return None

# =============================================================================
# FONCTIONS UTILITAIRES - SESSIONS PAR ONGLET
# =============================================================================
# Problème: Un utilisateur peut avoir plusieurs onglets ouverts.
# Solution: Chaque onglet a un ID unique pour éviter les conflits de session.

def get_or_create_tab_session():
    """
    Obtient ou crée un ID unique pour l'onglet/navigateur courant.
    
    Utilise un cookie 'tab_session_id' pour identifier l'onglet.
    Si le cookie n'existe pas, génère un UUID unique.
    
    Returns:
        str: UUID unique pour cet onglet
    """
    tab_id = request.cookies.get('tab_session_id')
    
    if not tab_id:
        tab_id = str(uuid.uuid4())  # Génère un nouvel ID unique
    
    return tab_id


# =============================================================================
# MIDDLEWARE AVANT RÉQUÊTE (@app.before_request)
# =============================================================================
# S'exécute avant chaque route. Permet de:
# - Vérifier l'état de l'utilisateur
# - Forcer l'onboarding
# - Initialiser des variables de requête
# =============================================================================

@app.before_request
def before_request():
    """
    Middleware exécuté avant chaque requête HTTP.
    
    Actions:
    1. Initialise l'ID de session par onglet
    2. Force l'onboarding si l'utilisateur ne l'a pas terminé
    """
    # 1. Gestion des sessions par onglet
    request.tab_session_id = get_or_create_tab_session()
    
    # 2. Vérification onboarding (sauf pour certaines routes)
    if current_user.is_authenticated and not current_user.onboarding_done:
        endpoint = request.endpoint or ''
        allowed_endpoints = {'onboarding', 'logout', 'static'}
        if endpoint not in allowed_endpoints:
            return redirect(url_for('onboarding'))


# =============================================================================
# MIDDLEWARE APRÈS RÉQUÊTE (@app.after_request)
# =============================================================================
# S'exécute après chaque requête (si pas d'erreur).
# Permet d'ajouter des headers ou modifier la réponse.
# =============================================================================

@app.after_request
def after_request(response):
    """
    Middleware exécuté après chaque requête réussie.
    
    Actions:
    1. Définit le cookie tab_session_id
    2. Ajoute des headers anti-cache pour la sécurité
    """
    # 1. Cookie pour identifier l'onglet
    if hasattr(request, 'tab_session_id'):
        response.set_cookie(
            'tab_session_id',
            request.tab_session_id,
            max_age=3600,
            httponly=True,
            samesite='Lax'
        )
    
    # 2. Headers anti-cache (empêche le navigateur de mettre en cache les pages)
    response.cache_control.no_cache = True
    response.cache_control.no_store = True
    response.cache_control.must_revalidate = True
    response.cache_control.max_age = 0
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    
    return response


# =============================================================================
# DÉCORATEUR admin_required
# =============================================================================
# Décorateur personnalisé pour protéger les routes admin.
# Utilisation: @admin_required au-dessus d'une route
# =============================================================================

def admin_required(f):
    """
    Décorateur qui vérifie que l'utilisateur est un administrateur.
    
    Si l'utilisateur n'est pas connecté ou n'est pas admin:
    - Affiche un message d'erreur
    - Redirige vers la page d'accueil
    
    Usage:
        @app.route('/admin')
        @login_required
        @admin_required
        def admin_panel():
            ...
    """
    @wraps(f)  # Préserve les métadonnées de la fonction décorée
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash("Accès refusé. Vous devez être administrateur.", "error")
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# =============================================================================
# FILTRE DE SÉRIALISATION (pour JSON API)
# =============================================================================

@app.template_filter('serialize_session')
def serialize_session(session):
    """
    Convertit un objet BookingSession en dictionnaire (pour JSON API).
    
    Permet de sérialiser les objets SQLAlchemy pour les renvoyer en JSON.
    
    Args:
        session: Objet BookingSession
    Returns:
        dict: Données sérialisées ou None
    """
    if not session:
        return None
    return {
        'id': session.id,
        'status': session.status,
        'scheduled_time': session.scheduled_time.isoformat() if session.scheduled_time else None,
        'requester': {
            'id': session.requester.id, 
            'username': session.requester.username,
            'profile_pic': session.requester.profile_pic or 'default.jpg'
        },
        'responsible': {
            'id': session.responsible.id, 
            'username': session.responsible.username,
            'profile_pic': session.responsible.profile_pic or 'default.jpg'
        }
    }


# =============================================================================
# ROUTE: PAGE D'ACCUEIL (FLUX D'ACTUALITÉ)
# =============================================================================
# Route principale - Affiche les publications selon différents filtres.
# =============================================================================

@app.route('/')
def index():
    """
    Page d'accueil - Flux d'actualités.
    
    Paramètres URL:
    - category: Filtrer par catégorie (Informatique, Maths, etc.)
    - search: Rechercher dans les publications
    - hashtag: Filtrer par hashtag (#tag)
    - author_id: Publications d'un utilisateur spécifique
    - feed: Mode du flux (for_you, following, recent)
    
    Logique:
    1. Filtre les publications approuvées uniquement
    2. Masque les publications signalées par l'utilisateur
    3. Applique les filtres de recherche/catégorie/hashtag
    4. Si connecté: utilise l'algorithme de recommandation
    5. Si non connecté: affiche les publications récentes
    """
    category = request.args.get('category')
    search = request.args.get('search')
    hashtag_raw = request.args.get('hashtag')
    hashtag = hashtag_raw.strip().lower().lstrip('#') if hashtag_raw else None
    author_id = request.args.get('author_id', type=int)
    feed_mode = request.args.get('feed', 'for_you')
    allowed_feed_modes = {'for_you', 'following', 'recent'}
    if feed_mode not in allowed_feed_modes:
        feed_mode = 'for_you'

    if not current_user.is_authenticated and feed_mode == 'following':
        feed_mode = 'recent'

    # Afficher uniquement les publications approuvées
    query = Publication.query.filter_by(approved=True)

    # Masquer les publications signalées par l'utilisateur courant
    if current_user.is_authenticated:
        hidden_pub_ids = [
            row[0] for row in db.session.query(Report.reported_publication_id)
            .filter(
                Report.reporter_id == current_user.id,
                Report.reason.like('[HIDE_FEED]%'),
                Report.reported_publication_id.isnot(None)
            ).all()
            if row[0] is not None
        ]
        if hidden_pub_ids:
            query = query.filter(~Publication.id.in_(hidden_pub_ids))

        if feed_mode == 'following':
            followed_ids = [
                row[0] for row in db.session.query(Follow.followed_id)
                .filter(Follow.follower_id == current_user.id).all()
            ]
            if followed_ids:
                query = query.filter(Publication.user_id.in_(followed_ids))
            else:
                query = query.filter(Publication.id == -1)

    if category:
        query = query.filter_by(category=category)

    if author_id:
        query = query.filter(Publication.user_id == author_id)

    users = []
    skills = []

    if hashtag:
        tag_obj = Hashtag.query.filter_by(name=hashtag.lower().lstrip('#')).first()
        if tag_obj:
            query = query.filter(Publication.hashtags.any(Hashtag.id == tag_obj.id))

    if search:
        term = f"%{search}%"
        # Also check for hashtag search (#word)
        if search.startswith('#'):
            tag_name = search.lstrip('#').lower()
            tag_obj = Hashtag.query.filter_by(name=tag_name).first()
            if tag_obj:
                query = query.filter(Publication.hashtags.any(Hashtag.id == tag_obj.id))
        else:
            query = query.filter(or_(Publication.title.ilike(term), Publication.content.ilike(term)))

        # Search Users
        users = User.query.filter(or_(User.username.ilike(term), User.bio.ilike(term))).all()

        # Search Skills
        skills = Skill.query.filter(or_(Skill.name.ilike(term), Skill.description.ilike(term))).all()

        if current_user.is_authenticated:
            update_user_search_history(current_user, search)
            db.session.commit()

    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 10
    total_count = query.count()
    
    # Personalised ordering for logged-in users
    if current_user.is_authenticated:
        if feed_mode in ('recent', 'following'):
            publications = query.order_by(Publication.timestamp.desc()).offset((page-1) * per_page).limit(per_page).all()
        else:
            # Get recommended then paginate
            all_recommended = get_recommended_publications(current_user, query)
            start = (page-1) * per_page
            publications = all_recommended[start:start+per_page]
        is_personalised = bool(current_user.interests)
    else:
        publications = query.order_by(Publication.timestamp.desc()).offset((page-1) * per_page).limit(per_page).all()
        is_personalised = False
    
    total_pages = (total_count + per_page - 1) // per_page

    # Suggestions de responsables
    suggested_responsibles = User.query.filter_by(is_responsible=True).order_by(User.username).all()

    # Feed enrichment for a more social homepage
    feed_metrics = {
        'publications': Publication.query.filter_by(approved=True).count(),
        'responsibles': User.query.filter_by(is_responsible=True).count(),
        'hashtags': Hashtag.query.count(),
    }

    latest_publications = Publication.query.filter_by(approved=True).order_by(Publication.timestamp.desc()).limit(8).all()
    featured_members = []
    seen_user_ids = set()
    for pub in latest_publications:
        if pub.author.id not in seen_user_ids:
            featured_members.append(pub.author)
            seen_user_ids.add(pub.author.id)
        if len(featured_members) == 6:
            break

    trending_hashtags = sorted(
        Hashtag.query.all(),
        key=lambda tag: len([pub for pub in tag.publications if pub.approved]),
        reverse=True
    )[:6]

    upcoming_calendar_sessions = Calendar.query.filter(
        Calendar.session_date >= datetime.now(timezone.utc)
    ).order_by(Calendar.session_date.asc()).limit(4).all()

    authors_for_filter = User.query.join(Publication, Publication.user_id == User.id).filter(
        Publication.approved == True
    ).distinct().order_by(User.username.asc()).all()

    suggested_follow_users = []
    following_users_count = 0
    following_publications_count = 0
    if current_user.is_authenticated:
        followed_ids = [row[0] for row in db.session.query(Follow.followed_id).filter(Follow.follower_id == current_user.id).all()]
        following_users_count = len(followed_ids)
        if followed_ids:
            following_publications_count = Publication.query.filter(
                Publication.approved == True,
                Publication.user_id.in_(followed_ids)
            ).count()
        follow_query = User.query.filter(User.id != current_user.id)
        if followed_ids:
            follow_query = follow_query.filter(~User.id.in_(followed_ids))
        suggested_follow_users = follow_query.order_by(User.is_responsible.desc(), User.rating.desc()).limit(5).all()

    return render_template('index.html',
                           publications=publications,
                           suggested_responsibles=suggested_responsibles,
                           suggested_follow_users=suggested_follow_users,
                           searched_users=users,
                           searched_skills=skills,
                           search_term=search,
                           active_hashtag=hashtag,
                           selected_category=category,
                           selected_author_id=author_id,
                           selected_feed_mode=feed_mode,
                           following_users_count=following_users_count,
                           following_publications_count=following_publications_count,
                           authors_for_filter=authors_for_filter,
                           is_personalised=is_personalised,
                           feed_metrics=feed_metrics,
                           featured_members=featured_members,
                           trending_hashtags=trending_hashtags,
                           upcoming_calendar_sessions=upcoming_calendar_sessions,
                           current_page=page,
                           total_pages=total_pages,
                           total_count=total_count)

# --- Auto-Moderation Helper ---
def check_content(text):
    """
    Vérifie si le contenu est approprié.
    Retourne (is_safe, reason)
    """
    bad_words = ['insulte', 'merde', 'connard', 'idiot', 'stupide'] # À enrichir
    text_lower = text.lower()
    for word in bad_words:
        if word in text_lower:
            return False, f"Contient des mots interdits: {word}"
    return True, None

# --- Availability Helper ---
def check_availability(responsible, requested_time):
    """
    Vérifie si l'heure demandée est dans les créneaux du responsable.
    requested_time est un objet datetime.
    """
    if not responsible.availability_start or not responsible.availability_end:
        return True # Si pas d'horaires définis, on considère disponible par défaut (ou false selon règle métier)
        
    req_time_str = requested_time.strftime('%H:%M')
    return responsible.availability_start <= req_time_str <= responsible.availability_end

# ---------------------------------------------------------------------------
# Hashtag helpers
# ---------------------------------------------------------------------------
HASHTAG_RE = re.compile(r'#([\w\u00C0-\u024F]+)', re.UNICODE)

def extract_hashtags(text):
    """Return list of lowercase hashtag names (without #) found in text."""
    return [m.lower() for m in HASHTAG_RE.findall(text)]

def attach_hashtags(publication, text):
    """Parse hashtags from text and attach corresponding Hashtag rows to publication."""
    names = extract_hashtags(text)
    publication.hashtags = []
    for name in set(names):
        tag = Hashtag.query.filter_by(name=name).first()
        if not tag:
            tag = Hashtag(name=name)
            db.session.add(tag)
        publication.hashtags.append(tag)

def render_hashtags(text):
    """Replace #tag occurrences with clickable links (used in Jinja filter)."""
    return HASHTAG_RE.sub(
        lambda m: f'<a href="/hashtag/{m.group(1).lower()}" class="hashtag-link">#{m.group(1)}</a>',
        text
    )

# =============================================================================
# SYSTÈME D'ONBOARDING - CONSTANTES
# =============================================================================
# Ces constantes définissent les options du questionnaire de première connexion.
# Elles sont utilisées dans le formulaire d'onboarding et pour les recommandations.
# =============================================================================

# Statuts/Profils utilisateur
ONBOARDING_STATUSES = [
    'Étudiant',
    'Enseignant / Formateur',
    'Professionnel actif',
    'Freelance / Indépendant',
    'En reconversion professionnelle',
    'Autre',
]

# Domaines d'intérêt
ONBOARDING_INTERESTS = [
    'Informatique & Technologie',
    'Mathématiques & Sciences',
    'Langues & Littérature',
    'Cuisine & Gastronomie',
    'Art & Design',
    'Sport & Bien-être',
    'Musique',
    'Business & Entrepreneuriat',
    'Développement Personnel',
    'Sciences Humaines',
]

# Niveaux
ONBOARDING_LEVELS = [
    'Débutant',
    'Intermédiaire',
    'Avancé',
]

# Objectifs
ONBOARDING_OBJECTIVES = [
    'Apprendre',
    'Partager',
    'Les deux',
]

# Formats préférés
ONBOARDING_FORMATS = [
    'Articles',
    'Vidéos',
    'Sessions live',
    'Groupes',
]


# =============================================================================
# MAPPAGES POUR LE SYSTÈME DE RECOMMANDATION
# =============================================================================
# Ces dictionnaires font le lien entre les choix d'onboarding et les catégories de publications.

# Map interest label → Publication.category values
# Ex: "Informatique & Technologie" → ["Informatique"]
INTEREST_CATEGORY_MAP = {
    'Informatique & Technologie': ['Informatique'],
    'Mathématiques & Sciences':   ['Mathématiques'],
    'Langues & Littérature':      ['Langues'],
    'Cuisine & Gastronomie':      ['Cuisine'],
    'Art & Design':               ['Art & Design'],
    'Sport & Bien-être':          ['Sport'],
    'Musique':                    ['Musique'],
    'Business & Entrepreneuriat': ['Business'],
    'Développement Personnel':    ['Développement Personnel'],
    'Sciences Humaines':          ['Sciences Humaines'],
}

# Map format préféré → catégories correspondantes
FORMAT_CATEGORY_MAP = {
    'Articles': ['Langues', 'Développement Personnel', 'Sciences Humaines'],
    'Vidéos': ['Informatique', 'Art & Design', 'Sport'],
    'Sessions live': ['Mathématiques', 'Business'],
    'Groupes': ['Informatique', 'Mathématiques', 'Langues', 'Cuisine', 'Art & Design', 'Sport', 'Musique', 'Business', 'Développement Personnel', 'Sciences Humaines'],
}

# Mots-clés pour détecter le niveau dans le contenu
LEVEL_KEYWORDS = {
    'Débutant': ['débutant', 'initiation', 'introduction', 'premier', 'bases'],
    'Intermédiaire': ['intermédiaire', 'pratique', 'projet', 'atelier'],
    'Avancé': ['avancé', 'expert', 'approfondi', 'architecture'],
}

# Mots-clés pour détecter le format dans le contenu
FORMAT_KEYWORDS = {
    'Articles': ['guide', 'article', 'explication', 'tutoriel'],
    'Vidéos': ['vidéo', 'youtube', 'démonstration'],
    'Sessions live': ['session', 'live', 'webinaire', 'planning'],
    'Groupes': ['groupe', 'communauté', 'discussion'],
}


# =============================================================================
# ALGORITHME DE RECOMMANDATION
# =============================================================================

def get_recommended_publications(user, base_query):
    """
    Algorithme de recommandation personnalisé.
    
    Cette fonction classe les publications selon leur pertinence pour l'utilisateur.
    Le score est basé sur:
    1. Intérêts déclarés lors de l'onboarding (+10 points)
    2. Catégories des publications aimées précédemment (+10 points)
    3. Format préféré détecté dans le contenu (+2 points par mot-clé)
    4. Mots-clés de niveau (Débutant/Intermédiaire/Avancé) (+3 points)
    5. Termes de recherche récents (+2 points)
    6. Nombre de likes (bonus minoritaire: +0.1 par like)
    
    Args:
        user: Objet User avec les données d'onboarding
        base_query: Requête SQLAlchemy de base (publications filtrées)
    
    Returns:
        list: Publications triées par score décroissant
    """
    preferred_cats = set()  # Catégories préférées de l'utilisateur

    # -------------------------------------------------------------------------
    # 1. Extraire les catégories depuis les intérêts d'onboarding
    # -------------------------------------------------------------------------
    if user.interests:
        for interest in user.interests.split(','):
            interest = interest.strip()
            cats = INTEREST_CATEGORY_MAP.get(interest, [])
            preferred_cats.update(cats)

    # -------------------------------------------------------------------------
    # 2. Extraire les catégories depuis les publications aimées
    # -------------------------------------------------------------------------
    liked_pub_ids = [l.publication_id for l in Like.query.filter_by(user_id=user.id).all()]
    if liked_pub_ids:
        liked_pubs = Publication.query.filter(Publication.id.in_(liked_pub_ids)).all()
        for lp in liked_pubs:
            if lp.category:
                preferred_cats.add(lp.category)

    # -------------------------------------------------------------------------
    # 3. Ajouter les catégories correspondant aux formats préférés
    # -------------------------------------------------------------------------
    preferred_formats = [fmt.strip() for fmt in (user.preferred_format or '').split(',') if fmt.strip()]
    for pref_format in preferred_formats:
        preferred_cats.update(FORMAT_CATEGORY_MAP.get(pref_format, []))

    # -------------------------------------------------------------------------
    # 4. Termes de recherche récents (pour personnaliser davantage)
    # -------------------------------------------------------------------------
    search_terms = []
    if user.search_history:
        search_terms = [term.strip().lower() for term in user.search_history.split(',') if term.strip()]

    # -------------------------------------------------------------------------
    # 5. Calcul du score pour chaque publication
    # -------------------------------------------------------------------------
    all_pubs = base_query.order_by(Publication.timestamp.desc()).all()

    def score_publication(pub):
        """
        Calcule le score de pertinence d'une publication.
        
        Plus le score est élevé, plus la publication est pertinente pour l'utilisateur.
        """
        score = 0
        
        # Catégorie correspondante aux intérêts
        if pub.category and pub.category in preferred_cats:
            score += 10
        
        # Contenu pour analyse textuelle
        content_blob = f"{pub.title} {pub.content}".lower()
        
        # Mots-clés de niveau (Débutant/Intermédiaire/Avancé)
        level_keywords = LEVEL_KEYWORDS.get((user.level or '').strip(), [])
        for keyword in level_keywords:
            if keyword in content_blob:
                score += 3
        
        # Mots-clés de format
        for pref_format in preferred_formats:
            for keyword in FORMAT_KEYWORDS.get(pref_format, []):
                if keyword in content_blob:
                    score += 2
        
        # Termes de recherche récents
        for term in search_terms:
            if term and term in content_blob:
                score += 2
        
        # Bonus populaire (minoritaire pour ne pas favoriser uniquement le viral)
        score += len(pub.likes) * 0.1
        
        return score

    # Retourne les publications triées par score décroissant
    return sorted(all_pubs, key=score_publication, reverse=True)


def update_user_search_history(user, raw_search):
    """
    Met à jour l'historique de recherche de l'utilisateur.
    
    Cette fonction est utilisée pour améliorer les recommandations:
    - Les termes recherchés sont stockés (max 20)
    - Les termes récents sont prioritaires dans le score de recommandation
    
    Args:
        user: Objet User à mettre à jour
        raw_search: Terme de recherche brut (non traité)
    """
    if not raw_search:
        return

    search = raw_search.strip().lower()
    if not search:
        return

    # Récupère les termes existants
    current_terms = [term.strip() for term in (user.search_history or '').split(',') if term.strip()]
    
    # Déplace le terme en première position (plus récent)
    if search in current_terms:
        current_terms.remove(search)
    current_terms.insert(0, search)
    
    # Garde uniquement les 20 derniers termes
    user.search_history = ','.join(current_terms[:20])


# =============================================================================
# ROUTE: CRÉATION D'UNE PUBLICATION
# =============================================================================
# Permet aux utilisateurs de créer une nouvelle publication.
# =============================================================================

@app.route('/create_publication', methods=['GET', 'POST'])
@login_required
def create_publication():
    """
    Route pour créer une nouvelle publication.
    
    Méthodes:
    - GET: Affiche le formulaire de création
    - POST: Traite le formulaire et crée la publication
    
    Étapes du traitement:
    1. Validation des champs (titre, contenu)
    2. Auto-modération (vérification du contenu)
    3. Upload d'image (si présente)
    4. Extraction et attachement des hashtags
    5. Création en base de données
    6. Notification admin si contenu suspect
    """
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        content = request.form.get('content', '').strip()
        
        # Validation
        if not title or not content:
            flash('Le titre et le contenu sont obligatoires.', 'error')
            return render_template('create_publication.html')
        
        if len(title) < 3:
            flash('Le titre doit contenir au moins 3 caractères.', 'error')
            return render_template('create_publication.html')
            
        if len(content) < 10:
            flash('Le contenu doit contenir au moins 10 caractères.', 'error')
            return render_template('create_publication.html')
        
        # Les publications sont visibles directement; l'admin intervient ensuite via la modération.
        is_safe, reason = check_content(title + " " + content)

        approval_status = 'approved'
        approved = True
        
        video_url = request.form.get('video_url', '').strip() or None
        
        # Handle image upload
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                # Validate file type
                allowed_extensions = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
                ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
                if ext not in allowed_extensions:
                    flash('Format de fichier non autorisé. Utilisez JPG, PNG, GIF ou WebP.', 'error')
                    return render_template('create_publication.html')
                
                # Validate file size (5MB max)
                file.seek(0, 2)
                file_size = file.tell()
                file.seek(0)
                if file_size > 5 * 1024 * 1024:
                    flash('La taille du fichier ne doit pas dépasser 5MB.', 'error')
                    return render_template('create_publication.html')
                
                # Generate unique filename
                import uuid
                image_filename = f"{uuid.uuid4().hex}.{ext}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)
                file.save(filepath)
        
        try:
            # Créer la publication
            new_pub = Publication(
                title=title, 
                category=category or None, 
                content=content,
                video_url=video_url,
                image=image_filename,
                author=current_user,
                approved=approved,
                approval_status=approval_status
            )
            db.session.add(new_pub)
            db.session.flush()  # get new_pub.id before commit

            # Attach hashtags extracted from content and title
            attach_hashtags(new_pub, title + ' ' + content)

            db.session.commit()
            
            if approved:
                flash('Publication créée avec succès !', 'success')
            else:
                flash(f'Publication soumise pour validation (Raison: Contenu potentiellement inapproprié).', 'warning')
                
                # Notifier admin
                admin = User.query.filter_by(role='admin').first()
                if admin:
                    notif = Notification(
                        user_id=admin.id,
                        content=f"Publication suspecte de {current_user.username} (Auto-Modération)",
                        link='/admin/pending_publications',
                        is_read=False
                    )
                    db.session.add(notif)
                    db.session.commit()
            
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            # Delete uploaded image if failed
            if image_filename:
                try:
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
                except:
                    pass
            flash(f'Erreur lors de la création: {str(e)}', 'error')
            return render_template('create_publication.html')
    
    return render_template('create_publication.html')



# =============================================================================
# ROUTE: PROFIL UTILISATEUR
# =============================================================================

@app.route('/profile/<int:user_id>')
def profile(user_id):
    """
    Affiche le profil public d'un utilisateur.
    
    Args:
        user_id: ID de l'utilisateur à afficher
    
    Données affichées:
    - Informations du profil (nom, bio, compétences)
    - Nombre de followers et following
    - Bouton follow/unfollow (si connecté et différent de soi)
    """
    user = User.query.get_or_404(user_id)
    followers_count = Follow.query.filter_by(followed_id=user.id).count()
    following_count = Follow.query.filter_by(follower_id=user.id).count()

    # Vérifie si l'utilisateur courant suit ce profil
    is_following = False
    if current_user.is_authenticated and current_user.id != user.id:
        is_following = Follow.query.filter_by(follower_id=current_user.id, followed_id=user.id).first() is not None

    return render_template('profile.html',
                           user=user,
                           followers_count=followers_count,
                           following_count=following_count,
                           is_following=is_following)


# =============================================================================
# ROUTE: SUIVRE UN UTILISATEUR
# =============================================================================

@app.route('/follow/<int:user_id>', methods=['POST'])
@login_required
def follow_user(user_id):
    """
    Permet à l'utilisateur courant de suivre un autre utilisateur.
    
    Crée une relation Follow dans la base de données.
    Empêche l'auto-follow (on ne peut pas se suivre soi-même).
    """
    target = User.query.get_or_404(user_id)
    
    # Empêche l'auto-follow
    if target.id == current_user.id:
        flash('Vous ne pouvez pas vous suivre vous-même.', 'error')
        return redirect(request.referrer or url_for('profile', user_id=user_id))

    # Vérifie si pas déjà suivi
    existing = Follow.query.filter_by(follower_id=current_user.id, followed_id=target.id).first()
    if not existing:
        db.session.add(Follow(follower_id=current_user.id, followed_id=target.id))
        db.session.commit()
        flash(f'Vous suivez maintenant {target.username}.', 'success')
    
    return redirect(request.referrer or url_for('profile', user_id=user_id))


# =============================================================================
# ROUTE: NE PLUS SUIVRE
# =============================================================================

@app.route('/unfollow/<int:user_id>', methods=['POST'])
@login_required
def unfollow_user(user_id):
    """
    Permet à l'utilisateur courant de ne plus suivre un utilisateur.
    
    Supprime la relation Follow de la base de données.
    """
    target = User.query.get_or_404(user_id)
    existing = Follow.query.filter_by(follower_id=current_user.id, followed_id=target.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash(f'Vous ne suivez plus {target.username}.', 'info')
    
    return redirect(request.referrer or url_for('profile', user_id=user_id))


# =============================================================================
# ROUTE: MODIFIER SON PROFIL
# =============================================================================

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """
    Permet à l'utilisateur de modifier son profil.
    
    Champs modifiables:
    - Nom d'utilisateur
    - Biographie
    - Compétences
    - Disponibilité (horaires)
    - Photo de profil
    
    Validations:
    - Vérification du format d'image
    - Vérification de la taille (< 2MB)
    - Vérification que l'heure de début < heure de fin
    """
    if request.method == 'POST':
        current_user.username = request.form.get('username')
        current_user.bio = request.form.get('bio')
        current_user.skills = request.form.get('skills')
        
        # Availability
        start = request.form.get('availability_start')
        end = request.form.get('availability_end')
        
        if start and end and start >= end:
             flash('L\'heure de début doit être avant l\'heure de fin.', 'error')
             return render_template('edit_profile.html')
             
        current_user.availability_start = start
        current_user.availability_end = end
        
        # Handle profile pic upload
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename:
                # Validate file type
                allowed_extensions = {'jpg', 'jpeg', 'png', 'gif'}
                ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
                if ext not in allowed_extensions:
                    flash('Format de fichier non autorisé. Utilisez JPG, PNG ou GIF.', 'error')
                    return render_template('edit_profile.html')
                
                # Validate file size (2MB max)
                file.seek(0, 2)
                file_size = file.tell()
                file.seek(0)
                if file_size > 2 * 1024 * 1024:
                    flash('La taille du fichier ne doit pas dépasser 2MB.', 'error')
                    return render_template('edit_profile.html')
                
                # Generate unique filename
                import uuid
                filename = f"{uuid.uuid4().hex}.{ext}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                
                # Save file
                file.save(filepath)
                
                # Delete old profile pic if not default
                if current_user.profile_pic and current_user.profile_pic != 'default.jpg':
                    old_path = os.path.join(app.config['UPLOAD_FOLDER'], current_user.profile_pic)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                
                current_user.profile_pic = filename
        
        db.session.commit()
        flash('Profil mis à jour !', 'success')
        return redirect(url_for('profile', user_id=current_user.id))
    return render_template('edit_profile.html')

# =============================================================================
# ROUTE: MES PUBLICATIONS
# =============================================================================

@app.route('/my_publications')
@login_required
def my_publications():
    """
    Affiche les publications de l'utilisateur connecté.
    
    Permet de voir le statut d'approbation de chaque publication:
    - approved=True: visible par tous
    - approved=False: en attente de validation
    """
    return render_template('my_publications.html')


# =============================================================================
# ROUTE: CONNEXION (LOGIN)
# =============================================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Authentification des utilisateurs.
    
    Étapes:
    1. Validation des champs (email, mot de passe)
    2. Vérification de l'existence de l'utilisateur
    3. Vérification du mot de passe hashé
    4. Création de la session par onglet
    5. Connexion via Flask-Login
    6. Notification admin (optionnelle)
    
    Sécurité:
    - Mot de passe hashé avec Werkzeug
    - Session par onglet pour éviter les conflits
    """
    if request.method == 'POST':
        email = request.form.get('email').strip().lower() if request.form.get('email') else None
        password = request.form.get('password')
        if not email or not password:
            flash('Veuillez remplir tous les champs.', 'error')
            return render_template('login.html')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            # Obtenir ou créer le tab_session_id
            tab_id = request.tab_session_id
            
            # Supprimer l'ancienne session pour cet onglet (peu importe l'utilisateur)
            old_session = SessionTab.query.filter_by(session_id=tab_id).first()
            if old_session:
                db.session.delete(old_session)
                db.session.flush()
            
            # Créer une nouvelle session pour cet onglet et cet utilisateur
            new_session = SessionTab(
                session_id=tab_id,
                user_id=user.id,
                created_at=datetime.now(timezone.utc),
                last_activity=datetime.now(timezone.utc)
            )
            db.session.add(new_session)
            db.session.commit()
            
            # Connexion Flask standard avec login_user
            login_user(user)
            
            # Créer notification pour l'admin
            admin = User.query.filter_by(role='admin').first()
            if admin:
                notif = Notification(
                    user_id=admin.id,
                    content=f"Connexion de {user.username}",
                    is_read=False
                )
                db.session.add(notif)
                db.session.commit()
            
            return redirect(url_for('index'))
        flash('Email ou mot de passe incorrect.', 'error')
    return render_template('login.html')

# =============================================================================
# ROUTE: VIDÉOS
# =============================================================================

@app.route('/videos')
def videos():
    """
    Page dédiée aux contenus vidéo.
    
    Affiche les publications contenant des vidéos (YouTube ou upload).
    """
    return render_template('videos.html')


# =============================================================================
# ROUTE: GROUPES
# =============================================================================

@app.route('/groups')
def groups():
    """
    Liste de tous les groupes de la plateforme.
    
    Les groupes sont créés par les responsables de compétences.
    Chaque groupe est associé à une compétence spécifique.
    """
    # Affiche tous les groupes triés par date de création
    all_groups = Group.query.order_by(Group.created_at.desc()).all() if hasattr(Group, 'created_at') else Group.query.all()
    return render_template('groups.html', all_groups=all_groups)


# =============================================================================
# ROUTE: COMPÉTENCES
# =============================================================================

@app.route('/skills', methods=['GET', 'POST'])
@login_required
def skills():
    """
    Gestion des compétences (skills).
    
    GET: Liste toutes les compétences approuvées
    POST: 
    - action='add': Ajouter une nouvelle compétence (en attente d'approbation)
    - action='delete': Supprimer une compétence (si propriétaire)
    """
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            skill_name = request.form.get('skill', '').strip()
            skill_description = request.form.get('description', '').strip()
            
            if skill_name and len(skill_name) > 0:
                # Créer une nouvelle compétence avec statut pending
                new_skill = Skill(
                    name=skill_name,
                    description=skill_description or None,
                    user_id=current_user.id,
                    approval_status='pending'
                )
                db.session.add(new_skill)
                db.session.commit()
                
                # Créer une notification pour l'admin
                admin = User.query.filter_by(role='admin').first()
                if admin:
                    notif = Notification(
                        user_id=admin.id,
                        content=f"Nouvelle compétence à approuver: '{skill_name}' par {current_user.username}",
                        link=f'/admin/pending_skills',
                        is_read=False
                    )
                    db.session.add(notif)
                    db.session.commit()
                
                flash('Compétence soumise pour approbation !', 'info')
        
        elif action == 'delete':
            skill_id = request.form.get('skill_id', type=int)
            skill = Skill.query.get_or_404(skill_id)
            
            # Vérifier que c'est bien le propriétaire
            if skill.user_id == current_user.id:
                db.session.delete(skill)
                db.session.commit()
                flash('Compétence supprimée !', 'success')
        
        return redirect(url_for('skills'))
    
    # Afficher uniquement les compétences approuvées de l'utilisateur
    my_skills = Skill.query.filter_by(user_id=current_user.id, approval_status='approved').all()
    pending_skills = Skill.query.filter_by(user_id=current_user.id, approval_status='pending').all()
    
    return render_template('skills.html', my_skills=my_skills, pending_skills=pending_skills)

@app.route('/skill/<int:skill_id>/manage', methods=['GET', 'POST'])
@login_required
def manage_skill(skill_id):
    """Gérer une compétence: créer des sessions, groupes, voir l'emploi du temps"""
    skill = Skill.query.get_or_404(skill_id)
    
    # Vérifier que l'utilisateur est le responsable de cette compétence
    if skill.responsible_id != current_user.id:
        flash("Vous n'avez pas accès à cette compétence.", "error")
        return redirect(url_for('skills'))
    
    # Récupérer les groupes et sessions associés
    groups = Group.query.filter_by(skill_id=skill_id).all()
    calendar_sessions = Calendar.query.filter_by(skill_id=skill_id).all()
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'create_group':
            group_name = request.form.get('group_name', '').strip()
            group_description = request.form.get('group_description', '').strip()
            max_members = request.form.get('max_members', type=int) or 10
            
            if group_name:
                new_group = Group(
                    name=group_name,
                    description=group_description or None,
                    responsible_id=current_user.id,
                    skill_id=skill_id,
                    max_members=max_members
                )
                db.session.add(new_group)
                db.session.commit()
                flash(f"Groupe '{group_name}' créé avec succès !", "success")
            else:
                flash("Le nom du groupe est requis.", "error")
        
        elif action == 'create_session':
            session_date = request.form.get('session_date')
            session_description = request.form.get('session_description', '').strip()
            location = request.form.get('location', '').strip()
            max_participants = request.form.get('max_participants', type=int) or 10
            group_id = request.form.get('group_id', type=int) or None
            
            if session_date:
                from datetime import datetime
                try:
                    session_datetime = datetime.fromisoformat(session_date)
                    new_session = Calendar(
                        responsible_id=current_user.id,
                        skill_id=skill_id,
                        group_id=group_id or None,
                        session_date=session_datetime,
                        description=session_description or None,
                        location=location or None,
                        max_participants=max_participants
                    )
                    db.session.add(new_session)
                    db.session.commit()
                    flash("Session créée avec succès !", "success")
                except ValueError:
                    flash("Format de date invalide.", "error")
            else:
                flash("La date de la session est requise.", "error")
        
        return redirect(url_for('manage_skill', skill_id=skill_id))
    
    return render_template('manage_skill.html', 
                         skill=skill, 
                         groups=groups, 
                         calendar_sessions=calendar_sessions)

@app.route('/skill/<int:skill_id>/sessions', methods=['GET'])
@login_required
def view_skill_sessions(skill_id):
    """Afficher les sessions d'une compétence (vue lecture pour non-responsables, écriture pour responsables)"""
    skill = Skill.query.get_or_404(skill_id)
    
    # Récupérer toutes les sessions de cette compétence
    calendar_sessions = Calendar.query.filter_by(skill_id=skill_id).order_by(Calendar.session_date).all()
    
    # Vérifier si l'utilisateur est le responsable
    is_responsible = skill.responsible_id == current_user.id
    
    return render_template('skill_sessions.html', 
                         skill=skill, 
                         calendar_sessions=calendar_sessions,
                         is_responsible=is_responsible)

@app.route('/session/<int:session_id>/delete', methods=['POST'])
@login_required
def delete_session(session_id):
    """Supprimer une session (seul le responsable peut)"""
    session = Calendar.query.get_or_404(session_id)
    skill = Skill.query.get(session.skill_id)
    
    # Vérifier que l'utilisateur est le responsable de la compétence
    if skill.responsible_id != current_user.id:
        flash("Vous n'avez pas accès à cette session.", "error")
        return redirect(url_for('index'))
    
    db.session.delete(session)
    db.session.commit()
    flash("Session supprimée avec succès !", "success")
    
    return redirect(url_for('manage_skill', skill_id=skill.id))

# =============================================================================
# ROUTE: PARAMÈTRES UTILISATEUR
# =============================================================================

@app.route('/settings')
@login_required
def settings():
    """
    Page des paramètres utilisateur.
    
    Affiche:
    - Publications masquées (signalées avec [HIDE_FEED])
    - Options pour restaurer les publications masquées
    """
    hidden_reports = Report.query.filter(
        Report.reporter_id == current_user.id,
        Report.reported_publication_id.isnot(None),
        Report.reason.like('[HIDE_FEED]%')
    ).order_by(Report.timestamp.desc()).all()
    return render_template('settings.html', hidden_reports=hidden_reports)


# =============================================================================
# ROUTE: RESTAURER UNE PUBLICATION MASQUÉE
# =============================================================================

@app.route('/settings/unhide/<int:pub_id>', methods=['POST'])
@login_required
def unhide_publication(pub_id):
    """
    Permet de restaurer une publication précédemment masquée.
    
    Supprime le signalement [HIDE_FEED] pour cette publication.
    """
    hidden_reports = Report.query.filter(
        Report.reporter_id == current_user.id,
        Report.reported_publication_id == pub_id,
        Report.reason.like('[HIDE_FEED]%')
    ).all()

    if not hidden_reports:
        flash('Ce contenu n\'est pas masqué dans votre fil.', 'info')
        return redirect(url_for('settings'))

    for hidden_report in hidden_reports:
        db.session.delete(hidden_report)
    db.session.commit()

    flash('Publication restaurée dans votre fil.', 'success')
    return redirect(url_for('settings'))


# =============================================================================
# ROUTE: AIDE
# =============================================================================

@app.route('/help')
def help_support():
    """
    Page d'aide et support.
    
    Affiche les FAQ, guides et informations de contact.
    """
    return render_template('help.html')

@app.route('/about')
def about_page():
    """Page À propos de la plateforme."""
    return render_template('about.html')

@app.route('/contact')
def contact_page():
    """Page de contact support."""
    return render_template('contact.html')

@app.route('/terms')
def terms_page():
    """Page des conditions d'utilisation."""
    return render_template('terms.html')


# =============================================================================
# ROUTE: LIKE/UNLIKE (API JSON)
# =============================================================================

@app.route('/like/<int:pub_id>', methods=['POST'])
@login_required
def like_publication(pub_id):
    """
    Ajoute ou retire un like d'une publication.
    
    Retourne JSON avec:
    - likes: nombre total de likes
    - liked: true si l'utilisateur a liké, false sinon
    
    Toggle: Si déjà liké → unlike, sinon → like
    """
    publication = Publication.query.get_or_404(pub_id)
    like = Like.query.filter_by(user_id=current_user.id, publication_id=publication.id).first()
    if like:
        # Unlike: supprimer le like existant
        db.session.delete(like)
        db.session.commit()
        return jsonify({
            "likes": Like.query.filter_by(publication_id=publication.id).count(),
            "liked": False
        })
    else:
        # Like: créer un nouveau like
        new_like = Like(user_id=current_user.id, publication_id=publication.id)
        db.session.add(new_like)
        db.session.commit()
        return jsonify({
            "likes": Like.query.filter_by(publication_id=publication.id).count(),
            "liked": True
        })


# =============================================================================
# ROUTE: AJOUTER UN COMMENTAIRE
# =============================================================================

@app.route('/comment/<int:pub_id>', methods=['POST'])
@login_required
def add_comment(pub_id):
    """
    Ajoute un commentaire à une publication.
    
    Args:
        pub_id: ID de la publication à commenter
    
    Validation:
    - Le contenu ne doit pas être vide
    """
    publication = Publication.query.get_or_404(pub_id)
    content = request.form.get('content', '').strip()
    wants_json = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or request.accept_mimetypes.best == 'application/json'
    )

    if not content:
        if wants_json:
            return jsonify({"ok": False, "error": "Le commentaire est vide."}), 400
        flash('Le commentaire est vide.', 'error')
        return redirect(request.referrer or url_for('index'))

    new_comment = Comment(content=content, user_id=current_user.id, publication_id=publication.id)
    db.session.add(new_comment)
    db.session.commit()

    if wants_json:
        return jsonify({
            "ok": True,
            "comment": {
                "id": new_comment.id,
                "content": new_comment.content,
                "username": current_user.username,
                "timestamp": new_comment.timestamp.strftime('%d %b %H:%M')
            },
            "comment_count": Comment.query.filter_by(publication_id=publication.id).count()
        })
    return redirect(request.referrer or url_for('index'))

# =============================================================================
# ROUTE: INSCRIPTION (SIGNUP)
# =============================================================================

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """
    Inscription d'un nouvel utilisateur.
    
    Étapes:
    1. Validation des champs (username, email, password)
    2. Vérification que l'email n'est pas déjà utilisé
    3. Hashage du mot de passe (scrypt)
    4. Création du compte utilisateur
    5. Création de la session par onglet
    6. Redirection vers l'onboarding
    
    Sécurité:
    - Mot de passe hashé avec scrypt
    - Email converti en minuscules
    """
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email').strip().lower() if request.form.get('email') else None
        password = request.form.get('password')
        
        # Validation des champs
        if not username or not email or not password:
            flash('Veuillez remplir tous les champs.', 'error')
            return redirect(url_for('signup'))
        
        # Vérification email unique
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Cet email est déjà utilisé.', 'error')
            return redirect(url_for('signup'))
        
        # Hashage du mot de passe
        hashed_password = generate_password_hash(password, method='scrypt')
        
        # Création de l'utilisateur (onboarding_done=False → doit compléter le questionnaire)
        new_user = User(username=username, email=email, password=hashed_password, onboarding_done=False)
        db.session.add(new_user)
        db.session.commit()
        
        # Créer une SessionTab pour l'onglet courant
        tab_id = request.tab_session_id
        new_session = SessionTab(
            session_id=tab_id,
            user_id=new_user.id,
            created_at=datetime.now(timezone.utc),
            last_activity=datetime.now(timezone.utc)
        )
        db.session.add(new_session)
        db.session.commit()
        
        # Connexion automatique
        login_user(new_user)
        
        # Redirection vers l'onboarding
        return redirect(url_for('onboarding'))
    
    return render_template('signup.html')


# =============================================================================
# ROUTE: ONBOARDING (QUESTIONNAIRE DE PREMIÈRE CONNEXION)
# =============================================================================

@app.route('/onboarding', methods=['GET', 'POST'])
@login_required
def onboarding():
    """
    Questionnaire de personnalisation du profil.
    
    Ce questionnaire est obligatoire pour les nouveaux utilisateurs.
    Il permet de:
    - Définir le statut (Étudiant, Enseignant, etc.)
    - Choisir le niveau (Débutant, Intermédiaire, Avancé)
    - Définir l'objectif (Apprendre, Partager, Les deux)
    - Sélectionner les intérêts
    - Choisir les formats préférés
    
    Ces données sont utilisées pour:
    - Personnaliser le flux d'actualité (recommandations)
    - Filtrer les contenus pertinents
    """

    if request.method == 'POST':
        status = request.form.get('status', '').strip()
        level = request.form.get('level', '').strip()
        objective = request.form.get('objective', '').strip()
        interests = request.form.getlist('interests')  # multiple checkboxes
        preferred_formats = request.form.getlist('preferred_format')

        if not interests:
            flash('Sélectionnez au moins un centre d\'intérêt pour activer les suggestions.', 'error')
            return render_template('onboarding.html',
                                   statuses=ONBOARDING_STATUSES,
                                   interests=ONBOARDING_INTERESTS,
                                   levels=ONBOARDING_LEVELS,
                                   objectives=ONBOARDING_OBJECTIVES,
                                   formats=ONBOARDING_FORMATS)

        if not preferred_formats:
            flash('Sélectionnez au moins un format préféré.', 'error')
            return render_template('onboarding.html',
                                   statuses=ONBOARDING_STATUSES,
                                   interests=ONBOARDING_INTERESTS,
                                   levels=ONBOARDING_LEVELS,
                                   objectives=ONBOARDING_OBJECTIVES,
                                   formats=ONBOARDING_FORMATS)

        current_user.status = status or None
        current_user.level = level or None
        current_user.objective = objective or None
        current_user.interests = ','.join(interests) if interests else None
        current_user.preferred_format = ','.join(preferred_formats) if preferred_formats else None
        current_user.onboarding_done = True
        db.session.commit()
        flash('Bienvenue sur EduShare ! Votre profil est prêt.', 'success')
        return redirect(url_for('index'))

    return render_template('onboarding.html',
                           statuses=ONBOARDING_STATUSES,
                           interests=ONBOARDING_INTERESTS,
                           levels=ONBOARDING_LEVELS,
                           objectives=ONBOARDING_OBJECTIVES,
                           formats=ONBOARDING_FORMATS,
                           selected_status=current_user.status,
                           selected_level=current_user.level,
                           selected_objective=current_user.objective,
                           selected_interests=[i.strip() for i in (current_user.interests or '').split(',') if i.strip()],
                           selected_formats=[i.strip() for i in (current_user.preferred_format or '').split(',') if i.strip()])


# =============================================================================
# ROUTE: FILTRE PAR HASHTAG
# =============================================================================

@app.route('/hashtag/<string:tag_name>')
def hashtag_feed(tag_name):
    """
    Affiche toutes les publications contenant un hashtag spécifique.
    
    Args:
        tag_name: Nom du hashtag (sans le #)
    
    Filtre:
    - Publications approuvées uniquement
    - Masque les publications signalées par l'utilisateur
    """
    tag_name = tag_name.lower()
    tag_obj = Hashtag.query.filter_by(name=tag_name).first_or_404()
    query = Publication.query.filter(
        Publication.approved == True,
        Publication.hashtags.any(Hashtag.id == tag_obj.id)
    )

    if current_user.is_authenticated:
        hidden_pub_ids = [
            row[0] for row in db.session.query(Report.reported_publication_id)
            .filter(
                Report.reporter_id == current_user.id,
                Report.reason.like('[HIDE_FEED]%'),
                Report.reported_publication_id.isnot(None)
            ).all()
            if row[0] is not None
        ]
        if hidden_pub_ids:
            query = query.filter(~Publication.id.in_(hidden_pub_ids))

    page = request.args.get('page', 1, type=int)
    per_page = 10
    total_count = query.count()
    total_pages = (total_count + per_page - 1) // per_page
    pubs = query.order_by(Publication.timestamp.desc()).offset((page - 1) * per_page).limit(per_page).all()
    suggested_responsibles = User.query.filter_by(is_responsible=True).order_by(User.username).all()

    authors_for_filter = User.query.join(Publication, Publication.user_id == User.id).filter(
        Publication.approved == True
    ).distinct().order_by(User.username.asc()).all()

    suggested_follow_users = []
    following_users_count = 0
    following_publications_count = 0
    if current_user.is_authenticated:
        followed_ids = [row[0] for row in db.session.query(Follow.followed_id).filter(Follow.follower_id == current_user.id).all()]
        following_users_count = len(followed_ids)
        if followed_ids:
            following_publications_count = Publication.query.filter(
                Publication.approved == True,
                Publication.user_id.in_(followed_ids)
            ).count()
        follow_query = User.query.filter(User.id != current_user.id)
        if followed_ids:
            follow_query = follow_query.filter(~User.id.in_(followed_ids))
        suggested_follow_users = follow_query.order_by(User.is_responsible.desc(), User.rating.desc()).limit(5).all()

    trending_hashtags = sorted(
        Hashtag.query.all(),
        key=lambda tag: len([pub for pub in tag.publications if pub.approved]),
        reverse=True
    )[:6]

    upcoming_calendar_sessions = Calendar.query.filter(
        Calendar.session_date >= datetime.now(timezone.utc)
    ).order_by(Calendar.session_date.asc()).limit(4).all()

    return render_template('index.html',
                           publications=pubs,
                           suggested_responsibles=suggested_responsibles,
                           suggested_follow_users=suggested_follow_users,
                           searched_users=[],
                           searched_skills=[],
                           search_term=None,
                           active_hashtag=tag_name,
                           selected_category=None,
                           selected_author_id=None,
                           selected_feed_mode='recent',
                           following_users_count=following_users_count,
                           following_publications_count=following_publications_count,
                           authors_for_filter=authors_for_filter,
                           is_personalised=False,
                           feed_metrics={
                               'publications': Publication.query.filter_by(approved=True).count(),
                               'responsibles': User.query.filter_by(is_responsible=True).count(),
                               'hashtags': Hashtag.query.count(),
                           },
                           featured_members=[],
                           trending_hashtags=trending_hashtags,
                           upcoming_calendar_sessions=upcoming_calendar_sessions,
                           current_page=page,
                           total_pages=total_pages,
                           total_count=total_count)

# =============================================================================
# ROUTE: MESSAGERIE (LISTE DES CONTACTS)
# =============================================================================

def get_conversation_contacts():
    """Return contacts ordered by their latest exchanged message."""
    exchanged_messages = Message.query.filter(
        (Message.sender_id == current_user.id) | (Message.receiver_id == current_user.id)
    ).order_by(Message.timestamp.desc()).all()

    contacts = []
    seen_ids = set()
    for msg in exchanged_messages:
        contact_id = msg.receiver_id if msg.sender_id == current_user.id else msg.sender_id
        if contact_id in seen_ids:
            continue
        contact = User.query.get(contact_id)
        if contact:
            contacts.append({
                'user': contact,
                'last_message': msg,
            })
            seen_ids.add(contact_id)
    return contacts

@app.route('/messages')
@login_required
def messages():
    """
    Affiche la liste des contacts avec lesquels l'utilisateur a échangé des messages.
    
    Logique:
    - Récupère tous les utilisateurs ayant envoyé ou reçu un message
    - Élimine les doublons avec un set
    - Affiche la liste triée par ordre alphabétique
    """
    contacts_info = get_conversation_contacts()
    contacts = [item['user'] for item in contacts_info]
    return render_template('messages.html', contacts=contacts, contacts_info=contacts_info)


# =============================================================================
# ROUTE: CONVERSATION (MESSAGERIE PRIVÉE)
# =============================================================================

@app.route('/conversation/<int:user_id>', methods=['GET', 'POST'])
@login_required
def conversation(user_id):
    """
    Affiche une conversation privée avec un autre utilisateur.
    
    GET: Affiche l'historique des messages
    POST: Envoie un nouveau message (texte ou fichier)
    
    Fonctionnalités:
    - Marque les notifications de message comme lues
    - Upload de fichiers (images, documents)
    - Horodatage des messages
    """
    other_user = User.query.get_or_404(user_id)
    
    # Mark message notifications from this user as read
    notifs = Notification.query.filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False,
        Notification.content.startswith(f'Nouveau message de')
    ).all()
    for notif in notifs:
        notif.is_read = True
    if notifs:
        db.session.commit()
    
    if request.method == 'POST':
        content = request.form.get('content')
        file = request.files.get('file')
        file_path = None
        
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            upload_path = os.path.join(app.config['UPLOAD_FOLDER'], 'messages')
            if not os.path.exists(upload_path):
                os.makedirs(upload_path)
            
            # Add timestamp to filename to avoid collisions
            filename = f"{int(datetime.now().timestamp())}_{filename}"
            file.save(os.path.join(upload_path, filename))
            file_path = f"uploads/messages/{filename}"
            
        if content or file_path:
            new_msg = Message(sender_id=current_user.id, receiver_id=user_id, content=content, file_path=file_path)
            db.session.add(new_msg)
            
            # Create notification for recipient
            notif = Notification(user_id=user_id, content=f"Nouveau message de {current_user.username}", link=url_for('conversation', user_id=current_user.id))
            db.session.add(notif)
            
            db.session.commit()
            return redirect(url_for('conversation', user_id=user_id))

    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.timestamp.asc()).all()
    
    contacts_info = get_conversation_contacts()
    return render_template(
        'conversation.html',
        other_user=other_user,
        messages=messages,
        contacts_info=contacts_info,
        active_user_id=user_id
    )

# =============================================================================
# ROUTE: DEMANDER UNE SESSION
# =============================================================================

@app.route('/request_session/<int:res_id>', methods=['POST'])
@login_required
def request_session(res_id):
    """
    Demande une session avec un responsable.
    
    Args:
        res_id: ID du responsable
    
    Étapes:
    1. Vérifie que l'utilisateur est bien un responsable
    2. Vérifie la disponibilité selon les horaires du responsable
    3. Crée la demande de session (statut 'pending')
    4. Notifie le responsable
    
    Validation:
    - L'heure demandée doit être dans les créneaux de disponibilité du responsable
    """
    responsible = User.query.get_or_404(res_id)
    if not responsible.is_responsible:
        flash("Cet utilisateur n'est pas un responsable.")
        return redirect(url_for('profile', user_id=res_id))
    
    scheduled_str = request.form.get('scheduled_time')
    scheduled_time = None
    if scheduled_str:
        try:
            scheduled_time = datetime.strptime(scheduled_str, '%Y-%m-%dT%H:%M')
            
            # Vérifier disponibilité
            if not check_availability(responsible, scheduled_time):
                flash(f"Le responsable n'est pas disponible à cette heure ({responsible.availability_start} - {responsible.availability_end}).", "error")
                return redirect(url_for('profile', user_id=res_id))
                
        except ValueError:
            pass
            
    new_session = BookingSession(requester_id=current_user.id, responsible_id=res_id, scheduled_time=scheduled_time)
    db.session.add(new_session)
    
    # Notify Responsible
    notif = Notification(user_id=res_id, content=f"{current_user.username} a demandé une session pour le {scheduled_time.strftime('%d/%m %H:%M') if scheduled_time else 'someday'}", link=url_for('manage_sessions'))
    db.session.add(notif)
    
    db.session.commit()
    flash("Demande de session envoyée !", "success")
    return redirect(url_for('manage_sessions'))


# =============================================================================
# ROUTE: GÉRER MES SESSIONS
# =============================================================================

@app.route('/manage_sessions')
@login_required
def manage_sessions():
    """
    Affiche les sessions de l'utilisateur.
    
    Deux catégories:
    - outgoing: sessions demandées par l'utilisateur (en tant qu'apprenant)
    - incoming: sessions reçues (en tant que responsable)
    
    Chaque liste est convertie en JSON pour l'affichage JavaScript.
    """
    outgoing = BookingSession.query.filter_by(requester_id=current_user.id).order_by(BookingSession.id.desc()).all()
    incoming = BookingSession.query.filter_by(responsible_id=current_user.id).order_by(BookingSession.id.desc()).all()
    
    # Créer des dicts sérialisables pour le JSON
    outgoing_dict = [
        {
            'id': s.id,
            'status': s.status,
            'scheduled_time': s.scheduled_time.isoformat() if s.scheduled_time else None,
            'requester': {'id': s.requester.id, 'username': s.requester.username, 'profile_pic': s.requester.profile_pic or 'default.jpg'},
            'responsible': {'id': s.responsible.id, 'username': s.responsible.username, 'profile_pic': s.responsible.profile_pic or 'default.jpg'}
        }
        for s in outgoing
    ]
    incoming_dict = [
        {
            'id': s.id,
            'status': s.status,
            'scheduled_time': s.scheduled_time.isoformat() if s.scheduled_time else None,
            'requester': {'id': s.requester.id, 'username': s.requester.username, 'profile_pic': s.requester.profile_pic or 'default.jpg'},
            'responsible': {'id': s.responsible.id, 'username': s.responsible.username, 'profile_pic': s.responsible.profile_pic or 'default.jpg'}
        }
        for s in incoming
    ]
    
    return render_template('sessions.html', outgoing=outgoing, incoming=incoming, 
                         outgoing_json=outgoing_dict, incoming_json=incoming_dict)

# =============================================================================
# ROUTE: SIGNALER DU CONTENU
# =============================================================================

@app.route('/report', methods=['POST'])
@login_required
def report_content():
    """
    Permet de signaler une publication ou un utilisateur.
    
    Types de signalement:
    - [HIDE_FEED]: Masque la publication du fil d'actualité (perso)
    - Autre raison: Signalement admin pour modération
    
    Vérifications:
    - Empêche les doublons de signalement
    """
    reason = request.form.get('reason')
    pub_id = request.form.get('publication_id', type=int)
    user_id = request.form.get('user_id', type=int)
    
    if not reason:
         flash('Une raison est requise.', 'error')
         return redirect(request.referrer or url_for('index'))

    # Détermine si c'est une action de masquage personnel
    is_hide_action = reason.startswith('[HIDE_FEED]')

    # Vérifie si déjà masqué
    if pub_id and is_hide_action:
        existing_hidden = Report.query.filter(
            Report.reporter_id == current_user.id,
            Report.reported_publication_id == pub_id,
            Report.reason.like('[HIDE_FEED]%')
        ).first()
        if existing_hidden:
            flash('Cette publication est déjà masquée dans votre fil.', 'info')
            return redirect(request.referrer or url_for('index'))

    # Vérifie si déjà signalé pour la même raison
    if pub_id and not is_hide_action:
        existing_report = Report.query.filter_by(
            reporter_id=current_user.id,
            reported_publication_id=pub_id,
            reason=reason
        ).first()
        if existing_report:
            flash('Ce signalement a déjà été envoyé.', 'info')
            return redirect(request.referrer or url_for('index'))
         
    # Créer le signalement
    new_report = Report(
        reporter_id=current_user.id,
        reason=reason,
        reported_publication_id=pub_id,
        reported_user_id=user_id
    )
    db.session.add(new_report)
    db.session.commit()

    if is_hide_action:
        flash('Publication masquée de votre fil.', 'success')
    else:
        flash('Signalement envoyé. Merci de contribuer à la sécurité de la plateforme.', 'success')
    return redirect(request.referrer or url_for('index'))


# =============================================================================
# ROUTE: METTRE À JOUR LE STATUT D'UNE SESSION
# =============================================================================

@app.route('/update_session/<int:session_id>/<string:status>', methods=['POST'])
@login_required
def update_session(session_id, status):
    """
    Met à jour le statut d'une session de réservation.
    
    Actions possibles:
    - accepted: Le responsable accepte la demande
    - rejected: Le responsable refuse la demande
    - completed: Les deux parties peuvent marquer comme terminée
    
    Notifications:
    - L'autre partie est notifiée du changement de statut
    """
    session = BookingSession.query.get_or_404(session_id)
    
    # Responsable: peut accepter ou rejeter
    if status in ['accepted', 'rejected'] and session.responsible_id == current_user.id:
        session.status = status
        # Notify Requester
        notif = Notification(user_id=session.requester_id, content=f"Votre demande de session a été {status}.", link=url_for('manage_sessions'))
        db.session.add(notif)
        db.session.commit()
        flash(f"Session {status} !", "success")
    # Les deux parties: peuvent marquer comme terminée
    elif status == 'completed' and (session.responsible_id == current_user.id or session.requester_id == current_user.id):
        session.status = status
        db.session.commit()
        flash("Session terminée !", "success")
    
    return redirect(url_for('manage_sessions'))

# =============================================================================
# ROUTE: NOTER UNE SESSION
# =============================================================================

@app.route('/rate_session/<int:session_id>', methods=['POST'])
@login_required
def rate_session(session_id):
    """
    Permet de noter une session terminée.
    
    Notes possibles: 1-5 étoiles
    Commentaire optionnel.
    
    Calcul de la note globale:
    - La note moyenne du responsable est mise à jour automatiquement
    - Basée sur toutes les notes reçues
    """
    session = BookingSession.query.get_or_404(session_id)
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment')
    
    # L'apprenant note le responsable
    if session.requester_id == current_user.id:
        session.res_rating = rating
        session.res_comment = comment
        
        # Update responsible user's overall rating
        responsible = User.query.get(session.responsible_id)
        sessions = BookingSession.query.filter(BookingSession.responsible_id == responsible.id, BookingSession.res_rating.isnot(None)).all()
        if sessions:
            avg_rating = sum([s.res_rating for s in sessions]) / len(sessions)
            responsible.rating = round(avg_rating, 1)
            
    # Le responsable note l'apprenant
    elif session.responsible_id == current_user.id:
        session.user_rating = rating
        session.user_comment = comment
        
    db.session.commit()
    flash("Merci pour votre évaluation !", "success")
    return redirect(url_for('manage_sessions'))


# =============================================================================
# ROUTE: DÉCONNEXION (LOGOUT)
# =============================================================================

@app.route('/logout')
@login_required
def logout():
    """
    Déconnecte l'utilisateur.
    
    Actions:
    1. Supprime la session de l'onglet courant (SessionTab)
    2. Détruit la session Flask-Login
    3. Redirige vers la page d'accueil
    """
    # Supprimer la session de l'onglet courant
    tab_id = request.tab_session_id
    tab_session = SessionTab.query.filter_by(session_id=tab_id).first()
    if tab_session:
        db.session.delete(tab_session)
        db.session.commit()
    
    logout_user()
    return redirect(url_for('index'))


# =============================================================================
# ============================================================================
# ROUTES ADMINISTRATEUR
# ============================================================================
# Ces routes sont protégées par @admin_required
# ============================================================================

@app.route('/admin')
@login_required
@admin_required
def admin():
    """
    Tableau de bord administrateur.
    
    Affiche:
    - Statistiques globales (utilisateurs, publications, responsables, sessions)
    - Liste des utilisateurs
    - Liste des publications
    """
    users = User.query.all()
    publications = Publication.query.all()
    stats = {
        'total_users': len(users),
        'total_pubs': len(publications),
        'total_responsibles': User.query.filter_by(is_responsible=True).count(),
        'total_sessions': BookingSession.query.count()
    }
    return render_template('admin.html', users=users, publications=publications, stats=stats)

@app.route('/admin/toggle_responsible/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def toggle_responsible(user_id):
    user = User.query.get_or_404(user_id)
    user.is_responsible = not user.is_responsible
    db.session.commit()
    flash(f"Statut de {user.username} mis à jour.", "success")
    return redirect(url_for('admin'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash("Un administrateur ne peut pas être supprimé.")
    else:
        try:
            # Supprimer toutes les références de clés étrangères avant de supprimer l'utilisateur
            # BookingSession - supprimer ou nettoyer
            BookingSession.query.filter_by(requester_id=user_id).delete()
            BookingSession.query.filter_by(responsible_id=user_id).delete()
            
            # Publication et Comments
            for pub in Publication.query.filter_by(user_id=user_id).all():
                Comment.query.filter_by(publication_id=pub.id).delete()
                Like.query.filter_by(publication_id=pub.id).delete()
                db.session.delete(pub)
            
            # Messages
            Message.query.filter_by(sender_id=user_id).delete()
            Message.query.filter_by(receiver_id=user_id).delete()
            
            # Skills et SkillRequest
            Skill.query.filter_by(user_id=user_id).delete()
            SkillRequest.query.filter_by(user_id=user_id).delete()
            
            # Notifications
            Notification.query.filter_by(user_id=user_id).delete()
            
            # SessionTab
            SessionTab.query.filter_by(user_id=user_id).delete()

            # Follow graph
            Follow.query.filter_by(follower_id=user_id).delete()
            Follow.query.filter_by(followed_id=user_id).delete()
            
            # SessionRequest
            SessionRequest.query.filter_by(user_id=user_id).delete()
            
            # Group et GroupMember
            for group in Group.query.filter_by(responsible_id=user_id).all():
                GroupMember.query.filter_by(group_id=group.id).delete()
                db.session.delete(group)
            GroupMember.query.filter_by(user_id=user_id).delete()
            
            # Calendar
            Calendar.query.filter_by(responsible_id=user_id).delete()
            
            # Finalement, supprimer l'utilisateur
            db.session.delete(user)
            db.session.commit()
            flash(f"Utilisateur {user.username} supprimé avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de la suppression: {str(e)}", "danger")
    return redirect(url_for('admin'))

@app.route('/admin/delete_pub/<int:pub_id>', methods=['POST'])
@login_required
@admin_required
def delete_pub(pub_id):
    pub = Publication.query.get_or_404(pub_id)
    db.session.delete(pub)
    db.session.commit()
    flash("Publication supprimée.", "success")
    return redirect(url_for('admin'))

# --- Routes d'Approbation de Publications ---
@app.route('/admin/pending_publications')
@login_required
@admin_required
def pending_publications():
    """Afficher les publications en attente d'approbation"""
    pending = Publication.query.filter_by(approval_status='pending').order_by(Publication.timestamp.desc()).all()
    approved = Publication.query.filter_by(approval_status='approved').count()
    rejected = Publication.query.filter_by(approval_status='rejected').count()
    
    return render_template('pending_publications.html', 
                         pending=pending, 
                         approved_count=approved, 
                         rejected_count=rejected)

@app.route('/admin/approve_publication/<int:pub_id>', methods=['POST'])
@login_required
@admin_required
def approve_publication(pub_id):
    """Approuver une publication"""
    pub = Publication.query.get_or_404(pub_id)
    pub.approved = True
    pub.approval_status = 'approved'
    db.session.commit()
    
    # Notifier l'utilisateur
    notif = Notification(
        user_id=pub.user_id,
        content=f"Votre publication '{pub.title}' a été approuvée et est maintenant visible.",
        link=f'/publication/{pub.id}',
        is_read=False
    )
    db.session.add(notif)
    db.session.commit()
    
    flash(f"Publication '{pub.title}' approuvée.", "success")
    return redirect(request.referrer or url_for('pending_publications'))

@app.route('/admin/reject_publication/<int:pub_id>', methods=['POST'])
@login_required
@admin_required
def reject_publication(pub_id):
    """Refuser une publication"""
    pub = Publication.query.get_or_404(pub_id)
    reason = request.form.get('reason', 'Raison non spécifiée')
    
    pub.approval_status = 'rejected'
    db.session.commit()
    
    # Notifier l'utilisateur
    notif = Notification(
        user_id=pub.user_id,
        content=f"Votre publication '{pub.title}' a été rejetée. Raison: {reason}",
        link=f'/publication/{pub.id}',
        is_read=False
    )
    db.session.add(notif)
    db.session.commit()
    
    flash(f"Publication '{pub.title}' rejetée.", "success")
    return redirect(request.referrer or url_for('pending_publications'))

# --- Routes d'Approbation des Compétences ---
@app.route('/admin/pending_skills')
@login_required
@admin_required
def pending_skills():
    """Afficher les compétences en attente d'approbation"""
    pending = Skill.query.filter_by(approval_status='pending').order_by(Skill.created_at.desc()).all()
    approved_count = Skill.query.filter_by(approval_status='approved').count()
    rejected_count = Skill.query.filter_by(approval_status='rejected').count()
    
    return render_template('pending_skills.html',
                         pending=pending,
                         approved_count=approved_count,
                         rejected_count=rejected_count)

@app.route('/admin/approve_skill/<int:skill_id>', methods=['POST'])
@login_required
@admin_required
def approve_skill(skill_id):
    """Approuver une compétence et assigner le créateur comme responsable"""
    skill = Skill.query.get_or_404(skill_id)
    skill.approved = True
    skill.approval_status = 'approved'
    skill.responsible_id = skill.user_id  # Assigner le créateur comme responsable
    
    # Ajouter le flag is_responsible à l'utilisateur
    user = User.query.get(skill.user_id)
    if user:
        user.is_responsible = True
    
    db.session.commit()
    
    # Notifier l'utilisateur
    notif = Notification(
        user_id=skill.user_id,
        content=f"Votre compétence '{skill.name}' a été approuvée ! Vous êtes maintenant responsable de cette compétence. Vous pouvez créer des sessions, des groupes et gérer votre emploi du temps.",
        link=f'/skill/{skill_id}/manage',
        is_read=False
    )
    db.session.add(notif)
    db.session.commit()
    
    flash(f"Compétence '{skill.name}' approuvée. L'utilisateur est maintenant responsable.", "success")
    return redirect(request.referrer or url_for('pending_skills'))

@app.route('/admin/reject_skill/<int:skill_id>', methods=['POST'])
@login_required
@admin_required
def reject_skill(skill_id):
    """Refuser une compétence"""
    skill = Skill.query.get_or_404(skill_id)
    reason = request.form.get('reason', 'Raison non spécifiée')
    
    skill.approval_status = 'rejected'
    db.session.commit()
    
    # Notifier l'utilisateur
    notif = Notification(
        user_id=skill.user_id,
        content=f"Votre compétence '{skill.name}' a été rejetée. Raison: {reason}",
        link=f'/skills',
        is_read=False
    )
    db.session.add(notif)
    db.session.commit()
    
    flash(f"Compétence '{skill.name}' rejetée.", "success")
    return redirect(request.referrer or url_for('pending_skills'))

# --- Routes de Gestion des Signalements ---
@app.route('/admin/reports')
@login_required
@admin_required
def admin_reports():
    """Afficher les signalements"""
    reports = Report.query.order_by(Report.timestamp.desc()).all()
    return render_template('admin_reports.html', reports=reports)

@app.route('/admin/report/<int:report_id>/resolve', methods=['POST'])
@login_required
@admin_required
def resolve_report(report_id):
    report = Report.query.get_or_404(report_id)
    report.status = 'resolved'
    db.session.commit()
    flash('Signalement marqué comme résolu.', 'success')
    return redirect(url_for('admin_reports'))

@app.route('/admin/report/<int:report_id>/dismiss', methods=['POST'])
@login_required
@admin_required
def dismiss_report(report_id):
    report = Report.query.get_or_404(report_id)
    report.status = 'dismissed'
    db.session.commit()
    flash('Signalement ignoré.', 'info')
    return redirect(url_for('admin_reports'))

@app.route('/admin/report/<int:report_id>/delete_content', methods=['POST'])
@login_required
@admin_required
def delete_pub_report(report_id):
    report = Report.query.get_or_404(report_id)
    
    if report.reported_publication:
        db.session.delete(report.reported_publication)
        report.status = 'resolved'
        db.session.commit()
        flash('Publication supprimée et signalement résolu.', 'success')
    else:
        flash('Contenu introuvable ou déjà supprimé.', 'warning')
        
    return redirect(url_for('admin_reports'))

@app.route('/update_settings', methods=['POST'])
@login_required
def update_settings():
    action = request.form.get('action')
    
    if action == 'change_password':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if not old_password or not new_password or not confirm_password:
            flash('Tous les champs sont obligatoires.', 'error')
            return redirect(url_for('settings'))
        
        if not check_password_hash(current_user.password, old_password):
            flash('Mot de passe actuel incorrect.', 'error')
            return redirect(url_for('settings'))
        
        if new_password != confirm_password:
            flash('Les nouveaux mots de passe ne correspondent pas.', 'error')
            return redirect(url_for('settings'))
        
        if len(new_password) < 8:
            flash('Le mot de passe doit contenir au moins 8 caractères.', 'error')
            return redirect(url_for('settings'))
        
        # Check for at least one uppercase, one lowercase, and one number
        if not any(c.isupper() for c in new_password):
            flash('Le mot de passe doit contenir au moins une majuscule.', 'error')
            return redirect(url_for('settings'))
        
        if not any(c.islower() for c in new_password):
            flash('Le mot de passe doit contenir au moins une minuscule.', 'error')
            return redirect(url_for('settings'))
        
        if not any(c.isdigit() for c in new_password):
            flash('Le mot de passe doit contenir au moins un chiffre.', 'error')
            return redirect(url_for('settings'))
        
        current_user.password = generate_password_hash(new_password, method='scrypt')
        db.session.commit()
        flash('Mot de passe mis à jour avec succès.', 'success')
            
    elif action == 'delete_account':
        # Logic to delete account (similar to admin delete user but self)
        # For safety/simplicity, we'll just deactivate or let admin do it, 
        # or implement a simple soft delete/hard delete.
        # Let's do a hard delete for now as per user request to be "functional".
        try:
             # Delete dependent data... (simplified here for brevity, rely on cascade if configured or manual)
             # Reuse admin logic or just simple delete + cleaner
             db.session.delete(current_user)
             db.session.commit()
             logout_user()
             flash('Votre compte a été supprimé.', 'info')
             return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de la suppression: {str(e)}', 'error')
            
    return redirect(url_for('settings'))

@app.context_processor
def inject_unread_counts():
    """Provide unread notification/message counts to all templates"""
    try:
        if current_user.is_authenticated:
            # Total unread notifications
            unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            # Message notifications specifically (start with 'Nouveau message')
            msg_notifs = Notification.query.filter(
                Notification.user_id == current_user.id,
                Notification.is_read == False,
                Notification.content.startswith('Nouveau message')
            ).all()
            unread_msg_count = len(msg_notifs) if msg_notifs else 0
        else:
            unread_count = 0
            unread_msg_count = 0
    except Exception as e:
        print(f'Error in context processor: {e}')
        unread_count = 0
        unread_msg_count = 0
    return dict(unread_notifications_count=unread_count, unread_message_notifications_count=unread_msg_count)


@app.route('/notifications/read/<int:notif_id>')
@login_required
def read_notification(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    if notif.user_id != current_user.id:
        flash("Accès refusé.", "error")
        return redirect(url_for('index'))
    notif.is_read = True
    db.session.commit()
    return redirect(notif.link or url_for('index'))


# Publication management: edit and delete for owners or admins
@app.route('/edit_publication/<int:pub_id>', methods=['GET', 'POST'])
@login_required
def edit_publication(pub_id):
    pub = Publication.query.get_or_404(pub_id)
    if pub.user_id != current_user.id and current_user.role != 'admin':
        flash("Accès refusé.", "error")
        return redirect(url_for('index'))
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        content = request.form.get('content', '').strip()
        if not title or not content:
            flash('Le titre et le contenu sont obligatoires.', 'error')
            return render_template('edit_publication.html', pub=pub)
        pub.title = title
        pub.category = category or None
        pub.content = content
        attach_hashtags(pub, title + ' ' + content)
        db.session.commit()
        flash('Publication mise à jour.', 'success')
        return redirect(url_for('profile', user_id=pub.user_id))
    return render_template('edit_publication.html', pub=pub)


@app.route('/delete_publication/<int:pub_id>', methods=['POST'])
@login_required
def delete_publication(pub_id):
    pub = Publication.query.get_or_404(pub_id)
    if pub.user_id != current_user.id and current_user.role != 'admin':
        flash("Accès refusé.", "error")
        return redirect(url_for('index'))
    db.session.delete(pub)
    db.session.commit()
    flash('Publication supprimée.', 'success')
    return redirect(request.referrer or url_for('index'))

# --- Notification Routes ---
@app.route('/notifications/read/all')
@login_required
def read_all_notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).all()
    for n in notifications:
        n.is_read = True
    db.session.commit()
    return redirect(request.referrer or url_for('index'))

# --- Skill Request Routes ---
@app.route('/request_skill', methods=['GET', 'POST'])
@login_required
def request_skill():
    """Utilisateur soumet une demande pour devenir responsable d'une compétence"""
    if request.method == 'POST':
        skill_name = request.form.get('skill_name')
        skill_description = request.form.get('skill_description')
        
        if not skill_name:
            flash('Le nom de la compétence est requis.', 'danger')
            return render_template('request_skill.html')
        
        # Vérifier si l'utilisateur a déjà une demande en attente pour cette compétence
        existing_request = SkillRequest.query.filter_by(
            user_id=current_user.id, 
            skill_name=skill_name,
            status='pending'
        ).first()
        
        if existing_request:
            flash('Vous avez déjà une demande en attente pour cette compétence.', 'warning')
            return redirect(url_for('request_skill'))
        
        new_request = SkillRequest(
            user_id=current_user.id,
            skill_name=skill_name,
            skill_description=skill_description
        )
        db.session.add(new_request)
        db.session.commit()
        
        # Notifier les admins
        admins = User.query.filter_by(role='admin').all()
        for admin in admins:
            notification = Notification(
                user_id=admin.id,
                content=f'{current_user.username} a demandé la compétence "{skill_name}"',
                link=url_for('admin_skill_requests')
            )
            db.session.add(notification)
        db.session.commit()
        
        flash('Votre demande a été envoyée avec succès. En attente de l\'approbation de l\'admin.', 'success')
        return redirect(url_for('request_skill'))
    
    # GET request - afficher les demandes précédentes
    user_requests = SkillRequest.query.filter_by(user_id=current_user.id).all()
    return render_template('request_skill.html', user_requests=user_requests)

    # GET request - afficher les demandes précédentes
    user_requests = SkillRequest.query.filter_by(user_id=current_user.id).all()
    return render_template('request_skill.html', user_requests=user_requests)

@app.route('/admin/skills/approve_all', methods=['POST'])
@login_required
@admin_required
def approve_all_skills():
    """Approuver toutes les compétences en attente"""
    pending_requests = SkillRequest.query.filter_by(status='pending').all()
    count = 0
    for req in pending_requests:
        req.status = 'approved'
        req.reviewed_at = datetime.now(timezone.utc)
        
        # Link to actual Skill model
        # Find existing skill or create new one?
        # Logic from approve_skill_request:
        # Create or update Skill object
        
        # Check if user already has this skill
        existing_skill = Skill.query.filter_by(user_id=req.user_id, name=req.skill_name).first()
        if existing_skill:
            existing_skill.approved = True
            existing_skill.description = req.skill_description
        else:
            new_skill = Skill(
                name=req.skill_name,
                user_id=req.user_id,
                description=req.skill_description,
                image='default_skill.jpg', # Default
                approved=True
            )
            db.session.add(new_skill)
        
        # Make user responsible
        user = User.query.get(req.user_id)
        if user:
            user.is_responsible = True
            
        # Notification
        notif = Notification(
            user_id=req.user_id,
            content=f"Votre compétence '{req.skill_name}' a été approuvée automatiquement.",
            link=url_for('skills'),
            is_read=False
        )
        db.session.add(notif)
        count += 1
        
    db.session.commit()
    flash(f'{count} compétences approuvées avec succès.', 'success')
    return redirect(url_for('admin_skill_requests'))

@app.route('/admin/skill_requests')
@login_required
@admin_required
def admin_skill_requests():
    """Admin affiche toutes les demandes de compétences en attente"""
    pending_requests = SkillRequest.query.filter_by(status='pending').all()
    approved_requests = SkillRequest.query.filter_by(status='approved').all()
    rejected_requests = SkillRequest.query.filter_by(status='rejected').all()
    
    return render_template('admin_skill_requests.html', 
                         pending_requests=pending_requests,
                         approved_requests=approved_requests,
                         rejected_requests=rejected_requests)

@app.route('/admin/skill_request/<int:request_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_skill_request(request_id):
    """Admin approuve une demande de compétence"""
    skill_request = SkillRequest.query.get(request_id)
    
    if not skill_request:
        flash('Demande non trouvée.', 'danger')
        return redirect(url_for('admin_skill_requests'))
    
    skill_request.status = 'approved'
    skill_request.reviewed_at = datetime.now(timezone.utc)
    skill_request.reviewed_by = current_user.id
    
    # Créer la compétence associée
    skill = Skill(
        name=skill_request.skill_name,
        description=skill_request.skill_description,
        user_id=skill_request.user_id,
        approved=True,
        approval_status='approved'
    )
    db.session.add(skill)
    
    # L'utilisateur devient responsable
    skill_request.user.is_responsible = True
    
    # Notifier l'utilisateur
    notification = Notification(
        user_id=skill_request.user_id,
        content=f'Votre demande pour la compétence "{skill_request.skill_name}" a été approuvée!',
        link=url_for('responsible_dashboard')
    )
    db.session.add(notification)
    
    db.session.commit()
    
    flash(f'Demande approuvée. {skill_request.user.username} est maintenant responsable de "{skill_request.skill_name}".', 'success')
    return redirect(url_for('admin_skill_requests'))

@app.route('/admin/skill_request/<int:request_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_skill_request(request_id):
    """Admin rejette une demande de compétence"""
    skill_request = SkillRequest.query.get(request_id)
    reason = request.form.get('reason', 'Aucune raison fournie')
    
    if not skill_request:
        flash('Demande non trouvée.', 'danger')
        return redirect(url_for('admin_skill_requests'))
    
    skill_request.status = 'rejected'
    skill_request.reason = reason
    skill_request.reviewed_at = datetime.now(timezone.utc)
    skill_request.reviewed_by = current_user.id
    
    # Notifier l'utilisateur
    notification = Notification(
        user_id=skill_request.user_id,
        content=f'Votre demande pour la compétence "{skill_request.skill_name}" a été rejetée.',
        link=url_for('request_skill')
    )
    db.session.add(notification)
    
    db.session.commit()
    
    flash(f'Demande rejetée pour {skill_request.user.username}.', 'warning')
    return redirect(url_for('admin_skill_requests'))

# --- Responsible Dashboard Routes ---
@app.route('/responsible/dashboard')
@login_required
def responsible_dashboard():
    """Tableau de bord pour les responsables"""
    if not current_user.is_responsible:
        flash('Vous n\'êtes pas responsable d\'une compétence.', 'danger')
        return redirect(url_for('index'))
    
    # Afficher les groupes et compétences du responsable
    user_skills = Skill.query.filter_by(user_id=current_user.id, approved=True).all()
    managed_groups = Group.query.filter_by(responsible_id=current_user.id).all()
    calendar_sessions = Calendar.query.filter_by(responsible_id=current_user.id).all()
    
    return render_template('responsible_dashboard.html',
                         skills=user_skills,
                         groups=managed_groups,
                         calendar_sessions=calendar_sessions)

# --- Group Routes ---
@app.route('/group/create', methods=['GET', 'POST'])
@login_required
def create_group():
    """Responsable crée un nouveau groupe"""
    if not current_user.is_responsible:
        flash('Vous devez être responsable pour créer un groupe.', 'danger')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        group_name = request.form.get('group_name')
        group_description = request.form.get('group_description')
        skill_id = request.form.get('skill_id')
        max_members = request.form.get('max_members', 10, type=int)
        
        if not group_name or not skill_id:
            flash('Le nom du groupe et la compétence sont requis.', 'danger')
            return redirect(url_for('create_group'))
        
        # Vérifier que l'utilisateur est responsable de cette compétence
        skill = Skill.query.get(skill_id)
        if not skill or skill.user_id != current_user.id:
            flash('Vous n\'êtes pas responsable de cette compétence.', 'danger')
            return redirect(url_for('create_group'))
        
        new_group = Group(
            name=group_name,
            description=group_description,
            responsible_id=current_user.id,
            skill_id=skill_id,
            max_members=max_members
        )
        db.session.add(new_group)
        db.session.commit()
        
        flash('Groupe créé avec succès!', 'success')
        return redirect(url_for('responsible_dashboard'))
    
    user_skills = Skill.query.filter_by(user_id=current_user.id, approved=True).all()
    return render_template('create_group.html', skills=user_skills)

@app.route('/group/<int:group_id>', endpoint='view_group')
def view_group(group_id):
    """Afficher les détails d'un groupe"""
    group = Group.query.get(group_id)
    
    if not group:
        flash('Groupe non trouvé.', 'danger')
        return redirect(url_for('index'))
    
    members = GroupMember.query.filter_by(group_id=group_id).all()
    
    return render_template('view_group.html', group=group, members=members)

@app.route('/group/<int:group_id>/join', methods=['POST'])
@login_required
def join_group(group_id):
    """Utilisateur rejoint un groupe"""
    group = Group.query.get(group_id)
    
    if not group:
        flash('Groupe non trouvé.', 'danger')
        return redirect(url_for('index'))
    
    # Vérifier si l'utilisateur est déjà membre
    existing_member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
    
    if existing_member:
        flash('Vous êtes déjà membre de ce groupe.', 'warning')
        return redirect(url_for('view_group', group_id=group_id))
    
    # Vérifier la limite de membres
    member_count = GroupMember.query.filter_by(group_id=group_id).count()
    if member_count >= group.max_members:
        flash('Ce groupe est plein.', 'danger')
        return redirect(url_for('view_group', group_id=group_id))
    
    new_member = GroupMember(group_id=group_id, user_id=current_user.id)
    db.session.add(new_member)
    db.session.commit()
    
    flash('Vous avez rejoint le groupe avec succès!', 'success')
    return redirect(url_for('view_group', group_id=group_id))

# --- Calendar/Session Routes ---
@app.route('/calendar/create/<int:skill_id>', methods=['GET', 'POST'])
@login_required
def create_calendar_session(skill_id):
    """Responsable crée une session de calendrier"""
    skill = Skill.query.get_or_404(skill_id)
    
    if skill.responsible_id != current_user.id:
        flash('Vous devez être responsable de cette compétence pour créer une session.', 'danger')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        session_date_str = request.form.get('session_date')
        description = request.form.get('description')
        location = request.form.get('location')
        max_participants = request.form.get('max_participants', 10, type=int)
        group_id = request.form.get('group_id', None)
        
        try:
            session_date = datetime.fromisoformat(session_date_str)
        except:
            flash('Date invalide.', 'danger')
            return redirect(url_for('create_calendar_session', skill_id=skill_id))
        
        new_session = Calendar(
            responsible_id=current_user.id,
            skill_id=skill_id,
            group_id=group_id if group_id else None,
            session_date=session_date,
            description=description,
            location=location,
            max_participants=max_participants
        )
        db.session.add(new_session)
        db.session.commit()
        
        flash('Session créée avec succès!', 'success')
        return redirect(url_for('manage_skill', skill_id=skill_id))
    
    user_groups = Group.query.filter_by(responsible_id=current_user.id, skill_id=skill_id).all()
    return render_template('create_calendar_session.html', groups=user_groups, skill=skill)

@app.route('/calendar/<int:calendar_id>/request', methods=['POST'])
@login_required
def request_calendar_session(calendar_id):
    """Utilisateur demande à rejoindre une session"""
    session = Calendar.query.get(calendar_id)
    
    if not session:
        flash('Session non trouvée.', 'danger')
        return redirect(url_for('index'))
    
    # Vérifier si l'utilisateur a déjà demandé
    existing_request = SessionRequest.query.filter_by(
        calendar_id=calendar_id,
        user_id=current_user.id
    ).first()
    
    if existing_request:
        flash('Vous avez déjà demandé à rejoindre cette session.', 'warning')
        return redirect(request.referrer or url_for('index'))
    
    # Créer la demande
    new_request = SessionRequest(
        calendar_id=calendar_id,
        user_id=current_user.id
    )
    db.session.add(new_request)
    
    # Notifier le responsable
    notification = Notification(
        user_id=session.responsible_id,
        content=f'{current_user.username} a demandé à rejoindre votre session',
        link=url_for('responsible_dashboard')
    )
    db.session.add(notification)
    db.session.commit()
    
    flash('Votre demande a été envoyée au responsable.', 'success')
    return redirect(request.referrer or url_for('index'))

@app.route('/calendar/<int:calendar_id>/session_request/<int:req_id>/approve', methods=['POST'])
@login_required
def approve_session_request(calendar_id, req_id):
    """Responsable approuve une demande de session"""
    session_req = SessionRequest.query.get(req_id)
    
    if not session_req or session_req.calendar_id != calendar_id:
        flash('Demande non trouvée.', 'danger')
        return redirect(request.referrer or url_for('responsible_dashboard'))
    
    session = session_req.session
    if session.responsible_id != current_user.id:
        flash('Vous n\'êtes pas autorisé à approuver cette demande.', 'danger')
        return redirect(url_for('responsible_dashboard'))
    
    # Vérifier la limite de participants
    accepted_count = SessionRequest.query.filter_by(
        calendar_id=calendar_id,
        status='accepted'
    ).count()
    
    if accepted_count >= session.max_participants:
        flash('Cette session est pleine.', 'danger')
        return redirect(request.referrer or url_for('responsible_dashboard'))
    
    session_req.status = 'accepted'
    
    # Notifier l'utilisateur
    notification = Notification(
        user_id=session_req.user_id,
        content=f'Votre demande pour la session a été acceptée!',
        link=url_for('index')
    )
    db.session.add(notification)
    db.session.commit()
    
    flash('Demande approuvée.', 'success')
    return redirect(request.referrer or url_for('responsible_dashboard'))

@app.route('/calendar/<int:calendar_id>/session_request/<int:req_id>/reject', methods=['POST'])
@login_required
def reject_session_request(calendar_id, req_id):
    """Responsable rejette une demande de session"""
    session_req = SessionRequest.query.get(req_id)
    
    if not session_req or session_req.calendar_id != calendar_id:
        flash('Demande non trouvée.', 'danger')
        return redirect(request.referrer or url_for('responsible_dashboard'))
    
    session = session_req.session
    if session.responsible_id != current_user.id:
        flash('Vous n\'êtes pas autorisé à rejeter cette demande.', 'danger')
        return redirect(url_for('responsible_dashboard'))
    
    session_req.status = 'rejected'
    
    # Notifier l'utilisateur
    notification = Notification(
        user_id=session_req.user_id,
        content=f'Votre demande pour la session a été rejetée.',
        link=url_for('index')
    )
    db.session.add(notification)
    db.session.commit()
    
    flash('Demande rejetée.', 'warning')
    return redirect(request.referrer or url_for('responsible_dashboard'))

# --- Error Handlers ---
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

# ============================================
# Routes pour les discussions de groupe
# ============================================
# Routes pour les discussions de groupe
# ============================================
# Routes pour les discussions de groupe
# ============================================

@app.route('/group/<int:group_id>/discussion', methods=['GET', 'POST'], endpoint='group_discussion')
def group_discussion(group_id):
    """Afficher la discussion du groupe"""
    if not current_user.is_authenticated:
        return redirect(url_for('login'))
    
    group = Group.query.get_or_404(group_id)
    
    # Vérifier que l'utilisateur est membre du groupe
    member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
    is_responsible = group.responsible_id == current_user.id
    
    if not member and not is_responsible:
        flash("Vous n'êtes pas membre de ce groupe.", "error")
        return redirect(url_for('groups'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'send_message':
            content = request.form.get('content', '').strip()
            
            if content:
                new_message = GroupMessage(
                    group_id=group_id,
                    user_id=current_user.id,
                    content=content
                )
                db.session.add(new_message)
                db.session.commit()
                
                # Créer une notification pour les autres membres
                for member_item in group.members:
                    if member_item.user_id != current_user.id:
                        notif = Notification(
                            user_id=member_item.user_id,
                            content=f"Nouveau message dans le groupe '{group.name}' de {current_user.username}",
                            link=f'/group/{group_id}',
                            is_read=False
                        )
                        db.session.add(notif)
                db.session.commit()
                
                flash('Message envoyé !', 'success')
            else:
                flash('Le message ne peut pas être vide.', 'error')
        
        return redirect(url_for('group_discussion', group_id=group_id))
    
    # Récupérer les messages du groupe
    messages = GroupMessage.query.filter_by(group_id=group_id).order_by(GroupMessage.created_at).all()
    
    return render_template('group_discussion.html', group=group, messages=messages, is_responsible=is_responsible)

@app.route('/group/<int:group_id>/members', methods=['GET', 'POST'], endpoint='group_members')
def group_members(group_id):
    """Gérer les membres du groupe"""
    if not current_user.is_authenticated:
        return redirect(url_for('login'))
    
    group = Group.query.get_or_404(group_id)
    
    # Seul le responsable peut gérer les membres
    if group.responsible_id != current_user.id:
        flash("Vous n'êtes pas le responsable de ce groupe.", "error")
        return redirect(url_for('groups'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_member':
            user_id = request.form.get('user_id', type=int)
            user = User.query.get_or_404(user_id)
            
            # Vérifier que l'utilisateur n'est pas déjà membre
            existing = GroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
            if existing:
                flash(f'{user.username} est déjà membre du groupe.', 'warning')
            elif len(group.members) >= group.max_members:
                flash('Le groupe est plein.', 'error')
            else:
                new_member = GroupMember(group_id=group_id, user_id=user_id)
                db.session.add(new_member)
                db.session.commit()
                
                # Notifier le nouvel utilisateur
                notif = Notification(
                    user_id=user_id,
                    content=f"Vous avez été ajouté au groupe '{group.name}' par {current_user.username}",
                    link=f'/group/{group_id}',
                    is_read=False
                )
                db.session.add(notif)
                db.session.commit()
                
                flash(f'{user.username} a été ajouté au groupe.', 'success')
        
        elif action == 'remove_member':
            user_id = request.form.get('user_id', type=int)
            member = GroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
            
            if member:
                db.session.delete(member)
                db.session.commit()
                flash('Membre supprimé du groupe.', 'success')
        
        return redirect(url_for('group_members', group_id=group_id))
    
    members = group.members
    # Récupérer tous les utilisateurs et les IDs des membres actuels
    all_users = User.query.filter(User.role == 'user').all()
    user_ids = [member.user_id for member in members]
    
    return render_template('group_members.html', group=group, members=members, all_users=all_users, user_ids=user_ids)

@app.route('/api/group/<int:group_id>/messages', methods=['GET'], endpoint='api_group_messages')
def api_group_messages(group_id):
    """API pour récupérer les messages du groupe (JSON)"""
    if not current_user.is_authenticated:
        return jsonify({'error': 'Not authenticated'}), 401
    
    group = Group.query.get_or_404(group_id)
    
    # Vérifier que l'utilisateur est membre
    member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
    is_responsible = group.responsible_id == current_user.id
    
    if not member and not is_responsible:
        return jsonify({'error': 'Access denied'}), 403
    
    messages = GroupMessage.query.filter_by(group_id=group_id).order_by(GroupMessage.created_at).all()
    
    return jsonify({
        'messages': [{
            'id': msg.id,
            'username': msg.user.username,
            'profile_pic': msg.user.profile_pic or 'default.jpg',
            'content': msg.content,
            'created_at': msg.created_at.isoformat(),
            'is_author': msg.user_id == current_user.id
        } for msg in messages]
    })

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        try:
            admin_email = 'admin@edushare.com'
            admin_pw = 'Admin@2026'
            admin = User.query.filter_by(email=admin_email).first()
            if admin:
                admin.username = 'admin'
                admin.role = 'admin'
                admin.password = generate_password_hash(admin_pw, method='scrypt')
                db.session.commit()
                print('Admin user updated.')
            else:
                new_admin = User(
                    username='admin',
                    email=admin_email,
                    password=generate_password_hash(admin_pw, method='scrypt'),
                    role='admin'
                )
                db.session.add(new_admin)
                db.session.commit()
                print('Admin user created.')
        except Exception as e:
            print('Error ensuring admin user:', e)
    app.run(debug=True)
