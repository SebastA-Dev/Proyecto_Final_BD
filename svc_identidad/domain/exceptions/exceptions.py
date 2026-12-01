"""
Excepciones de dominio para Identidad y Accesos.
"""

class DominioIdentidadException(Exception):
    """Excepción base del dominio de identidad."""
    pass

class UsuarioNoEncontradoException(DominioIdentidadException):
    pass

class EmpleadoNoEncontradoException(DominioIdentidadException):
    pass

class CredencialesInvalidasException(DominioIdentidadException):
    pass

class UsuarioBloqueadoException(DominioIdentidadException):
    pass

class EmpleadoInactivoException(DominioIdentidadException):
    pass

class ViolacionUnicidadException(DominioIdentidadException):
    pass

class SesionInvalidaException(DominioIdentidadException):
    pass

class TokenResetInvalidoException(DominioIdentidadException):
    pass

class OperacionNoPermitidaException(DominioIdentidadException):
    pass
