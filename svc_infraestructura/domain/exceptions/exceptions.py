"""
Excepciones de dominio para Infraestructura y Sedes.
"""

class DominioInfraestructuraException(Exception):
    pass

class SedeNoEncontradaException(DominioInfraestructuraException):
    pass

class AlmacenNoEncontradoException(DominioInfraestructuraException):
    pass

class HorarioInvalidoException(DominioInfraestructuraException):
    pass

class ViolacionUnicidadException(DominioInfraestructuraException):
    pass
