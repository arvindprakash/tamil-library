# தமிழ் நூலகம் · Tamil Library

A website with 1,201 Tamil books. Each one has an ordinary reading page and a 3D edition with turning pages.
It is made of static files only, with no database or server code.

| Folder | What it holds |
|---|---|
| `docs/` | The website: home page, `book/` reading pages, and `3d/` (3D reader and its EPUB files) |
| `tools/` | Python scripts that build the pages from Project Madurai files |
| `reader/` | The changes made to Bookworm for this library |

## Run it on your computer

```
cd docs
python -m http.server 8000
```

Then open http://localhost:8000

## Put it on web hosting

Upload everything inside `docs/` to any folder on the host. Folders need permission 755 and files 644.
`python tools/make_zip.py docs library.zip` makes a zip with those permissions.

## Rebuild the books

Needs Python 3 and `pip install lxml`. `SOURCE` is a folder with Project Madurai's `pmuni*.html` files and
`pmworks.html`, its list of works.

```
python tools/make_library.py SOURCE docs
python tools/build_site.py docs
python tools/make_3d.py docs
```

## Rebuild the 3D reader

Needs Node.js 24.

```
git clone https://github.com/resarytrew/bookworm && cd bookworm
git checkout 17c0bbc4b4ea15f48a03af45c464e55ec4ac67a9
git apply ../reader/tamil-library-bookworm.patch
npm ci
BOOKWORM_BASE_PATH=/3d npm run build:pages
python3 ../reader/portable.py site/out
```

Copy `site/out` into `docs/3d`, keeping `docs/3d/books` and `docs/3d/.htaccess`, then run
`python tools/fix_folder_address.py docs`.

## Credits

- **Texts:** [Project Madurai](https://www.projectmadurai.org/), an open, voluntary initiative that publishes Tamil
  works free on the internet. Its files may be distributed freely provided the header page is kept intact, so every
  book here carries its original notice. Rights in individual works stay with their owners.
- **3D reader:** based on [Bookworm](https://github.com/resarytrew/bookworm), MIT licence. See `docs/3d/LICENSE.txt`
  and `docs/3d/third-party-notices.txt`.
- **Fonts:** Noto Serif Tamil and Anek Tamil, SIL Open Font License.
