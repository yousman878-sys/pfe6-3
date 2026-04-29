from datetime import datetime, timedelta, timezone
import argparse

from werkzeug.security import generate_password_hash

from app import app, attach_hashtags
from models import (
    db,
    User,
    Publication,
    Skill,
    Group,
    GroupMember,
    Message,
    Comment,
    Like,
    BookingSession,
    SessionRequest,
    Calendar,
    Notification,
    Follow,
    GroupMessage,
)


def now_utc():
    return datetime.now(timezone.utc)


def upsert_user(email, username, password, **fields):
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(email=email, username=username, password=generate_password_hash(password, method="scrypt"))
        db.session.add(user)

    user.username = username
    user.password = generate_password_hash(password, method="scrypt")
    user.role = fields.pop("role", user.role or "user")
    user.profile_pic = fields.pop("profile_pic", user.profile_pic or "default.jpg")
    user.onboarding_done = fields.pop("onboarding_done", True)

    for key, value in fields.items():
        setattr(user, key, value)

    return user


def get_or_create_skill(owner, name, description):
    skill = Skill.query.filter_by(name=name, user_id=owner.id).first()
    if not skill:
        skill = Skill(name=name, user_id=owner.id)
        db.session.add(skill)

    skill.description = description
    skill.responsible_id = owner.id
    skill.approved = True
    skill.approval_status = "approved"
    return skill


def get_or_create_group(name, responsible, skill, description, max_members=16):
    group = Group.query.filter_by(name=name).first()
    if not group:
        group = Group(name=name, responsible_id=responsible.id, skill_id=skill.id)
        db.session.add(group)

    group.description = description
    group.responsible_id = responsible.id
    group.skill_id = skill.id
    group.max_members = max_members
    return group


def ensure_group_member(group, user):
    exists = GroupMember.query.filter_by(group_id=group.id, user_id=user.id).first()
    if not exists:
        db.session.add(GroupMember(group_id=group.id, user_id=user.id, joined_at=now_utc()))


def ensure_follow(follower, followed):
    if follower.id == followed.id:
        return
    exists = Follow.query.filter_by(follower_id=follower.id, followed_id=followed.id).first()
    if not exists:
        db.session.add(Follow(follower_id=follower.id, followed_id=followed.id))


def get_or_create_publication(author, title, content, category, days_ago=1, video_url=None, image=None):
    pub = Publication.query.filter_by(title=title, user_id=author.id).first()
    if not pub:
        pub = Publication(title=title, user_id=author.id)
        db.session.add(pub)

    pub.content = content
    pub.category = category
    pub.video_url = video_url
    pub.image = image
    pub.approved = True
    pub.approval_status = "approved"
    pub.timestamp = now_utc() - timedelta(days=days_ago)
    db.session.flush()
    attach_hashtags(pub, f"{title} {content}")
    return pub


def ensure_comment(pub, user, content, hours_ago):
    exists = Comment.query.filter_by(publication_id=pub.id, user_id=user.id, content=content).first()
    if not exists:
        db.session.add(
            Comment(
                publication_id=pub.id,
                user_id=user.id,
                content=content,
                timestamp=now_utc() - timedelta(hours=hours_ago),
            )
        )


def ensure_like(pub, user):
    exists = Like.query.filter_by(publication_id=pub.id, user_id=user.id).first()
    if not exists:
        db.session.add(Like(publication_id=pub.id, user_id=user.id))


def ensure_message(sender, receiver, content, hours_ago):
    exists = Message.query.filter_by(sender_id=sender.id, receiver_id=receiver.id, content=content).first()
    if not exists:
        db.session.add(
            Message(
                sender_id=sender.id,
                receiver_id=receiver.id,
                content=content,
                timestamp=now_utc() - timedelta(hours=hours_ago),
            )
        )


def ensure_group_message(group, user, content, hours_ago):
    exists = GroupMessage.query.filter_by(group_id=group.id, user_id=user.id, content=content).first()
    if not exists:
        db.session.add(
            GroupMessage(
                group_id=group.id,
                user_id=user.id,
                content=content,
                created_at=now_utc() - timedelta(hours=hours_ago),
            )
        )


def ensure_calendar(responsible, skill, group, description, days_from_now, location, max_participants):
    session_date = now_utc() + timedelta(days=days_from_now, hours=2)
    exists = Calendar.query.filter_by(responsible_id=responsible.id, skill_id=skill.id, description=description).first()
    if exists:
        exists.group_id = group.id if group else None
        exists.session_date = session_date
        exists.location = location
        exists.max_participants = max_participants
        return exists

    calendar = Calendar(
        responsible_id=responsible.id,
        skill_id=skill.id,
        group_id=group.id if group else None,
        session_date=session_date,
        description=description,
        location=location,
        max_participants=max_participants,
    )
    db.session.add(calendar)
    return calendar


def ensure_session_request(calendar, user, status="pending"):
    exists = SessionRequest.query.filter_by(calendar_id=calendar.id, user_id=user.id).first()
    if not exists:
        db.session.add(
            SessionRequest(
                calendar_id=calendar.id,
                user_id=user.id,
                status=status,
                requested_at=now_utc() - timedelta(hours=6),
            )
        )
    else:
        exists.status = status


def ensure_booking(requester, responsible, status, days_from_now, **rating_fields):
    exists = BookingSession.query.filter_by(
        requester_id=requester.id,
        responsible_id=responsible.id,
        status=status,
    ).first()
    if not exists:
        exists = BookingSession(requester_id=requester.id, responsible_id=responsible.id, status=status)
        db.session.add(exists)

    exists.scheduled_time = now_utc() + timedelta(days=days_from_now)
    for key, value in rating_fields.items():
        setattr(exists, key, value)


def ensure_notification(user, content, link, hours_ago, is_read=False):
    exists = Notification.query.filter_by(user_id=user.id, content=content).first()
    if not exists:
        db.session.add(
            Notification(
                user_id=user.id,
                content=content,
                link=link,
                is_read=is_read,
                timestamp=now_utc() - timedelta(hours=hours_ago),
            )
        )
    else:
        exists.link = link
        exists.is_read = is_read


def seed_data(reset=False):
    with app.app_context():
        if reset:
            print("Reset demandé: suppression puis recréation de la base.")
            db.drop_all()

        db.create_all()

        admin = upsert_user(
            "admin@edushare.com",
            "admin",
            "admin123",
            role="admin",
            status="Administrateur",
            bio="Administration et modération de la plateforme EduShare.",
            interests="Informatique & Technologie,Business & Entrepreneuriat",
            level="Avancé",
            objective="Les deux",
            preferred_format="Articles,Groupes,Sessions live",
        )

        users = [
            upsert_user(
                "sophie@edushare.com",
                "Sophie_Dev",
                "sophie123",
                bio="Développeuse fullstack. J'aide les débutants à passer de l'idée au prototype.",
                is_responsible=True,
                rating=4.8,
                availability_start="09:00",
                availability_end="17:00",
                status="Professionnel actif",
                interests="Informatique & Technologie,Business & Entrepreneuriat",
                level="Avancé",
                objective="Partager",
                preferred_format="Articles,Vidéos,Sessions live",
            ),
            upsert_user(
                "marc@edushare.com",
                "Marc_Maths",
                "marc123",
                bio="Formateur en mathématiques appliquées, patient avec les vrais blocages.",
                is_responsible=True,
                rating=4.9,
                availability_start="14:00",
                availability_end="20:00",
                status="Enseignant / Formateur",
                interests="Mathématiques & Sciences,Développement Personnel",
                level="Avancé",
                objective="Les deux",
                preferred_format="Articles,Sessions live",
            ),
            upsert_user(
                "elena@edushare.com",
                "Elena_Design",
                "elena123",
                bio="Designer UX/UI. Interfaces propres, accessibles, et utilisables avant tout.",
                is_responsible=True,
                rating=4.7,
                availability_start="10:00",
                availability_end="18:00",
                status="Freelance / Indépendant",
                interests="Art & Design,Informatique & Technologie",
                level="Intermédiaire",
                objective="Partager",
                preferred_format="Vidéos,Groupes,Sessions live",
            ),
            upsert_user(
                "amina@edushare.com",
                "Amina_Data",
                "amina123",
                bio="Data analyst. Je transforme les tableaux compliqués en décisions simples.",
                is_responsible=True,
                rating=4.6,
                availability_start="08:00",
                availability_end="16:00",
                status="Professionnel actif",
                interests="Informatique & Technologie,Mathématiques & Sciences,Business & Entrepreneuriat",
                level="Avancé",
                objective="Partager",
                preferred_format="Articles,Sessions live",
            ),
            upsert_user(
                "jean@edushare.com",
                "Jean_Etudiant",
                "jean123",
                bio="Étudiant en informatique. Je construis mon portfolio pas à pas.",
                is_responsible=False,
                rating=3.8,
                status="Étudiant",
                interests="Informatique & Technologie,Mathématiques & Sciences",
                level="Débutant",
                objective="Apprendre",
                preferred_format="Articles,Vidéos,Groupes",
            ),
            upsert_user(
                "marie@edushare.com",
                "Marie_Designer",
                "marie123",
                bio="En reconversion vers le design produit. Curieuse, appliquée, très visuelle.",
                is_responsible=False,
                rating=4.1,
                status="En reconversion professionnelle",
                interests="Art & Design,Développement Personnel",
                level="Débutant",
                objective="Apprendre",
                preferred_format="Vidéos,Groupes",
            ),
            upsert_user(
                "nora@edushare.com",
                "Nora_Business",
                "nora123",
                bio="Je prépare un projet entrepreneurial et je viens chercher des retours concrets.",
                is_responsible=False,
                rating=4.0,
                status="Freelance / Indépendant",
                interests="Business & Entrepreneuriat,Langues & Communication",
                level="Intermédiaire",
                objective="Les deux",
                preferred_format="Articles,Sessions live",
            ),
        ]
        db.session.commit()

        sophie, marc, elena, amina, jean, marie, nora = users

        skill_map = {
            sophie: [
                ("Flask", "Construire une application Flask claire avec routes, templates et base de données."),
                ("Python", "Bases solides, automatisation et bonnes pratiques de code."),
                ("Docker", "Préparer une application pour un déploiement propre."),
            ],
            marc: [
                ("Algèbre", "Comprendre les équations, matrices et méthodes de résolution."),
                ("Géométrie", "Raisonner visuellement avec des exemples concrets."),
            ],
            elena: [
                ("UI Design", "Créer des interfaces modernes, cohérentes et lisibles."),
                ("Figma", "Prototyper rapidement avec composants et variantes."),
            ],
            amina: [
                ("Data Analysis", "Nettoyer, analyser et raconter les données."),
                ("Excel avancé", "Tableaux, formules et tableaux de bord utiles."),
            ],
        }

        skills = {}
        for owner, owner_skills in skill_map.items():
            for name, description in owner_skills:
                skills[(owner.email, name)] = get_or_create_skill(owner, name, description)
        db.session.commit()

        groups = [
            get_or_create_group("Atelier Flask propre", sophie, skills[(sophie.email, "Flask")], "On construit une mini app web complète, étape par étape.", 18),
            get_or_create_group("Maths sans panique", marc, skills[(marc.email, "Algèbre")], "Un espace calme pour poser des questions et s'entraîner.", 20),
            get_or_create_group("Studio UI moderne", elena, skills[(elena.email, "UI Design")], "Critiques d'interface, composants, couleurs et expérience utilisateur.", 16),
            get_or_create_group("Data pour décider", amina, skills[(amina.email, "Data Analysis")], "De la donnée brute au tableau de bord lisible.", 14),
        ]
        db.session.commit()

        for group in groups:
            ensure_group_member(group, group.responsible)
            for learner in [jean, marie, nora]:
                ensure_group_member(group, learner)

        for follower, followed in [
            (jean, sophie), (jean, marc), (marie, elena), (marie, sophie),
            (nora, amina), (nora, elena), (sophie, elena), (elena, sophie),
        ]:
            ensure_follow(follower, followed)
        db.session.commit()

        publications = [
            get_or_create_publication(sophie, "Créer une route Flask propre", "Une bonne route Flask reste courte: elle valide les données, appelle la logique utile, puis renvoie une réponse claire. Exemple simple pour éviter les contrôleurs trop lourds. #Flask #Python #WebDev", "Informatique", 1),
            get_or_create_publication(sophie, "Checklist avant de publier un projet", "Avant de montrer ton projet: données de démo, erreurs lisibles, boutons cohérents, et parcours utilisateur testé du début à la fin. #Projet #UX #Developpement", "Informatique", 3),
            get_or_create_publication(marc, "Comprendre les matrices sans stress", "Une matrice est surtout une manière organisée de manipuler plusieurs valeurs. Commence par visualiser les lignes, colonnes et transformations. #Maths #Algebre #Etudes", "Mathématiques", 2),
            get_or_create_publication(marc, "Méthode simple pour réviser", "Travaille en cycles courts: notion, exemple, exercice, correction. Le progrès vient souvent de la correction, pas seulement de la lecture. #Apprentissage #Organisation", "Mathématiques", 5),
            get_or_create_publication(elena, "Un style moderne n'est pas juste un dégradé", "Moderniser une interface, c'est surtout clarifier les espacements, hiérarchiser les textes et réduire le bruit visuel. #UIDesign #UX #DesignSystem", "Art & Design", 1),
            get_or_create_publication(elena, "Trois détails qui rendent une page utilisable", "Contraste lisible, états de boutons visibles, et formulaires qui ne font pas perdre le contexte. Les petits détails changent toute l'expérience. #UX #Interface", "Art & Design", 4),
            get_or_create_publication(amina, "Nettoyer un dataset avant de l'analyser", "Supprime les doublons, uniformise les catégories, vérifie les dates, puis seulement après crée tes graphiques. #Data #Excel #Analyse", "Informatique", 2),
            get_or_create_publication(amina, "Un bon dashboard répond à une question", "Un tableau de bord doit aider à décider. S'il affiche tout, il n'explique rien. #Dashboard #Business #Data", "Business", 6),
            get_or_create_publication(jean, "Mon premier mini-projet Python", "J'ai enfin relié formulaire, base SQLite et affichage HTML. Ce n'est pas parfait, mais ça commence à ressembler à une vraie app. #Python #ProjetEtudiant", "Informatique", 7),
            get_or_create_publication(marie, "Mes notes sur les cartes UI", "Je remarque que les cartes marchent mieux quand elles ont un rôle précis: item, profil, message ou publication. Sinon la page devient vite lourde. #Design #UXUI", "Art & Design", 8),
            get_or_create_publication(nora, "Préparer un pitch en 5 slides", "Problème, solution, cible, preuve, prochaine étape. Cinq slides suffisent pour tester une idée sans noyer l'audience. #Business #Communication", "Business", 4),
            get_or_create_publication(nora, "Demander un feedback utile", "Au lieu de demander si c'est bien, demande: qu'est-ce qui bloque, qu'est-ce qui manque, quelle action feriez-vous ensuite ? #Feedback #Projet", "Développement Personnel", 9),
        ]
        db.session.commit()

        comment_templates = [
            (jean, "Merci, c'est clair et directement applicable."),
            (marie, "J'aime bien la manière dont tu expliques avec des exemples."),
            (nora, "Je vais tester ça sur mon projet cette semaine."),
            (sophie, "Bonne question, je peux détailler dans une prochaine publication."),
            (elena, "Le point sur la lisibilité est vraiment important."),
        ]

        for index, pub in enumerate(publications):
            for offset, (commenter, text) in enumerate(comment_templates[:3]):
                if commenter.id != pub.user_id:
                    ensure_comment(pub, commenter, text, hours_ago=(index + 1) * 3 + offset)
            for liker in users:
                if liker.id != pub.user_id and (liker.id + pub.id) % 2 == 0:
                    ensure_like(pub, liker)
        db.session.commit()

        ensure_message(jean, sophie, "Salut Sophie, ton post sur Flask m'aide beaucoup. Tu conseillerais quoi après les routes ?", 36)
        ensure_message(sophie, jean, "Passe ensuite aux templates et aux formulaires. Après ça, tu connectes la base.", 34)
        ensure_message(marie, elena, "Coucou Elena, tu peux regarder mon premier écran de profil ?", 20)
        ensure_message(elena, marie, "Oui, commence par réduire les couleurs et renforcer l'alignement.", 18)
        ensure_message(nora, amina, "J'ai un fichier Excel de ventes, je ne sais pas quel graphique choisir.", 16)
        ensure_message(amina, nora, "Commence par la question métier: évolution, comparaison ou répartition ?", 14)

        for group in groups:
            ensure_group_message(group, group.responsible, f"Bienvenue dans {group.name}. Posez vos questions ici.", 30)
            ensure_group_message(group, jean, "Merci, je vais suivre les exercices cette semaine.", 24)
            ensure_group_message(group, marie, "Est-ce qu'on peut partager nos essais pour avoir un retour ?", 18)
            ensure_group_message(group, group.responsible, "Oui, partagez vos essais et je répondrai avec des pistes concrètes.", 12)
        db.session.commit()

        calendars = [
            ensure_calendar(sophie, skills[(sophie.email, "Flask")], groups[0], "Atelier pratique: formulaires Flask sans rechargement inutile.", 2, "Google Meet", 12),
            ensure_calendar(marc, skills[(marc.email, "Algèbre")], groups[1], "Séance corrigée: matrices et systèmes linéaires.", 4, "Zoom", 18),
            ensure_calendar(elena, skills[(elena.email, "UI Design")], groups[2], "Critique UI: moderniser une page sans copier Facebook.", 5, "Discord EduShare", 14),
            ensure_calendar(amina, skills[(amina.email, "Data Analysis")], groups[3], "Nettoyage de données et mini dashboard décisionnel.", 7, "Google Meet", 10),
        ]
        db.session.commit()

        ensure_session_request(calendars[0], jean, "accepted")
        ensure_session_request(calendars[1], marie, "pending")
        ensure_session_request(calendars[2], marie, "accepted")
        ensure_session_request(calendars[3], nora, "pending")

        ensure_booking(jean, sophie, "accepted", 3)
        ensure_booking(marie, elena, "pending", 5)
        ensure_booking(jean, marc, "completed", -2, res_rating=5, res_comment="Explications très claires.", user_rating=5, user_comment="Participant sérieux.")

        ensure_notification(jean, "Votre session Flask a été acceptée.", "/manage_sessions", 3)
        ensure_notification(marie, "Elena_Design a répondu à votre message.", f"/conversation/{elena.id}", 7)
        ensure_notification(sophie, "Jean_Etudiant a rejoint votre atelier Flask.", "/manage_sessions", 9, True)
        ensure_notification(admin, "La base de démonstration EduShare est prête.", "/", 1)
        db.session.commit()

        print("Seed terminé sans suppression.")
        print(f"Utilisateurs: {User.query.count()}")
        print(f"Publications: {Publication.query.count()}")
        print(f"Compétences: {Skill.query.count()}")
        print(f"Groupes: {Group.query.count()}")
        print(f"Messages de groupe: {GroupMessage.query.count()}")
        print("\nComptes de démonstration:")
        print("admin@edushare.com / admin123")
        for user in users:
            print(f"{user.email} / {user.email.split('@')[0]}123")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Remplir la base EduShare avec des données de démonstration.")
    parser.add_argument("--reset", action="store_true", help="Supprime toutes les tables avant de remplir la base.")
    args = parser.parse_args()
    seed_data(reset=args.reset)
