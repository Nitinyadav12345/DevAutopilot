import type { Workspace } from "./workspaces/api";
import { HttpClient, HttpErrorResponse } from "@angular/common/http";
import { Injectable, inject, signal } from "@angular/core";
import { finalize, timeout } from "rxjs";
import { environment } from "../environment";

interface Session {
  user: { id: string; username: string; github_user_id: number | null };
  workspaces: Workspace[];
}

@Injectable({ providedIn: "root" })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.api + "/auth";
  readonly startUrl = this.base + "/github/start";
  readonly user = signal<Session["user"] | null>(null);
  readonly pending = signal(false);
  readonly error = signal("");

  constructor() {
    this.refresh();
  }

  refresh() {
    if (this.pending()) return;
    this.pending.set(true);
    this.error.set("");
    this.http
      .get<Session>(this.base + "/me")
      .pipe(
        timeout(8000),
        finalize(() => this.pending.set(false)),
      )
      .subscribe({
        next: (session) => this.user.set(session.user),
        error: (error: HttpErrorResponse) => {
          if (error.status === 401) this.user.set(null);
          else this.error.set("Could not check your session.");
        },
      });
  }

  logout() {
    if (this.pending()) return;
    this.pending.set(true);
    this.error.set("");
    this.http
      .post<void>(this.base + "/logout", null)
      .pipe(
        timeout(8000),
        finalize(() => this.pending.set(false)),
      )
      .subscribe({
        next: () => this.user.set(null),
        error: (error: HttpErrorResponse) => {
          if (error.status === 401) this.user.set(null);
          else this.error.set("Sign-out could not be confirmed.");
        },
      });
  }
}
