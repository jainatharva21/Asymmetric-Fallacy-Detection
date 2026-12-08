"""Deterministically extract R2's exact rules and six templates, excluding example tables/history."""
import re

VERSION = 'i1-openai-drafting-v2'


def build_profile(codebook):
    sections = re.split(r'(?m)^(## .+)\n', codebook)
    by_heading = {sections[i].strip(): sections[i + 1] for i in range(1, len(sections), 2)}
    required = ('## Rules for every item', '## Labelling procedure')
    if not all(key in by_heading for key in required):
        raise ValueError('R2 profile extraction failed; review changed codebook structure')
    definitions = [line for line in codebook.splitlines() if line.startswith('| **') and any('(' + typ + ')' in line for typ in ('HG', 'SS', 'FD', 'AH', 'AP', 'AFA'))]
    if len(definitions) != 6:
        raise ValueError('R2 profile needs exactly six authoritative definition rows')
    out = ['# R2 generation profile v2', '', 'Exact definitions from the pinned codebook:', '']
    out.extend('| ' + ' | '.join(line.split('|')[1:3]).strip() + ' |' for line in definitions)
    out.extend(['', '**Terms**', *[line for line in by_heading.get('## At a glance', '').splitlines() if line.startswith('- **')]])
    for title in required:
        out.extend(['', title, by_heading[title].strip()])
    types = [key for key in by_heading if re.match(r'## [1-6]\. ', key)]
    if len(types) != 6:
        raise ValueError('R2 profile needs six type sections')
    for title in types:
        bullets = [line for line in by_heading[title].splitlines() if line.startswith('- **')]
        if len(bullets) < 4:
            raise ValueError('Missing R2 template/repair/boundary text')
        out.extend(['', title, *bullets])
    return '\n'.join(out).strip() + '\n'
