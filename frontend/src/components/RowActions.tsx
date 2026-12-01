import { Pencil, Trash2 } from "lucide-react";
import { PermissionGate } from "./PermissionGate";

interface RowActionsProps {
  esquema: string;
  tabla: string;
  onEdit?: () => void;
  onDelete?: () => void;
}

export function RowActions({ esquema, tabla, onEdit, onDelete }: RowActionsProps) {
  return (
    <td className="py-2.5 px-4 text-right whitespace-nowrap">
      <div className="inline-flex items-center gap-1.5">
        {onEdit && (
          <PermissionGate access={{ esquema, tabla, accion: "UPDATE" }}>
            <button
              type="button"
              onClick={onEdit}
              title="Editar registro"
              className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2 py-1 text-[11px] text-slate-200"
            >
              <Pencil className="h-3 w-3 text-blue-400" />
              Editar
            </button>
          </PermissionGate>
        )}
        {onDelete && (
          <PermissionGate access={{ esquema, tabla, accion: "DELETE" }}>
            <button
              type="button"
              onClick={onDelete}
              title="Eliminar registro"
              className="inline-flex items-center gap-1 rounded-md border border-red-500/30 bg-red-500/10 hover:bg-red-500/20 px-2 py-1 text-[11px] text-red-300"
            >
              <Trash2 className="h-3 w-3" />
              Eliminar
            </button>
          </PermissionGate>
        )}
      </div>
    </td>
  );
}
