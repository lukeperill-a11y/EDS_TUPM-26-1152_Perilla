import re
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Email, Length, EqualTo, ValidationError


def strong_password(form, field):
    pw = field.data or ''
    if not (re.search(r'[A-Za-z]', pw) and re.search(r'\d', pw)):
        raise ValidationError('Password must contain at least one letter and one number.')


class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email(), Length(max=50)],
                        description="Your school email address")
    password = PasswordField('Password', validators=[InputRequired(), Length(min=8, max=128), strong_password])
    confirm = PasswordField('Confirm password',
                            validators=[InputRequired(), EqualTo('password', message='Passwords must match.')])
    submit = SubmitField('Create account')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired()])
    submit = SubmitField('Sign in')
