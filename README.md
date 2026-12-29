# A year-in-review story from an Apple Photos album

A tap-through story of photos and stats, made for a phone. Photos are processed on this Mac. Nothing is uploaded until you deploy.

## From album to ready-to-deploy

Run these from the project folder.

### 1. Set up (once)

```bash
brew install uv
uv tool install --python 3.12 osxphotos
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r pipeline/requirements.txt
npm install
npm run config        # creates wrapped.config.ts if you don't have one
```

Edit `wrapped.config.ts`: names, album, personality, message, music, and which cards to show. It is gitignored.

### 2. Export from Apple Photos

This only reads your library. The app running the command needs Full Disk Access: System Settings > Privacy & Security > Full Disk Access, turn on Terminal, then quit and reopen it.

```bash
mkdir -p photos work
~/.local/bin/osxphotos export ./photos --album "ALBUM NAME" --sidecar json --skip-original-if-edited
~/.local/bin/osxphotos query --album "ALBUM NAME" --json > work/library.json
```

The second command saves Apple's place names, which the sidecars don't include. Without it, places come from GPS clusters that you name yourself.

If photos are reported missing, they are only in iCloud. In Photos, choose Settings > iCloud > Download Originals to this Mac and wait, or add `--download-missing --update` to the export command.

To name places automatically, download this town list once. Matching happens on your Mac, and no coordinates are sent anywhere:

```bash
mkdir -p work/geo && cd work/geo && for f in cities500.zip admin1CodesASCII.txt countryInfo.txt; do curl -fO https://download.geonames.org/export/dump/$f; done; cd ../..
```

`places.areas` in the config sets the names; anywhere else is named by US state or by country. `npm run scan` prints how many photos were taken at each place, and `work/places.json` adds the towns. Town data: [GeoNames](https://www.geonames.org/), CC BY 4.0.

### 3. Choose photos

```bash
npm run scan
open work/review.html
```

Keep, reject, swap and caption photos (captions appear on the top-month prints and in the montage, one per month), then click **Download selections.json** and move it here:

```bash
mv ~/Downloads/selections.json .
```

If the page lists places that need a name, add them to `places.rename` in the config and run `npm run scan` again.

### 4. Build

```bash
npm run media         # or `npm run media -- --auto` to use the suggested photos
npm run build         # fails if any output image has metadata
npm run preview       # http://localhost:4173
```

`out/` is now ready to deploy. To check it on your phone, join the same Wi-Fi and open `http://YOUR-MAC-IP:4173`. While the preview runs, anyone on that network can open it too.

Changed only text or card settings? Run `npm run build` again. Changed `customCards` photos? Run `npm run media` first.

### The look-back slideshow

`lookBack` in the config shows random photos from past trips, oldest trip first. Each entry in `places` uses a place name or `spot-` code from `places.rename`; `before` limits it to earlier photos. `npm run media` prints the photos it picked. To swap one, add its file name to `leaveOut`; for a new shuffle, change `pipeline.seed` (this also changes the suggested photos). Then run `npm run scan`, `npm run media` and `npm run build`. Set `cards.lookBack` to `false` to turn it off.

## Hosting with real password protection

A password check written in the page itself doesn't count: the image files would still be public. These options check on the server. Details checked December 2026.

| Option | Cost | What she does | Notes |
| --- | --- | --- | --- |
| **Cloudflare Workers + Access** (recommended) | Free for up to 50 users | Enters her email, then a one-time code | Can protect a free `workers.dev` address. Only emails you list get in. |
| **Netlify, password protection** | Pro plan, from about $20/month | Types one shared password | Simplest for her. Not on Free or Personal plans. |
| **Vercel, Password Protection** | Pro plan, plus $20/month per project | Types one shared password | The free option, Vercel Authentication, makes visitors log in to Vercel. |

GitHub Pages is not suitable: it has no password protection for personal sites.

Netlify's blog says `Basic-Auth` in a `_headers` file works on every plan, but its docs say Pro and Enterprise only. Don't rely on it for free.

### Cloudflare steps

The address gets its login **before** the photos go up. `npm run deploy` refuses to upload until it does.

1. `npx wrangler login`, then approve it in the browser.
2. `npm run deploy:placeholder` puts an empty page online and saves its address in `.site-url`.
3. In the Cloudflare dashboard, open Workers & Pages > `our-year` > Access and protect all traffic to this Worker. Then, in Zero Trust > Access > Applications, edit its policy so it allows only specific **emails**: yours and hers. Don't allow an email domain such as gmail.com, because that lets in everyone who uses it. New accounts don't have the emailed code turned on: add One-time PIN in Zero Trust > Integrations > Identity providers, and make sure the application accepts it.
4. `npm run deploy:check` confirms that visitors who aren't signed in get the login page.
5. `npm run deploy` builds the site, checks the login, uploads, and checks the page and photos again.

To change something later, run `npm run deploy` again. To take the site down, run `npx wrangler delete`.

Sources: [Access on workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/), [Access free plan](https://blog.cloudflare.com/teams-plans), [Netlify protection](https://docs.netlify.com/visitor-access/site-protection/), [Netlify Basic-Auth](https://docs.netlify.com/manage/security/secure-access-to-sites/basic-authentication-with-custom-http-headers), [Vercel pricing](https://vercel.com/docs/deployment-protection/usage-and-pricing)

## Privacy

- `photos/`, `work/`, `public/media/`, `selections.json`, `stats.json`, `wrapped.config.ts` and music are gitignored.
- Output images are rebuilt from raw pixels, converted to sRGB and given neutral names. Every file is checked for EXIF, GPS, XMP and color profiles.
- Coordinates stay in `work/` and are never sent anywhere. The site only contains place names.
- `noindex` and `robots.txt` ask search engines to stay away. They are not access control.

## Development

```bash
npm run fixture       # made-up photos, so you can work without real ones
npm run dev
npm test              # pipeline, card logic and types, side by side
npm run shots         # needs a build and Google Chrome; writes screenshots/
WRAPPED_DEMO=1 npm run build   # uses the example text instead of your config
```

`npm run fixture` won't replace real photos on the site unless you add `-- --force`.
