import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { EMPTY, expand, reduce } from "rxjs";
import { environment } from "../../environment";

export type MemberRole = "developer" | "reviewer";
type Role = "owner" | MemberRole;
export interface Workspace {
  id: string;
  owner_id: string;
  name: string;
  role: Role;
}
export interface Member {
  id: string;
  user_id: string;
  username: string;
  role: Role;
}

interface Page<T> {
  items: T[];
  next_cursor: string | null;
}

@Injectable({ providedIn: "root" })
export class WorkspaceApi {
  private readonly http = inject(HttpClient);
  private readonly base = environment.api + "/workspaces";

  private list<T>(url: string) {
    return this.http.get<Page<T>>(url).pipe(
      expand((page) =>
        page.next_cursor
          ? this.http.get<Page<T>>(url, {
              params: { cursor: page.next_cursor },
            })
          : EMPTY,
      ),
      reduce((rows, page) => rows.concat(page.items), [] as T[]),
    );
  }

  workspaces() {
    return this.list<Workspace>(this.base);
  }
  create(name: string) {
    return this.http.post<Workspace>(this.base, { name });
  }
  members(id: string) {
    return this.list<Member>(this.base + "/" + id + "/members");
  }
  add(id: string, userId: string, role: MemberRole) {
    return this.http.post<Member>(this.base + "/" + id + "/members", {
      user_id: userId,
      role,
    });
  }
  change(id: string, memberId: string, role: MemberRole) {
    return this.http.patch<Member>(
      this.base + "/" + id + "/members/" + memberId,
      { role },
    );
  }
  remove(id: string, memberId: string) {
    return this.http.delete<void>(
      this.base + "/" + id + "/members/" + memberId,
    );
  }
}
