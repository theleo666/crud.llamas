from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración de la aplicación
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'llama_las_llamas_secret_2024')

# Configuración de la base de datos
DATABASE_URL = os.getenv('DATABASE_URL')
if DATABASE_URL:
    if DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
else:
    # Si no hay DATABASE_URL, usar SQLite local
    DATABASE_URL = 'sqlite:///llama.db'

app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializar base de datos
db = SQLAlchemy(app)

# Modelo Producto
class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # DDR3, DDR4, DDR5
    capacidad = db.Column(db.Integer, nullable=False)  # GB
    velocidad = db.Column(db.Integer)  # MHz
    precio = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Producto {self.nombre}>'

# Crear tablas
with app.app_context():
    db.create_all()

# ========== RUTAS ==========

@app.route('/')
def index():
    """Página principal - Lista de productos"""
    productos = Producto.query.order_by(Producto.fecha_creacion.desc()).all()
    return render_template('index.html', productos=productos)

@app.route('/agregar', methods=['GET', 'POST'])
def agregar():
    """Agregar nuevo producto"""
    if request.method == 'POST':
        try:
            nombre = request.form.get('nombre')
            tipo = request.form.get('tipo')
            capacidad = request.form.get('capacidad')
            velocidad = request.form.get('velocidad')
            precio = request.form.get('precio')
            stock = request.form.get('stock')
            
            if not nombre or not tipo or not capacidad or not precio:
                flash('Por favor completa todos los campos obligatorios', 'danger')
                return render_template('agregar.html')
            
            nuevo_producto = Producto(
                nombre=nombre,
                tipo=tipo,
                capacidad=int(capacidad),
                velocidad=int(velocidad) if velocidad else None,
                precio=float(precio),
                stock=int(stock) if stock else 0
            )
            
            db.session.add(nuevo_producto)
            db.session.commit()
            
            flash('¡Producto agregado exitosamente!', 'success')
            return redirect(url_for('index'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al agregar producto: {str(e)}', 'danger')
            return render_template('agregar.html')
    
    return render_template('agregar.html')

@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar(id):
    """Editar producto existente"""
    producto = Producto.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            if not request.form.get('nombre') or not request.form.get('tipo'):
                flash('Por favor completa todos los campos obligatorios', 'danger')
                return render_template('editar.html', producto=producto)
            
            producto.nombre = request.form.get('nombre')
            producto.tipo = request.form.get('tipo')
            producto.capacidad = int(request.form.get('capacidad'))
            
            velocidad = request.form.get('velocidad')
            producto.velocidad = int(velocidad) if velocidad else None
            
            producto.precio = float(request.form.get('precio'))
            
            stock = request.form.get('stock')
            producto.stock = int(stock) if stock else 0
            
            db.session.commit()
            flash('¡Producto actualizado exitosamente!', 'success')
            return redirect(url_for('index'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar producto: {str(e)}', 'danger')
            return render_template('editar.html', producto=producto)
    
    return render_template('editar.html', producto=producto)

@app.route('/eliminar/<int:id>', methods=['POST'])
def eliminar(id):
    """Eliminar producto"""
    try:
        producto = Producto.query.get_or_404(id)
        db.session.delete(producto)
        db.session.commit()
        flash('¡Producto eliminado exitosamente!', 'warning')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar producto: {str(e)}', 'danger')
    
    return redirect(url_for('index'))

@app.route('/buscar')
def buscar():
    """Buscar productos"""
    query = request.args.get('q', '')
    if query:
        productos = Producto.query.filter(
            Producto.nombre.ilike(f'%{query}%') |
            Producto.tipo.ilike(f'%{query}%')
        ).order_by(Producto.fecha_creacion.desc()).all()
    else:
        productos = Producto.query.order_by(Producto.fecha_creacion.desc()).all()
    
    return render_template('index.html', productos=productos, query=query)

@app.route('/acerca')
def acerca():
    """Página acerca de"""
    return render_template('acerca.html')

# ========== API REST ==========

@app.route('/api/productos', methods=['GET'])
def api_get_productos():
    """API: Obtener todos los productos"""
    productos = Producto.query.all()
    productos_list = []
    for p in productos:
        productos_list.append({
            'id': p.id,
            'nombre': p.nombre,
            'tipo': p.tipo,
            'capacidad': p.capacidad,
            'velocidad': p.velocidad,
            'precio': p.precio,
            'stock': p.stock,
            'fecha_creacion': p.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S')
        })
    return {'productos': productos_list}

@app.route('/api/productos/<int:id>', methods=['GET'])
def api_get_producto(id):
    """API: Obtener un producto"""
    producto = Producto.query.get_or_404(id)
    return {
        'id': producto.id,
        'nombre': producto.nombre,
        'tipo': producto.tipo,
        'capacidad': producto.capacidad,
        'velocidad': producto.velocidad,
        'precio': producto.precio,
        'stock': producto.stock,
        'fecha_creacion': producto.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S')
    }

@app.route('/api/productos', methods=['POST'])
def api_create_producto():
    """API: Crear producto"""
    try:
        data = request.get_json()
        
        if not data or 'nombre' not in data or 'tipo' not in data:
            return {'error': 'Datos incompletos'}, 400
        
        producto = Producto(
            nombre=data['nombre'],
            tipo=data['tipo'],
            capacidad=int(data.get('capacidad', 8)),
            velocidad=int(data.get('velocidad', 0)) if data.get('velocidad') else None,
            precio=float(data.get('precio', 0)),
            stock=int(data.get('stock', 0))
        )
        
        db.session.add(producto)
        db.session.commit()
        
        return {
            'id': producto.id,
            'nombre': producto.nombre,
            'mensaje': 'Producto creado exitosamente'
        }, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@app.route('/api/productos/<int:id>', methods=['PUT'])
def api_update_producto(id):
    """API: Actualizar producto"""
    try:
        producto = Producto.query.get_or_404(id)
        data = request.get_json()
        
        if 'nombre' in data:
            producto.nombre = data['nombre']
        if 'tipo' in data:
            producto.tipo = data['tipo']
        if 'capacidad' in data:
            producto.capacidad = int(data['capacidad'])
        if 'velocidad' in data:
            producto.velocidad = int(data['velocidad']) if data['velocidad'] else None
        if 'precio' in data:
            producto.precio = float(data['precio'])
        if 'stock' in data:
            producto.stock = int(data['stock'])
        
        db.session.commit()
        
        return {
            'id': producto.id,
            'nombre': producto.nombre,
            'mensaje': 'Producto actualizado exitosamente'
        }
        
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@app.route('/api/productos/<int:id>', methods=['DELETE'])
def api_delete_producto(id):
    """API: Eliminar producto"""
    try:
        producto = Producto.query.get_or_404(id)
        db.session.delete(producto)
        db.session.commit()
        
        return {'mensaje': 'Producto eliminado exitosamente'}
        
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check para Render"""
    return {'status': 'ok', 'service': 'Llama las Llamas API'}

# ========== ERROR HANDLERS ==========

@app.errorhandler(404)
def pagina_no_encontrada(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def error_servidor(error):
    return render_template('500.html'), 500

# ========== INICIALIZACIÓN ==========

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)