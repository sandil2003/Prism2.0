"use client";

import type { CSSProperties } from "react";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Calculator,
  CheckCircle2,
  ChevronDown,
  Circle,
  Clock,
  CloudUpload,
  Compass,
  Cpu,
  ExternalLink,
  Eye,
  EyeOff,
  FileScan,
  FileText,
  FileUp,
  Folder,
  FolderOpen,
  Gauge,
  GitFork,
  Home,
  Inbox,
  Layers,
  LayoutGrid,
  Link2,
  ListOrdered,
  LogOut,
  Menu,
  NotebookPen,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Search,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  Volume2,
  VolumeX,
  X,
  type LucideIcon,
} from "lucide-react";

export type PrismIconName =
  | "account_tree"
  | "activity"
  | "add"
  | "arrow_back"
  | "arrow_forward"
  | "arrow_outward"
  | "auto_awesome"
  | "calculate"
  | "check_circle"
  | "clock"
  | "close"
  | "cloud_upload"
  | "cpu"
  | "delete"
  | "description"
  | "document_scanner"
  | "edit_note"
  | "error"
  | "expand_more"
  | "explore"
  | "folder"
  | "folder_open"
  | "format_list_numbered"
  | "gauge"
  | "grid_view"
  | "home"
  | "inbox"
  | "library_books"
  | "link"
  | "logout"
  | "menu"
  | "open_in_new"
  | "pause"
  | "play_arrow"
  | "radio_button_unchecked"
  | "refresh"
  | "search"
  | "south"
  | "tune"
  | "upload_file"
  | "visibility"
  | "visibility_off"
  | "volume_off"
  | "volume_up"
  | "warning"
  | "workspaces";

const ICON_MAP: Readonly<Record<PrismIconName, LucideIcon>> = {
  account_tree: GitFork,
  activity: Activity,
  add: Plus,
  arrow_back: ArrowLeft,
  arrow_forward: ArrowRight,
  arrow_outward: ArrowUpRight,
  auto_awesome: Sparkles,
  calculate: Calculator,
  check_circle: CheckCircle2,
  clock: Clock,
  close: X,
  cloud_upload: CloudUpload,
  cpu: Cpu,
  delete: Trash2,
  description: FileText,
  document_scanner: FileScan,
  edit_note: NotebookPen,
  error: AlertCircle,
  expand_more: ChevronDown,
  explore: Compass,
  folder: Folder,
  folder_open: FolderOpen,
  format_list_numbered: ListOrdered,
  gauge: Gauge,
  grid_view: LayoutGrid,
  home: Home,
  inbox: Inbox,
  library_books: BookOpen,
  link: Link2,
  logout: LogOut,
  menu: Menu,
  open_in_new: ExternalLink,
  pause: Pause,
  play_arrow: Play,
  radio_button_unchecked: Circle,
  refresh: RefreshCw,
  search: Search,
  south: ArrowDown,
  tune: SlidersHorizontal,
  upload_file: FileUp,
  visibility: Eye,
  visibility_off: EyeOff,
  volume_off: VolumeX,
  volume_up: Volume2,
  warning: AlertTriangle,
  workspaces: Layers,
};

export interface PrismIconProps {
  name: PrismIconName | string;
  size?: number;
  strokeWidth?: number;
  className?: string;
  style?: CSSProperties;
}

/**
 * Tree-shakable SVG icon adapter backed by lucide-react, eliminating the
 * external Google Fonts Material Symbols stylesheet download.
 */
export default function PrismIcon({
  name,
  size = 18,
  strokeWidth = 1.9,
  className = "",
  style,
}: PrismIconProps) {
  const IconComponent = ICON_MAP[name as PrismIconName] ?? Sparkles;
  return (
    <IconComponent
      size={size}
      strokeWidth={strokeWidth}
      aria-hidden="true"
      className={`inline-block shrink-0 ${className}`.trim()}
      style={style}
    />
  );
}