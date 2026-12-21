# I20: Several accounts in one browser (2026-12-21)

## Idea (user)

Testing party screens needs several players logged in at once. In Chrome, one
browser holds one login per site address, so all tabs on the same address
are the same player. Logging in with different accounts in the same browser
on the same port would be highly beneficial.

## Workarounds today

- **Different addresses for the same server.** Cookies are kept per host
  name, not per port, and each address logs in on its own. Examples: the
  nginx domain, `http://<server-IP>:5100`, `http://<server-hostname>:5100`,
  and on the server itself `localhost` and `127.0.0.1`. The login origin check
  accepts each of them.
- **Chrome profiles, a Guest window, or Incognito** (all Incognito windows
  share one extra login).
- The user tests with separate browsers and Incognito for now.

## Options discussed

- **One account per tab on one address.** Every page, API call and WebSocket
  would need to know which account a tab belongs to (for example a per-tab
  session slot instead of a single cookie). Considerable work.
- **"View as party" links** in the Parties panel: the DM sees exactly what a
  party's players see, without logging in as them. Small;
  `viewer-preview?party=` already exists.

## Status

Shelved (2026-12-21) until all other work is done.
