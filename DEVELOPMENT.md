# Cure Dolly `TeX`tbook: Development guide

As a reference to future me, when I inevitably put down the project and pick it
up months later.

## Tools

The TeX macro framework used in this project is [ConTeXt](https://wiki.contextgarden.net/).
The `context` executable is needed to compile the book from the source files. The
book needs ConTeXt LMTX, as installed by the [standalone installer](https://wiki.contextgarden.net/Installation),
and was last built with version 2026.12.16.

- ConTeXt macro code is checked with the built-in checker as well as with [ChkTeX](https://www.nongnu.org/chktex/),
  but these are both quite limited in what errors they're able to detect, and ChkTeX can give a lot of false positives.

Conversion of the documents from Markdown to ConTeXt was done via [Pandoc](https://pandoc.org/)
using the `scripts/convert.sh` script. Other one-off bulk transformations are
also preserved in the `scripts` directory.

Conversion of `.webp` images to PNG requires the `dwebp` executable, included in
the `webp` utilities package from [Google Developers](https://developers.google.com/speed/webp/docs/dwebp).

Taking snapshots of PDF as PNG requires `pdftoppm`, included in the [`poppler`](https://poppler.freedesktop.org/) toolkit.

The EPUB build has additional tool requirements described below.

## Workflow tasks

Repeatable shortcuts are defined as [Just](https://just.systems/) recipes for
convenience. Requires a POSIX shell.

- ```just fonts```
  - Refresh ConTeXt's font database, with the project's `fonts/` directory as `OSFONTDIR`.
    NB: fonts with the same name in your ConTeXt installation's `texmf-fonts` directory
    will take precedence.
- ```just compile <file.tex> [mode]```
  - Compile the given file in the given build mode (`print`, `epub`, or default)
    and place all outputs in `out/` directory. (The file can be one component,
    or the whole book.) Fails only on engine errors.
- ```just compile-checked <file.tex> [mode] [errors]```
  - Make an extra build pass that fails on additional error categories. The checks
    and the summary are Python modules in `build_log/`.
- ```just setup```
  - Create the Python environment for the EPUB builder.
- ```just epub <file.tex>```
  - Build and package the EPUB edition as `out/product-epub.epub`.
- ```just test```
  - Run the unit tests of the EPUB builder.
- ```just clean```
  - Delete all files in the `out/` directory.
- ```just nextfigure <image-name>```
  - Convert the given image from WEBP to PNG and save as the next incremented
    figure number in the `media/` directory.
- ```just snapshot <page> [region]```
  - Take a snapshot of a page or page region from the rendered PDF.

## EPUB edition

Requires Pandoc, Python, `pdftotext` from `poppler`, and [EPUBCheck](https://www.w3.org/publishing/epubcheck/)
which needs a Java runtime.

ConTeXt exports the book as XML in `epub` mode. `env_Epub.tex` replaces macros that only
make sense in print, and tags what the export would otherwise lose.

`just epub` runs these stages using the `epub_builder` Python module:

1. `pandoc_check`: stop unless the pinned panflute supports the installed Pandoc
2. `lost_text pdf`: stop if letters of the PDF from the same run are missing in the export
3. `export_html`: translate the export (`out/<job>-export/<job>-raw.xml`) to HTML
4. Pandoc filters the HTML with [panflute](https://scorreia.com/software/panflute/) filters
5. `lost_text epub`: stop if letters of the export are missing in the EPUB
6. Validate with EPUBCheck

Metadata including title, author, cover, and language are in `epub.yaml`, next to the
product file. Its `lang` must match the `\mainlanguage` in the product's `env_Config.tex`.
Adding a `css:` key can override the shared `epub.css` stylesheet.

The builder relies on these conventions in the sources:

- Write footnotes in place with `\footnote{...}`, not `\note` + `\footnotetext`.
- All rows in a `TABLE` must have the same number of cells, including empty ones.
- `\ruby` annotations must have either no `|`, or one part for each character; sectioning
  heads can't use `\ruby` with `|`.
- Use the custom semantic tags `\Strong` and `\Ital` instead of `\em` or `\bf`; font
  switches are lost during export.
- Fake smallcaps (`\Cap` and `\cap`) become actual capital letters in the export.

For handling a new kind of block, define a name in `env_Epub.tex`, and style its class in
`epub_builder/epub.css`.

### Screen reader a11y annotations

These have special handling in the EPUB builder and tag the text with hidden screen reader
annotations.

- `\ReadAs`: for correcting screen reader mispronunciations
  - Use on ambiguous は and へ, and misread kanji that aren't already annotated with `\ruby`.
  - The corrected pronunciation will show up as 【bracketed】text in EPUB if not using the
    book's stylesheet, like fallback `<rp>` elements.
- `\ReadAlso`: for adding a comment in the main language that only a screen reader will see
  - Use after kanji that are being discussed as ideographs.
- `\DontRead`: for hiding printed text content from the screen reader
  - Use for redundant romaji in exercises and examples.
- `\NullMorpheme`: for the empty set ⟨∅⟩ symbol, tagged so screen readers can pronounce it
- `\OmittedWord`: enhanced `\NullMorpheme`, surrounds its argument in `()` and adds a
  screen reader comment in the main language to announce it as omitted
  - Use in the translation of a Japanese sentence to represent what the zero-pronoun is
    replacing.

## Style conventions

- No hard line wrapping in source files (to more closely follow the original
  Markdown documents).
- Punctuation goes outside of quotation marks, unless part of the quotation.
- Use Oxford comma in lists of 3 or more items.
- <mark>Highlighting</mark> and `code` markup are replaced with the below text
  styles according to their purpose.
- Surround em dashes `---` with spaces to allow TeX to adjust interword glue around them.
- Surround references to written characters (graphemes) with ⟨angle brackets⟩.
- Surround references to sounds (phonemes) with /slashes/.
- For phonetic transcriptions in...
  - **English:** use IPA symbols and surround in [square brackets].
  - **Japanese (in furigana)**: use hiragana only, regardless of kun' or on'
    reading.
  - **Japanese (in body text):** use hiragana for kun' readings; katakana for
    on' readings; no brackets.
- Use conventional kanji + kana spelling for Japanese words as found in the
  [WWJDIC](https://www.edrdg.org/cgi-bin/wwwjdic/wwwjdic?1C) server. Exceptions:
  Sakura's name; some words in the very first lessons.
  - Furigana appear on only the first occurrence of a kanji reading.
  - Use rōmaji only in the context of introducing glossary terms, and for
    Japanese loan words in English context. Exception: images (frames from the
    original videos) are left as-is. Long e &rarr; ⟨ei⟩; long o &rarr; ⟨ō⟩.

| Type       | Used for | Markup example |
|------------|----------|----------------|
| *Italic* | Object references; foreign words (non-Japanese); titles of works | `The subject is \Ital{Sakura}` |
| <small>SMALL CAPS</small> | Initialisms and acronyms; first usage of glossary terms | `\cap{CE}`<br />`\Cap{subject}` |
| **Boldface** | Emphasis | `Use \Strong{sparingly} in examples` |
| Ellipsis ⟨&hellip;⟩ | Continuation | `To be continued\ldots{}` |
| 'Single quotes' | Translations and glosses | `\quote{walk}` |
| <q>Double quotes</q> | Scare quotes; direct quotations in English | `\quotation{eihongo}` |
| <ruby>Ru<rp>【</rp><rt>る</rt><rp>】</rp></ruby><ruby>by<rp>【</rp><rt>び</rt><rp>】</rp></ruby> annotations | Furigana | `\ruby{日本人}{に\|ほん\|じん}` |
| <blockquote>Blockquote</blockqote> | Longer quotations | `\startblockquote`<br />`This is a blockquote`<br />`\stopblockquote` |

| Symbol  | Used for  | Markup example |
|---------|-----------|----------------|
| ⟨Angle brackets⟩ | References to symbols or characters | (Define a custom delimited text macro) |
| [Square brackets] | English phonetic transcription | `{[}fənɛtɪks{]}` |
| Em dash ⟨&mdash;⟩ | English dash mark | `I used them --- before AI did` |
| En dash ⟨&ndash;⟩ | Numerical ranges; linking relationships | `English--Japanese translation` |
| Empty set symbol ⟨&empty;⟩ | Null subject ("zero-ga") | `\varnothing{}` |

### Japanese punctuation

Japanese text in the book should use the appropriate Japanese Unicode symbols.
When referring to Japanese punctuation marks in English body text, use halfwidth
variants and surround with ⟨angle brackets⟩.

| Usage | Unicode name | Codepoint | Glyph |
|-------|--------------|-----------|-------|
| Open parenthesis | Left black lenticular bracket | `0x3010` | 【 |
| Close parenthesis | Right black lenticular bracket | `0x3011` | 】 |
| Period | Ideographic full stop | `0x3002` | 。 |
| Comma | Ideographic comma | `0x3001` | 、 |
| Open quote | Left corner bracket | `0x300C` | 「 |
| Close quote | Right corner bracket | `0x300D` | 」 |
| Dakuten | Katakana-hiragana voiced sound mark | `0x309B` | ゛ |
| Handakuten | Katakana-hiragana semi-voiced sound mark | `0x309C` | ゜ |
| Sokuon | Katakana-hiragana prolonged sound mark | `0x30FC` | ー |
| Spacer | Katakana middle dot | `0x30FB` | ・ |
