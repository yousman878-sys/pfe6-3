from app import app
from models import db, User, Publication, Skill, Group, Message, Comment, Like, GroupMember

def check_data():
    with app.app_context():
        print('='*70)
        print('📊 VÉRIFICATION COMPLÈTE BASE DE DONNÉES')
        print('='*70)
        
        # Users
        users = User.query.all()
        print(f'\n✅ UTILISATEURS: {len(users)} créés')
        for u in users:
            role = '(ADMIN)' if u.role == 'admin' else '(RESPONSABLE ⭐)' if u.is_responsible else '(USER)'
            print(f'   • {u.username} {role} | Email: {u.email}')
        
        # Publications
        pubs = Publication.query.all()
        print(f'\n✅ PUBLICATIONS: {len(pubs)} créées')
        for p in pubs:
            print(f'   • "{p.title}" par {p.author.username}')
        
        # Comments
        comments = Comment.query.all()
        print(f'\n✅ COMMENTAIRES: {len(comments)} créés')
        
        # Likes
        likes = Like.query.all()
        print(f'\n✅ LIKES: {len(likes)} distribués')
        
        # Groups
        groups = Group.query.all()
        print(f'\n✅ GROUPES: {len(groups)} créés')
        for g in groups:
            members = GroupMember.query.filter_by(group_id=g.id).count()
            print(f'   • {g.name} (Responsable: {g.responsible.username}, {members} membres)')
        
        # Messages
        msgs = Message.query.all()
        print(f'\n✅ MESSAGES PRIVÉS: {len(msgs)} échangés')
        
        # Skills
        skills = Skill.query.all()
        print(f'\n✅ COMPÉTENCES: {len(skills)} créées')
        
        # Summary
        print('\n' + '='*70)
        if len(users) > 1 and len(pubs) > 0 and len(msgs) > 0:
            print('✅ ✅ ✅ BASE DE DONNÉES COMPLÈTE ET REMPLIE! ✅ ✅ ✅')
        else:
            print('❌ Données manquantes')
        print('='*70)

if __name__ == '__main__':
    check_data()
