"""
Excepciones de dominio para Catálogo de Productos.
"""

class DominioCatalogoException(Exception):
    pass

class ProductoNoEncontradoException(DominioCatalogoException):
    pass

class CategoriaNoEncontradaException(DominioCatalogoException):
    pass

class PaisNoEncontradoException(DominioCatalogoException):
    pass

class ViolacionUnicidadException(DominioCatalogoException):
    pass
