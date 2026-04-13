import React, { ReactNode } from "react";
import Link from "next/link";
import { useRouter } from "next/router";
import { useAuthStore } from "@/hooks/useAuthStore";
import clsx from "clsx";

interface LayoutProps { children: ReactNode; title?: string; }

const NAV = [
  { href: "/dashboard",    label: "Overview",    icon: GridIcon },
  { href: "/connections",  label: "Connections", icon: DatabaseIcon },
  { href: "/extract",      label: "Extract",     icon: DownloadIcon },
  { href: "/data",         label: "Data Grid",   icon: TableIcon },
  { href: "/files",        label: "Files",       icon: FolderIcon },
];

export default function Layout({ children, title }: LayoutProps) {
  const { user, logout } = useAuthStore();
  const router = useRouter();

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  return (
    <div className="flex min-h-screen" style={{ background: "var(--surface)" }}>
      {/* ── Sidebar ── */}
      <aside
        className="flex flex-col w-56 shrink-0 border-r"
        style={{ borderColor: "var(--surface-border)", background: "var(--surface-raised)" }}
      >
        {/* Logo */}
        <div className="px-5 py-5 border-b" style={{ borderColor: "var(--surface-border)" }}>
          <div className="flex items-center gap-2">
            <span
              className="font-display font-bold text-base tracking-tight"
              style={{ color: "var(--accent)" }}
            >
              DCP
            </span>
            <span
              className="font-display font-medium text-sm"
              style={{ color: "var(--text-secondary)" }}
            >
              Platform
            </span>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
          {NAV.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={clsx("nav-item", router.pathname.startsWith(href) && "active")}
            >
              <Icon size={15} />
              {label}
            </Link>
          ))}
        </nav>

        {/* User */}
        <div className="p-3 border-t" style={{ borderColor: "var(--surface-border)" }}>
          <div className="card-overlay p-3">
            <p className="text-xs font-medium mb-0.5" style={{ color: "var(--text-primary)" }}>
              {user?.username || "—"}
            </p>
            <div className="flex items-center justify-between">
              <span
                className={clsx("badge text-xs", user?.role === "admin" ? "badge-blue" : "badge-gray")}
              >
                {user?.role || "user"}
              </span>
              <button
                onClick={handleLogout}
                className="text-xs"
                style={{ color: "var(--text-muted)" }}
              >
                Sign out
              </button>
            </div>
          </div>
        </div>
      </aside>

      {/* ── Main ── */}
      <main className="flex-1 overflow-auto">
        {title && (
          <header
            className="px-8 py-5 border-b flex items-center justify-between"
            style={{ borderColor: "var(--surface-border)" }}
          >
            <h1
              className="font-display font-semibold text-xl"
              style={{ color: "var(--text-primary)" }}
            >
              {title}
            </h1>
          </header>
        )}
        <div className="p-8 page-enter">{children}</div>
      </main>
    </div>
  );
}

/* ── Inline SVG icons (avoids icon library dep) ─────────────────────────────── */
function GridIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
      <rect x="1" y="1" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.4"/>
      <rect x="9" y="1" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.4"/>
      <rect x="1" y="9" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.4"/>
      <rect x="9" y="9" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.4"/>
    </svg>
  );
}
function DatabaseIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
      <ellipse cx="8" cy="4" rx="6" ry="2.2" stroke="currentColor" strokeWidth="1.4"/>
      <path d="M2 4v4c0 1.2 2.7 2.2 6 2.2S14 9.2 14 8V4" stroke="currentColor" strokeWidth="1.4"/>
      <path d="M2 8v4c0 1.2 2.7 2.2 6 2.2S14 13.2 14 12V8" stroke="currentColor" strokeWidth="1.4"/>
    </svg>
  );
}
function DownloadIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
      <path d="M8 2v8M5 7l3 3 3-3" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M2 12h12" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round"/>
    </svg>
  );
}
function TableIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
      <rect x="1.5" y="1.5" width="13" height="13" rx="2" stroke="currentColor" strokeWidth="1.4"/>
      <path d="M1.5 5.5h13M5.5 5.5v9" stroke="currentColor" strokeWidth="1.4"/>
    </svg>
  );
}
function FolderIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
      <path d="M2 4.5A1.5 1.5 0 013.5 3h2.379a1.5 1.5 0 011.06.44l.622.621A1.5 1.5 0 008.62 4.5H12.5A1.5 1.5 0 0114 6v5.5A1.5 1.5 0 0112.5 13h-9A1.5 1.5 0 012 11.5v-7z" stroke="currentColor" strokeWidth="1.4"/>
    </svg>
  );
}
