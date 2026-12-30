"""OfflineTranslate: translate text files on your own computer with Argos Translate."""
import argparse
import os
import sys
from pathlib import Path

import documents
from offline import no_network

INSTALL_HELP = "Argos Translate is not installed. Run:  pip install argostranslate==1.11.0"
TYPES = {".txt", ".md", ".srt", ".vtt"}


class TranslateError(Exception):
    pass


class WholeText:
    """Replaces Argos sentence splitters, which may download models. We split sentences ourselves."""

    def __init__(self, pkg):
        pass

    def split_sentences(self, text):
        return [text]


def load_argos():
    os.environ["ARGOS_MODEL_PROVIDER"] = "OPENNMT"  # never a remote translation service
    os.environ["ARGOS_CHUNK_TYPE"] = "DEFAULT"
    try:
        import argostranslate.package
        import argostranslate.translate
    except ImportError:
        raise TranslateError(INSTALL_HELP) from None
    engine = argostranslate.translate
    for name in ("StanzaSentencizer", "MiniSBDSentencizer", "SpacySentencizerSmall"):
        if not hasattr(engine, name):
            raise TranslateError("This Argos Translate version is not supported. " + INSTALL_HELP)
        setattr(engine, name, WholeText)
    return argostranslate.package, engine


def find_translation(engine, source, target):
    languages = {language.code: language for language in engine.get_installed_languages()}
    if source in languages and target in languages:
        translation = languages[source].get_translation(languages[target])
        if translation:
            return translation.translate
    raise TranslateError(
        f"No installed model for {source} -> {target}. See what you have:  python offlinetranslate.py languages\n"
        f"To add one (needs internet):  argospm update  then  argospm install translate-{source}_{target}"
    )


def translate_file(path, translate, source, target, out=None, force=False, join_wrapped=False, progress=None):
    path = Path(path)
    kind = path.suffix.lower()
    if kind not in TYPES:
        raise TranslateError(f"Only {', '.join(sorted(TYPES))} files are supported.")
    result_path = Path(out) if out else path.with_name(f"{path.stem}.{target}{path.suffix}")
    if result_path.resolve() == path.resolve():
        raise TranslateError("The result would replace the original. Choose another --out name.")
    if result_path.exists() and not force:
        raise TranslateError(f"{result_path} already exists. Use --force to replace it.")
    try:
        content = path.read_text(encoding="utf-8-sig")  # line endings become \n
    except (OSError, UnicodeDecodeError) as error:
        raise TranslateError(f"Could not read {path} as UTF-8 text: {error}") from None

    translator = documents.Translator(translate, target)
    if kind in (".srt", ".vtt"):
        result = documents.translate_subtitles(content, translator, progress)
    else:
        result = documents.translate_text(content, translator, join_wrapped, progress)
    result_path.write_text(result, encoding="utf-8")
    return result_path


def show_progress(done, total):
    if done % 50 == 0:
        print(f"  {done} of {total} lines", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Translate files without sending them anywhere.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("languages", help="list installed translation models")
    add = commands.add_parser("install", help="install a downloaded .argosmodel file")
    add.add_argument("file")
    run = commands.add_parser("translate", help="translate a .txt, .md, .srt or .vtt file")
    run.add_argument("file")
    run.add_argument("--from", dest="source", required=True, help="language code, for example en")
    run.add_argument("--to", dest="target", required=True, help="language code, for example ar")
    run.add_argument("--out", help="result file (default: name.<language>.ext)")
    run.add_argument("--join-wrapped", action="store_true", help="join wrapped lines into paragraphs first")
    run.add_argument("--force", action="store_true", help="replace an existing result")
    args = parser.parse_args(argv)

    try:
        with no_network():
            package, engine = load_argos()
            if args.command == "languages":
                pairs = sorted(f"{p.from_code} -> {p.to_code}" for p in package.get_installed_packages() if p.from_code)
                print("\n".join(pairs) or "No translation models installed yet. See the README.")
            elif args.command == "install":
                if not Path(args.file).is_file():
                    raise TranslateError(f"No such file: {args.file}")
                package.install_from_path(Path(args.file))
                print("Installed.")
            else:
                translate = find_translation(engine, args.source, args.target)
                result = translate_file(args.file, translate, args.source, args.target, args.out,
                                        args.force, args.join_wrapped, show_progress)
                print("Saved", result)
                print("Machine translation. Ask someone who knows the language to check anything important.")
    except TranslateError as error:
        print(error, file=sys.stderr)
        return 1
    except Exception as error:  # damaged model files and similar engine errors
        print(f"Translation failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
