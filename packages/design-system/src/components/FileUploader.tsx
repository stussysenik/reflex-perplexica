import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Composer attachment control. Presentational: it surfaces each file's lifecycle
 * status (uploading / processing / ready / error, driven by the upload machine in
 * the host) and dispatches select/remove intents. Research is gated by the host
 * until every file is `ready`.
 */
export const fileUploaderVariants = cva("rxp-uploader", {
  variants: {
    state: { idle: "rxp-uploader--idle", busy: "rxp-uploader--busy" },
  },
  defaultVariants: { state: "idle" },
});

export type UploadFileStatus = "uploading" | "processing" | "ready" | "error";

export interface UploadFile {
  name: string;
  status: UploadFileStatus;
  error?: string;
}

export interface FileUploaderProps extends VariantProps<typeof fileUploaderVariants> {
  files: UploadFile[];
  accept?: string;
  disabled?: boolean;
  chatId?: string;
  onSelect?: (fileNames: string[]) => void;
  onRemove?: (name: string) => void;
  className?: string;
}

const STATUS_LABEL: Record<UploadFileStatus, string> = {
  uploading: "Uploading…",
  processing: "Processing…",
  ready: "Ready",
  error: "Failed",
};

export function FileUploader({
  files,
  accept = ".pdf,.docx,.txt",
  disabled = false,
  chatId,
  onSelect,
  onRemove,
  state = "idle",
  className,
}: FileUploaderProps) {
  return (
    <div className={cn(fileUploaderVariants({ state }), className)}>
      <label className="rxp-uploader__label">
        <input
          type="file"
          multiple
          accept={accept}
          disabled={disabled}
          className="rxp-uploader__input"
          onChange={async (e) => {
            const selectedFiles = Array.from(e.target.files ?? []);
            if (onSelect) {
              onSelect(selectedFiles.map((f) => f.name));
            }
            if (chatId) {
              const uploadPromises = selectedFiles.map(async (file) => {
                const formData = new FormData();
                formData.append("file", file);
                try {
                  await fetch(`/api/upload/${chatId}`, {
                    method: "POST",
                    body: formData,
                  });
                } catch (err) {
                  console.error("File upload error:", err);
                }
              });
              await Promise.all(uploadPromises);
            }
          }}
        />
        <span>Attach files</span>
      </label>
      <ul className="rxp-uploader__list" aria-label="Attached files">
        {files.map((f) => (
          <li key={f.name} className="rxp-uploader__file" data-status={f.status}>
            <span className="rxp-uploader__name">{f.name}</span>
            <span className="rxp-uploader__status">{STATUS_LABEL[f.status]}</span>
            <button
              type="button"
              className="rxp-uploader__remove"
              aria-label={`Remove ${f.name}`}
              onClick={() => onRemove?.(f.name)}
            >
              ×
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
