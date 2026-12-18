from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length


class LoginForm(FlaskForm):
    email = StringField(
        "E-mail",
        validators=[DataRequired(), Email(), Length(max=254)],
    )
    password = PasswordField("Senha", validators=[DataRequired()])
    submit = SubmitField("Entrar")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "Senha atual",
        validators=[DataRequired()],
    )
    new_password = PasswordField(
        "Nova senha",
        validators=[
            DataRequired(),
            Length(min=12, message="A senha deve ter pelo menos 12 caracteres."),
        ],
    )
    confirm_password = PasswordField(
        "Confirme a nova senha",
        validators=[
            DataRequired(),
            EqualTo("new_password", message="As senhas não conferem."),
        ],
    )
