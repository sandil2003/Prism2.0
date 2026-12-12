"use client";

import { useCallback, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Check, ChevronDown } from "lucide-react";
import { prismSpectrum, type PrismFacetId } from "@/lib/theme/prismSpectrum";

export interface PrismSelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export type PrismSelectAccent = PrismFacetId;
export type PrismSelectSize = "sm" | "md" | "lg";

export interface PrismSelectProps {
  id?: string;
  value: string;
  onChange: (value: string) => void;
  options: readonly PrismSelectOption[];
  placeholder?: string;
  ariaLabel?: string;
  testId?: string;
  accent?: PrismSelectAccent;
  size?: PrismSelectSize;
  pill?: boolean;
  disabled?: boolean;
  className?: string;
  triggerClassName?: string;
  menuMinWidth?: number;
  align?: "left" | "right";
}

interface MenuPosition {
  top?: number;
  bottom?: number;
  left: number;
  width: number;
  placement: "bottom" | "top";
}

const SIZE_CLASSES: Readonly<Record<PrismSelectSize, { box: string; pillRadius: string; rectRadius: string }>> = {
  sm: {
    box: "min-h-[38px] px-3 py-1.5 text-[13px]",
    pillRadius: "rounded-full px-3.5",
    rectRadius: "rounded-xl",
  },
  md: {
    box: "min-h-[42px] px-3.5 py-2 text-[13px]",
    pillRadius: "rounded-full",
    rectRadius: "rounded-2xl",
  },
  lg: {
    box: "min-h-[46px] px-4 py-2.5 text-[14px] sm:text-[15px]",
    pillRadius: "rounded-full",
    rectRadius: "rounded-2xl",
  },
};

export default function PrismSelect({
  id,
  value,
  onChange,
  options,
  placeholder = "Select...",
  ariaLabel,
  testId,
  accent = "obsidian",
  size = "md",
  pill = false,
  disabled = false,
  className = "",
  triggerClassName,
  menuMinWidth,
  align = "left",
}: PrismSelectProps) {
  const generatedId = useId();
  const listboxId = `${id || generatedId}-listbox`;

  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const [isOpen, setIsOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState<number>(-1);
  const [menuPosition, setMenuPosition] = useState<MenuPosition | null>(null);

  const facet = prismSpectrum.getFacet(accent);
  const selectedOption = options.find((opt) => opt.value === value) ?? null;
  const displayText = selectedOption?.label ?? (placeholder || options[0]?.label || "");

  const computeMenuPosition = useCallback((): MenuPosition | null => {
    const trigger = triggerRef.current;
    if (!trigger || typeof window === "undefined") return null;

    const rect = trigger.getBoundingClientRect();
    const viewportH = window.innerHeight || 800;
    const viewportW = window.innerWidth || 1280;
    const gap = 6;
    const width = Math.min(
      Math.max(rect.width, menuMinWidth ?? 0),
      Math.max(160, viewportW - 16)
    );
    const spaceBelow = viewportH - rect.bottom - gap;
    const spaceAbove = rect.top - gap;
    const openUp = spaceBelow < 240 && spaceAbove > spaceBelow;
    const rawLeft = align === "right" ? rect.right - width : rect.left;
    const clampedLeft = Math.max(8, Math.min(rawLeft, viewportW - width - 8));

    if (openUp) {
      return {
        bottom: Math.max(8, viewportH - rect.top + gap),
        left: clampedLeft,
        width,
        placement: "top",
      };
    }

    return {
      top: Math.max(8, rect.bottom + gap),
      left: clampedLeft,
      width,
      placement: "bottom",
    };
  }, [align, menuMinWidth]);

  const closeMenu = useCallback(() => {
    setIsOpen(false);
    setHighlightedIndex(-1);
  }, []);

  const findNextEnabledIndex = useCallback(
    (startIndex: number, step: 1 | -1): number => {
      if (options.length === 0) return -1;
      for (let offset = 1; offset <= options.length; offset += 1) {
        const candidate = (startIndex + step * offset + options.length) % options.length;
        if (!options[candidate]?.disabled) {
          return candidate;
        }
      }
      return -1;
    },
    [options]
  );

  const openMenu = useCallback(
    (initialHighlight?: number) => {
      if (disabled || options.length === 0) return;
      const pos = computeMenuPosition();
      if (pos) setMenuPosition(pos);
      const selectedIdx = options.findIndex((o) => o.value === value && !o.disabled);
      const firstEnabledIdx = options.findIndex((o) => !o.disabled);
      const nextHighlight =
        initialHighlight !== undefined && initialHighlight >= 0
          ? initialHighlight
          : selectedIdx >= 0
            ? selectedIdx
            : firstEnabledIdx;
      setHighlightedIndex(nextHighlight);
      setIsOpen(true);
    },
    [computeMenuPosition, disabled, options, value]
  );

  const selectOption = useCallback(
    (opt: PrismSelectOption) => {
      if (opt.disabled) return;
      if (opt.value !== value) {
        onChange(opt.value);
      }
      closeMenu();
      triggerRef.current?.focus();
    },
    [closeMenu, onChange, value]
  );

  useEffect(() => {
    if (!isOpen) return;

    const handleEscapeCapture = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        closeMenu();
        triggerRef.current?.focus();
      }
    };

    const handleOutsideMouseDown = (e: MouseEvent) => {
      const target = e.target as Node | null;
      if (!target) return;
      if (triggerRef.current?.contains(target) || menuRef.current?.contains(target)) {
        return;
      }
      closeMenu();
    };

    const handleReposition = () => {
      const pos = computeMenuPosition();
      if (pos) setMenuPosition(pos);
    };

    window.addEventListener("keydown", handleEscapeCapture, true);
    document.addEventListener("mousedown", handleOutsideMouseDown);
    window.addEventListener("resize", handleReposition);
    window.addEventListener("scroll", handleReposition, true);

    return () => {
      window.removeEventListener("keydown", handleEscapeCapture, true);
      document.removeEventListener("mousedown", handleOutsideMouseDown);
      window.removeEventListener("resize", handleReposition);
      window.removeEventListener("scroll", handleReposition, true);
    };
  }, [closeMenu, computeMenuPosition, isOpen]);

  useEffect(() => {
    if (!isOpen || highlightedIndex < 0) return;
    const item = menuRef.current?.querySelector(
      `#${CSS?.escape ? CSS.escape(`${listboxId}-opt-${highlightedIndex}`) : `${listboxId}-opt-${highlightedIndex}`}`
    );
    if (item && typeof (item as HTMLElement).scrollIntoView === "function") {
      (item as HTMLElement).scrollIntoView({ block: "nearest" });
    }
  }, [highlightedIndex, isOpen, listboxId]);

  const handleTriggerKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>) => {
    if (disabled) return;

    if (!isOpen) {
      if (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openMenu();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        openMenu(findNextEnabledIndex(0, -1));
      }
      return;
    }

    if (e.key === "ArrowDown") {
      e.preventDefault();
      setHighlightedIndex((prev) => findNextEnabledIndex(prev < 0 ? -1 : prev, 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlightedIndex((prev) => findNextEnabledIndex(prev < 0 ? 0 : prev, -1));
    } else if (e.key === "Home") {
      e.preventDefault();
      setHighlightedIndex(options.findIndex((o) => !o.disabled));
    } else if (e.key === "End") {
      e.preventDefault();
      setHighlightedIndex(findNextEnabledIndex(0, -1));
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      const target = options[highlightedIndex];
      if (target && !target.disabled) {
        selectOption(target);
      } else {
        closeMenu();
      }
    } else if (e.key === "Tab") {
      closeMenu();
    }
  };

  const sizeConfig = SIZE_CLASSES[size];
  const radiusClass = pill ? sizeConfig.pillRadius : sizeConfig.rectRadius;
  const surfaceClasses = triggerClassName
    ? triggerClassName
    : "bg-[#FAF9F6] border-[#E8E6DF] text-[#161B26] hover:bg-white hover:border-[#CFCBC0]";

  const portalMenu =
    isOpen && typeof document !== "undefined"
      ? createPortal(
          <div
            ref={menuRef}
            data-testid={testId ? `${testId}-menu` : undefined}
            data-placement={menuPosition?.placement ?? "bottom"}
            style={{
              position: "fixed",
              top: menuPosition?.top,
              bottom: menuPosition?.bottom,
              left: menuPosition?.left ?? 8,
              width: menuPosition?.width ?? 200,
            }}
            onMouseDown={(e) => e.stopPropagation()}
            onClick={(e) => e.stopPropagation()}
            className="z-[70] bg-white/98 backdrop-blur-md border border-[#E8E6DF] rounded-2xl shadow-[0_20px_48px_-14px_rgba(22,27,38,0.20),0_4px_12px_-4px_rgba(22,27,38,0.06)] overflow-hidden animate-prism-dropdown font-sans"
          >
            <div className="h-[2px] w-full" style={{ background: facet.gradient }} />
            <ul
              id={listboxId}
              role="listbox"
              aria-label={ariaLabel || placeholder}
              className="max-h-60 overflow-y-auto p-1.5 space-y-0.5 prism-dropdown-scroll"
            >
              {options.map((opt, idx) => {
                const isSelected = opt.value === value;
                const isHighlighted = highlightedIndex === idx;
                return (
                  <li
                    key={`${opt.value}-${idx}`}
                    id={`${listboxId}-opt-${idx}`}
                    role="option"
                    aria-selected={isSelected}
                    aria-disabled={opt.disabled || undefined}
                    onMouseEnter={() => {
                      if (!opt.disabled) setHighlightedIndex(idx);
                    }}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={(e) => {
                      e.stopPropagation();
                      selectOption(opt);
                    }}
                    style={
                      isSelected
                        ? {
                            backgroundColor: facet.softWash,
                            color: facet.textOnSoft,
                          }
                        : undefined
                    }
                    className={`px-3 py-2 rounded-xl text-[13px] flex items-center justify-between gap-2.5 transition-colors select-none ${
                      opt.disabled
                        ? "opacity-45 cursor-not-allowed text-[#6E788C]"
                        : isSelected
                          ? "font-semibold cursor-pointer"
                          : isHighlighted
                            ? "bg-[#FAF9F6] text-[#161B26] font-medium cursor-pointer"
                            : "text-[#353D4F] font-medium hover:bg-[#FAF9F6] hover:text-[#161B26] cursor-pointer"
                    }`}
                  >
                    <span className="truncate">{opt.label}</span>
                    {isSelected && (
                      <Check
                        className="w-3.5 h-3.5 shrink-0"
                        style={{ color: facet.base }}
                        aria-hidden="true"
                      />
                    )}
                  </li>
                );
              })}
            </ul>
          </div>,
          document.body
        )
      : null;

  return (
    <div className={`relative ${className}`.trim()}>
      <button
        ref={triggerRef}
        id={id}
        data-testid={testId}
        type="button"
        role="combobox"
        aria-label={ariaLabel}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        aria-controls={isOpen ? listboxId : undefined}
        aria-activedescendant={
          isOpen && highlightedIndex >= 0 ? `${listboxId}-opt-${highlightedIndex}` : undefined
        }
        disabled={disabled}
        onClick={(e) => {
          e.stopPropagation();
          if (isOpen) {
            closeMenu();
          } else {
            openMenu();
          }
        }}
        onKeyDown={handleTriggerKeyDown}
        style={
          isOpen
            ? {
                borderColor: facet.base,
                boxShadow: `0 0 0 3px ${facet.softWash}`,
              }
            : undefined
        }
        className={`w-full flex items-center justify-between gap-2 border transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#161B26]/20 disabled:opacity-55 disabled:cursor-not-allowed ${sizeConfig.box} ${radiusClass} ${surfaceClasses}`.trim()}
      >
        <span
          className={`truncate flex-1 text-left ${
            selectedOption ? "" : "text-[#596377]"
          }`.trim()}
        >
          {displayText}
        </span>
        <ChevronDown
          size={15}
          aria-hidden="true"
          style={isOpen ? { color: facet.base } : undefined}
          className={`shrink-0 transition-transform duration-150 ${
            isOpen ? "rotate-180" : "opacity-65"
          }`}
        />
      </button>
      {portalMenu}
    </div>
  );
}
