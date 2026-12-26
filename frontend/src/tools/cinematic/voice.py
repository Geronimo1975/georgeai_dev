#!/usr/bin/env python3
"""Studio voice for the guide in the towers (georgeai.dev hero).

  python3 tools/cinematic/voice.py

1. Reads every line the guide can say from the generated pages (run gen.py and
   translate.py first) and writes one script per language: tools/cinematic/voice/<lang>.csv
   (columns: file, text).
2. Lists the recordings that exist in pages/cinematic/assets/district/voice/<lang>/
   in voice.json. The page only ever speaks with these recordings; a text without
   one is shown as text (the browser's own voice is never used).

The guide's voice is the one in the greeting videos: HeyGen voice "Daphne",
id 812d4eea4a8442a382dcaf2dbaddbd93. Never mix in another one.
The voice engine must be the greeting's too: engine "elevenlabs", model "eleven_v3",
stability 0.5. HeyGen's plain speech tool uses another engine and sounds like a
different person; those recordings are kept, unused, in tools/cinematic/voice/alt-motor/.

Record each text in the voice service, save it as MP3 under the name in the "file"
column, put it in the language folder and run this again. The name is a hash of the
text, so a changed text never plays an outdated recording.
"""
import csv, html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGES, OUT = ROOT / 'pages/cinematic', ROOT / 'tools/cinematic/voice'
AUDIO = PAGES / 'assets/district/voice'
FAQ_USED = (0, 2, 4)   # the same three questions as chips() in district.js


def key(text):   # FNV-1a over UTF-16 code units; district.js computes the same value
    h, b = 0x811c9dc5, text.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h = ((h ^ (b[i] | b[i + 1] << 8)) * 0x01000193) & 0xffffffff
    return f'{h:08x}'


def clean(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def lines(page):
    s = page.read_text(encoding='utf-8')
    data = s[s.index('id="d-data"'):]
    data = data[:data.index('</section>')]
    out = [clean(re.search(r'data-s="hello"[^>]*>(.*?)</', data, re.S).group(1))]
    out += [f'{clean(a)}. {clean(b)}' for a, b in re.findall(r'<li[^>]*><b>(.*?)</b>\s*<span>(.*?)</span>', data, re.S)]
    faq = s[s.index('id="faq"'):]
    qa = re.findall(r'<details.*?</details>', faq[:faq.index('</section>')], re.S)
    out += [clean(re.search(r'<p\b[^>]*>(.*?)</p>', qa[i], re.S).group(1)) for i in FAQ_USED]
    return list(dict.fromkeys(out))


def main():
    index = {}
    OUT.mkdir(exist_ok=True)
    for lang in ('en', 'de', 'fr', 'ro', 'ar'):
        todo = lines(PAGES / ('' if lang == 'en' else lang) / 'index.html')
        with open(OUT / f'{lang}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(('file', 'text'))
            w.writerows((key(t) + '.mp3', t) for t in todo)
        have = {p.stem for p in (AUDIO / lang).glob('*.mp3')}
        index[lang] = sorted(have & {key(t) for t in todo})
        print(f'{lang}: {len(index[lang])}/{len(todo)} recorded, {sum(map(len, todo))} characters')
    AUDIO.mkdir(exist_ok=True)
    (AUDIO / 'voice.json').write_text(json.dumps(index) + '\n')


if __name__ == '__main__':
    main()
