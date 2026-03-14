from flask import Flask, render_template, redirect, url_for, flash, request
from config import DevelopmentConfig
from models import db, Cliente, Pizza, Pedido, DetallePedido
from forms import PedidoForm, TerminarForm, ConsultaForm
from datetime import date, datetime
from sqlalchemy import extract

app = Flask(__name__)
app.config.from_object(DevelopmentConfig)
db.init_app(app)

with app.app_context():
    db.create_all()

PRECIOS_TAMANO = {'Chica': 40, 'Mediana': 80, 'Grande': 120}
PRECIO_ING = 10

carrito = []
cliente_temp = {}

DIAS = {
    'domingo': 1, 'lunes': 2, 'martes': 3, 'miercoles': 4,
    'miércoles': 4, 'jueves': 5, 'viernes': 6, 'sabado': 7, 'sábado': 7
}

MESES = {
    'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4,
    'mayo': 5, 'junio': 6, 'julio': 7, 'agosto': 8,
    'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
}


@app.route('/', methods=['GET', 'POST'])
def index():

    global carrito
    global cliente_temp

    form = PedidoForm()
    form_terminar = TerminarForm()

    if request.method == 'POST' and 'agregar' in request.form:

        if form.validate():

            tamano = form.tamano.data
            ings = form.ingredientes.data
            num = form.num_pizzas.data

            precio_unit = PRECIOS_TAMANO[tamano] + len(ings) * PRECIO_ING
            subtotal = precio_unit * num

            carrito.append({
                'tamano': tamano,
                'ingredientes': ', '.join(ings) if ings else 'Sin extras',
                'cantidad': num,
                'precio_unit': precio_unit,
                'subtotal': subtotal
            })

            cliente_temp['nombre'] = form.nombre.data
            cliente_temp['direccion'] = form.direccion.data
            cliente_temp['telefono'] = form.telefono.data
            cliente_temp['fecha'] = str(form.fecha.data)

            flash('Pizza agregada.', 'info')

        else:
            flash('Completa todos los campos.', 'warning')

        return redirect(url_for('index'))


    if request.method == 'POST' and 'terminar' in request.form:

        if not carrito:
            flash('Agrega al menos una pizza.', 'warning')
            return redirect(url_for('index'))

        nombre = cliente_temp.get('nombre', '')
        direccion = cliente_temp.get('direccion', '')
        telefono = cliente_temp.get('telefono', '')
        fecha_str = cliente_temp.get('fecha', str(date.today()))

        if not nombre:
            flash('Faltan datos del cliente.', 'warning')
            return redirect(url_for('index'))

        fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
        total = sum(i['subtotal'] for i in carrito)

        cliente = Cliente(
            nombre=nombre,
            direccion=direccion,
            telefono=telefono
        )

        db.session.add(cliente)
        db.session.flush()

        pedido = Pedido(
            id_cliente=cliente.id_cliente,
            fecha=fecha,
            total=total
        )

        db.session.add(pedido)
        db.session.flush()

        for item in carrito:

            pizza = Pizza.query.filter_by(
                tamano=item['tamano'],
                ingredientes=item['ingredientes']
            ).first()

            if not pizza:
                pizza = Pizza(
                    tamano=item['tamano'],
                    ingredientes=item['ingredientes'],
                    precio=item['precio_unit']
                )
                db.session.add(pizza)
                db.session.flush()

            detalle = DetallePedido(
                id_pedido=pedido.id_pedido,
                id_pizza=pizza.id_pizza,
                cantidad=item['cantidad'],
                subtotal=item['subtotal']
            )

            db.session.add(detalle)

        db.session.commit()

        carrito.clear()
        cliente_temp.clear()

        flash(f'Pedido guardado. Total: ${total:.2f}', 'success')

        return redirect(url_for('index'))

    hoy = date.today()

    ventas_hoy = (
        db.session.query(Cliente.nombre, Pedido.total)
        .join(Pedido, Pedido.id_cliente == Cliente.id_cliente)
        .filter(Pedido.fecha == hoy)
        .all()
    )

    total_hoy = sum(v.total for v in ventas_hoy)

    return render_template(
        'pedido.html',
        form=form,
        form_terminar=form_terminar,
        carrito=carrito,
        ventas_hoy=ventas_hoy,
        total_hoy=total_hoy
    )


@app.route('/quitar/<int:idx>')
def quitar(idx):

    global carrito

    if 0 <= idx < len(carrito):
        carrito.pop(idx)

    flash('Pizza eliminada.', 'info')

    return redirect(url_for('index'))


@app.route('/ventas', methods=['GET', 'POST'])
def ventas():

    form = ConsultaForm()
    resultados = []
    total_acumulado = 0
    tipo_busqueda = None

    if form.buscar.data:

        dia_txt = (form.dia.data or '').strip().lower()
        mes_txt = (form.mes.data or '').strip().lower()

        if dia_txt:

            num_dia = DIAS.get(dia_txt)

            if not num_dia:
                flash('Día no reconocido.', 'warning')

            else:

                tipo_busqueda = dia_txt.capitalize()

                resultados = (
                    db.session.query(
                        Cliente.nombre,
                        Pedido.fecha,
                        Pedido.total,
                        Pedido.id_pedido
                    )
                    .join(Pedido, Pedido.id_cliente == Cliente.id_cliente)
                    .filter(db.func.dayofweek(Pedido.fecha) == num_dia)
                    .all()
                )

                total_acumulado = sum(r.total for r in resultados)

        elif mes_txt:

            num_mes = MESES.get(mes_txt)

            if not num_mes:
                flash('Mes no reconocido.', 'warning')

            else:

                tipo_busqueda = mes_txt.capitalize()

                resultados = (
                    db.session.query(
                        Cliente.nombre,
                        Pedido.fecha,
                        Pedido.total,
                        Pedido.id_pedido
                    )
                    .join(Pedido, Pedido.id_cliente == Cliente.id_cliente)
                    .filter(extract('month', Pedido.fecha) == num_mes)
                    .all()
                )

                total_acumulado = sum(r.total for r in resultados)

        else:
            flash('Escribe un día o un mes.', 'warning')

    return render_template(
        'ventas.html',
        form=form,
        resultados=resultados,
        total_acumulado=total_acumulado,
        tipo_busqueda=tipo_busqueda
    )


@app.route('/detalle/<int:id_pedido>')
def detalle_pedido(id_pedido):

    pedido = Pedido.query.get_or_404(id_pedido)
    cliente = Cliente.query.get(pedido.id_cliente)

    detalles = (
        db.session.query(DetallePedido, Pizza)
        .join(Pizza, Pizza.id_pizza == DetallePedido.id_pizza)
        .filter(DetallePedido.id_pedido == id_pedido)
        .all()
    )

    return render_template(
        'detalle.html',
        pedido=pedido,
        cliente=cliente,
        detalles=detalles
    )


if __name__ == '__main__':
    app.run(debug=True)