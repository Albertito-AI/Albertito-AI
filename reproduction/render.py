"""Render the exercise section from checked project records, independent of JS."""
import hashlib
from html import escape
from pathlib import Path
import re
from verify import load

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / 'site' / 'projects'
def contents(rows):
    entries, options = [], []
    for name, r in sorted(rows.items(), key=lambda pair: pair[1]['title'].casefold()):
        key = 'try-' + name
        url = 'https://github.com/Albertito-AI/' + name
        title = escape(r['title'])
        options.append(f'<option value="{key}">{title}</option>')
        rev = r['revision']
        ref = r['comparison']
        links = ' · '.join(f'<a href="{url}/blob/{rev}/{f["path"]}">{f["path"]}</a>' for f in r['files'])
        files = ''.join(f'<option data-size="{f["size"]}" data-sha="{f["sha256"]}">{f["path"]}</option>' for f in r['files'])
        entries.append(f'''<details class="practice" id="{key}"><summary>{title}</summary>
<p class="challenge">{escape(r["question"])}</p>
<p class="sources">{links}</p>
<details class="worked"><summary>Compare your reasoning</summary>
<p>{escape(r["answer"])}</p><p><strong>Limit</strong> · {escape(r["limit"])}</p></details>
<div class="file-check" hidden><h3>Check a local copy</h3>
<p>Choose the original file saved from the source link. Your browser checks the bytes against <a href="{url}/tree/{rev}">revision {rev[:9]}</a>. Nothing is uploaded.</p>
<label>Recorded source<select>{files}</select></label><label>Local file<input type="file"></label>
<p aria-live="polite"></p></div>
<details class="worked"><summary>Try a comparison</summary><p>{escape(ref["task"])}</p>
<p><a href="{escape(ref["url"])}">{escape(ref["comparator"])}</a> · {escape(ref["metric"])}</p><p>{escape(ref["scope"])}</p></details>
</details>''')
    return f'''<section id="verify"><h2>Test a decision</h2>
<p>Choose an exercise and inspect the original sources. Decide what the evidence supports before opening the worked answer.</p>
<label hidden>Choose a project<select>{''.join(options)}</select></label>
{chr(10).join(entries)}
<p><a href="https://github.com/Albertito-AI/Albertito-AI/tree/main/reproduction">Offline verification and methods</a> · <a href="https://github.com/Albertito-AI/Albertito-AI/tree/main/reproduction/comparisons">Comparison results</a></p></section>'''


if __name__ == '__main__':
    p = SITE / 'index.html'
    text = p.read_text(encoding='utf-8')
    start, end = '<!-- exercise-start -->', '<!-- exercise-end -->'
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('Expected one exercise section')
    front, old = text.split(start)
    text = front + start + '\n' + contents(load()) + '\n' + end + old.split(end)[1]
    for f in ('directory.js', 'directory.css', 'check.js'):
        sha = hashlib.sha256((SITE / f).read_bytes()).hexdigest()[:12]
        text = re.sub(re.escape(f) + r'\?v=[0-9a-f]{12}', f + '?v=' + sha, text)
    p.write_text(text, encoding='utf-8')
