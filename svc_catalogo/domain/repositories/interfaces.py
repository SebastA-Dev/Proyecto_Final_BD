"""
Interfaces abstractas de repositorio para Catálogo de Productos.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import Pais, Categoria, Producto

class PaisRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, pais: Pais) -> Pais:
        pass

    @abstractmethod
    def buscar_por_id(self, id_pais: int) -> Optional[Pais]:
        pass

    @abstractmethod
    def buscar_por_codigo_iso(self, codigo_iso: str) -> Optional[Pais]:
        pass

    @abstractmethod
    def listar(self) -> List[Pais]:
        pass


class CategoriaRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, categoria: Categoria) -> Categoria:
        pass

    @abstractmethod
    def buscar_por_id(self, id_categoria: int) -> Optional[Categoria]:
        pass

    @abstractmethod
    def buscar_por_nombre(self, nombre: str) -> Optional[Categoria]:
        pass

    @abstractmethod
    def listar(self) -> List[Categoria]:
        pass


class ProductoRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, producto: Producto) -> Producto:
        pass

    @abstractmethod
    def buscar_por_id(self, id_producto: int) -> Optional[Producto]:
        pass

    @abstractmethod
    def buscar_por_sku(self, sku: str) -> Optional[Producto]:
        pass

    @abstractmethod
    def listar(self, id_categoria: Optional[int] = None) -> List[Producto]:
        pass
