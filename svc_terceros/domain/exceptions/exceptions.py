"""
Excepciones de dominio para Gestión de Terceros.
"""

class DominioTercerosException(Exception):
    pass

class ProveedorNoEncontradoException(DominioTercerosException):
    pass

class ClienteNoEncontradoException(DominioTercerosException):
    pass

class SegmentoNoEncontradoException(DominioTercerosException):
    pass

class CupoCreditoInsuficienteException(DominioTercerosException):
    pass

class ViolacionUnicidadException(DominioTercerosException):
    pass
