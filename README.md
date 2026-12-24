# PresupuObra

## 1. Descripción

PresupuObra es un software para la elaboración de cantidades y presupuestos básicos de obra en Colombia.

El proyecto utiliza un motor de cálculo desarrollado en Python y una base de datos PostgreSQL. Su objetivo es facilitar el cálculo, validación y gestión de cantidades de obra a partir de mediciones de elementos constructivos.

## 2. Tecnologías

- Python 3.14
- PostgreSQL 16
- Psycopg 3
- Pytest
- Git y GitHub
- ReportLab

## 3. Componentes principales

- Motor de cálculo de cantidades.
- Evaluador de fórmulas.
- Validación integral de entradas y resultados.
- Procesamiento de cálculos por lotes.
- Repositorios de acceso a datos.
- Catálogo de actividades de construcción.
- Persistencia de resultados y versiones de cálculo.
- Generación de informes PDF.
- Pruebas automatizadas unitarias y de integración.

## 4. Requisitos previos

Para trabajar con el proyecto se requiere:

- Python 3.14 o compatible con las dependencias.
- PostgreSQL 16.
- Git.
- Windows 11 o un sistema operativo compatible.

## 5. Instalación

### 5.1. Obtener el proyecto

Clonar el repositorio:

```bash
git clone URL_DEL_REPOSITORIO
cd PresupuObra
```

### 5.2. Crear el entorno virtual

```bash
python -m venv .venv
```

### 5.3. Activar el entorno virtual

En Windows CMD:

```cmd
.venv\Scripts\activate
```

### 5.4. Instalar dependencias

Para ejecutar la aplicación:

```bash
python -m pip install -r requirements.txt
```

Para desarrollo y ejecución de pruebas:

```bash
python -m pip install -r requirements-dev.txt
```

## 6. Configuración de PostgreSQL

Crear una base de datos PostgreSQL y configurar las variables de conexión.

Copiar el archivo de ejemplo:

```cmd
copy .env.example .env
```

Editar `.env` con los datos de conexión correspondientes:

```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=nombre_base_datos
DB_USER=usuario
DB_PASSWORD=clave
```

**Importante:** el archivo `.env` contiene credenciales y no debe publicarse en GitHub.

## 7. Ejecución de pruebas

Ejecutar todas las pruebas:

```bash
python -m pytest tests -v
```

Comprobar dependencias:

```bash
python -m pip check
```

La última ejecución de referencia registró:

- Pruebas recopiladas: 91.
- Pruebas aprobadas: 91.
- Pruebas fallidas: 0.
- Tiempo: 4.65 segundos.

Este resultado corresponde a la ejecución registrada durante el desarrollo y debe actualizarse con futuras ejecuciones.

## 8. Estructura del proyecto

```text
PresupuObra/
│
├── app/
│   ├── modelos/
│   ├── motor/
│   ├── reglas/
│   ├── repositorios/
│   ├── config.py
│   ├── database.py
│   └── main.py
│
├── docs/
├── modelos/
├── Scripts/
├── tests/
│
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

## 9. Seguridad y buenas prácticas

- Las credenciales se administran mediante variables de entorno.
- El archivo `.env` está excluido de Git.
- El entorno virtual `.venv` no se publica en el repositorio.
- Las pruebas de integración utilizan bases de datos de prueba.
- Los cálculos se validan antes de persistir los resultados.
- Los lotes de cálculo conservan trazabilidad de su ejecución.

## 10. Estado del proyecto

**Proyecto en desarrollo.**

El motor de cálculo, las validaciones integrales, el procesamiento por lotes y la integración con PostgreSQL cuentan con pruebas automatizadas.

Continúa el desarrollo de los módulos de costos, análisis de precios unitarios, presupuestos, informes y funcionalidades de usuario.
