from flask_wtf import FlaskForm
from wtforms import StringField, RadioField, SelectMultipleField, IntegerField, SubmitField, DateField, widgets
from wtforms.validators import DataRequired, NumberRange

class MultiCheckboxField(SelectMultipleField):
    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()

class PedidoForm(FlaskForm):
    nombre    = StringField('Nombre', validators=[DataRequired()])
    direccion = StringField('Dirección', validators=[DataRequired()])
    telefono  = StringField('Teléfono', validators=[DataRequired()])
    fecha     = DateField('Fecha de compra', validators=[DataRequired()])

    tamano = RadioField('Tamaño Pizza', choices=[
        ('Chica',   'Chica $40'),
        ('Mediana', 'Mediana $80'),
        ('Grande',  'Grande $120'),
    ], validators=[DataRequired()])

    ingredientes = MultiCheckboxField('Ingredientes', choices=[
        ('Jamon',       'Jamón $10'),
        ('Piña',        'Piña $10'),
        ('Champinones', 'Champiñones $10'),
    ])

    num_pizzas = IntegerField('Núm. de Pizzas', validators=[DataRequired(), NumberRange(min=1)])
    agregar    = SubmitField('Agregar')

class TerminarForm(FlaskForm):
    terminar = SubmitField('Terminar')

class ConsultaForm(FlaskForm):
    dia    = StringField('Día de la semana (ej: lunes)')
    mes    = StringField('Mes (ej: enero)')
    buscar = SubmitField('Buscar')