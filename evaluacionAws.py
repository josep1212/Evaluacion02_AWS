from flask import Flask, render_template, request, jsonify
import mysql.connector
import boto3
from datetime import datetime
import uuid

app = Flask(__name__)

# --- CONFIGURACIÓN DE CONEXIONES ---

# Configuración RDS MySQL 
db_config = {
    'host': 'database-1.cy8yrb4j06nu.us-east-1.rds.amazonaws.com',
    'user': 'admin',
    'password': 'Inacap2026',
    'database': 'e_commerce'  # Coincide con tu CREATE DATABASE en HeidiSQL
}

# Configuración DynamoDB (Asegúrate de que la tabla se llame 'EventosUsuario')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
tabla_eventos = dynamodb.Table('EventosUsuario')

# --- RUTAS ---

@app.route('/')
def inicio():
    return render_template('evaAws.html')

@app.route('/add_order', methods=['POST'])
def add_order():
    """Módulo 1: Lógica Transaccional en RDS MySQL"""
    data = request.json
    cliente_nombre = data.get('cliente')
    producto = data.get('producto')
    
    conn = None
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        
        # Iniciar Transacción (Garantiza ACID) [cite: 115, 241]
        conn.start_transaction()

        # 1. Insertar Cliente (Añadimos email porque es obligatorio en tu SQL) 
        query_cliente = "INSERT INTO Cliente (nombre, email) VALUES (%s, %s)"
        email_generico = f"{cliente_nombre.lower().replace(' ', '_')}@ejemplo.com"
        cursor.execute(query_cliente, (cliente_nombre, email_generico))
        cliente_id = cursor.lastrowid

        # 2. Insertar Pedido 
        query_pedido = "INSERT INTO Pedido (cliente_id, fecha) VALUES (%s, %s)"
        cursor.execute(query_pedido, (cliente_id, datetime.now().date()))
        pedido_id = cursor.lastrowid

        # 3. Insertar Detalle (Nombre de tabla y columnas según tu HeidiSQL) 
        query_detalle = "INSERT INTO DetallePedido (pedido_id, producto, cantidad) VALUES (%s, %s, %s)"
        cursor.execute(query_detalle, (pedido_id, producto, 1)) # Se envía 1 por defecto

        # Confirmar Transacción en RDS
        conn.commit()
        
        # Módulo 2: Registro automático en DynamoDB [cite: 162, 175]
        registrar_evento_nosql(cliente_nombre, f"Compra Exitosa: {producto}")

        return jsonify({"status": "success", "message": "Pedido procesado en RDS y auditado en DynamoDB"})

    except mysql.connector.Error as err:
        if conn:
            conn.rollback() # Si algo falla, se deshace todo (Atomicidad)
        return jsonify({"status": "error", "message": f"Error en RDS: {str(err)}"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error general: {str(e)}"}), 500
    finally:
        if conn:
            cursor.close()
            conn.close()

@app.route('/log_event', methods=['POST'])
def log_event():
    """Módulo 2: Registro de tracking manual en DynamoDB"""
    data = request.json
    usuario = data.get('usuario', 'Usuario_Anonimo')
    accion = data.get('accion')
    
    try:
        registrar_evento_nosql(usuario, accion)
        return jsonify({"status": "success", "message": "Evento trackeado en DynamoDB"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

def registrar_evento_nosql(usuario, accion):
    """Función para insertar en DynamoDB siguiendo tu modelo PK/SK"""
    tabla_eventos.put_item(
        Item={
            'userId': usuario,                # Partition Key 
            'Timestamp': str(datetime.now()), # Sort Key 
            'evento': accion,
            'session_id': str(uuid.uuid4()),
            'ip_origen': request.remote_addr
        }
    )

if __name__ == '__main__':
    # host='0.0.0.0' permite acceso desde la IP pública si estás en EC2 [cite: 137]
    app.run(host='0.0.0.0', port=5000, debug=True)


try:
    test_conn = mysql.connector.connect(**db_config)
    print("¡Conexión exitosa a RDS MySQL!")
    test_conn.close()
except Exception as e:
    print(f"Error de conexión: {e}")