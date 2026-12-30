import { createContext, useContext, useState, useCallback } from "react";
import { CheckCircle2, XCircle, Info } from "lucide-react";

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const addToast = useCallback((message, type = "info", duration = 3000) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, message, type }]);
    setTimeout(() => {
      setToasts((t) => t.filter((x) => x.id !== id));
    }, duration);
  }, []);

  return (
    <ToastContext.Provider value={addToast}>
      {children}
      <div className="fixed bottom-6 right-6 z-[100] flex flex-col gap-2 pointer-events-none">
        {toasts.map((t) => (
          <ToastItem key={t.id} {...t} />
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used within ToastProvider");
  return ctx;
}

function ToastItem({ message, type }) {
  const styles = {
    success: "border-success/40 bg-success/10 text-success",
    error: "border-danger/40 bg-danger/10 text-danger",
    info: "border-accent/40 bg-accent/10 text-accent",
  }[type];

  const Icon = { success: CheckCircle2, error: XCircle, info: Info }[type];

  return (
    <div
      className={`pointer-events-auto animate-slide-in-right px-4 py-3 rounded-md border backdrop-blur-md shadow-card flex items-center gap-2 text-sm font-medium ${styles} bg-bg-surface`}
    >
      <Icon size={16} className="shrink-0" />
      <span>{message}</span>
    </div>
  );
}