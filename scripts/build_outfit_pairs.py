"""Recompute the aggregate table from Han et al.'s Maryland Polyvore training split.

Source: https://github.com/xthan/polyvore-dataset/tree/ba8aa71b6589e8920d172a8b5df84746be724d00
Run python scripts/build_outfit_pairs.py /path/to/polyvore.tar.gz.
No images, product descriptions, outfit IDs or user data are exported.
"""
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
import tarfile

SHA256 = '37c36efc67cabdaa58f2d73cbc1c5143d87f9918ff3d4da20e271e40c89e902b'
# Category IDs in the source category_id.txt. A set contributes at most once per pair.
GROUPS = {
    'تیشرت': [21, 275], 'تاپ': [11, 104, 343], 'بلوز': [17],
    'بافت': [18, 19, 273], 'هودی و سویشرت': [4495, 4496, 4497, 4498],
    'کت و ژاکت': [25, 236, 277, 4456], 'پالتو': [24, 4455],
    'شلوار': [27, 28, 237, 238, 239, 240, 278, 279, 310, 332, 4452, 4458, 4459],
    'شلوارک': [29], 'دامن': [7, 8, 9, 10], 'کتانی': [49, 297],
    'بوت': [42, 261, 262, 263, 264, 292], 'صندل': [46, 293],
    'کیف': [35, 36, 37, 38, 258, 259, 318, 4461, 4521],
    'کلاه': [55, 303], 'شال و روسری': [105], 'کمربند': [52, 300],
}


def build(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Unexpected Polyvore archive. Check the source revision.')
    with tarfile.open(archive, 'r:gz') as source:
        outfits = json.load(source.extractfile('train_no_dup.json'))
    group = {k: label for label, keys in GROUPS.items() for k in keys}
    counts, pairs = Counter(), Counter()
    for outfit in outfits:
        labels = {group[i['categoryid']] for i in outfit['items'] if i['categoryid'] in group}
        counts.update(labels)
        pairs.update('|'.join(pair) for pair in combinations(sorted(labels), 2))
    return dict(total=len(outfits), counts=counts, pairs=pairs)


if __name__ == '__main__':
    dest = Path(__file__).resolve().parents[1] / 'app/services/outfit_pairs.json'
    dest.write_text(json.dumps(build(Path(sys.argv[1])), ensure_ascii=False, sort_keys=True, indent=2) + '\n',
                    encoding='utf-8')
