# Current site inventory (Wix)

Source: full automated scrape of https://www.grupelho.org on 15 December 2026 (server-rendered HTML of every route, plus Wix's public page-data JSON for each page). The extracted text is in `source/pages/`, the structured dump in `source/content.json`, the image list in `source/media.csv`, the video list in `source/videos.csv`, and the downloaded originals in `source/media/`. A human should still compare the result with the live site.

## General

- Built with Wix (meta generator: Wix.com). Canonical host is `www.grupelho.org`.
- Language: mostly Portuguese, with deliberately playful mixed spellings and words from Spanish, Italian and German. Keep these spellings exactly; they are part of the identity, not typos.
- `/sitemap.xml` returns 404. The page list below comes from the route table embedded in the home page.
- No page has a meta description. Titles follow `<page title> | Grupelho`. The favicon is the Wix default.
- The site has 74 routes: 44 pages and 30 lightboxes (pop-ups). The earlier inventory listed 10.

## Navigation

Side menu (hamburger): Início, grupelho, Quienes, Produtchones, Partiçypêichons, Extervenções, Incontri, Contato. "grupelho" opens the about pop-up; the others scroll to home page sections.

Header menu on inner pages (different labels): Quienes, Produziones, Incontri, Aktionen, Contato.

To confirm: which header label maps to which section (for example, whether "Aktionen" is "Extervenções"). The header menu was not extracted.

## Home page

In order:

- **Logo** (top right). Opens the about pop-up. There is no about text on the page itself.
- **Quienes**: 27 people. Each has a round photo inside a scribble frame, a name, and a pop-up with a bio.
- **produtchones**: 6 tiles with captions, each linking to a page: SLAM I, SLAM II, SLAM III, grupelho na pandemia: onde estou?, GRANDE FESTIVAL DE EPISTEMOLOGIAS DISSIDENTES - 2021, DISSEMINÁRIO - 2018.
- **partiçypêichons**: 6 tiles with captions. Four link to the pages 2014, 2015, 2016 and 2017. "1ª Bienal Internacional de Filosofia Prática [2018]" is a Wix-hosted video with no link. "do caos ao cais - cidade e pandemia [2020]" is a YouTube video.
- **Extervenções**: 9 tiles with captions, each linking to a page.
- **Incontri**: 9 number tiles (1, 10, 9, 8, 7, 6, 5, 4, 3). Tile 1 links to "galeria incontri"; tiles 10 down to 3 link to incontri 2013 up to incontri 2020. There is no tile 2.
- **Fala com a gente!**: form with Nome (required), Sobrenome, Email, Telefone, Mensagem, and an "Enviar" button.
- A small animated GIF at the bottom.

## Pop-ups (30)

- About text "grupelho" in three languages (PT, ES, IN), each with buttons to switch language.
- 27 member bios. Each has the name as heading and a bio text.

Pop-ups cannot be opened by URL on Wix (direct requests return 404), so they need no redirects.

## Pages (44)

| Group | Pages | Content |
| --- | --- | --- |
| Home | Início | See above |
| Incontri texts | incontri 2013 to incontri 2020 (8 pages) | Long meeting notes, text only |
| Incontri photos | galeria incontri | Gallery of 273 items (4 are videos) |
| Participations | 2014, 2015, 2016, 2017 | Video and/or photo gallery, no text |
| Extervenções | como é sua dança?, perder-se para encontrar-se, como você resiste, di vagar, como é a sua filosofia, como matar políticos com poemas, extervenção de si, sua vida passará, como você aprende | Short text (on 6 of 9) and a photo gallery; "sua vida passará" is a single video |
| Productions | SLAM 1, SLAM 2, SLAM 3, grupelho na pandemia, GFEDi, disseminario | Galleries, text, 8 YouTube videos on GFEDi |
| Not linked from the home page | 2018, 2020 do cais ao caos, galeria, Porrada no Pensamento 1ª edição | Dropped for now, see below |
| Old copies | 2014 to 2020 "backup (antigo)" (7 pages), memorias2020, 2021 | Duplicate the incontri texts, or are empty. Dropped |
| Wix leftovers | Fullscreen Page, Política de Cookies | Empty app page; untouched Wix template text. Dropped |

The Wix URL slugs do not match the page titles (for example `/cópia-como-você-resiste` is the page "di vagar"). The mapping for every page is in `source/content.json` (`wix_slug`). Use it for the redirects, not the slug text.

## Media

- 1,109 original images downloaded (1.8 GB) into `source/media/`, sorted into folders by `tools/scrape/organise_media.py` (`site/`, `members/`, `home/<section>/`, `pages/<page>/`, `dropped/<page>/`; `source/media-files.csv` maps Wix ids to files): every gallery in full (1,054 items, fetched through the site's public gallery API with `tools/scrape/fetch_galleries.py`), member photos, the logo, the page background drawing, the scribble frame and the torn-paper label behind section titles.
- Member photos are cropped by Wix. The crop rectangles are in `source/media.csv` (`wix_crop`).
- **Videos hosted on Wix**: 12 files, listed with URLs in `source/videos.csv`. All are downloaded to `source/videos/` (1.4 GB, the largest is 818 MB) and listed in `source/videos/index.csv`. Four are clips of 1 to 3 seconds inside the galeria incontri gallery. Decision: they move to YouTube, including "2020 do cais ao caos".
- **YouTube**: 8 videos on GFEDi, 1 on the home page, and a few links inside the incontri texts.
- No captions exist on gallery photos, apart from the home page tiles.

## Dropped pages (decision of 15 December 2026)

The 15 pages not linked from the home page are left out of the rebuild for now. Their content stays in `source/`. Checked for unique content:

| Page | Unique content |
| --- | --- |
| 2014 to 2019 "backup (antigo)" (6 pages) | None. The text is the same as incontri 2014 to 2019 |
| 2020 backup (antigo), memorias2020, 2021, Fullscreen Page | None. Empty |
| 2018 | None. Same video as the home tile "1ª Bienal Internacional de Filosofia Prática [2018]" |
| Política de Cookies | None. Untouched Wix template text |
| Porrada no Pensamento 1ª edição | None. Only a decorative button image |
| **galeria** | **18 photos used nowhere else** |
| **2020 do cais ao caos** | **One 24-minute Wix-hosted video (340 MB) used nowhere else.** To check by eye: whether it is the same as the YouTube video "do caos ao cais - cidade e pandemia [2020]" on the home page |

## Design

- Colours: dark olive `#443E2B` (text), sand `#BBAD84`, mid olive `#625A41`.
- Fonts: Jura (headings, menus; free, OFL). Body text uses Avenir Light, DIN Next Light, Helvetica, Futura and Brandon Grotesque. Those are commercial fonts licensed through Wix and cannot be reused; substitutes are needed.
- Background: one large drawing, shown heavily blurred and fixed behind every page.

## Inconsistencies found (kept as they are)

- Names differ between the home grid and the pop-up title: "Camila Neder" / "Camila Nader", "Débora Fantini" / "Débora Rossi", "Peterson Moreira" / "Peterson Thiago", "renata lima aspis" / "rena aspis", "Tuliola Lima" / "Tulíola Lima", "Liberia Neves" / "Libéria Neves", "Julia Campolina" / "Júlia Campolina".
- The home page shows 27 people; the earlier estimate was about 30.

## Not present

No blog, events calendar, store, donations, members area, maps, or social media links were found.

## Still to collect

- YouTube URLs for the 12 downloaded videos, once uploaded (fill the `youtube_url` column in `source/videos/index.csv`).
- Full-page screenshots of every page as visual reference (one of the home page exists so far).
- The header menu mapping.
- Any media that is in the Wix media manager but not used on a page.
