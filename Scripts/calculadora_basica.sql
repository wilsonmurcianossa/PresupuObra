
# =================================================
# PRESUPUOBRA
# CALCULADORA BASICA DE CANTIDADES DE CONSTRUCCION
# Version educativa 1.0
# =================================================


# -------------------------------------------------
# 1. CALCULAR AREA DE MURO
# -------------------------------------------------

def calcular_muro(largo, altura, cantidad):

    area = largo * altura * cantidad

    return area


# -------------------------------------------------
# 2. CALCULAR AREA DE PISO
# -------------------------------------------------

def calcular_piso(largo, ancho, cantidad):

    area = largo * ancho * cantidad

    return area


# -------------------------------------------------
# 3. CALCULAR VOLUMEN DE PLACA
# -------------------------------------------------

def calcular_placa(largo, ancho, espesor, cantidad):

    volumen = (
        largo * ancho * espesor * cantidad
    )

    return volumen


# -------------------------------------------------
# 4. CALCULAR AREA NETA DE MURO
# -------------------------------------------------

def calcular_muro_neto(
    largo,
    altura,
    ancho_puerta,
    alto_puerta,
    ancho_ventana,
    alto_ventana
):

    area_bruta = largo * altura

    area_puerta = ancho_puerta * alto_puerta

    area_ventana = ancho_ventana * alto_ventana

    area_neta = (
        area_bruta - area_puerta - area_ventana
    )

    return area_bruta, area_neta


# -------------------------------------------------
# PROGRAMA PRINCIPAL
# -------------------------------------------------

print("======================================")
print("       PRESUPUOBRA")
print("  CALCULADORA DE CANTIDADES")
print("======================================")


# Datos del muro
area_muro = calcular_muro(5, 2.5, 1)

print("Area muro:", area_muro, "m2")


# Datos del piso
area_piso = calcular_piso(4.5, 3.2, 1)

print("Area piso:", area_piso, "m2")


# Datos de la placa
volumen_placa = calcular_placa(5, 4, 0.15, 1)

print("Volumen placa:", volumen_placa, "m3")


# Muro con puertas y ventanas
bruta, neta = calcular_muro_neto(
    5,
    2.5,
    0.9,
    2.1,
    1.2,
    1.0
)

print("Area bruta muro:", bruta, "m2")

print("Area neta muro:", neta, "m2")

print("======================================")
print("       FIN DEL CALCULO")
print("======================================")
