# Pruebas automatizadas de PresupuObra

## 1. Objetivo

Documentar el procedimiento para ejecutar las pruebas automatizadas del proyecto PresupuObra y verificar el correcto funcionamiento de sus componentes.

## 2. Herramienta utilizada

El proyecto utiliza **pytest** como herramienta para ejecutar las pruebas automatizadas desarrolladas en Python.

## 3. Ejecución de las pruebas

Desde la carpeta principal del proyecto, ejecutar:

```cmd
pytest
```

Este comando permite descubrir y ejecutar las pruebas disponibles en el proyecto.

## 4. Interpretación de resultados

Cuando las pruebas se ejecutan correctamente, pytest muestra un resumen indicando la cantidad de pruebas aprobadas.

Por ejemplo:

```text
43 passed
```

Esto significa que las 43 pruebas se ejecutaron satisfactoriamente.

## 5. Importancia de las pruebas

Las pruebas automatizadas permiten:

- Detectar errores durante el desarrollo.
- Verificar que los cambios no afecten funcionalidades existentes.
- Comprobar el funcionamiento del motor de cálculo.
- Facilitar el mantenimiento y evolución de PresupuObra.

## 6. Recomendación de desarrollo

Ejecutar las pruebas automatizadas antes de realizar un commit y antes de integrar una nueva funcionalidad en la rama principal del proyecto.
