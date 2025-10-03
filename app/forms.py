# app/forms.py

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, ValidationError
from .models import User, Visit, Department

class LoginForm(FlaskForm):
    username = StringField("Nom d'utilisateur", validators=[DataRequired()])
    password = PasswordField("Mot de passe", validators=[DataRequired()])
    remember_me = BooleanField("Se souvenir de moi")
    submit = SubmitField("Connexion")

class VisitForm(FlaskForm):
    first_name = StringField("Prénom", validators=[DataRequired()])
    last_name = StringField("Nom", validators=[DataRequired()])
    phone = StringField("Téléphone", validators=[DataRequired()])
    id_card_number = StringField("Numéro pièce d'identité", validators=[DataRequired()])
    visitor_type = SelectField("Type d'invité", validators=[DataRequired()])
    badge_number = StringField("Numéro de badge", render_kw={'readonly': True})
    department = SelectField("Service ou département rencontré", validators=[DataRequired()])
    reason = TextAreaField("Motif de la visite", validators=[DataRequired(), Length(max=200)])
    submit = SubmitField("Enregistrer la Visite")

    def validate_phone(self, phone):
        if Visit.query.filter_by(phone=phone.data, status='Entré').first():
            raise ValidationError("Ce numéro de téléphone est déjà utilisé par un visiteur présent.")

    def validate_id_card_number(self, id_card_number):
        if Visit.query.filter_by(id_card_number=id_card_number.data, status='Entré').first():
            raise ValidationError("Ce numéro de pièce d'identité est déjà utilisé par un visiteur présent.")

class UserForm(FlaskForm):
    username = StringField("Nom d'utilisateur", validators=[DataRequired(), Length(min=4, max=25)])
    password = PasswordField("Mot de passe", validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField("Confirmer le mot de passe", validators=[DataRequired(), EqualTo('password', message="Les mots de passe doivent correspondre.")])
    role = SelectField('Rôle', choices=[('Agent', 'Agent'), ('Administrateur', 'Administrateur')], validators=[DataRequired()])
    submit = SubmitField("Ajouter l'Utilisateur")

    def validate_username(self, username):
        if User.query.filter_by(username=username.data).first():
            raise ValidationError("Ce nom d'utilisateur est déjà pris. Veuillez en choisir un autre.")

class UpdateUserForm(FlaskForm):
    username = StringField("Nom d'utilisateur", validators=[DataRequired(), Length(min=4, max=25)])
    password = PasswordField("Nouveau mot de passe (laisser vide pour ne pas changer)")
    role = SelectField('Rôle', choices=[('Agent', 'Agent'), ('Administrateur', 'Administrateur')], validators=[DataRequired()])
    submit = SubmitField("Mettre à jour l'Utilisateur")

    def __init__(self, original_username, *args, **kwargs):
        super(UpdateUserForm, self).__init__(*args, **kwargs)
        self.original_username = original_username

    def validate_username(self, username):
        if username.data != self.original_username:
            if User.query.filter_by(username=username.data).first():
                raise ValidationError('Ce nom d\'utilisateur est déjà pris.')

class DepartmentForm(FlaskForm):
    name = StringField('Nom du service', validators=[DataRequired()])
    submit = SubmitField('Ajouter')

    def validate_name(self, name):
        if Department.query.filter_by(name=name.data).first():
            raise ValidationError('Ce nom de service est déjà utilisé. Veuillez en choisir un autre.')

class UpdateDepartmentForm(FlaskForm):
    name = StringField('Nouveau nom du service', validators=[DataRequired()])
    submit = SubmitField('Mettre à jour')

    def __init__(self, original_name, *args, **kwargs):
        super(UpdateDepartmentForm, self).__init__(*args, **kwargs)
        self.original_name = original_name

    def validate_name(self, name):
        if name.data != self.original_name:
            if Department.query.filter_by(name=name.data).first():
                raise ValidationError('Ce nom de service est déjà pris.')

# --- NOUVEAU FORMULAIRE POUR LE PROFIL UTILISATEUR ---
class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Mot de passe actuel', validators=[DataRequired()])
    new_password = PasswordField('Nouveau mot de passe', validators=[DataRequired(), Length(min=6)])
    new_password2 = PasswordField(
        'Confirmer le nouveau mot de passe', 
        validators=[DataRequired(), EqualTo('new_password', message='Les nouveaux mots de passe doivent correspondre.')]
    )
    submit = SubmitField('Changer le mot de passe')
