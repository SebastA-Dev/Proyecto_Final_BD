import { AlertTriangle } from "lucide-react";
import { Modal } from "./Modal";

interface ConfirmDeleteModalProps {
  open: boolean;
  title: string;
  description: string;
  deleting: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

export function ConfirmDeleteModal({
  open,
  title,
  description,
  deleting,
  onConfirm,
  onClose,
}: ConfirmDeleteModalProps) {
  return (
    <Modal open={open} title={title} maxWidthClass="max-w-md" onClose={onClose}>
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-xl border border-red-500/30 bg-red-500/10 p-3.5 text-xs text-red-200">
          <AlertTriangle className="h-4 w-4 shrink-0 text-red-400 mt-0.5" />
          <p>{description}</p>
        </div>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            disabled={deleting}
            className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={deleting}
            className="rounded-lg bg-red-600 hover:bg-red-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
          >
            {deleting ? "Eliminando..." : "Eliminar"}
          </button>
        </div>
      </div>
    </Modal>
  );
}
