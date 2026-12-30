import { provideHttpClient } from "@angular/common/http";
import {
  HttpTestingController,
  provideHttpClientTesting,
} from "@angular/common/http/testing";
import { ComponentFixture, TestBed } from "@angular/core/testing";
import { provideRouter } from "@angular/router";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { Settings } from "./settings";
import { routes } from "../routes";
import { Member, Workspace } from "./api";

const base = "/api/v1/workspaces";
const workspace: Workspace = {
  id: "team",
  name: "Core",
  owner_id: "me",
  role: "owner",
};
const owner: Member = {
  id: "first",
  user_id: "me",
  username: "owner",
  role: "owner",
};
const peer: Member = {
  id: "second",
  user_id: "peer",
  username: "Sarah",
  role: "developer",
};
const list = base + "/team/members";

describe("Workspace settings", () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<Settings>;
  let root: HTMLElement;
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(Settings);
    root = fixture.nativeElement;
    fixture.detectChanges();
  });
  afterEach(() => http.verify());

  function session(items: Workspace[]) {
    http
      .expectOne("/api/v1/auth/me")
      .flush({ user: { id: "me", username: "owner" }, workspaces: items });
    fixture.detectChanges();
    http.expectOne(base).flush({ items, next_cursor: null });
    fixture.detectChanges();
  }
  function click(label: string) {
    const button = Array.from(root.querySelectorAll("button")).find(
      (b) => b.textContent.trim() === label,
    );
    expect(button).toBeDefined();
    button!.click();
    fixture.detectChanges();
  }

  it("avoids workspace requests before authentication", () => {
    http
      .expectOne("/api/v1/auth/me")
      .flush({}, { status: 401, statusText: "Unauthorized" });
    fixture.detectChanges();
    expect(root.querySelector("a")?.getAttribute("href")).toBe("/login");
    expect(root.querySelector("form")).toBeNull();
  });

  it("creates a workspace then adds, changes and removes a member", () => {
    session([]);
    root.querySelector("input")!.value = " Core ";
    click("Create");
    const creation = http.expectOne({ url: base, method: "POST" });
    expect(creation.request.body).toEqual({ name: "Core" });
    creation.flush(workspace);
    http.expectOne(list).flush({ items: [owner], next_cursor: null });
    fixture.detectChanges();
    expect(root.textContent).not.toContain("Remove");
    root.querySelector<HTMLInputElement>('input[autocomplete="off"]')!.value =
      "peer";
    click("Add member");
    const add = http.expectOne({ url: list, method: "POST" });
    expect(add.request.body).toEqual({ user_id: "peer", role: "developer" });
    add.flush(peer);
    fixture.detectChanges();
    click("Make reviewer");
    const change = http.expectOne({ url: list + "/second", method: "PATCH" });
    expect(change.request.body).toEqual({ role: "reviewer" });
    change.flush({ ...peer, role: "reviewer" });
    fixture.detectChanges();
    expect(root.querySelector("ul")?.textContent).toContain("reviewer");
    click("Remove");
    http.expectNone(list + "/second");
    click("Confirm removal");
    http
      .expectOne({ url: list + "/second", method: "DELETE" })
      .flush(null, { status: 204, statusText: "No Content" });
    fixture.detectChanges();
    expect(root.querySelector("ul")?.textContent).not.toContain("Sarah");
  });

  it.each(["developer", "reviewer"] as const)(
    "keeps %s access read-only and clears revoked data",
    (role) => {
      session([{ ...workspace, role }]);
      http.expectOne(list).flush({ items: [owner], next_cursor: "next" });
      http
        .expectOne(list + "?cursor=next")
        .flush({ items: [peer], next_cursor: null });
      fixture.detectChanges();
      expect(root.textContent).toContain("Sarah");
      expect(root.textContent).not.toContain("Add member");
      expect(root.querySelector("li button")).toBeNull();
      click("Reload");
      http.expectOne(base).flush({ items: [], next_cursor: null });
      fixture.detectChanges();
      expect(root.textContent).not.toContain("Sarah");
    },
  );

  it("resets the roster and unfinished member form when switching teams", () => {
    session([workspace, { ...workspace, id: "other", name: "Second team" }]);
    http.expectOne(list).flush({ items: [owner, peer], next_cursor: null });
    fixture.detectChanges();
    const account = root.querySelector<HTMLInputElement>(
      'input[autocomplete="off"]',
    )!;
    account.value = "pending-user";
    const picker = root.querySelector("select")!;
    picker.value = "other";
    picker.dispatchEvent(new Event("change"));
    fixture.detectChanges();
    expect(account.value).toBe("");
    expect(root.textContent).not.toContain("Sarah");
    http
      .expectOne(base + "/other/members")
      .flush({ items: [owner], next_cursor: null });
    fixture.detectChanges();
    expect(picker.value).toBe("other");
  });

  it("clears stale controls on access denial", () => {
    session([workspace]);
    http.expectOne(list).flush({ items: [owner, peer], next_cursor: null });
    fixture.detectChanges();
    click("Make reviewer");
    http
      .expectOne(list + "/second")
      .flush({}, { status: 403, statusText: "Forbidden" });
    fixture.detectChanges();
    expect(root.querySelector("[role=alert]")?.textContent).toContain("access");
    expect(root.textContent).not.toContain("Sarah");
  });
});
