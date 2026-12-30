# OfflineTranslate

**Translate documents and subtitles without uploading them.**

Letters to parents, staff notices and lesson material often contain names and private details. OfflineTranslate translates them on your own computer with [Argos Translate](https://github.com/argosopentech/argos-translate).

## Features

- Translates `.txt`, `.md`, `.srt` and `.vtt` files
- Keeps headings, lists, tables, code blocks and subtitle times
- Never overwrites the original
- Blocks internet connections while it works

## Setup (needs internet once)

Python 3.12:

```
pip install argostranslate==1.11.0
argospm update
argospm install translate-en_ar
```

Change `en_ar` to the languages you need (the first is the source). Each direction is a separate download. For a computer with no internet, copy a `.argosmodel` file across and run `python offlinetranslate.py install the-file.argosmodel`. Installing the Python packages there is a separate task (see `pip download`).

## Use

```
python offlinetranslate.py languages
python offlinetranslate.py translate example-notice.txt --from en --to ar
python offlinetranslate.py translate lesson.srt --from en --to fr
```

The result is saved next to the original, for example `example-notice.ar.txt`. Use `--join-wrapped` if the text was wrapped at a fixed width.

## How it works

The program splits the file into lines and sentences and asks Argos to translate each sentence. Argos's own sentence splitters are switched off because they can download extra models while running. This relies on Argos internals, which is why the version is pinned.

## Limits

- **Machine translation can be wrong or misleading.** Have a person who knows both languages check anything important, especially dates, amounts, names, medical or legal wording and "not".
- Quality varies by language pair and has not been measured here. Some pairs are translated through English, which loses more.
- Sentences are translated one at a time, so pronouns and terms may be inconsistent.
- Markdown links and bold or italic marks inside a sentence may be damaged. Subtitle styling tags are removed, and two-line subtitles become one line.
- Word and PDF files are not supported; save them as text first.
- The network block covers Python connections only.

## Licences

The code here is [MIT](LICENSE). Argos Translate is MIT or CC0. Translation models come from different sources; check the licence of each model you use.

## Run the tests

No installs or models needed:

```
python -m unittest discover -s tests
```

## Ideas for contributions

- Word (.docx) files
- A glossary of school or office terms
- Side-by-side review file

## License

[MIT](LICENSE)
