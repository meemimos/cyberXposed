# Search engines

`python3 scripts/build.py` keeps these up to date; never edit them by hand:

| File | Purpose |
|---|---|
| `index.html` head | Title, description, canonical URL, Open Graph and Twitter tags, `WebSite` and `Dataset` JSON-LD |
| `incident/<slug>/` | One page per incident with `NewsArticle` JSON-LD |
| `<year>/`, `sector/<name>/` | Landing pages with a short summary (`CollectionPage` JSON-LD). A sector needs at least 2 incidents. |
| `sitemap.xml`, `robots.txt` | Every page above; robots.txt points to the sitemap |

The site URL lives in `SITE_URL` in `scripts/pages.py`. Change it there if the domain changes.

## Register the site (maintainer, once)

### Google Search Console
1. Go to https://search.google.com/search-console and choose **Add property**, then **URL prefix**: `https://cyberxposed.vercel.app/`.
2. Verify with the **HTML tag** method: copy the `<meta name="google-site-verification" ...>` tag into the `<head>` of `src/index.html`, run `scripts/build.py`, merge, wait for the deploy, then press **Verify**.
3. Open **Sitemaps**, submit `sitemap.xml`.
4. After a few days, check **Pages** for indexing errors and **Enhancements** for structured-data warnings.

### Bing Webmaster Tools
1. Go to https://www.bing.com/webmasters and sign in.
2. Choose **Import from Google Search Console** (fastest), or add the site and verify with the `msvalidate.01` meta tag the same way as above.
3. Submit `https://cyberxposed.vercel.app/sitemap.xml` under **Sitemaps**.

### Google Dataset Search
The home page carries `Dataset` JSON-LD pointing at `data/incidents.json` and `data/incidents.csv`. Once Google has crawled it, the dataset appears at https://datasetsearch.research.google.com/ (search "cyberXposed").

## Check it
- Rich results: https://search.google.com/test/rich-results with the home page and an incident page.
- Lighthouse: Chrome DevTools > Lighthouse > SEO.
- Share previews: https://www.linkedin.com/post-inspector/ and https://cards-dev.x.com (or post in a private Slack channel).
