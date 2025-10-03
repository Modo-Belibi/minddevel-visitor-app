# app/__init__.py

import json
import os
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session, Response
from flask_login import LoginManager, login_required, current_user, login_user, logout_user
from flask_wtf.csrf import CSRFProtect, generate_csrf
from sqlalchemy import func, extract
from datetime import datetime, timedelta, time
from weasyprint import HTML

# --- Importations depuis les modules locaux de l'application ---
from .models import db, User, Visit, Badge, Department, Log
from .forms import (
    LoginForm, VisitForm, UserForm, UpdateUserForm, 
    DepartmentForm, UpdateDepartmentForm, ChangePasswordForm
)

# --- Initialisation des extensions Flask ---
login_manager = LoginManager()
csrf = CSRFProtect()

# --- Logique de traduction ---
def load_translations(lang_code):
    base_dir = os.path.dirname(__file__)
    file_path = os.path.join(base_dir, 'translations', f'{lang_code}.json')
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except Exception as e:
        print(f"AVERTISSEMENT: Impossible de charger le fichier de traduction '{file_path}': {e}")
        return {}

# --- Fonction d'aide pour le journal ---
def add_log(action):
    try:
        log_entry = Log(
            user_id=current_user.id,
            username=current_user.username,
            action=action
        )
        db.session.add(log_entry)
        db.session.commit()
    except Exception as e:
        print(f"ERREUR lors de l'enregistrement du log: {e}")
        db.session.rollback()

# --- Fonction de création de l'application (Factory Pattern) ---
def create_app():
    app = Flask(__name__)
    
    # --- Configuration ---
    app.config['SECRET_KEY'] = 'une-cle-secrete-tres-difficile-a-deviner'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:GerardetLydie98@localhost/minddevel_db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['POSTS_PER_PAGE'] = 15
    app.config['MAX_VISIT_DURATION_HOURS'] = 8
    
    # --- Initialisations ---
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    # --- Configuration de Flask-Login ---
    login_manager.login_view = 'login'
    login_manager.login_message = "Veuillez vous connecter pour accéder à cette page."
    login_manager.login_message_category = "error"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # --- Context Processor pour la traduction (LOGIQUE SIMPLIFIÉE ET CORRIGÉE) ---
    @app.context_processor
    def inject_translator():
        # 1. On récupère la langue de la session, avec 'fr' comme valeur par défaut.
        lang = session.get('language', 'fr')
        
        # 2. On charge le dictionnaire de traduction approprié.
        translations = {}
        if lang == 'en':
            # Si l'utilisateur veut de l'anglais, on charge le dictionnaire qui traduit les clés françaises en anglais.
            translations = load_translations('fr') # Charger fr.json
        else: # lang == 'fr'
            # Si l'utilisateur veut du français, on charge le dictionnaire qui traduit les clés anglaises en français.
            translations = load_translations('en') # Charger en.json

        # La fonction gettext cherche une clé dans le dictionnaire chargé.
        # Si elle ne trouve pas, elle renvoie la clé elle-même (comportement par défaut).
        def gettext(key):
            return translations.get(key, key)
            
        return dict(_=gettext, current_language=lang)

    # --- Définition de TOUTES les routes de l'application ---
    
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('index'))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(username=form.username.data).first()
            if user and user.check_password(form.password.data):
                login_user(user, remember=form.remember_me.data)
                add_log(f"Connexion réussie.")
                next_page = request.args.get('next')
                flash("Connexion réussie !", "success")
                return redirect(next_page or url_for('index'))
            else:
                flash("Nom d'utilisateur ou mot de passe invalide", 'error')
        return render_template('login.html', form=form)

    @app.route('/')
    @login_required
    def index():
        page = request.args.get('page', 1, type=int)
        search_query = request.args.get('search', '')
        query = Visit.query.filter_by(status='Entré')
        if search_query:
            query = query.filter((Visit.first_name.ilike(f'%{search_query}%')) | (Visit.last_name.ilike(f'%{search_query}%')))
        
        pagination = query.order_by(Visit.entry_time.desc()).paginate(
            page=page, per_page=app.config['POSTS_PER_PAGE'], error_out=False
        )
        visits = pagination.items

        now = datetime.utcnow()
        max_duration = timedelta(hours=app.config['MAX_VISIT_DURATION_HOURS'])
        for visit in visits:
            duration = now - visit.entry_time
            if duration > max_duration:
                visit.is_overdue = True
            else:
                visit.is_overdue = False

        try:
            badge_counts = {
                'Invité': Badge.query.filter_by(type='Invité', status='disponible').count(),
                'Visiteur': Badge.query.filter_by(type='Visiteur', status='disponible').count(),
                'Employé hors service': Badge.query.filter_by(type='Employé hors service', status='disponible').count()
            }
            total_badges = { 'Invité': 25, 'Visiteur': 25, 'Employé hors service': 15 }
        except Exception as e:
            print(f"AVERTISSEMENT: Erreur lors du comptage des badges: {e}.")
            badge_counts = {'Invité': 0, 'Visiteur': 0, 'Employé hors service': 0}
            total_badges = {'Invité': 25, 'Visiteur': 25, 'Employé hors service': 15}
            
        return render_template('index.html', visits=visits, badge_counts=badge_counts, total_badges=total_badges, pagination=pagination, csrf_token=generate_csrf())

    @app.route('/add_visitor', methods=['GET', 'POST'])
    @login_required
    def add_visitor():
        form = VisitForm()
        form.department.choices = [('', '--- Sélectionnez un service ---')] + [(d.name, d.name) for d in Department.query.order_by('name').all()]
        visitor_types = db.session.query(Badge.type).distinct().order_by(Badge.type).all()
        form.visitor_type.choices = [('', '--- Sélectionnez un type ---')] + [(t[0], t[0]) for t in visitor_types]
        
        if form.validate_on_submit():
            visitor_type = form.visitor_type.data
            badge = Badge.query.filter_by(type=visitor_type, status='disponible').first()
            if not badge:
                return jsonify({'success': False, 'errors': {'visitor_type': ['Aucun badge disponible pour ce type.']}}), 400
            
            new_visit = Visit(
                first_name=form.first_name.data, last_name=form.last_name.data, 
                phone=form.phone.data, id_card_number=form.id_card_number.data, 
                visitor_type=visitor_type, department=form.department.data, 
                reason=form.reason.data, badge_number=badge.number
            )
            badge.status = 'utilisé'
            db.session.add(new_visit)
            db.session.commit()
            add_log(f"A ajouté la visite pour '{new_visit.first_name} {new_visit.last_name}'.")
            
            flash('Visite ajoutée avec succès !', 'success')
            return jsonify({'success': True, 'redirect_url': url_for('index')})
        
        if request.method == 'POST':
            return jsonify({'success': False, 'errors': form.errors}), 400

        return render_template('add_visitor.html', form=form, title="Ajouter une Visite")

    @app.route('/history')
    @login_required
    def history():
        page = request.args.get('page', 1, type=int)
        search_query = request.args.get('search_query', '')
        start_date_str = request.args.get('start_date', '')
        end_date_str = request.args.get('end_date', '')

        query = Visit.query.filter_by(status='Sorti')

        if search_query:
            search_term = f"%{search_query}%"
            query = query.filter(
                (Visit.first_name.ilike(search_term)) |
                (Visit.last_name.ilike(search_term)) |
                (Visit.phone.ilike(search_term)) |
                (Visit.badge_number.ilike(search_term))
            )
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
                query = query.filter(Visit.entry_time >= start_date)
            except ValueError:
                flash("Format de date de début invalide. Utilisez AAAA-MM-JJ.", "error")
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d') + timedelta(days=1)
                query = query.filter(Visit.entry_time < end_date)
            except ValueError:
                flash("Format de date de fin invalide. Utilisez AAAA-MM-JJ.", "error")

        pagination = query.order_by(Visit.exit_time.desc()).paginate(
            page=page, per_page=app.config['POSTS_PER_PAGE'], error_out=False
        )
        visits = pagination.items
        
        return render_template('history.html', title="Historique des visites", visits=visits, pagination=pagination)

    @app.route('/statistics')
    @login_required
    def statistics():
        most_visited_query = db.session.query(Visit.department, func.count(Visit.id).label('visit_count')).group_by(Visit.department).order_by(func.count(Visit.id).desc()).first()
        most_visited_dept = most_visited_query[0] if most_visited_query else "N/A"
        most_visited_count = most_visited_query[1] if most_visited_query else 0
        visits_by_type_query = db.session.query(Visit.visitor_type, func.count(Visit.id)).group_by(Visit.visitor_type).all()
        type_labels = [item[0] for item in visits_by_type_query]
        type_data = [item[1] for item in visits_by_type_query]
        visits_by_hour_query = db.session.query(extract('hour', Visit.entry_time).label('hour'), func.count(Visit.id)).group_by('hour').order_by('hour').all()
        hourly_labels = [f"{int(h or 0):02d}h" for h, count in visits_by_hour_query]
        hourly_data = [count for h, count in visits_by_hour_query]
        seven_days_ago = datetime.utcnow().date() - timedelta(days=6)
        visits_last_7_days_query = db.session.query(func.date(Visit.entry_time).label('day'), func.count(Visit.id)).filter(func.date(Visit.entry_time) >= seven_days_ago).group_by('day').order_by('day').all()
        visits_dict = {d.strftime('%Y-%m-%d'): count for d, count in visits_last_7_days_query}
        daily_labels = []
        daily_data = []
        for i in range(7):
            day = seven_days_ago + timedelta(days=i)
            daily_labels.append(day.strftime('%d/%m'))
            daily_data.append(visits_dict.get(day.strftime('%Y-%m-%d'), 0))
        
        # Note: La traduction dans les routes spécifiques n'est plus nécessaire
        # car le context_processor s'en charge globalement.
        # On peut appeler _() directement dans le template.
        
        return render_template(
            'statistics.html', title="Statistiques", most_visited_dept=most_visited_dept,
            most_visited_count=most_visited_count, type_labels=type_labels, type_data=type_data,
            daily_labels=daily_labels, daily_data=daily_data, hourly_labels=hourly_labels,
            hourly_data=hourly_data
        )

    # --- ROUTES D'ADMINISTRATION ---
    @app.route('/users', methods=['GET', 'POST'])
    @login_required
    def users():
        if not current_user.is_admin():
            flash("Accès non autorisé. Seuls les administrateurs peuvent gérer les utilisateurs.", "error")
            return redirect(url_for('index'))
        form = UserForm()
        if form.validate_on_submit():
            new_user = User(username=form.username.data, role=form.role.data)
            new_user.set_password(form.password.data)
            db.session.add(new_user)
            db.session.commit()
            add_log(f"A créé le nouvel utilisateur '{new_user.username}' avec le rôle '{new_user.role}'.")
            flash("Nouvel utilisateur ajouté avec succès !", "success")
            return redirect(url_for('users'))
        all_users = User.query.all()
        update_forms_tokens = {}
        for user in all_users:
            update_form = UpdateUserForm(prefix=f'form-{user.id}', original_username=user.username)
            update_forms_tokens[user.id] = update_form.csrf_token.current_token
        return render_template(
            'users.html', title="Gérer les Utilisateurs", form=form, 
            users=all_users, update_forms_tokens=update_forms_tokens
        )

    @app.route('/user/edit/<int:user_id>', methods=['POST'])
    @login_required
    def edit_user(user_id):
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        user_to_edit = User.query.get_or_404(user_id)
        form = UpdateUserForm(prefix=f'form-{user_id}', original_username=user_to_edit.username)
        if form.validate_on_submit():
            add_log(f"A modifié l'utilisateur '{user_to_edit.username}' (ID: {user_id}).")
            user_to_edit.username = form.username.data
            user_to_edit.role = form.role.data
            if form.password.data:
                user_to_edit.set_password(form.password.data)
            db.session.commit()
            flash(f"L'utilisateur '{user_to_edit.username}' a été mis à jour avec succès.", "success")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    flash(f"Erreur pour le champ {field}: {error}", 'error')
        return redirect(url_for('users'))

    @app.route('/user/delete/<int:user_id>', methods=['POST'])
    @login_required
    def delete_user(user_id):
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        if user_id == current_user.id:
            flash("Vous ne pouvez pas supprimer votre propre compte.", "error")
            return redirect(url_for('users'))
        user_to_delete = User.query.get_or_404(user_id)
        add_log(f"A supprimé l'utilisateur '{user_to_delete.username}' (ID: {user_id}).")
        db.session.delete(user_to_delete)
        db.session.commit()
        flash("Utilisateur supprimé avec succès.", "success")
        return redirect(url_for('users'))

    @app.route('/manage_departments', methods=['GET', 'POST'])
    @login_required
    def manage_departments():
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        form = DepartmentForm()
        if form.validate_on_submit():
            new_dept = Department(name=form.name.data)
            db.session.add(new_dept)
            db.session.commit()
            add_log(f"A ajouté le service '{new_dept.name}'.")
            flash("Nouveau service ajouté avec succès !", "success")
            return redirect(url_for('manage_departments'))
        departments = Department.query.order_by('name').all()
        update_forms_tokens = {}
        for dept in departments:
            update_form = UpdateDepartmentForm(prefix=f'form-{dept.id}', original_name=dept.name)
            update_forms_tokens[dept.id] = update_form.csrf_token.current_token
        return render_template(
            'manage_departments.html', title="Gérer les Services", form=form, 
            departments=departments, update_forms_tokens=update_forms_tokens
        )

    @app.route('/edit_department/<int:department_id>', methods=['POST'])
    @login_required
    def edit_department(department_id):
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        dept = Department.query.get_or_404(department_id)
        form = UpdateDepartmentForm(prefix=f'form-{department_id}', original_name=dept.name)
        if form.validate_on_submit():
            add_log(f"A modifié le service '{dept.name}' en '{form.name.data}'.")
            dept.name = form.name.data
            db.session.commit()
            flash("Le nom du service a été mis à jour.", "success")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    flash(error, 'error')
        return redirect(url_for('manage_departments'))

    @app.route('/department/delete/<int:department_id>', methods=['POST'])
    @login_required
    def delete_department(department_id):
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        dept_to_delete = Department.query.get_or_404(department_id)
        add_log(f"A supprimé le service '{dept_to_delete.name}'.")
        db.session.delete(dept_to_delete)
        db.session.commit()
        flash("Service supprimé avec succès.", "success")
        return redirect(url_for('manage_departments'))

    @app.route('/logs')
    @login_required
    def logs():
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        
        page = request.args.get('page', 1, type=int)
        search_query = request.args.get('search_query', '')

        query = Log.query

        if search_query:
            search_term = f"%{search_query}%"
            query = query.filter(
                (Log.username.ilike(search_term)) |
                (Log.action.ilike(search_term))
            )

        pagination = query.order_by(Log.timestamp.desc()).paginate(
            page=page, per_page=app.config['POSTS_PER_PAGE'], error_out=False
        )
        log_entries = pagination.items

        return render_template('logs.html', title="Journal d'Audit", logs=log_entries, pagination=pagination)

    @app.route('/manage_badges')
    @login_required
    def manage_badges():
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        
        all_badges = Badge.query.order_by('number').all()
        
        for badge in all_badges:
            if badge.status == 'utilisé':
                badge.active_visit = Visit.query.filter_by(
                    badge_number=badge.number, 
                    status='Entré'
                ).first()
            else:
                badge.active_visit = None

        return render_template('manage_badges.html', title="Gestion des Badges", badges=all_badges, csrf_token=generate_csrf())

    @app.route('/badge/release/<int:badge_id>', methods=['POST'])
    @login_required
    def release_badge(badge_id):
        if not current_user.is_admin():
            flash("Accès non autorisé.", "error")
            return redirect(url_for('index'))
        
        badge_to_release = Badge.query.get_or_404(badge_id)
        
        active_visit = Visit.query.filter_by(
            badge_number=badge_to_release.number,
            status='Entré'
        ).first()

        if active_visit:
            active_visit.status = 'Sorti'
            active_visit.exit_time = datetime.utcnow()
            add_log(f"A forcé la sortie pour '{active_visit.first_name} {active_visit.last_name}' via la gestion des badges.")

        badge_to_release.status = 'disponible'
        db.session.commit()
        add_log(f"A libéré manuellement le badge '{badge_to_release.number}'.")
        flash(f"Le badge {badge_to_release.number} a été libéré et est maintenant disponible.", "success")
        return redirect(url_for('manage_badges'))

    @app.route('/get_next_badge_number')
    @login_required
    def get_next_badge_number():
        visitor_type = request.args.get('visitor_type')
        if not visitor_type:
            return jsonify({'error': 'Type de visiteur manquant'}), 400
        
        badge = Badge.query.filter_by(type=visitor_type, status='disponible').order_by(Badge.number).first()
        
        if badge:
            return jsonify({'badge_number': badge.number})
        else:
            return jsonify({'error': 'Aucun badge disponible pour ce type.'}), 404

    @app.route('/language/<language>')
    def set_language(language=None):
        # On s'assure que la langue est soit 'en', soit 'fr'
        if language in ['en', 'fr']:
            session['language'] = language
        return redirect(request.referrer or url_for('index'))

    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        form = ChangePasswordForm()
        if form.validate_on_submit():
            if current_user.check_password(form.current_password.data):
                current_user.set_password(form.new_password.data)
                db.session.commit()
                add_log("A changé son propre mot de passe.")
                flash('Votre mot de passe a été mis à jour avec succès !', 'success')
                return redirect(url_for('profile'))
            else:
                flash('Le mot de passe actuel est incorrect.', 'error')
        return render_template('profile.html', title="Mon Profil", form=form)

    @app.route('/logout')
    @login_required
    def logout():
        add_log("Déconnexion.")
        logout_user()
        flash("Vous avez été déconnecté avec succès.", "success")
        return redirect(url_for('login'))

    @app.route('/visit/<int:visit_id>/checkout', methods=['POST'])
    @login_required
    def checkout_visitor(visit_id):
        try:
            visit = Visit.query.get_or_404(visit_id)
            if visit.status == 'Entré':
                visit.status = 'Sorti'
                visit.exit_time = datetime.utcnow()
                
                badge = Badge.query.filter_by(number=visit.badge_number).first()
                if badge:
                    badge.status = 'disponible'
                
                db.session.commit()
                add_log(f"A enregistré la sortie pour '{visit.first_name} {visit.last_name}'.")
                
                message = f"Sortie enregistrée pour {visit.first_name} {visit.last_name}."
                flash(message, "success")
                return jsonify({'success': True, 'message': message})
            else:
                message = 'Ce visiteur est déjà marqué comme sorti.'
                return jsonify({'success': False, 'message': message}), 400
        except Exception as e:
            db.session.rollback()
            print(f"ERREUR lors de la sortie du visiteur (ID: {visit_id}): {e}")
            return jsonify({'success': False, 'message': 'Une erreur interne est survenue. Veuillez contacter l\'administrateur.'}), 500

    @app.route('/export/pdf')
    @login_required
    def export_pdf():
        visits = Visit.query.order_by(Visit.entry_time.desc()).all()
        generation_time_str = datetime.now().strftime('%d/%m/%Y à %H:%M:%S')
        rendered_html = render_template(
            'pdf_template.html', 
            visits=visits, 
            generation_time=generation_time_str
        )
        pdf = HTML(string=rendered_html).write_pdf()
        add_log("A exporté l'historique des visites en PDF.")
        return Response(
            pdf,
            mimetype='application/pdf',
            headers={'Content-Disposition': 'attachment;filename=historique_visites.pdf'}
        )

    @app.route('/api/overdue_visits')
    @login_required
    def overdue_visits():
        cutoff_time = time(15, 30)
        now = datetime.utcnow()

        if now.time() < cutoff_time:
            return jsonify({'overdue_visitors': []})

        today_start = datetime.combine(now.date(), time.min)
        
        overdue_visitors = Visit.query.filter(
            Visit.status == 'Entré',
            Visit.entry_time >= today_start
        ).all()

        visitors_list = [
            f"{v.first_name} {v.last_name}" for v in overdue_visitors
        ]

        return jsonify({'overdue_visitors': visitors_list})

    # --- NOUVELLES ROUTES POUR LES VISITEURS EN ATTENTE ---

    @app.route('/pending_visits')
    @login_required
    def pending_visits():
        """Affiche la page des visiteurs en attente."""
        return render_template('pending_visits.html', title="Visiteurs en Attente", csrf_token=generate_csrf())

    @app.route('/api/pending_visits_data')
    @login_required
    def pending_visits_data():
        """Fournit les données des visiteurs en attente au format JSON."""
        pending = Visit.query.filter_by(
            status='Entré',
            prise_en_charge_status='en_attente'
        ).order_by(Visit.entry_time.asc()).all()
        
        pending_list = [
            {
                'id': v.id,
                'full_name': f"{v.first_name} {v.last_name}",
                'department': v.department,
                'entry_time': v.entry_time.strftime('%H:%M:%S')
            } for v in pending
        ]
        return jsonify(pending_visits=pending_list)

    @app.route('/visit/<int:visit_id>/take_charge', methods=['POST'])
    @login_required
    def take_charge_visitor(visit_id):
        """Marque un visiteur comme étant pris en charge."""
        visit = Visit.query.get_or_404(visit_id)
        if visit.status == 'Entré' and visit.prise_en_charge_status == 'en_attente':
            visit.prise_en_charge_status = 'pris_en_charge'
            db.session.commit()
            add_log(f"A pris en charge le visiteur '{visit.first_name} {visit.last_name}'.")
            return jsonify({'success': True, 'message': 'Visiteur pris en charge.'})
        else:
            return jsonify({'success': False, 'message': 'Le statut du visiteur ne permet pas cette action.'}), 400

    return app
