export type NivelAcceso = "NINGUNO" | "LECTURA" | "LECTURA_ESCRITURA" | "TOTAL";

export type AccionSQL = "SELECT" | "INSERT" | "UPDATE" | "DELETE";

export interface TablaPermiso {
  select: boolean;
  insert: boolean;
  update: boolean;
  delete: boolean;
}

export interface PoliticasRBAC {
  esquemas: Record<string, NivelAcceso>;
  tablas: Record<string, TablaPermiso>;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_hours: number;
  expires_in_seconds?: number;
  refresh_token?: string;
  user_id: number;
  username: string;
  rol: string;
  sede_id: number;
  tenant_id: string;
  politicas: PoliticasRBAC;
}

export interface UserProfile {
  user_id: number;
  username: string;
  rol: string;
  estado_usuario: string;
  tenant_id: string;
  id_empleado: number;
  id_sede: number;
  num_documento: string;
  nombre_completo: string;
  cargo: string;
  correo: string;
  estado_empleado: string;
  fecha_creacion: string;
  politicas: PoliticasRBAC;
}
