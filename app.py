from flask import Flask, request, redirect, url_for, session
from flask import flash
from flask import render_template

import mysql.connector

app = Flask(__name__)
app.secret_key = 'mi_clave_secreta'


# Funcion para conectarme a MySQL, asi no repito los datos en cada ruta
def get_conexion():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="12345",
        database="BD_Prepa",
        port=3306
    )


#========================
#==== Login inicio ======
#========================

# Login: muestra el formulario y guarda el usuario en la sesion
@app.route("/")
def frmLogin():
    return render_template("login.html")


@app.route("/login", methods=['POST'])
def login():
    usuario = request.form['usuario']
    if usuario != "":
        session['usuario'] = usuario
        return redirect("/index")

    respuesta = "Acceso Denegado"
    return render_template("login.html", respuesta=respuesta)


@app.route("/index")
def index():
    # Si no ha iniciado sesion lo regreso al login
    if 'usuario' in session:
        return render_template("index.html", usuario=session['usuario'])
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

#========================
#==== Login fin =========
#========================


#========================
#==== Prepa inicio ======
#========================

# Listar prepas (CU-02). Si no se escribe nada en el buscador salen todas
@app.route("/Prepa/frmListarPrepa")
def frmListarPrepa():
    if 'usuario' not in session:
        return redirect("/")

    buscar = request.args.get('buscar', '')

    conexion = get_conexion()
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM Prepa WHERE nomPre LIKE %s", ('%' + buscar + '%',))
    prepas = cursor.fetchall()
    cursor.close()
    conexion.close()

    return render_template("Prepa/frmListarPrepa.html", prepas=prepas, buscar=buscar)


# Agregar prepa (CU-01)
@app.route("/Prepa/frmAgregarPrepa")
def frmAgregarPrepa():
    if 'usuario' not in session:
        return redirect("/")
    return render_template("Prepa/frmAgregarPrepa.html")


@app.route("/guardar_prepa", methods=['POST'])
def guardar_prepa():
    cvePre = request.form.get('cvePre')
    nomPre = request.form.get('nomPre')
    telefono = request.form.get('telefono')


    # Validaciones antes de guardar (CU-05), si algo falla regreso al formulario con el mensaje
    if cvePre == '' or nomPre == '' or telefono == '':
        flash("Todos los campos son obligatorios.")
        return redirect(url_for("frmAgregarPrepa"))

    if not cvePre.isdigit() or int(cvePre) <= 0:
        flash("La clave debe ser un número mayor que 0.")
        return redirect(url_for("frmAgregarPrepa"))

    if len(nomPre) < 3 or len(nomPre) > 100:
        flash("El nombre debe tener entre 3 y 100 caracteres.")
        return redirect(url_for("frmAgregarPrepa"))

    if not telefono.isdigit() or len(telefono) != 10:
        flash("El teléfono debe tener 10 dígitos.")
        return redirect(url_for("frmAgregarPrepa"))

    conexion = get_conexion()
    cursor = conexion.cursor()

    # Reviso que la clave no exista porque es la llave primaria
    cursor.execute("SELECT cvePre FROM Prepa WHERE cvePre = %s", (cvePre,))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash(f"La clave {cvePre} ya existe.")
        return redirect(url_for("frmAgregarPrepa"))

    cursor.execute("SELECT cvePre FROM Prepa WHERE nomPre = %s", (nomPre,))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash(f"La prepa {nomPre} ya está registrada.")
        return redirect(url_for("frmAgregarPrepa"))

    cursor.execute("INSERT INTO Prepa(cvePre, nomPre, telefono) VALUES(%s, %s, %s)",
                   (cvePre, nomPre, telefono))
    conexion.commit()
    cursor.close()
    conexion.close()

    mensaje = f"Prepa {nomPre} registrada exitosamente!!"
    return render_template("Prepa/frmAgregarPrepa.html", mensaje=mensaje)


# Modificar prepa (CU-03). Primero se busca por clave y luego se editan los datos
@app.route("/Prepa/frmModificarPrepa")
def frmModificarPrepa():
    if 'usuario' not in session:
        return redirect("/")

    cvePre = request.args.get('cvePre')
    prepa = None

    if cvePre:
        conexion = get_conexion()
        cursor = conexion.cursor()
        cursor.execute("SELECT * FROM Prepa WHERE cvePre = %s", (cvePre,))
        prepa = cursor.fetchone()
        cursor.close()
        conexion.close()

        if not prepa:
            flash(f"No se encontró la prepa con clave {cvePre}")

    return render_template("Prepa/frmModificarPrepa.html", prepa=prepa)


@app.route("/modificar_prepa", methods=['POST'])
def modificar_prepa():
    cvePre = request.form.get('cvePre')
    nomPre = request.form.get('nomPre')
    telefono = request.form.get('telefono')

    if nomPre == '' or telefono == '':
        flash("Todos los campos son obligatorios.")
        return redirect(url_for("frmModificarPrepa", cvePre=cvePre))

    if len(nomPre) < 3 or len(nomPre) > 100:
        flash("El nombre debe tener entre 3 y 100 caracteres.")
        return redirect(url_for("frmModificarPrepa", cvePre=cvePre))

    if not telefono.isdigit() or len(telefono) != 10:
        flash("El teléfono debe tener 10 dígitos.")
        return redirect(url_for("frmModificarPrepa", cvePre=cvePre))

    conexion = get_conexion()
    cursor = conexion.cursor()

    # El cvePre <> %s es para que no se encuentre a si misma si dejo el mismo nombre
    cursor.execute("SELECT cvePre FROM Prepa WHERE nomPre = %s AND cvePre <> %s", (nomPre, cvePre))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash(f"Ya existe otra prepa con el nombre {nomPre}.")
        return redirect(url_for("frmModificarPrepa", cvePre=cvePre))

    cursor.execute("UPDATE Prepa SET nomPre = %s, telefono = %s WHERE cvePre = %s",
                   (nomPre, telefono, cvePre))
    conexion.commit()
    cursor.close()
    conexion.close()

    return redirect(url_for("frmListarPrepa"))


# Eliminar prepa (CU-04). Primero se busca y se pide confirmacion
@app.route("/Prepa/frmEliminarPrepa")
def frmEliminarPrepa():
    if 'usuario' not in session:
        return redirect("/")

    cvePre = request.args.get('cvePre')
    prepa = None

    if cvePre:
        conexion = get_conexion()
        cursor = conexion.cursor()
        cursor.execute("SELECT * FROM Prepa WHERE cvePre = %s", (cvePre,))
        prepa = cursor.fetchone()
        cursor.close()
        conexion.close()

        if not prepa:
            flash(f"No se encontró la prepa con clave {cvePre}")

    return render_template("Prepa/frmEliminarPrepa.html", prepa=prepa)


@app.route("/eliminar_prepa", methods=['POST'])
def eliminar_prepa():
    cvePre = request.form.get('cvePre')

    conexion = get_conexion()
    cursor = conexion.cursor()

    # try/except porque si la prepa tiene alumnos MySQL no deja borrarla (llave foranea)
    try:
        cursor.execute("DELETE FROM Prepa WHERE cvePre = %s", (cvePre,))
        conexion.commit()
        mensaje = f"Prepa {cvePre} eliminada exitosamente!!"
    except mysql.connector.Error:
        mensaje = "No se puede eliminar, la prepa tiene alumnos."

    cursor.close()
    conexion.close()

    return render_template("Prepa/frmEliminarPrepa.html", prepa=None, mensaje=mensaje)

#========================
#==== Prepa fin =========
#========================
