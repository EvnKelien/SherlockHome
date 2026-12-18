import { Link, Outlet, createFileRoute } from "@tanstack/react-router";

import { useAppName } from "@/app-name";

export const Route = createFileRoute("/_app")({
  component: AppLayout,
});

const links = [
  { to: "/_app/index", label: "Tableau de bord" },
  { to: "/_app/annonces", label: "Annonces" },
  { to: "/_app/marche", label: "Marché" },
  { to: "/_app/reglages", label: "Réglages" },
] as const;

function AppLayout() {
  const appName = useAppName();
  return (
    <div className="flex min-h-full flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <Link to="/_app/index" className="text-lg font-semibold">
            🏠 {appName}
          </Link>
          <nav className="flex flex-wrap gap-1 text-sm">
            {links.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                activeProps={{ className: "bg-slate-900 text-white" }}
                className="rounded-md px-3 py-1.5 hover:bg-slate-100"
              >
                {link.label}
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
