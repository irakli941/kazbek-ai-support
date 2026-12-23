# Publish the demo site, or roll it back

Used last: 23 Dec 2026, publishing. Rolling back has not been tried yet.

The site is the Cloudflare Worker `kazbek`: https://kazbek.iraklishelia941.workers.dev ([ADR 0016](../adr/0016-the-demo-site-is-a-cloudflare-worker.md)).

## Publish
Once: `site/.env` holds `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, as in `site/.env.example`. wrangler reads it by itself.

1. Be on `main`, up to date, with nothing changed. Once `site/wrangler.jsonc` binds `kazbek-chat`, that Worker has to stay published, or Cloudflare refuses the site ([deploy-the-chat.md](deploy-the-chat.md)).
2. `cd site && npm ci && npm run deploy`
3. Open the address. A new Worker answered 404 for its first few seconds.
4. For about 20 seconds a page can ask for files of the other version. It loads itself again, once. If it still stays bare, load it again before looking for a fault.
5. Check that the mountain draws and turns, and that the browser's console is empty.

## Roll back
`cd site && npx wrangler@4.176.1 rollback` puts the version before back. `npx wrangler@4.176.1 deployments list` shows them.

## The owner's pass
`harness/owner-pass new` makes one and gives it to the site, `harness/owner-pass open` hands it to the browser. Each browser needs it once a year. A new pass is a new version of the Worker, so when rolling back, name the version you want (`rollback <id>`), and make a new pass afterwards ([owner-pass.md](../specs/owner-pass.md)).

## Take it offline
Cloudflare dashboard, Workers & Pages, `kazbek`, Settings, Domains & Routes: switch off `workers.dev`.

## Change the token
Make a new one at https://dash.cloudflare.com/profile/api-tokens with Workers Scripts Edit for this account only, put it in `site/.env`, publish once, then delete the old one.
