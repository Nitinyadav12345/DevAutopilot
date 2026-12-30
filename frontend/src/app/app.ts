import { Component, DestroyRef, inject, signal } from "@angular/core";
import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import { RouterLink, RouterLinkActive, RouterOutlet } from "@angular/router";
import { catchError, of, switchMap, timer } from "rxjs";
import { Activity, HealthService } from "./network";
import { AuthService } from "./auth";
import { sections } from "./routes";
import { environment } from "../environment";

@Component({
  selector: "app-status",
  template: `<span
    role="status"
    class="badge"
    [class.online]="status() === 'Online'"
    >● API {{ status() }}</span
  >`,
})
export class Status {
  status = signal("Checking…");
  constructor() {
    const health = inject(HealthService);
    timer(0, 30000)
      .pipe(
        switchMap(() => health.check().pipe(catchError(() => of(false)))),
        takeUntilDestroyed(inject(DestroyRef)),
      )
      .subscribe((ok) => this.status.set(ok ? "Online" : "Offline"));
  }
}

@Component({
  selector: "app-root",
  imports: [RouterLink, RouterLinkActive, RouterOutlet, Status],
  template: ` <header class="flex items-center justify-between">
      <div class="flex items-center gap-3">
        <button
          class="md:hidden"
          type="button"
          aria-controls="nav"
          [attr.aria-expanded]="open()"
          (click)="open.set(!open())"
        >
          ☰ Menu</button
        ><b><i>⟫</i> DevAutopilot</b>
      </div>
      <app-status />
      @if (activity.pending()) {
        <progress aria-label="Loading"></progress>
      }
    </header>
    <div class="md:flex">
      <aside
        id="nav"
        class="md:block"
        [class.hidden]="!open()"
        aria-label="Workspace"
      >
        <nav aria-label="Primary">
          <p class="eyebrow">Navigation</p>
          @for (item of sections; track item[0]) {
            <a
              [routerLink]="'/' + item[0]"
              routerLinkActive="active"
              ariaCurrentWhenActive="page"
              (click)="open.set(false)"
              ><span aria-hidden="true">{{ icons[$index] }}</span
              >{{ item[1] }}</a
            >
          }
        </nav>
        <section class="account" aria-label="Account">
          @if (auth.error()) {
            <p role="alert">{{ auth.error() }}</p>
            <button type="button" (click)="auth.refresh()">
              Check session again
            </button>
          } @else if (auth.pending()) {
            <p role="status">Updating session…</p>
          } @else if (auth.user(); as user) {
            <strong>{{ user.username }}</strong>
            <button type="button" (click)="auth.logout()">Sign out</button>
          } @else {
            <a routerLink="/login" (click)="open.set(false)"
              >Sign in with GitHub →</a
            >
          }
        </section>
        <small>{{ label }}</small>
      </aside>
      <main>
        @if (activity.error()) {
          <p role="alert">
            Something went wrong. Reload the page to try again.
          </p>
        }
        <router-outlet />
      </main>
    </div>`,
})
export class App {
  sections = sections;
  icons = ["⊞", "▤", "◎", "▷", "⑂", "▥", "⚙"];
  activity = inject(Activity);
  readonly auth = inject(AuthService);
  open = signal(false);
  label = environment.label;
}
