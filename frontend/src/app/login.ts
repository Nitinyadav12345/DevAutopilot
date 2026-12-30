import { Component, inject } from "@angular/core";
import { ActivatedRoute, RouterLink } from "@angular/router";
import { AuthService } from "./auth";

@Component({
  selector: "app-login",
  imports: [RouterLink],
  template: `
    <section class="card mx-auto max-w-xl">
      <p class="eyebrow">DevAutopilot account</p>
      <h1>Sign in</h1>
      @if (auth.error()) {
        <p role="alert">{{ auth.error() }}</p>
        <button class="action" type="button" (click)="auth.refresh()">
          Retry
        </button>
      } @else if (auth.pending()) {
        <p role="status">Checking session…</p>
      } @else if (auth.user(); as user) {
        <p>Signed in as {{ user.username }}</p>
        <a routerLink="/dashboard">Go to dashboard →</a>
      } @else {
        <p>
          Use your public GitHub identity. Repository connections are managed
          separately.
        </p>
        @if (reason === "unavailable") {
          <p class="mt-4" role="alert">
            GitHub sign-in is unavailable. Check the server’s OAuth
            configuration or try again later.
          </p>
        } @else if (reason === "rejected") {
          <p class="mt-4" role="alert">
            Sign-in was canceled or expired. Start again to continue.
          </p>
        }
        <a class="action" [href]="auth.startUrl">Continue with GitHub →</a>
      }
    </section>
  `,
})
export class Login {
  readonly auth = inject(AuthService);
  readonly reason = inject(ActivatedRoute).snapshot.queryParamMap.get("error");
}
