# Hoang Maths — branded learning hub

This is a functional website prototype and starter migration, not an official school website or a complete verified replacement. The original site is untouched. Obtain Mr Hoang's approval and confirm school publishing and resource permissions before public deployment.

## Open the preview

Open `index.html` in a normal web browser. No installation or account is needed. The standalone preview is seeded with 13 course pathways and 175 topic/exam collections, including a small set of individual source links. Search, course navigation, bookmarks, HSC exam browsing, and teacher preview editing are interactive. Links to original collections preserve access to the original content. Local preview edits are browser-only; export them to a JSON backup if needed.

## Run the shared teacher workspace

Python 3.10+ is required; no extra packages for serving the app. In the folder containing `server.py`, run:

**Windows PowerShell:**
```powershell
$env:HOANG_ADMIN_PASSWORD = 'choose-a-long-unique-password'
python server.py
```
**macOS/Linux:**
```bash
export HOANG_ADMIN_PASSWORD='choose-a-long-unique-password'
python3 server.py
```
Open `http://127.0.0.1:8000/`. The teacher selects **Teacher workspace**, chooses a course and topic (or creates a topic), enters a resource name, type, URL, and the password, then selects **Publish resource**. Edits and removals are supported. On refresh, students connected to the same server receive the updated catalogue. Export JSON backs it up; Import JSON replaces the catalogue after confirmation. The server also preserves the previous catalogue as `catalog.backup.json`. Bookmarks remain device-local. Do not use the example password.

For a real public deployment, put the server behind an HTTPS reverse proxy, configure rate limiting and access controls, use a persistent volume for `catalog.json` (`HOANG_CATALOG` can point to it), and have school IT approve hosting. Set `HOANG_HOST=0.0.0.0` only for a suitable host/container. `PORT` defaults to 8000. This single-teacher prototype uses a password-protected write endpoint and atomic JSON updates; it is not a production multi-user CMS. Concurrent editors can overwrite one another, so use one editor or add version checks before multi-user use. No student accounts or personal data are required.

## Complete the source migration

The directory was manually seeded using original course and topic links visible through web indexing. Some old source pages were unreachable in the retrieval tool; a few entries intentionally point to the course index rather than an unverified specific URL. The raw Google Sites HTML could not be retrieved from the build environment, so most individual YouTube and worksheet URLs, photos, and embeds have not been migrated into the app yet. Existing files are not copied or access permissions changed.

Run on an internet-connected machine that can access the public Google Site:
```bash
python -m pip install beautifulsoup4
python migrate.py --output imported-catalog.json
```
The crawler follows the original site's internal navigation, extracts links, videos, image references and embedded resources from the main content, merges them into the catalogue without deleting manually added resources, and creates `imported-catalog-report.json`. Review failed URLs, unassigned pages, the remaining queue, duplicate labels, image permissions, and the original navigation. It does not bypass Google sign-in, replicate protected files, or guarantee every dynamic embed is detected. For pages requiring authorised access, add links manually in the teacher workspace or use an authorised export. Compare all original pages against the import before switching over.

To apply the imported catalogue, use **Teacher workspace → Import JSON** on the running server (enter the teacher password in the form first). Alternatively stop the server, back up `catalog.json`, replace it with `imported-catalog.json`, and run `python build.py` to update the offline preview. The server reads `catalog.json` at request time. `index.template.html` is the editable HTML/CSS/JS source; `logo.svg` is the original vector brand mark. `build.py` combines them and the catalogue into a portable `index.html`.

## Source and design decisions

Original source: https://sites.google.com/education.nsw.gov.au/hoangmaths/
The course names reflect the legacy source website rather than a claim of current NSW syllabus completeness. Colour palette: forest green `#104E42`, jade `#116653`, pale mint `#E5F2EB`, paper `#F7F8F5`. The H monogram uses intersecting mathematical curves. The teacher biography is paraphrased; original biography and contact form are linked. All externally hosted links retain their permissions. YouTube embeds use youtube-nocookie.com and have a direct-open fallback.
