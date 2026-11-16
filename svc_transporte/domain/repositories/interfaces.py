"""
Interfaces abstractas de repositorio para Logística y Transporte.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import EmpresaTransporte, Vehiculo, Conductor, DespachoTransporte

class EmpresaTransporteRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, empresa: EmpresaTransporte) -> EmpresaTransporte:
        pass

    @abstractmethod
    def buscar_por_id(self, id_transportadora: int) -> Optional[EmpresaTransporte]:
        pass

    @abstractmethod
    def buscar_por_identificacion(self, identificacion: str) -> Optional[EmpresaTransporte]:
        pass

    @abstractmethod
    def listar(self) -> List[EmpresaTransporte]:
        pass


class VehiculoRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, vehiculo: Vehiculo) -> Vehiculo:
        pass

    @abstractmethod
    def buscar_por_id(self, id_vehiculo: int) -> Optional[Vehiculo]:
        pass

    @abstractmethod
    def buscar_por_placa(self, placa: str) -> Optional[Vehiculo]:
        pass

    @abstractmethod
    def listar_por_transportadora(self, id_transportadora: int) -> List[Vehiculo]:
        pass


class ConductorRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, conductor: Conductor) -> Conductor:
        pass

    @abstractmethod
    def buscar_por_id(self, id_conductor: int) -> Optional[Conductor]:
        pass

    @abstractmethod
    def buscar_por_documento(self, num_documento: str) -> Optional[Conductor]:
        pass

    @abstractmethod
    def listar_por_transportadora(self, id_transportadora: int) -> List[Conductor]:
        pass


class DespachoRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, despacho: DespachoTransporte) -> DespachoTransporte:
        pass

    @abstractmethod
    def buscar_por_id(self, id_despacho: str) -> Optional[DespachoTransporte]:
        pass

    @abstractmethod
    def buscar_por_guia(self, numero_guia: str) -> Optional[DespachoTransporte]:
        pass

    @abstractmethod
    def buscar_por_relacion(self, id_relacion: str) -> Optional[DespachoTransporte]:
        pass

    @abstractmethod
    def listar(self) -> List[DespachoTransporte]:
        pass
