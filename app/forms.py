"""Flask-WTF forms with server-side validation."""

from flask_wtf import FlaskForm
from wtforms import DateField, FloatField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, ValidationError


class SignUpForm(FlaskForm):
    email = StringField("Email address", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create account")


class SignInForm(FlaskForm):
    email = StringField("Email address", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")


class AnalysisFilterForm(FlaskForm):
    start_date = DateField("From date", validators=[Optional()])
    end_date = DateField("To date", validators=[Optional()])
    min_speed = FloatField("Minimum wind speed", validators=[Optional(), NumberRange(min=0)])
    max_speed = FloatField("Maximum wind speed", validators=[Optional(), NumberRange(min=0)])
    submit = SubmitField("Run analysis")

    def validate_end_date(self, field):
        if field.data and self.start_date.data and field.data < self.start_date.data:
            raise ValidationError("The end date cannot be earlier than the start date.")

    def validate_max_speed(self, field):
        if field.data is not None and self.min_speed.data is not None and field.data < self.min_speed.data:
            raise ValidationError("Maximum wind speed cannot be lower than minimum wind speed.")
