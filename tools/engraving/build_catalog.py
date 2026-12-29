"""Build an index of score notes. Keep library paths and scans in the local viewer only."""
import argparse
import json
from pathlib import Path
import re

REPO = Path(__file__).resolve().parents[2]
BASE = REPO / 'docs/engraving/corpus'
PRIVATE = REPO / 'tmp/engraving/corpus'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def score_example(library, note, number):
    text = (library / note).read_text(encoding='utf-8').partition('<!-- research-notes -->')[0]
    match = re.search(rf"^## {number}\s+([^\n]+)\n\n([^\n]+)", text, re.MULTILINE)
    if not match:
        raise ValueError(f'No reading example for {number} in {note}')
    return match.groups()


def catalog(base, private):
    inventory = read_json(base / 'inventory.json')
    review = read_json(base / 'reviews.json')
    records = read_json(base.parent / 'progress.json')['corpus']['closeout_records']
    complete = {r['id']: r for r in review['scores']}
    partial = {r['id']: r for r in review.get('partial_scores', [])}
    comparisons = {}
    for name in {r['note'] for r in [*complete.values(), *partial.values()]}:
        text = (base / name).read_text(encoding='utf-8').partition('<!-- research-notes -->')[0]
        prompt = re.search(r'^\*\*对照着读。\*\* (.+)$', text, re.MULTILINE)
        if prompt:
            comparisons[name] = re.sub(r'\[(A\d{3})\]\(#a\d{3}\)', r'\1', prompt[1])
    lines = [
        f'# {inventory["score_count"]} 份钢琴谱，按曲名找例子', '',
        '在页内搜曲名或编号。点曲名看这份谱最值得借鉴的一处，点右栏可展开初读记录。'
        '页码从原 PDF 的第 1 页开始，一行包括钢琴上下两行谱表。', '',
        f'原谱共 {inventory["total_pages"]} 页，已读完 {len(complete)} 份。'
        '想边读边看谱，可用[本机对照目录](../../ENGRAVING_SKILL.md)。', '',
        '[研究进度](../STATUS_AND_ROADMAP.md) · [文件清单](inventory.json) · '
        '[初读页码](reviews.json) · [原件核对](verification.json)', '',
        '| 编号 | 曲名与读谱判断 | 页数 | 初读 |', '| --- | --- | ---: | --- |',
    ]
    cards = []
    for score in inventory['scores']:
        number = score['id']
        row = complete.get(number) or partial.get(number)
        state = 'read' if number in complete else 'partial' if row else 'pending'
        note = records.get(number, {}).get('note')
        title, explanation = (score_example(base.parent, note, number) if note else
                              (Path(score['relative_path']).stem, '还没有这份谱的读谱建议。'))
        anchor = '#' + number.lower()
        name = title.replace('|', '&#124;')
        if note:
            name = f'[{name}](../{note}{anchor})'
        first = '—'
        if row:
            group = Path(row['note']).stem.removeprefix('READING_')
            label = f'第 {int(group)} 组' if group.isdigit() else '分章导读'
            first = f'[{label}]({row["note"]}{anchor})'
        lines.append(f'| {number} | {name} | {score["pages"]} | {first} |')
        card = dict(id=number, title=title, advice=explanation, pages=score['pages'], state=state,
                    comparison=comparisons.get(row['note'], '') if row else '',
                    topics=row['topics'] if row else [], filename=score['relative_path'] if private else '')
        # Jump only to a page explicitly mentioned by the author of the note.
        page = re.search(r'第\s*(\d+)\s*页', explanation)
        card['page'] = int(page[1]) if page else 1
        if not 1 <= card['page'] <= score['pages']:
            raise ValueError(f'Page outside {number}: {card["page"]}')
        if state == 'partial':
            card['read_pages'] = len(row['screened_pages'])
        if private:
            folder = PRIVATE / number
            card['images'] = {int(p.stem.split('-')[-1]): p.relative_to(PRIVATE).as_posix()
                              for p in folder.glob('page-*.jpg')}
            card['boards'] = [p.relative_to(PRIVATE).as_posix() for p in sorted(folder.glob('board-*.jpg'))]
            pdf = Path(score['source_path'])
            if pdf.is_file():
                card['pdf'] = pdf.as_uri()
            if row:
                card['first'] = (base / row['note']).as_uri() + anchor
            if note:
                card['note'] = (base.parent / note).as_uri() + anchor
        cards.append(card)
    return '\n'.join(lines) + '\n', cards


def viewer(cards):
    template = Path(__file__).with_name('catalog.html').read_text(encoding='utf-8')
    # Escape markup in filenames even inside an inert JSON script.
    data = json.dumps(cards, ensure_ascii=False).replace('<', r'\u003c')
    return template.replace('<!-- scores -->', data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--portable', type=Path, help='Generate only the text viewer, without private paths.')
    args = parser.parse_args()
    index, cards = catalog(BASE, private=not args.portable)
    if args.portable:
        output = args.portable
    else:
        (BASE / 'INDEX.md').write_bytes(index.encode('utf-8'))
        output = PRIVATE / 'index.html'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(viewer(cards).encode('utf-8'))
    print(f'{len(cards)} scores. {output}')


if __name__ == '__main__':
    main()
