"""
Excepciones de dominio para Compras y Abastecimiento.
"""

class DominioComprasException(Exception):
    pass

class OrdenCompraNoEncontradaException(DominioComprasException):
    pass

class RecepcionNoEncontradaException(DominioComprasException):
    pass

class FechaInvalidaException(DominioComprasException):
    pass

class CantidadInvalidaException(DominioComprasException):
    pass

class ViolacionUnicidadException(DominioComprasException):
    pass
