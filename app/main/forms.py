from flask_wtf import FlaskForm
from wtforms import HiddenField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional


class LoginForm(FlaskForm):
    username = StringField("Benutzername", validators=[DataRequired()])
    password = PasswordField("Passwort", validators=[DataRequired()])
    submit = SubmitField("Anmelden")


class PhaseSelectionForm(FlaskForm):
    phase = SelectField("Aktuelle Phase", validators=[DataRequired()], choices=[])
    submit = SubmitField("Phase übernehmen")


class CreateNextYearForm(FlaskForm):
    submit = SubmitField("Tage für kommendes Jahr anlegen")


class UserCreateForm(FlaskForm):
    username = StringField("Benutzername", validators=[Optional(), Length(min=2, max=80)])
    first_name = StringField("Vorname", validators=[DataRequired(), Length(max=120)])
    last_name = StringField("Nachname", validators=[DataRequired(), Length(max=120)])
    email = StringField("E-Mail", validators=[Optional(), Email(), Length(max=255)])
    mobile_number = StringField("Handynummer", validators=[Optional(), Length(max=32)])
    password = PasswordField("Passwort", validators=[DataRequired(), Length(min=6)])
    role_id = SelectField("Rolle", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Benutzer anlegen")


class UserEditForm(FlaskForm):
    username = StringField("Benutzername", validators=[DataRequired(), Length(min=3, max=80)])
    first_name = StringField("Vorname", validators=[DataRequired(), Length(max=120)])
    last_name = StringField("Nachname", validators=[DataRequired(), Length(max=120)])
    email = StringField("E-Mail", validators=[Optional(), Email(), Length(max=255)])
    mobile_number = StringField("Handynummer", validators=[Optional(), Length(max=32)])
    password = PasswordField("Neues Passwort", validators=[Optional(), Length(min=6)])
    role_id = SelectField("Rolle", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Änderungen speichern")


class UserDeleteForm(FlaskForm):
    user_id = HiddenField(validators=[DataRequired()])
    submit = SubmitField("Löschen")


class AssignDayForm(FlaskForm):
    day_id = HiddenField(validators=[DataRequired()])
    user_id = SelectField("Benutzer", coerce=int, validators=[DataRequired()], choices=[])
    submit = SubmitField("Speichern")


class UnassignDayForm(FlaskForm):
    day_id = HiddenField(validators=[DataRequired()])
    submit = SubmitField("Zuweisung entfernen")
