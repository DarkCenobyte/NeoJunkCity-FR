"""Generate LoadWords from the local scene table, preserving lookup keys."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
entries = json.loads((here/'scene.json').read_text(encoding='utf-8-sig'))
seen = set()
lines = ['namespace NJC { public static partial class FrenchCredits { static void LoadWords() {']
for row in entries:
    mode, source, fr = row['mode'], row['source'], row['fr']
    if mode not in ('ui','speech','label','chat','word') or (mode,source) in seen:
        raise ValueError(f'Clé invalide ou en double : {mode} / {source}')
    if not all(isinstance(x,str) and x.strip() for x in (source,fr)):
        raise ValueError(f'Texte absent : {source}')
    seen.add((mode,source))
    args = ', '.join(json.dumps(s,ensure_ascii=False) for s in (source,fr))
    lines.append(f'{mode}.Add({args});')
lines.append('} } }')
(here/'Words.g.cs').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
