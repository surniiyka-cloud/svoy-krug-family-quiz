"""Import editor JSON into the source tree, extracting embedded media."""
import base64, hashlib, json, mimetypes, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python scripts/import_pack.py "exported pack.json"')
    pack = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    if len(pack.get('boards', [])) != 3 or len(pack.get('questions', [])) != 120 or len(pack.get('finals', [])) != 6:
        raise ValueError('Expected 3 rounds, 120 questions and 6 final themes')
    media = ROOT / 'assets/user'
    media.mkdir(parents=True, exist_ok=True)
    for q in pack['questions'] + pack['finals']:
        for field in ('image', 'audioSrc'):
            value = q.get(field)
            if not value:
                continue
            if value.startswith('data:'):
                header, payload = value.split(';base64,', 1)
                mime = header[5:]
                if field == 'image' and mime not in ('image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/avif'):
                    raise ValueError('Unsupported image type')
                if field == 'audioSrc' and not mime.startswith('audio/'):
                    raise ValueError('Unsupported audio type')
                content = base64.b64decode(payload, validate=True)
                if len(content) > 20 * 1024 * 1024:
                    raise ValueError('Media file exceeds 20 MB')
                name = hashlib.sha256(content).hexdigest()[:24] + (mimetypes.guess_extension(mime) or '.bin')
                (media / name).write_bytes(content)
                q[field] = 'assets/user/' + name
            elif not value.startswith(('https://', 'http://')):
                target = (ROOT / value).resolve()
                if not target.is_relative_to((ROOT / 'assets').resolve()) or not target.is_file():
                    raise ValueError('Missing or unsafe local asset')
        if q.get('imageOriginal', '').startswith('data:'):
            del q['imageOriginal']
    (ROOT / 'data/questions.json').write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Imported pack. Run python scripts/build.py, then commit data/ and assets/.')

if __name__ == '__main__':
    main()
