"""
Excepciones de dominio para Inventarios y Transferencias.
"""

class DominioInventariosException(Exception):
    pass

class StockInsuficienteException(DominioInventariosException):
    pass

class ItemInventarioNoEncontradoException(DominioInventariosException):
    pass

class TransferenciaNoEncontradaException(DominioInventariosException):
    pass

class AjusteInvalidoException(DominioInventariosException):
    pass

class ViolacionUnicidadException(DominioInventariosException):
    pass
