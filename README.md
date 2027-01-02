# IsraelFulton.github.io

Personal homepage at **https://israelfulton.com**, built with Jekyll and GitHub Pages using custom layouts, styles, and scripts.

## Local build and review

Use Ruby 3.3 and Bundler 2.6.9 (the lockfile's version):

```sh
bundle install
JEKYLL_ENV=production bundle exec jekyll build --strict_front_matter
bundle exec ruby script/check-site.rb
bundle exec jekyll serve
```

`Gemfile` targets GitHub Pages 232, matching its supported Jekyll 3.10 dependency set. Build dependencies are documented at https://pages.github.com/versions/.

The check script inspects generated HTML for broken local links and fragments, missing assets, metadata, heading structure, contact consistency, preserved routes, and accidental publication of authoring files. External services may block automated requests; review those links separately.

Build and preview the proposed branch before merging. The existing GitHub Pages deployment remains controlled by the repository's current settings; no deployment workflow is added here.

## Content structure

- `index.md`: introduction and selected projects/writing; no automatic recent-post archive.
- `_pages/`: About, Projects, Writing, and Contact; included as standalone pages so they have no synthetic publication dates or post pagination. Existing URLs are preserved.
- `_projects/`: case studies, rendered by `_layouts/project.html`.
- `_includes/project-card.html`: homepage cards for featured projects.
- `_data/writing.yml`: curated external essays/publications with real publication dates.
- `_posts/`: local posts. The original June 2025 introduction remains at `/meta/hello-world/`, labeled as an archive item.
- `_data/authors.yml`: public profile and social links; `_config.yml` holds the primary email and canonical identity.
- `feed.xml`: a summary-only Atom feed combining public projects, curated external essays, and substantive local posts. Site housekeeping notes and drafts are excluded; external essays link to their original publication URLs. Publication dates remain stable, and `last_modified_at` records substantive updates.
- `llms.txt`: a plain-Markdown index at `/llms.txt` generated automatically from `_config.yml`, `_projects/`, `_data/writing.yml`, and `_data/authors.yml` for AI agents and lightweight crawlers.
- `assets/images/social/`: editable SVG sources and 1200 × 630 PNG exports for project link previews. Update both formats together; project front matter points to the PNG and provides its alternative text and dimensions.
- `_layouts/riverside.html` provides the shared page shell. The five scenes each have their own layout. Project details, posts and the 404 page share `_layouts/article.html`.
- `assets/css/` contains the shared and page-specific styles. The illustrations in `assets/images/city/` use the same framing as the links in `_data/landmarks.yml`. The latter stores each link’s destination and percentage coordinates for desktop and mobile.
- To verify the interactions, open a project from the easel and follow “All projects” back to that sheet. Cycle the newsstand, choose a different piece from the archive, and check that the front page changes. Test the landmarks with keyboard and touch.

### Reading the ticket study charts

The ticket study opts into the native chart dialog with `chart_viewer: true`. Each figure keeps a full-size image link, dimensions, alternative text and a caption. Check zoom with + and −, fit with 0, and close with Escape. The article should retain its position and return focus to the original chart. With JavaScript off, the image links should still work.

### Motion on the easel and newsstand

The page scripts update the selection, URL and screen-reader message before sending a `sheetchange` event. Only Projects and Writing load `assets/js/pager-motion.js`. It skips the local Motion mini import for reduced motion and Data Saver. Without the module, selections change immediately.

On the easel, a path with `pathLength="1"` and `data-trace="0"` draws at the first step. At half speed, each step adds 110 ms. Use `data-tip` for matching arrowheads. Both the full and compact drawings work without these optional attributes. On the newsstand, only the previous front-page engraving is wiped away.

To check a change, page in both directions with the buttons and arrow keys, then repeat with reduced motion. The headline and links should update immediately. A linked selection should open at rest. Check both sides of the 760px drawing breakpoint.

The checked-in `assets/js/motion-mini.js` contains the MIT notice followed by the browser bundle of `export { animate } from "npm:motion@15.1.0/mini";`. To regenerate the bundle, put that line in a temporary `entry.js` and run `deno bundle --no-config --platform browser --minify --output mini.js entry.js` (Deno 2.9.8). Retain the license notice when replacing the bundle. Jekyll and GitHub Pages use the checked-in file directly.

### Add a project

Copy `_templates/project-case-study.md` into `_projects/<slug>.md`. Replace every bracketed placeholder with verified content and set `published: true` only when ready. Set `featured: true` for homepage inclusion and use `order` to control display. The project URL is `/projects/<filename>/`.

The easel and index automatically include published projects in order. New projects get a title sheet by default. For a custom drawing, add an entry keyed by slug in `_data/studio.yml` and a matching inline diagram at `_includes/studio/<slug>.svg`. Give each diagram unique element IDs.

Set `date` to the actual case-study publication date so it stays stable between builds. Write in first person about what you studied, did, and learned; choose headings that fit the work. Use two or three concrete sentences in `summary` for the shared cards. An optional `subtitle` provides a descriptive title beneath the main heading, and an optional `paper_url` links a public PDF in `llms.txt` and `Article` JSON-LD. Project dates remain in metadata, while `show_date: false` suppresses the visible date. Do not imply completed outcomes, publication, or peer review. Client identities, confidential work, private repository URLs, licensed raw records, and unapproved manuscripts do not belong in the site source or output.

The SeatData and First Amendment pages describe verified research. Keep authoring placeholders in this unpublished template only; omit unavailable resources and empty sections from public pages. No private datasets or manuscripts are copied into the repository.

### Add writing or notes

Add a verified public link, exact title, publication date, publication name, kind, and concise description to `_data/writing.yml`. The same entries supply the homepage and Writing page. Keep preferred entries first; the homepage shows the first two. Other publications can use the same format.

The newsstand opens with the most recent `kind: Essay` by publication date. The other papers follow archive order. Optional `lead` and `small` fields specify headline line breaks with a vertical bar. `engraving` selects an illustration from the four panels in reading order, numbered 0 through 3. The archive, paper links and summaries use the same entries.

For a local essay or research note, add a Markdown post in `_posts/` with a title, date, excerpt, and optional `kind: research-note`. The Notes section appears only when an entry exists. Use `kind: site-note` for housekeeping posts to keep them out of the selected work.
