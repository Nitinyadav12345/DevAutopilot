import { HttpErrorResponse } from "@angular/common/http";
import {
  Component,
  DestroyRef,
  ElementRef,
  inject,
  signal,
  viewChild,
} from "@angular/core";
import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import { RouterLink } from "@angular/router";
import { Observable, timeout } from "rxjs";
import { AuthService } from "../auth";
import { Member, MemberRole, Workspace, WorkspaceApi } from "./api";

@Component({
  selector: "app-workspace-manager",
  templateUrl: "./manager.component.html",
  styleUrl: "./manager.css",
})
export class WorkspaceManager {
  private readonly api = inject(WorkspaceApi);
  private readonly auth = inject(AuthService);
  private readonly destroy = inject(DestroyRef);
  private readonly addForm = viewChild<ElementRef<HTMLFormElement>>("addForm");
  readonly workspaces = signal<Workspace[]>([]);
  readonly current = signal<Workspace | undefined>(undefined);
  readonly members = signal<Member[]>([]);
  readonly busy = signal(false);
  readonly error = signal("");
  readonly notice = signal("");
  readonly confirming = signal("");

  constructor() {
    this.reload();
  }

  private run<T>(request: Observable<T>, success: (result: T) => void) {
    if (this.busy()) return;
    this.busy.set(true);
    this.error.set("");
    this.notice.set("");
    this.confirming.set("");
    request.pipe(timeout(15000), takeUntilDestroyed(this.destroy)).subscribe({
      next: (result) => {
        this.busy.set(false);
        success(result);
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        if (err.status === 401) {
          this.auth.refresh();
          return;
        }
        if (err.status === 403 || err.status === 404) {
          this.current.set(undefined);
          this.members.set([]);
          this.workspaces.set([]);
          this.error.set(
            "Check your workspace access and the account ID, then reload.",
          );
        } else if (err.status === 409) {
          this.error.set(
            "This account is already a member or the owner cannot be changed.",
          );
        } else if (err.status === 400) {
          this.error.set("Check the workspace name, account ID and role.");
        } else {
          this.error.set(
            "Could not confirm the workspace details. Reload before retrying.",
          );
        }
      },
    });
  }

  reload() {
    const id = this.current()?.id;
    this.current.set(undefined);
    this.members.set([]);
    this.run(this.api.workspaces(), (items) => {
      this.workspaces.set(items);
      const selected = items.find((item) => item.id === id) ?? items[0];
      if (selected) this.select(selected.id);
    });
  }

  select(id: string) {
    const workspace = this.workspaces().find((item) => item.id === id);
    if (!workspace || this.busy()) return;
    this.addForm()?.nativeElement.reset();
    this.members.set([]);
    this.current.set(workspace);
    this.run(this.api.members(id), (members) => this.members.set(members));
  }

  create(input: HTMLInputElement) {
    const name = input.value.trim();
    if (!name) {
      this.error.set("Enter a workspace name.");
      return;
    }
    this.run(this.api.create(name), (workspace) => {
      input.value = "";
      this.workspaces.update((items) => [workspace, ...items]);
      this.select(workspace.id);
    });
  }

  add(workspace: Workspace, input: HTMLInputElement, role: string) {
    if (role !== "developer" && role !== "reviewer") return;
    this.run(this.api.add(workspace.id, input.value.trim(), role), (member) => {
      this.members.update((items) => [...items, member]);
      input.value = "";
      this.notice.set(member.username + " added as " + member.role + ".");
    });
  }

  change(workspace: Workspace, member: Member) {
    const role: MemberRole =
      member.role === "developer" ? "reviewer" : "developer";
    this.run(this.api.change(workspace.id, member.id, role), (updated) => {
      this.members.update((items) =>
        items.map((item) => (item.id === updated.id ? updated : item)),
      );
      this.notice.set(updated.username + " is now a " + updated.role + ".");
    });
  }

  remove(workspace: Workspace, member: Member) {
    this.run(this.api.remove(workspace.id, member.id), () => {
      this.members.update((items) =>
        items.filter((item) => item.id !== member.id),
      );
      this.notice.set(member.username + " removed.");
    });
  }
}

@Component({
  selector: "app-settings",
  imports: [WorkspaceManager, RouterLink],
  template: `
    <p class="eyebrow">Settings</p>
    <h1>Workspaces</h1>
    @if (auth.pending()) {
      <p role="status">Checking session…</p>
    } @else if (auth.error()) {
      <p role="alert">{{ auth.error() }}</p>
      <button type="button" (click)="auth.refresh()">Retry</button>
    } @else if (auth.user(); as user) {
      <section class="card mb-5">
        <p class="eyebrow">Your account ID</p>
        <code class="block my-3 select-all break-all">{{ user.id }}</code>
        <p>Share this ID with a workspace owner to join their team.</p>
      </section>
      <app-workspace-manager />
    } @else {
      <section class="card">
        <h2>Manage your team</h2>
        <p>Sign in to create a workspace or manage membership.</p>
        <a class="action" routerLink="/login">Sign in with GitHub →</a>
      </section>
    }
  `,
})
export class Settings {
  readonly auth = inject(AuthService);
}
