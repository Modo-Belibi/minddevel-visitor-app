# init_db.py

import os
from app import create_app, db
from app.models import User, Badge, Department, Log # Assurez-vous que Log est bien importé

# --- Configuration ---
# Les données à insérer si les tables sont vides
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "password"
BADGES_TO_ADD = [
    # Plage pour Invité (25 badges)
    *[Badge(number=f'INV{i:03}', type='Invité', status='disponible') for i in range(1, 26)],
    # Plage pour Visiteur (25 badges)
    *[Badge(number=f'VIS{i:03}', type='Visiteur', status='disponible') for i in range(26, 51)],
    # Plage pour Employé hors service (15 badges)
    *[Badge(number=f'EMP{i:03}', type='Employé hors service', status='disponible') for i in range(51, 66)],
]

# --- Script principal ---
def initialize_database():
    """
    Crée les tables si elles n'existent pas et ajoute les données initiales
    (admin, badges) si nécessaire.
    """
    print("--- Début du script d'initialisation de la base de données ---")
    
    app = create_app()
    with app.app_context():
        print("1. Contexte de l'application chargé.")
        
        # Cette commande est "intelligente". Elle ne crée que les tables manquantes.
        # Elle ne supprimera pas vos tables existantes (user, visit, etc.)
        db.create_all()
        print("2. Commande db.create_all() exécutée. La table 'log' a été créée si elle n'existait pas.")

        # Vérifier et créer l'utilisateur admin si nécessaire
        if not User.query.filter_by(username=ADMIN_USERNAME).first():
            print(f"3. L'utilisateur '{ADMIN_USERNAME}' n'existe pas. Création...")
            admin_user = User(username=ADMIN_USERNAME, role='Administrateur')
            admin_user.set_password(ADMIN_PASSWORD)
            db.session.add(admin_user)
            print("-> Utilisateur admin créé.")
        else:
            print(f"3. L'utilisateur '{ADMIN_USERNAME}' existe déjà. Aucune action n'est nécessaire.")

        # Vérifier et ajouter les badges si nécessaire
        if not Badge.query.first():
            print("4. La table 'badge' est vide. Ajout des badges de test...")
            db.session.bulk_save_objects(BADGES_TO_ADD)
            print(f"-> {len(BADGES_TO_ADD)} badges ajoutés.")
        else:
            print("4. La table 'badge' contient déjà des données. Aucune action n'est nécessaire.")
        
        # Sauvegarder toutes les modifications
        db.session.commit()
        print("5. Modifications sauvegardées dans la base de données (commit).")

    print("--- Script d'initialisation terminé avec succès ! ---")

if __name__ == '__main__':
    initialize_database()
