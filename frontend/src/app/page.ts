import { Component, inject } from "@angular/core";
import { ActivatedRoute, RouterLink } from "@angular/router";
import { sections } from "./routes";

@Component({
  selector: "app-page",
  imports: [RouterLink],
  template: `
    <p class="eyebrow">Workspace</p>
    <h1>{{ page["title"] }}</h1>
    @if (page["path"] === "dashboard") {
      <section class="hero">
        <svg aria-hidden="true" viewBox="0 0 300 200">
          <g fill="none" stroke="currentColor" stroke-width="3">
            <path
              d="M45 150H105Q130 150 130 125V75Q130 50 155 50H255M45 150H255"
            />
            @for (
              point of [
                [45, 150],
                [255, 50],
                [255, 150],
                [130, 100],
              ];
              track $index
            ) {
              <circle
                [attr.cx]="point[0]"
                [attr.cy]="point[1]"
                r="10"
                fill="#0e2327"
              />
            }
          </g>
        </svg>
        <p class="eyebrow">Project foundation</p>
        <h2>From issue to pull request</h2>
        <p>
          Start with a repository. GitHub connections and automated runs are
          planned for upcoming releases.
        </p>
        <a routerLink="/repositories">Explore repositories →</a>
      </section>
      <h2 class="mt-10">Development workflow</h2>
      <div class="grid gap-4 md:grid-cols-3">
        @for (section of workflow; track section[0]) {
          <a class="card" [routerLink]="'/' + section[0]"
            ><span class="eyebrow">0{{ $index + 1 }} / Planned</span>
            <h3>{{ section[1] }} ↗</h3>
            <p>{{ section[2] }}</p></a
          >
        }
      </div>
    } @else {
      <section class="card">
        <p class="eyebrow">Planned feature</p>
        <h2>{{ page["description"] }}</h2>
        <a routerLink="/dashboard">← Back to dashboard</a>
      </section>
    }
  `,
})
export class Page {
  page = inject(ActivatedRoute).snapshot.data;
  workflow = sections.slice(2, 5);
}
