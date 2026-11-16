"""
Excepciones de dominio para Logística y Transporte.
"""

class DominioTransporteException(Exception):
    pass

class TransportadoraNoEncontradaException(DominioTransporteException):
    pass

class VehiculoNoEncontradoException(DominioTransporteException):
    pass

class ConductorNoEncontradoException(DominioTransporteException):
    pass

class DespachoNoEncontradoException(DominioTransporteException):
    pass

class VehiculoNoDisponibleException(DominioTransporteException):
    pass

class ViolacionUnicidadException(DominioTransporteException):
    pass
