import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "./app/App";
import { AuthProvider } from "./hooks/useAuth";
import { apiClient, setAccessToken } from "./services/apiClient";

function renderApp(initialEntries = ["/"]) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("PulseCircle Social Media Frontend", () => {
  beforeEach(() => {
    setAccessToken(null);
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("redirects unauthenticated visitors to /login and signs in", async () => {
    vi.spyOn(apiClient, "post").mockImplementation(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        const err = new Error("Unauthorized");
        err.response = { status: 401 };
        throw err;
      }
      if (url.includes("/auth/login/")) {
        return {
          data: {
            access: "jwt-acc-1",
            user: { id: 1, username: "alice", display_name: "Alice Rivera" },
          },
        };
      }
      return { data: {} };
    });
    vi.spyOn(apiClient, "get").mockImplementation(async (url) => {
      if (url.includes("/feed/")) {
        return { data: { next: null, previous: null, results: [] } };
      }
      return { data: {} };
    });

    renderApp(["/"]);
    expect(await screen.findByRole("heading", { name: "Sign in to PulseCircle" })).toBeInTheDocument();

    const user = userEvent.setup();
    await user.type(screen.getByLabelText("Email"), "alice@pulsecircle.local");
    await user.type(screen.getByLabelText("Password"), "DemoPass123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Your feed is quiet")).toBeInTheDocument();
  });

  it("publishes a post, toggles a reaction, and adds a comment on the feed", async () => {
    vi.spyOn(apiClient, "post").mockImplementation(async (url, body) => {
      if (url.includes("/auth/token/refresh/")) {
        return { data: { access: "jwt-acc-1" } };
      }
      if (url === "/posts/") {
        return {
          data: {
            id: 50,
            author: { id: 1, username: "alice", display_name: "Alice Rivera" },
            body: body.body,
            audience: body.audience,
            media: [],
            share_info: null,
            reaction_count: 0,
            comment_count: 0,
            viewer_reaction: null,
            created_at: "2026-12-16T12:00:00Z",
          },
        };
      }
      if (url === "/posts/50/comments/") {
        return {
          data: {
            id: 9,
            post_id: 50,
            parent_id: null,
            author: { id: 1, username: "alice" },
            body: body.body,
            replies: [],
            created_at: "2026-12-16T12:01:00Z",
          },
        };
      }
      return { data: {} };
    });
    vi.spyOn(apiClient, "put").mockResolvedValue({
      data: { id: 1, post_id: 50, user_id: 1, reaction_type: "love" },
    });
    vi.spyOn(apiClient, "get").mockImplementation(async (url) => {
      if (url.includes("/auth/me/")) {
        return { data: { id: 1, username: "alice", display_name: "Alice Rivera" } };
      }
      if (url.includes("/feed/")) {
        return { data: { next: null, previous: null, results: [] } };
      }
      if (url.includes("/posts/50/comments/")) {
        return { data: { results: [] } };
      }
      return { data: {} };
    });

    renderApp(["/"]);

    const user = userEvent.setup();
    const textarea = await screen.findByLabelText("What is on your mind?");
    await user.type(textarea, "Hello from PulseCircle!");
    await user.click(screen.getByRole("button", { name: "Post" }));

    expect(await screen.findByText("Hello from PulseCircle!")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "love" }));
    expect(await screen.findByText("1 reactions")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Comments \(0\)/i }));
    await user.type(await screen.findByLabelText("Write a comment"), "First comment!");
    await user.click(screen.getByRole("button", { name: "Send" }));

    await waitFor(() => {
      expect(screen.getByText("First comment!")).toBeInTheDocument();
    });
  });

  it("displays friend requests and accepts an incoming request", async () => {
    let accepted = false;
    let sentFrank = false;
    const postSpy = vi.spyOn(apiClient, "post").mockImplementation(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        return { data: { access: "jwt-acc-1" } };
      }
      if (url.includes("/friend-requests/11/accept/")) {
        accepted = true;
        return { data: { id: 11, status: "accepted" } };
      }
      if (url.endsWith("/friend-requests/")) {
        sentFrank = true;
        return {
          data: {
            id: 12,
            receiver: { id: 6, username: "frank", display_name: "Frank Lee" },
            status: "pending",
          },
        };
      }
      return { data: {} };
    });
    vi.spyOn(apiClient, "get").mockImplementation(async (url) => {
      if (url.includes("/auth/me/")) {
        return { data: { id: 1, username: "alice" } };
      }
      if (url.includes("/friends/suggestions/")) {
        return {
          data: {
            results: sentFrank ? [] : [{ id: 6, username: "frank", display_name: "Frank Lee" }],
          },
        };
      }
      if (url.includes("/friends/")) {
        return {
          data: {
            results: accepted ? [{ id: 2, username: "bob", display_name: "Bob Chen" }] : [],
          },
        };
      }
      if (url.includes("direction=sent")) {
        return {
          data: {
            results: sentFrank
              ? [{ id: 12, receiver: { id: 6, username: "frank", display_name: "Frank Lee" } }]
              : [],
          },
        };
      }
      if (url.includes("/friend-requests/")) {
        return {
          data: {
            results: accepted
              ? []
              : [{ id: 11, sender: { id: 2, username: "bob", display_name: "Bob Chen" } }],
          },
        };
      }
      if (url.includes("/blocks/")) {
        return { data: { results: [] } };
      }
      return { data: {} };
    });

    renderApp(["/friends"]);
    expect(await screen.findByText("Bob Chen")).toBeInTheDocument();
    expect(await screen.findByText("Frank Lee")).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Add Friend" }));
    expect(postSpy).toHaveBeenCalledWith("/friend-requests/", { receiver_id: 6 });
    expect(await screen.findByText("Friend request sent to @frank.")).toBeInTheDocument();
    expect(await screen.findByText("Sent Friend Requests (1)")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Accept" }));
    expect(await screen.findByText("Friends (1)")).toBeInTheDocument();
  });

  it("renders search results cleanly across users and posts", async () => {
    vi.spyOn(apiClient, "post").mockImplementation(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        return { data: { access: "jwt-acc-1" } };
      }
      return { data: {} };
    });
    vi.spyOn(apiClient, "get").mockImplementation(async (url) => {
      if (url.includes("/auth/me/")) {
        return { data: { id: 1, username: "alice" } };
      }
      if (url.includes("/search/users/")) {
        return { data: { results: [{ id: 2, username: "bob", display_name: "Bob Chen" }] } };
      }
      if (url.includes("/search/posts/")) {
        return {
          data: {
            results: [
              {
                id: 77,
                author: { id: 2, username: "bob", display_name: "Bob Chen" },
                body: "Hiking trail photos",
                audience: "public",
                media: [],
                reaction_count: 0,
                comment_count: 0,
                created_at: "2026-12-16T12:00:00Z",
              },
            ],
          },
        };
      }
      return { data: {} };
    });

    renderApp(["/search"]);
    expect(await screen.findByLabelText("Quick search PulseCircle")).toBeInTheDocument();
    expect(screen.getByRole("complementary", { name: "Sidebar shortcuts" })).toBeInTheDocument();
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText("Search users and posts"), "hiking");
    await user.click(screen.getByRole("button", { name: "Search" }));

    expect(await screen.findByText("Hiking trail photos")).toBeInTheDocument();
  });

  it("renders user profile pictures and cover image on profile", async () => {
    vi.spyOn(apiClient, "post").mockImplementation(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        return { data: { access: "jwt-acc-1" } };
      }
      return { data: {} };
    });
    vi.spyOn(apiClient, "get").mockImplementation(async (url) => {
      if (url.includes("/auth/me/")) {
        return {
          data: {
            id: 1,
            username: "alice",
            display_name: "Alice Rivera",
            avatar: "/media/avatars/2026/12/avatar_alice.png",
          },
        };
      }
      if (url.includes("/profiles/me/privacy/")) {
        return { data: { profile_visibility: "public", default_post_audience: "friends" } };
      }
      if (url.includes("/profiles/me/")) {
        return {
          data: {
            user_id: 1,
            username: "alice",
            display_name: "Alice Rivera",
            avatar: "/media/avatars/2026/12/avatar_alice.png",
            cover_image: "/media/covers/2026/12/cover_alice.png",
            profile_visibility: "public",
          },
        };
      }
      return { data: {} };
    });

    renderApp(["/profile"]);
    const avatarImgs = await screen.findAllByAltText("Alice Rivera profile picture");
    expect(avatarImgs.length).toBeGreaterThanOrEqual(2);
    expect(avatarImgs[0]).toHaveAttribute("src", "/media/avatars/2026/12/avatar_alice.png");
    expect(await screen.findByAltText("Alice Rivera cover photo")).toHaveAttribute(
      "src",
      "/media/covers/2026/12/cover_alice.png"
    );
  });

  it("handles verify-email and forgot-password flows cleanly", async () => {
    const postSpy = vi.spyOn(apiClient, "post").mockImplementation(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        const err = new Error("Unauthorized");
        err.response = { status: 401 };
        throw err;
      }
      if (url.includes("/auth/verify-email/")) {
        return { data: { detail: "Email verified successfully." } };
      }
      if (url.includes("/auth/password-reset/confirm/")) {
        return { data: { detail: "Password has been reset." } };
      }
      if (url.includes("/auth/password-reset/")) {
        return { data: { detail: "If an active account exists for that email, a reset link has been sent." } };
      }
      return { data: {} };
    });

    const firstRender = renderApp(["/verify-email?token=sample-token"]);
    expect(await screen.findByText("Email verified successfully.")).toBeInTheDocument();
    expect(postSpy).toHaveBeenCalledWith(
      "/auth/verify-email/",
      { token: "sample-token" },
      { skipAuth: true }
    );
    firstRender.unmount();

    renderApp(["/forgot-password"]);
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText("Account Email"), "alice@pulsecircle.local");
    await user.click(screen.getByRole("button", { name: "Send Reset Link" }));
    expect(
      await screen.findByText("If an active account exists for that email, a reset link has been sent.")
    ).toBeInTheDocument();
  });

  it("displays API failure alert when feed fails and shows WS status in messages", async () => {
    vi.spyOn(apiClient, "post").mockImplementation(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        return { data: { access: "jwt-acc-1" } };
      }
      if (url.includes("/auth/ws-ticket/")) {
        return { data: { ticket: "ws-ticket-1", expires_in: 30 } };
      }
      return { data: {} };
    });
    vi.spyOn(apiClient, "get").mockImplementation(async (url) => {
      if (url.includes("/auth/me/")) {
        return { data: { id: 1, username: "alice", display_name: "Alice Rivera" } };
      }
      if (url.includes("/feed/")) {
        const err = new Error("Feed error");
        err.response = { status: 500, data: { detail: "Feed temporarily unavailable." } };
        throw err;
      }
      if (url.includes("/conversations/10/messages/")) {
        return { data: { results: [{ id: 1, sender: { id: 2, username: "bob" }, body: "Hey!" }] } };
      }
      if (url.includes("/conversations/")) {
        return {
          data: {
            results: [{ id: 10, participants: [{ id: 1, username: "alice" }, { id: 2, username: "bob" }] }],
          },
        };
      }
      return { data: {} };
    });

    const feedView = renderApp(["/"]);
    expect(await screen.findByText("Feed temporarily unavailable.")).toBeInTheDocument();
    feedView.unmount();

    renderApp(["/messages"]);
    expect(await screen.findByText("Hey!")).toBeInTheDocument();
    expect(await screen.findByLabelText("WebSocket status")).toBeInTheDocument();
  });
});
