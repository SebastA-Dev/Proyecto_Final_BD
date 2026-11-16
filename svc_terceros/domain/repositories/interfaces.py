"""
Interfaces abstractas de repositorio para Gestión de Terceros.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import (
    Proveedor, ProductoProveedor, SegmentoCliente, Cliente, DireccionCliente
)

class ProveedorRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, proveedor: Proveedor) -> Proveedor:
        pass

    @abstractmethod
    def buscar_por_id(self, id_proveedor: int) -> Optional[Proveedor]:
        pass

    @abstractmethod
    def buscar_por_identificacion(self, identificacion: str) -> Optional[Proveedor]:
        pass

    @abstractmethod
    def listar(self) -> List[Proveedor]:
        pass


class ProductoProveedorRepositoryInterface(ABC):
    @abstractmethod
    def asociar(self, item: ProductoProveedor) -> ProductoProveedor:
        pass

    @abstractmethod
    def listar_por_proveedor(self, id_proveedor: int) -> List[ProductoProveedor]:
        pass

    @abstractmethod
    def buscar_por_producto_y_proveedor(self, id_producto: int, id_proveedor: int) -> Optional[ProductoProveedor]:
        pass


class SegmentoClienteRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, segmento: SegmentoCliente) -> SegmentoCliente:
        pass

    @abstractmethod
    def buscar_por_id(self, id_segmento: int) -> Optional[SegmentoCliente]:
        pass

    @abstractmethod
    def listar(self) -> List[SegmentoCliente]:
        pass


class ClienteRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, cliente: Cliente) -> Cliente:
        pass

    @abstractmethod
    def buscar_por_id(self, id_cliente: int) -> Optional[Cliente]:
        pass

    @abstractmethod
    def buscar_por_documento(self, tipo_documento: str, num_documento: str) -> Optional[Cliente]:
        pass

    @abstractmethod
    def listar(self) -> List[Cliente]:
        pass


class DireccionClienteRepositoryInterface(ABC):
    @abstractmethod
    def registrar(self, direccion: DireccionCliente) -> DireccionCliente:
        pass

    @abstractmethod
    def listar_por_cliente(self, id_cliente: int) -> List[DireccionCliente]:
        pass
