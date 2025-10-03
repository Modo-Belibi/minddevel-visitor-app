# MINDDEVEL_NOUVEAU/create_admin.py

from app import create_app, db
from app.models import User

# On crée une instance de l'application pour avoir le contexte
app = create_app()

# On utilise le contexte de l'application pour pouvoir interagir avec la base de données
with app.app_context():
    
    # --- CORRECTION APPLIQUÉE ICI ---
    # Étape 1 : On crée TOUTES les tables (user, visit) si elles n'existent pas.
    # C'est la ligne la plus importante qui manquait ou était mal placée.
    print("Création des tables de la base de données...")
    db.create_all()
    print("Tables créées avec succès.")

    # Étape 2 : Maintenant que la table 'user' existe, on peut vérifier si l'admin est présent.
    admin_username = 'admin'
    admin_password = 'password' # Mettez ici le mot de passe que vous souhaitez pour l'admin

    print(f"Vérification de l'existence de l'utilisateur '{admin_username}'...")
    if User.query.filter_by(username=admin_username).first():
        print(f"L'utilisateur '{admin_username}' existe déjà. Aucune action nécessaire.")
    else:
        # Si l'admin n'existe pas, on le crée.
        print(f"L'utilisateur '{admin_username}' n'existe pas. Création en cours...")
        admin_user = User(username=admin_username)
        admin_user.set_password(admin_password)
        db.session.add(admin_user)
        db.session.commit()
        print(f"Utilisateur '{admin_username}' créé avec succès avec le mot de passe '{admin_password}'.")

print("Le script de configuration de la base de données est terminé.")
