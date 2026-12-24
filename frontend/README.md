# Frontend

Vue 3 and TypeScript. Ask questions, search passages, and list, add, edit or delete documents.
Everyone can edit their profile, and administrators can also invite people.

## Run

```bash
make web-install        # from the repository root
make dev                # the API, in another terminal
make web-dev            # http://localhost:5173
```

The dev server sends `/v1` to `http://127.0.0.1:8000`. To use another API, copy `.env.example`
to `.env.local`.

`make web-check` runs everything that must pass before a commit. While working, `npm run
test:watch` and `npm run test:coverage` are useful too.

## The first administrator

Only administrators can invite people, so the first one needs a token from the command line:

```bash
curl -s http://127.0.0.1:8000/v1/auth/invitations \
  -H "Authorization: Bearer $(make -s token USER_ID=setup ROLES=admin)" \
  -H 'Content-Type: application/json' \
  -d '{"email": "you@example.com", "full_name": "Your Name", "position": "admin"}'
```

Then open `http://localhost:5173/accept-invitation#token=<invitation_token>`.

## Layout

| Path                    | Contents                                                            |
| ----------------------- | ------------------------------------------------------------------- |
| `src/app/create-app.ts` | Wires everything together, like `app/main.py`                       |
| `src/app/router.ts`     | Routes, and the permission each one needs                           |
| `src/api/`              | The API client, its errors, and types generated from `openapi.json` |
| `src/features/`         | One folder per feature: pages, components, logic and tests          |
| `src/shared/`           | Form handling and UI components; may not import from features       |
| `src/test/`             | Mounts the real app for tests, with only the network faked          |

To add a page: a component in its feature folder and one entry in `src/app/router.ts`. To show a
table: `src/shared/ui/DataTable.vue`, with a list of columns and a slot for each cell that is more
than text. To call a new endpoint: `make openapi web-api`, then one function in `src/api/client.ts`.

## Decisions

- **The API contract is generated.** `src/api/schema.d.ts` comes from `openapi.json`, and
  `make web-check` fails when it is out of date.
- **Roles are copied from `config.yaml`** into `src/features/auth/permissions.ts`, because the API
  does not expose them. A test compares the two. They only decide what the UI shows; the API
  enforces permissions. A deployment with other roles needs a matching build.
- **The access token is in `sessionStorage`.** It survives a reload and disappears with the tab.
  A script injected into the page could read it, so answers and documents are rendered without raw HTML or
  images, and `v-html` is a lint error outside `MarkdownText.vue`. An HttpOnly cookie would be
  safer, but needs support in the API.
- **Server data is in TanStack Query, not in a store.** The cache is emptied when a session ends,
  since the next user may see fewer documents.

## Deployment

`npm run build` writes static files to `dist/`. Serve them from the same origin as the API: send
`/v1` to the API, and answer unknown paths with `index.html`. The API sets no CORS headers, so
another origin does not work.
