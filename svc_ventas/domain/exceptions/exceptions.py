"""
Excepciones de Dominio para el Bounded Context de Ventas.
"""

class VentasDomainException(Exception):
    """Excepción base del dominio de ventas."""
    pass

class PedidoNoEncontradoException(VentasDomainException):
    """Lanzada cuando un pedido no existe en el sistema o sede."""
    pass

class PagoInvalidoException(VentasDomainException):
    """Lanzada cuando un pago no cumple los requisitos o reglas de negocio."""
    pass

class EstadoInvalidoException(VentasDomainException):
    """Lanzada cuando una transición de estado de pedido o pago no es válida."""
    pass

class CupoCreditoInsuficienteException(VentasDomainException):
    """Lanzada cuando un cliente B2B no cuenta con cupo para pago con CREDITO_DIRECTO."""
    pass

class DevolucionNoEncontradaException(VentasDomainException):
    """Lanzada cuando una devolución solicitada no existe."""
    pass
