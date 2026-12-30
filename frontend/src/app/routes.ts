import { Routes } from "@angular/router";
export const sections = [
  ["dashboard", "Dashboard", "Workspace overview"],
  [
    "repositories",
    "Repositories",
    "GitHub connections will appear here once installation support is available.",
  ],
  ["issues", "Issues", "Import and triage issues from connected repositories."],
  ["runs", "Agent Runs", "Follow investigation, patching and verification."],
  [
    "pull-requests",
    "Pull Requests",
    "Review changes before publishing to GitHub.",
  ],
  [
    "analytics",
    "Analytics",
    "Track verification outcomes and execution costs.",
  ],
  ["settings", "Settings", "Manage workspace access and integrations."],
] as const;
export const routes: Routes = [
  {
    path: "login",
    title: "Sign in · DevAutopilot",
    loadComponent: () => import("./login").then((m) => m.Login),
  },
  ...sections.map(([path, title, description]) => ({
    path,
    title: title + " · DevAutopilot",
    data: { title, description, path },
    loadComponent:
      path === "settings"
        ? () => import("./workspaces/settings").then((m) => m.Settings)
        : () => import("./page").then((m) => m.Page),
  })),
  { path: "**", redirectTo: "dashboard" },
];
