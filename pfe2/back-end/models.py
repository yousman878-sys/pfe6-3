"""
================================================================================
MODÈLES DE DONNÉES - EDUSHARE
================================================================================
Ce fichier définit la structure de la base de données SQLite avec SQLAlchemy.
Chaque classe représente une table avec ses colonnes et relations.

Auteur: Équipe PFE
Description: Modèles ORM pour la plateforme éducative collaborative
================================================================================
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, timezone


def utc_now():
    """
    Fonction utilitaire qui retourne la date/heure actuelle en UTC.
    Utilisée comme valeur par défaut pour les timestamps.
    """
    return datetime.now(timezone.utc)

# Initialisation de SQLAlchemy - gère la connexion à la DB et le mapping ORM
db = SQLAlchemy()


class User(db.Model, UserMixin):
    """
    =============================================================================
    MODÈLE UTILISATEUR
    =============================================================================
    Représente un utilisateur de la plateforme EDUSHARE.
    
    Rôles possibles:
    - 'user' : Utilisateur standard (apprenant)
    - 'admin' : Administrateur de la plateforme
    - 'responsible' : Responsable/Formateur (via is_responsible)
    
    Le modèle intègre:
    - Informations de base (identifiants, profil)
    - Données d'onboarding (préférences, niveau, objectifs)
    - Relations vers autres entités (publications, messages, etc.)
    """
    # -------------------------------------------------------------------------
    # Champs d'identification
    # -------------------------------------------------------------------------
    id = db.Column(db.Integer, primary_key=True)  # Clé primaire auto-incrémentée
    username = db.Column(db.String(80), unique=True, nullable=False)  # Nom unique
    email = db.Column(db.String(120), unique=True, nullable=False)  # Email unique
    password = db.Column(db.String(200), nullable=False)  # Mot de passe hashé
    
    # -------------------------------------------------------------------------
    # Rôle et permissions
    # -------------------------------------------------------------------------
    role = db.Column(db.String(20), default='user')  # 'user' ou 'admin'
    is_responsible = db.Column(db.Boolean, default=False)  # True = formateur/responsable
    
    # -------------------------------------------------------------------------
    # Profil public
    # -------------------------------------------------------------------------
    profile_pic = db.Column(db.String(200), default='default.jpg')  # Photo de profil
    bio = db.Column(db.Text, nullable=True)  # Biographie
    skills = db.Column(db.String(500), nullable=True)  # Compétences (séparées par virgule)
    rating = db.Column(db.Float, default=0.0)  # Note moyenne (0-5)
    
    # -------------------------------------------------------------------------
    # Disponibilité pour les sessions (format "HH:MM", ex: "09:00")
    # -------------------------------------------------------------------------
    availability_start = db.Column(db.String(5), nullable=True)  # Heure début dispo
    availability_end = db.Column(db.String(5), nullable=True)    # Heure fin dispo
    
    # -------------------------------------------------------------------------
    # Données d'Onboarding - Questionnaire de première connexion
    # -------------------------------------------------------------------------
    status = db.Column(db.String(80), nullable=True)       # Ex: Étudiant, Enseignant, Professionnel
    interests = db.Column(db.String(500), nullable=True)   # Intérêts (séparés par virgule)
    level = db.Column(db.String(40), nullable=True)        # Niveau: Débutant/Intermédiaire/Avancé
    objective = db.Column(db.String(80), nullable=True)    # Objectif: Apprendre/Partager/Les deux
    preferred_format = db.Column(db.String(200), nullable=True)  # Format préféré: Articles/Vidéos/Sessions/Groupes
    onboarding_done = db.Column(db.Boolean, default=False)  # True = a terminé l'onboarding
    search_history = db.Column(db.String(1000), nullable=True)  # Historique de recherche (pour recommandations)
    
    # -------------------------------------------------------------------------
    # Relations ORM (accès aux données liées)
    # -------------------------------------------------------------------------
    # publications: toutes les publications créées par cet utilisateur
    publications = db.relationship('Publication', backref='author', lazy=True)
    # comments: tous les commentaires écrits par cet utilisateur
    comments = db.relationship('Comment', backref='user', lazy=True)
    # sent_messages: messages envoyés
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy=True)
    # received_messages: messages reçus
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy=True)

class Publication(db.Model):
    """
    =============================================================================
    MODÈLE PUBLICATION
    =============================================================================
    Représente un post/article partagé sur la plateforme.
    
    Fonctionnalités:
    - Titre et contenu textuel
    - Médias optionnels (image, vidéo YouTube)
    - Catégorisation (Informatique, Maths, Langues, etc.)
    - Système de hashtags (#tag)
    - Modération (approval par admin)
    - Système de likes et commentaires
    
    Le système d'approbation:
    - approved=True: visible immédiatement
    - approved=False: en attente de validation admin
    - Auto-modération: contenu suspect → pending
    """
    # -------------------------------------------------------------------------
    # Contenu principal
    # -------------------------------------------------------------------------
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)  # Titre du post
    content = db.Column(db.Text, nullable=False)       # Corps du texte
    video_url = db.Column(db.String(500), nullable=True)  # URL YouTube ou autre
    image = db.Column(db.String(300), nullable=True)   # Chemin de l'image uploadée
    
    # -------------------------------------------------------------------------
    # Métadonnées
    # -------------------------------------------------------------------------
    category = db.Column(db.String(50), nullable=True)  # Catégorie: Informatique, Maths, etc.
    timestamp = db.Column(db.DateTime, default=utc_now)  # Date de création (auto)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Auteur
    
    # -------------------------------------------------------------------------
    # Modération
    # -------------------------------------------------------------------------
    approved = db.Column(db.Boolean, default=False)  # True = approuvé par admin
    approval_status = db.Column(db.String(20), default='pending')  # pending/approved/rejected
    
    # -------------------------------------------------------------------------
    # Relations
    # -------------------------------------------------------------------------
    comments = db.relationship('Comment', backref='publication', lazy=True)  # Commentaires
    likes = db.relationship('Like', backref='publication', lazy=True)  # Likes
    # Hashtags: relation many-to-many via table de jointure
    hashtags = db.relationship('Hashtag', secondary='publication_hashtags', 
                               backref=db.backref('publications', lazy=True), lazy=True)

class Comment(db.Model):
    """
    =============================================================================
    MODÈLE COMMENTAIRE
    =============================================================================
    Représente un commentaire sur une publication.
    
    Relations:
    - belongs_to: un utilisateur (auteur)
    - belongs_to: une publication
    """
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)  # Texte du commentaire
    timestamp = db.Column(db.DateTime, default=utc_now)  # Date de création
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Auteur
    publication_id = db.Column(db.Integer, db.ForeignKey('publication.id'), nullable=False)  # Publication


class Like(db.Model):
    """
    =============================================================================
    MODÈLE LIKE
    =============================================================================
    Représente un "j'aime" sur une publication.
    
    Note: Table de jointure implicite User <-> Publication.
    Contrainte: Un utilisateur ne peut liker qu'une fois chaque publication.
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Qui like
    publication_id = db.Column(db.Integer, db.ForeignKey('publication.id'), nullable=False)  # Ce qui est liké


class Message(db.Model):
    """
    =============================================================================
    MODÈLE MESSAGE (Messagerie privée)
    =============================================================================
    Permet la communication directe entre deux utilisateurs.
    
    Fonctionnalités:
    - Messages texte
    - Transfert de fichiers
    - Timestamps
    """
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Émetteur
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Récepteur
    content = db.Column(db.Text, nullable=True)  # Contenu du message
    file_path = db.Column(db.String(200), nullable=True)  # Chemin du fichier joint
    timestamp = db.Column(db.DateTime, default=utc_now)  # Date d'envoi


class BookingSession(db.Model):
    """
    =============================================================================
    MODÈLE SESSION DE RESERVATION
    =============================================================================
    Gère les demandes de session entre un apprenant et un responsable.
    
    Flux:
    1. requester crée une demande (pending)
    2. responsible accepte ou rejette
    3. Si acceptée, la session est planifiée (scheduled_time)
    4. Après la session, les deux peuvent se noter (rating + commentaire)
    
    Statuts:
    - 'pending': en attente de réponse
    - 'accepted': acceptée, en attente de réalisation
    - 'rejected': refusée par le responsable
    - 'completed': session réalisée (avec notes)
    """
    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Apprenant
    responsible_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Responsable
    status = db.Column(db.String(20), default='pending')  # pending/accepted/rejected/completed
    scheduled_time = db.Column(db.DateTime, nullable=True)  # Date/heure planifiée
    
    # -------------------------------------------------------------------------
    # Système de notation (après session complétée)
    # -------------------------------------------------------------------------
    user_rating = db.Column(db.Integer, nullable=True)  # Note du responsable pour l'apprenant (1-5)
    res_rating = db.Column(db.Integer, nullable=True)   # Note de l'apprenant pour le responsable
    user_comment = db.Column(db.Text, nullable=True)    # Commentaire du responsable
    res_comment = db.Column(db.Text, nullable=True)     # Commentaire de l'apprenant
    
    # -------------------------------------------------------------------------
    # Relations
    # -------------------------------------------------------------------------
    requester = db.relationship('User', foreign_keys=[requester_id], backref='outgoing_sessions')
    responsible = db.relationship('User', foreign_keys=[responsible_id], backref='incoming_sessions')


class Notification(db.Model):
    """
    =============================================================================
    MODÈLE NOTIFICATION
    =============================================================================
    Alerte发送给用户 pour les événements importants.
    
    Types de notifications:
    - Nouveau message
    - Demande de session
    - Publication approuvée/rejetée
    - Nouveau follower
    - Demande de compétence
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Destinataire
    content = db.Column(db.String(200), nullable=False)  # Texte de la notification
    link = db.Column(db.String(200), nullable=True)  # URL de redirection au clic
    is_read = db.Column(db.Boolean, default=False)  # True = lue
    timestamp = db.Column(db.DateTime, default=utc_now)  # Date de création
    
    user = db.relationship('User', backref=db.backref('notifications', lazy=True))

class SessionTab(db.Model):
    """
    =============================================================================
    MODÈLE SESSION PAR ONGLET
    =============================================================================
    Gère les sessions de navigateur multiples pour un même utilisateur.
    
    Problème résolu: Permet à un utilisateur d'avoir plusieurs onglets ouverts
    avec des sessions indépendantes (pour éviter les conflits de cookies).
    """
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), unique=True, nullable=False, index=True)  # UUID unique par onglet
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Propriétaire
    created_at = db.Column(db.DateTime, default=utc_now)  # Création de l'onglet
    last_activity = db.Column(db.DateTime, default=utc_now)  # Dernière activité
    
    user = db.relationship('User', backref=db.backref('session_tabs', lazy=True))


class Skill(db.Model):
    """
    =============================================================================
    MODÈLE COMPÉTENCE
    =============================================================================
    Représente une compétence teachable sur la plateforme.
    
    Fonctionnalités:
    - Nom et description de la compétence
    - Créateur (utilisateur qui propose la compétence)
    - Responsable assigné (formateur)
    - Système d'approbation par admin
    
    Exemples: "Python", "Gestion de projet", "Anglais", "Photographie"
    """
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  # Nom de la compétence
    description = db.Column(db.Text, nullable=True)   # Description détaillée
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Créateur
    responsible_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Responsable (formateur)
    
    # -------------------------------------------------------------------------
    # Modération
    # -------------------------------------------------------------------------
    approved = db.Column(db.Boolean, default=False)  # Approuvée par admin?
    approval_status = db.Column(db.String(20), default='pending')  # pending/approved/rejected
    created_at = db.Column(db.DateTime, default=utc_now)
    
    user = db.relationship('User', foreign_keys=[user_id], backref=db.backref('user_skills', lazy=True))
    responsible = db.relationship('User', foreign_keys=[responsible_id], backref=db.backref('responsible_skills', lazy=True))


class SkillRequest(db.Model):
    """
    =============================================================================
    MODÈLE DEMANDE DE COMPÉTENCE
    =============================================================================
    Demande d'un utilisateur pour devenir responsable d'une compétence.
    
    Flux:
    1. Utilisateur demande à être responsable d'une compétence
    2. Admin examine la demande
    3. Admin approuve ou rejette (avec raison si rejeté)
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Demandeur
    skill_name = db.Column(db.String(100), nullable=False)  # Compétence souhaitée
    skill_description = db.Column(db.Text, nullable=True)   # Justification
    status = db.Column(db.String(20), default='pending')  # pending/approved/rejected
    reason = db.Column(db.Text, nullable=True)  # Raison du rejet (si applicable)
    created_at = db.Column(db.DateTime, default=utc_now)
    reviewed_at = db.Column(db.DateTime, nullable=True)  # Date de traitement
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Admin traitant
    
    user = db.relationship('User', foreign_keys=[user_id], backref=db.backref('skill_requests', lazy=True))
    admin = db.relationship('User', foreign_keys=[reviewed_by])

class Group(db.Model):
    """
    =============================================================================
    MODÈLE GROUPE
    =============================================================================
    Groupe de discussion créé par un responsable pour une compétence.
    
    Fonctionnalités:
    - Discussion collective entre membres
    - Sessions planifiées pour le groupe
    - Gestion des membres par le responsable
    
    Relations:
    - belongs_to: un responsable (créateur/admin du groupe)
    - belongs_to: une compétence
    - has_many: membres (GroupMember)
    - has_many: messages (GroupMessage)
    - has_many: sessions (Calendar)
    """
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)  # Nom du groupe
    description = db.Column(db.Text, nullable=True)   # Description
    responsible_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Créateur/responsable
    skill_id = db.Column(db.Integer, db.ForeignKey('skill.id'), nullable=False)  # Compétence associée
    max_members = db.Column(db.Integer, default=10)  # Nombre max de membres
    created_at = db.Column(db.DateTime, default=utc_now)
    
    responsible = db.relationship('User', backref=db.backref('managed_groups', lazy=True))
    skill = db.relationship('Skill', backref=db.backref('groups', lazy=True))
    # cascade='all, delete-orphan': supprime les membres si le groupe est supprimé
    members = db.relationship('GroupMember', backref='group', lazy=True, cascade='all, delete-orphan')


class GroupMember(db.Model):
    """
    =============================================================================
    MODÈLE MEMBRE DE GROUPE
    =============================================================================
    Table de jointure pour la relation many-to-many User <-> Group.
    """
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)  # Groupe
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)    # Membre
    joined_at = db.Column(db.DateTime, default=utc_now)  # Date d'adhésion
    
    user = db.relationship('User', backref=db.backref('group_memberships', lazy=True))


class Calendar(db.Model):
    """
    =============================================================================
    MODÈLE CALENDRIER (Session planifiée)
    =============================================================================
    Session de formation planifiée par un responsable.
    
    Fonctionnalités:
    - Date et heure de la session
    - Lieu (physique ou lien vidéo)
    - Nombre max de participants
    - Gestion des demandes de participation
    
    Peut être associé à un groupe (session collective) ou non (session individuelle).
    """
    id = db.Column(db.Integer, primary_key=True)
    responsible_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Responsable
    skill_id = db.Column(db.Integer, db.ForeignKey('skill.id'), nullable=False)  # Compétence
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=True)  # Groupe (optionnel)
    session_date = db.Column(db.DateTime, nullable=False)  # Date/heure de la session
    description = db.Column(db.Text, nullable=True)  # Description
    location = db.Column(db.String(200), nullable=True)  # Lieu ou lien
    max_participants = db.Column(db.Integer, default=10)  # Capacité max
    created_at = db.Column(db.DateTime, default=utc_now)
    
    responsible = db.relationship('User', backref=db.backref('calendar_sessions', lazy=True))
    skill = db.relationship('Skill', backref=db.backref('calendar_sessions', lazy=True))
    group = db.relationship('Group', backref=db.backref('calendar_sessions', lazy=True))
    # Supprime les demandes si la session est supprimée
    session_requests = db.relationship('SessionRequest', backref='session', lazy=True, cascade='all, delete-orphan')


class SessionRequest(db.Model):
    """
    =============================================================================
    MODÈLE DEMANDE DE SESSION
    =============================================================================
    Demande d'un utilisateur pour participer à une session planifiée.
    
    Flux:
    1. Utilisateur demande à rejoindre une session
    2. Responsable accepte ou rejette
    3. Si accepté, l'utilisateur peut participer
    """
    id = db.Column(db.Integer, primary_key=True)
    calendar_id = db.Column(db.Integer, db.ForeignKey('calendar.id'), nullable=False)  # Session
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Demandeur
    status = db.Column(db.String(20), default='pending')  # pending/accepted/rejected
    requested_at = db.Column(db.DateTime, default=utc_now)
    
    user = db.relationship('User', backref=db.backref('session_requests', lazy=True))


class GroupMessage(db.Model):
    """
    =============================================================================
    MODÈLE MESSAGE DE GROUPE
    =============================================================================
    Message dans la discussion d'un groupe.
    
    Fonctionnalités:
    - Texte et fichiers
    - Timestamp
    - Suppression en cascade si le groupe est supprimé
    """
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)  # Groupe
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Auteur
    content = db.Column(db.Text, nullable=False)  # Contenu
    file_path = db.Column(db.String(200), nullable=True)  # Fichier joint
    created_at = db.Column(db.DateTime, default=utc_now)
    
    # Supprime les messages si le groupe est supprimé
    group = db.relationship('Group', backref=db.backref('messages', lazy=True, cascade='all, delete-orphan'))
    user = db.relationship('User', backref=db.backref('group_messages', lazy=True))


class Report(db.Model):
    """
    =============================================================================
    MODÈLE SIGNALEMENT
    =============================================================================
    Permet aux utilisateurs de signaler du contenu inapproprié ou des utilisateurs.
    
    Types de signalements:
    - reported_user_id: signalement d'un profil
    - reported_publication_id: signalement d'une publication
    
    Statuts:
    - 'pending': en attente d'examen
    - 'resolved': traité et sanction appliqué
    - 'dismissed': examiné mais non fondé
    """
    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Qui signale
    # Au moins un des deux doit être rempli
    reported_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Profil signalé
    reported_publication_id = db.Column(db.Integer, db.ForeignKey('publication.id'), nullable=True)  # Publication signalée
    reason = db.Column(db.Text, nullable=False)  # Raison du signalement
    status = db.Column(db.String(20), default='pending')  # pending/resolved/dismissed
    timestamp = db.Column(db.DateTime, default=utc_now)
    
    reporter = db.relationship('User', foreign_keys=[reporter_id], backref='submitted_reports')
    reported_user = db.relationship('User', foreign_keys=[reported_user_id], backref='received_reports')
    reported_publication = db.relationship('Publication', backref='reports')


class Follow(db.Model):
    """
    =============================================================================
    MODÈLE SUIVI (Follow)
    =============================================================================
    Relation follower -> followed entre utilisateurs (comme Twitter/Instagram).
    
    Contrainte d'unicité: Un utilisateur ne peut suivre un autre qu'une seule fois.
    """
    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)  # Qui suit
    followed_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)  # Qui est suivi
    created_at = db.Column(db.DateTime, default=utc_now)

    # Contrainte: empêche les doublons (même follower + followed)
    __table_args__ = (
        db.UniqueConstraint('follower_id', 'followed_id', name='uq_follow_pair'),
    )

    follower = db.relationship('User', foreign_keys=[follower_id], 
                               backref=db.backref('following_links', lazy=True, cascade='all, delete-orphan'))
    followed = db.relationship('User', foreign_keys=[followed_id], 
                               backref=db.backref('follower_links', lazy=True, cascade='all, delete-orphan'))


# =============================================================================
# TABLE DE JOINTURE (Many-to-Many)
# =============================================================================
# Publication <-> Hashtag: Une publication peut avoir plusieurs hashtags,
# et un hashtag peut être utilisé dans plusieurs publications.
# =============================================================================
publication_hashtags = db.Table(
    'publication_hashtags',
    db.Column('publication_id', db.Integer, db.ForeignKey('publication.id'), primary_key=True),
    db.Column('hashtag_id',     db.Integer, db.ForeignKey('hashtag.id'),     primary_key=True)
)


class Hashtag(db.Model):
    """
    =============================================================================
    MODÈLE HASHTAG
    =============================================================================
    Hashtag utilisé dans les publications.
    
    Stocké en minuscules sans le '#'.
    Indexé pour des recherches rapides.
    """
    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)  # stocké sans #