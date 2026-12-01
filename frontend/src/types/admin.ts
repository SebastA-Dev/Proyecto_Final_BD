import type { NivelAcceso } from "./auth";

export interface PaginatedResponse<T> {
  count: number;
  page: number;
  page_size: number;
  results: T[];
}

export type EstadoEmpleado = "ACTIVO" | "SUSPENDIDO" | "RETIRADO";
export type EstadoUsuario = "ACTIVO" | "BLOQUEADO" | "INACTIVO";

export interface EmpleadoRecord {
  id_empleado: number;
  id_sede: number;
  num_documento: string;
  nombre_completo: string;
  cargo: string;
  correo: string;
  estado: EstadoEmpleado;
}

export interface UsuarioRecord {
  id_usuario: number;
  id_empleado: number;
  nombre_usuario: string;
  rol: string;
  estado: EstadoUsuario;
  fecha_creacion: string;
}

export interface SedeOption {
  id_sede: number;
  nombre: string;
  ciudad?: string;
}

export interface RolTablaRegla {
  esquema: string;
  tabla: string;
  puede_select: boolean;
  puede_insert: boolean;
  puede_update: boolean;
  puede_delete: boolean;
}

export interface RolRecord {
  id_rol: number;
  codigo: string;
  nombre: string;
  descripcion: string;
  es_sistema: boolean;
  estado: "ACTIVO" | "INACTIVO";
  esquemas: Record<string, NivelAcceso>;
  tablas: RolTablaRegla[];
}

export interface AuditoriaRecord {
  id_auditoria: string;
  id_usuario: number | null;
  accion: string;
  objeto_consultado: string;
  fecha_hora: string;
}
