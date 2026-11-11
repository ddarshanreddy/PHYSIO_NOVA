"use client";

import * as React from "react";
import { Check, ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

interface SelectContextValue {
  value?: string;
  onValueChange: (value: string) => void;
  open: boolean;
  setOpen: React.Dispatch<React.SetStateAction<boolean>>;
  registerOption: (value: string, label: string) => void;
  unregisterOption: (value: string) => void;
  options: Map<string, string>;
  selectedLabel?: string;
  listboxId: string;
}

const SelectContext = React.createContext<SelectContextValue | null>(null);

function useSelectContext(componentName: string): SelectContextValue {
  const ctx = React.useContext(SelectContext);
  if (!ctx) {
    throw new Error(`${componentName} must be used within <Select>`);
  }
  return ctx;
}

export interface SelectProps
  extends Omit<React.HTMLAttributes<HTMLDivElement>, "onChange" | "value"> {
  value?: string;
  onValueChange?: (value: string) => void;
  disabled?: boolean;
}

function Select({
  value,
  onValueChange,
  disabled = false,
  className,
  children,
  ...props
}: SelectProps) {
  const [open, setOpen] = React.useState(false);
  const [options, setOptions] = React.useState<Map<string, string>>(() => new Map());
  const containerRef = React.useRef<HTMLDivElement>(null);
  const listboxId = React.useId();

  const registerOption = React.useCallback((optionValue: string, label: string) => {
    setOptions((prev) => {
      if (prev.get(optionValue) === label) return prev;
      const next = new Map(prev);
      next.set(optionValue, label);
      return next;
    });
  }, []);

  const unregisterOption = React.useCallback((optionValue: string) => {
    setOptions((prev) => {
      if (!prev.has(optionValue)) return prev;
      const next = new Map(prev);
      next.delete(optionValue);
      return next;
    });
  }, []);

  React.useEffect(() => {
    if (!open) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  const handleValueChange = React.useCallback(
    (nextValue: string) => {
      onValueChange?.(nextValue);
      setOpen(false);
    },
    [onValueChange]
  );

  const contextValue = React.useMemo<SelectContextValue>(
    () => ({
      value,
      onValueChange: handleValueChange,
      open,
      setOpen,
      registerOption,
      unregisterOption,
      options,
      selectedLabel: value !== undefined ? options.get(value) : undefined,
      listboxId,
    }),
    [value, handleValueChange, open, registerOption, unregisterOption, options, listboxId]
  );

  return (
    <SelectContext.Provider value={contextValue}>
      <div
        ref={containerRef}
        data-disabled={disabled}
        className={cn("relative", disabled && "pointer-events-none opacity-60", className)}
        {...props}
      >
        {children}
      </div>
    </SelectContext.Provider>
  );
}

export type SelectTriggerProps = React.ButtonHTMLAttributes<HTMLButtonElement>;

function SelectTrigger({ className, children, ...props }: SelectTriggerProps) {
  const { open, setOpen, listboxId } = useSelectContext("SelectTrigger");

  return (
    <button
      type="button"
      role="combobox"
      aria-expanded={open}
      aria-controls={listboxId}
      aria-haspopup="listbox"
      onClick={() => setOpen((prev) => !prev)}
      className={cn(
        "flex h-10 w-full items-center justify-between rounded-md border border-border bg-slate-900/60 px-3 py-2 text-sm text-foreground ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:border-primary disabled:cursor-not-allowed disabled:opacity-50 transition-colors",
        className
      )}
      {...props}
    >
      {children}
      <ChevronDown
        aria-hidden="true"
        className={cn(
          "h-4 w-4 shrink-0 text-muted-foreground transition-transform duration-200",
          open && "rotate-180"
        )}
      />
    </button>
  );
}

function SelectValue({ placeholder }: { placeholder?: string }) {
  const { selectedLabel } = useSelectContext("SelectValue");

  if (selectedLabel === undefined || selectedLabel === "") {
    return <span className="truncate text-muted-foreground">{placeholder}</span>;
  }
  return <span className="truncate">{selectedLabel}</span>;
}

function SelectContent({ className, children }: { className?: string; children: React.ReactNode }) {
  const { open, setOpen, listboxId } = useSelectContext("SelectContent");
  const contentRef = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    if (open && contentRef.current) {
      const activeItem = contentRef.current.querySelector<HTMLElement>("[data-selected='true']");
      activeItem?.scrollIntoView({ block: "nearest" });
    }
  }, [open]);

  return (
    <div
      ref={contentRef}
      id={listboxId}
      role="listbox"
      aria-hidden={!open}
      onClick={(event) => {
        if (event.target === event.currentTarget) setOpen(false);
      }}
      className={cn(
        "absolute z-50 mt-1 max-h-64 w-full min-w-[8rem] overflow-y-auto overflow-x-hidden rounded-md border border-border bg-slate-900 p-1 text-sm shadow-xl shadow-black/40 animate-in fade-in zoom-in-95 duration-150",
        !open && "hidden",
        className
      )}
    >
      {children}
    </div>
  );
}

export interface SelectItemProps extends React.HTMLAttributes<HTMLDivElement> {
  value: string;
}

function SelectItem({ value, className, children, ...props }: SelectItemProps) {
  const { value: selectedValue, onValueChange, registerOption, unregisterOption } =
    useSelectContext("SelectItem");

  const label = typeof children === "string" ? children : String(children);

  React.useEffect(() => {
    registerOption(value, label);
    return () => unregisterOption(value);
  }, [value, label, registerOption, unregisterOption]);

  const isSelected = selectedValue === value;

  return (
    <div
      role="option"
      aria-selected={isSelected}
      data-selected={isSelected}
      onClick={() => onValueChange(value)}
      className={cn(
        "relative flex w-full cursor-pointer select-none items-center rounded-sm py-2 pl-8 pr-2 text-sm outline-none transition-colors hover:bg-primary/10 hover:text-primary",
        isSelected && "bg-primary/15 text-primary font-medium",
        className
      )}
      {...props}
    >
      <span className="absolute left-2 flex h-3.5 w-3.5 items-center justify-center">
        {isSelected && <Check className="h-4 w-4" />}
      </span>
      {children}
    </div>
  );
}

export { Select, SelectTrigger, SelectValue, SelectContent, SelectItem };
