"""Software FJ: demostración de gestión en memoria."""
from abc import ABC, abstractmethod
import logging
import math
import re
import sys
from pathlib import Path

# Registrar eventos sin utilizar una base de datos.
logging.basicConfig(filename=Path(__file__).with_name('eventos.log'), level=logging.INFO, encoding='utf-8',
                    format='%(asctime)s %(levelname)s %(message)s')

class ErrorSistema(Exception):
    """Error controlado de la aplicación."""

class DatosInvalidos(ErrorSistema):
    """Datos o parámetros incorrectos."""

class ReservaError(ErrorSistema):
    """Operación de reserva no permitida."""

# Convertir valores y conservar la causa original de los errores.
def numero(valor, minimo=0, maximo=math.inf):
    try:
        if isinstance(valor, bool):
            raise ValueError('Valor booleano')
        n = float(valor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise DatosInvalidos('Se requiere un número válido') from exc
    if not math.isfinite(n) or not minimo <= n <= maximo:
        raise DatosInvalidos('Número fuera del rango permitido')
    return n

def texto(valor):
    # Rechazar campos vacíos o de tipo incorrecto.
    if not isinstance(valor, str) or not valor.strip():
        raise DatosInvalidos('Campo de texto obligatorio')
    return valor.strip()

class Entidad(ABC):
    # Identificador común de solo lectura.
    def __init__(self, codigo):
        self.__codigo = texto(codigo)

    @property
    def codigo(self):
        return self.__codigo

    @abstractmethod
    def describir(self):
        pass

class Cliente(Entidad):
    # Encapsular y validar los datos personales.
    def __init__(self, codigo, nombre, correo):
        super().__init__(codigo)
        self.__nombre = texto(nombre)
        correo = texto(correo)
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', correo):
            raise DatosInvalidos('Correo inválido')
        self.__correo = correo

    @property
    def nombre(self):
        return self.__nombre

    @property
    def correo(self):
        return self.__correo

    def describir(self):
        return f'Cliente {self.codigo}: {self.nombre}'

class Servicio(Entidad):
    # Definir atributos y contratos comunes a todos los servicios.
    def __init__(self, codigo, tarifa, disponible=True):
        super().__init__(codigo)
        self.__tarifa = numero(tarifa, 0.01)
        if not isinstance(disponible, bool):
            raise DatosInvalidos('Disponibilidad debe ser booleana')
        self.__disponible = disponible

    @property
    def tarifa(self):
        return self.__tarifa

    @property
    def disponible(self):
        return self.__disponible

    def cambiar_disponibilidad(self, valor):
        if not isinstance(valor, bool):
            raise DatosInvalidos('Disponibilidad inválida')
        self.__disponible = valor

    @abstractmethod
    def validar(self, duracion):
        pass

    @abstractmethod
    def costo_base(self, duracion):
        pass

    def calcular_costo(self, duracion, impuesto=0, descuento=0):
        # Parámetros opcionales simulan sobrecarga en Python.
        duracion = self.validar(duracion)
        impuesto = numero(impuesto, 0, 100)
        descuento = numero(descuento, 0, 100)
        total = self.costo_base(duracion) * (1-descuento/100) * (1+impuesto/100)
        return round(numero(total), 2)

class Sala(Servicio):
    def validar(self, duracion):
        # Una sala admite de una a ocho horas.
        return numero(duracion, 1, 8)

    def costo_base(self, duracion):
        return self.tarifa * duracion

    def describir(self):
        return f'Sala {self.codigo}'

class Equipo(Servicio):
    def validar(self, duracion):
        # Alquiler por horas hasta un día.
        return numero(duracion, 1, 24)

    def costo_base(self, duracion):
        # Añadir cargo fijo de preparación.
        return self.tarifa * duracion + 10000

    def describir(self):
        return f'Equipo {self.codigo}'

class Asesoria(Servicio):
    def validar(self, duracion):
        # Asesorías de media hora a cuatro horas.
        return numero(duracion, 0.5, 4)

    def costo_base(self, duracion):
        # Aplicar tarifa especializada.
        return self.tarifa * duracion * 1.2

    def describir(self):
        return f'Asesoría {self.codigo}'

class Reserva(Entidad):
    def __init__(self, codigo, cliente, servicio, duracion):
        super().__init__(codigo)
        if not isinstance(cliente, Cliente) or not isinstance(servicio, Servicio):
            raise DatosInvalidos('Cliente o servicio inválido')
        self.__cliente = cliente
        self.__servicio = servicio
        self.__duracion = servicio.validar(duracion)
        self.__estado = 'Pendiente'
        self.__total = None

    @property
    def estado(self):
        return self.__estado

    def procesar(self, impuesto=0, descuento=0):
        # Validar antes de modificar el estado de la reserva.
        if self.estado != 'Pendiente':
            raise ReservaError('La reserva no está pendiente')
        if not self.__servicio.disponible:
            raise ReservaError('Servicio no disponible')
        return self.__servicio.calcular_costo(self.__duracion, impuesto, descuento)

    def confirmar(self, impuesto=0, descuento=0):
        try:
            total = self.procesar(impuesto, descuento)
        except ErrorSistema as exc:
            raise ReservaError('No se pudo confirmar: ' + str(exc)) from exc
        else:
            self.__total = total
            self.__estado = 'Confirmada'
            return total

    def cancelar(self):
        if self.estado == 'Cancelada':
            raise ReservaError('La reserva ya fue cancelada')
        self.__estado = 'Cancelada'

    def describir(self):
        return f'Reserva {self.codigo}: {self.estado} | Cliente {self.__cliente.codigo} | Servicio {self.__servicio.codigo} | {self.__duracion} h | Total: {self.__total}'

class Sistema:
    def __init__(self):
        # Todas las colecciones permanecen en memoria.
        self.__clientes = []
        self.__servicios = []
        self.__reservas = []

    def _agregar(self, lista, objeto):
        if any(x.codigo == objeto.codigo for x in lista):
            raise DatosInvalidos('Identificador duplicado')
        lista.append(objeto)
        return objeto

    def _buscar(self, lista, codigo):
        for objeto in lista:
            if objeto.codigo == codigo:
                return objeto
        raise DatosInvalidos('Identificador no encontrado')

    def registrar_cliente(self, *args):
        return self._agregar(self.__clientes, Cliente(*args))

    def registrar_servicio(self, clase, *args):
        if clase not in (Sala, Equipo, Asesoria):
            raise DatosInvalidos('Tipo de servicio desconocido')
        return self._agregar(self.__servicios, clase(*args))

    def crear_reserva(self, codigo, cliente, servicio, duracion):
        c = self._buscar(self.__clientes, cliente)
        s = self._buscar(self.__servicios, servicio)
        return self._agregar(self.__reservas, Reserva(codigo, c, s, duracion))

    def listar(self, tipo):
        # Entregar una copia inmutable de la colección solicitada.
        return tuple({"clientes": self.__clientes, "servicios": self.__servicios, "reservas": self.__reservas}[tipo])

    def reserva(self, codigo):
        return self._buscar(self.__reservas, codigo)

    def servicio(self, codigo):
        return self._buscar(self.__servicios, codigo)

# Ejecutar cada operación de forma aislada para continuar ante errores.
def ejecutar(nombre, accion):
    try:
        resultado = accion()
    except Exception as exc:
        logging.exception('%s: %s', nombre, exc)
        print(f'ERROR | {nombre}: {exc}')
        return False
    else:
        logging.info('%s: operación exitosa', nombre)
        print(f'OK    | {nombre}: {resultado if resultado is not None else "Completada"}' if not isinstance(resultado, Entidad) else f'OK    | {nombre}: {resultado.describir()}')
        return True
    finally:
        logging.info('Fin de operación: %s', nombre)


def pruebas():
    s = Sistema()
    # Casos válidos e inválidos; el resultado esperado se verifica en cada uno.
    casos = [
        ('Cliente válido', lambda: s.registrar_cliente('C1','Ana Ejemplo','ana@example.com'), True),
        ('Correo inválido', lambda: s.registrar_cliente('C2','Luis','sin-correo'), False),
        ('Cliente duplicado', lambda: s.registrar_cliente('C1','Luis','l@example.com'), False),
        ('Crear sala', lambda: s.registrar_servicio(Sala,'S1',50000), True),
        ('Crear equipo', lambda: s.registrar_servicio(Equipo,'S2',30000), True),
        ('Crear asesoría', lambda: s.registrar_servicio(Asesoria,'S3',80000), True),
        ('Tarifa inválida', lambda: s.registrar_servicio(Sala,'S4',-100), False),
        ('Reserva válida', lambda: s.crear_reserva('R1','C1','S1',2), True),
        ('Confirmar con descuento e impuesto', lambda: s.reserva('R1').confirmar(19,10), True),
        ('Duración inválida', lambda: s.crear_reserva('R2','C1','S1',0), False),
        ('Cliente inexistente', lambda: s.crear_reserva('R3','C9','S1',2), False),
        ('Deshabilitar equipo', lambda: s.servicio('S2').cambiar_disponibilidad(False), True),
        ('Reserva de equipo', lambda: s.crear_reserva('R4','C1','S2',3), True),
        ('Confirmar servicio no disponible', lambda: s.reserva('R4').confirmar(), False),
        ('Cancelar reserva', lambda: s.reserva('R1').cancelar(), True),
        ('Cancelar dos veces', lambda: s.reserva('R1').cancelar(), False),
        ('Reserva asesoría', lambda: s.crear_reserva('R5','C1','S3',1), True),
        ('Descuento inválido', lambda: s.reserva('R5').confirmar(0,120), False),
        ('Confirmar asesoría', lambda: s.reserva('R5').confirmar(), True),
        ('Rehabilitar equipo', lambda: s.servicio('S2').cambiar_disponibilidad(True), True),
        ('Confirmar equipo', lambda: s.reserva('R4').confirmar(), True),
        ('Parámetro faltante', lambda: s.registrar_cliente('C3','Ana'), False),
    ]
    correctos = sum(ejecutar(nombre, accion) == esperado for nombre, accion, esperado in casos)
    print(f'\nPruebas con resultado esperado: {correctos}/{len(casos)}')
    return correctos == len(casos)

def mostrar(s, tipo):
    # Consultar objetos sin modificar las listas internas.
    for objeto in s.listar(tipo):
        detalle = objeto.describir()
        if isinstance(objeto, Servicio):
            detalle += f" | Tarifa: {objeto.tarifa:,.2f} | Disponible: {objeto.disponible}"
        print(detalle)
    if not s.listar(tipo):
        print("No hay registros.")


def crear_servicio(s):
    # Seleccionar una clase concreta y validar el tipo ingresado.
    tipos = {"1": Sala, "2": Equipo, "3": Asesoria}
    tipo = input("1. Sala  2. Equipo  3. Asesoría: ").strip()
    if tipo not in tipos:
        raise DatosInvalidos("Tipo de servicio inválido")
    return s.registrar_servicio(tipos[tipo], input("Código: "), input("Tarifa por hora: "))


def disponibilidad(s):
    # No aceptar valores distintos de las dos opciones previstas.
    servicio = s.servicio(input("Código del servicio: ").strip())
    valor = input("Disponible (s/n): ").strip().lower()
    if valor not in ("s", "n"):
        raise DatosInvalidos("Ingrese s o n")
    servicio.cambiar_disponibilidad(valor == "s")


def menu():
    # Mantener una sola instancia durante toda la sesión interactiva.
    s = Sistema()
    acciones = {
        "1": ("Registrar cliente", lambda: s.registrar_cliente(input("Código: "), input("Nombre: "), input("Correo: "))),
        "2": ("Consultar clientes", lambda: mostrar(s, "clientes")),
        "3": ("Crear servicio", lambda: crear_servicio(s)),
        "4": ("Consultar servicios", lambda: mostrar(s, "servicios")),
        "5": ("Crear reserva", lambda: s.crear_reserva(input("Código reserva: "), input("Código cliente: ").strip(), input("Código servicio: ").strip(), input("Duración en horas: "))),
        "6": ("Confirmar reserva", lambda: s.reserva(input("Código reserva: ").strip()).confirmar(input("Impuesto % (Enter=0): ") or 0, input("Descuento % (Enter=0): ") or 0)),
        "7": ("Cancelar reserva", lambda: s.reserva(input("Código reserva: ").strip()).cancelar()),
        "8": ("Consultar reservas", lambda: mostrar(s, "reservas")),
        "9": ("Ejecutar pruebas automáticas", pruebas),
        "10": ("Cambiar disponibilidad", lambda: disponibilidad(s)),
    }
    while True:
        print("\n=== SOFTWARE FJ ===")
        for clave, (nombre, _) in acciones.items():
            print(f"{clave}. {nombre}")
        print("0. Salir")
        try:
            opcion = input("Seleccione una opción: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSesión finalizada.")
            break
        if opcion == "0":
            logging.info("Sesión finalizada")
            break
        if opcion not in acciones:
            logging.warning("Opción de menú inválida")
            print("Opción inválida. Intente nuevamente.")
            continue
        ejecutar(*acciones[opcion])


if __name__ == '__main__':
    if '--pruebas' in sys.argv:
        raise SystemExit(0 if pruebas() else 1)
    menu()

