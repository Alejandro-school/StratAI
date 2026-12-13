"""Bound one hypothesis's reference union without changing its grouped prose."""
from copy import deepcopy
import json
import math

from jsonschema import Draft202012Validator

VERSION = 'stratai.replay_hypothesis_fragment@2'
MAX_REFERENCES = 12


def reference_pool_schema(legacy_schema):
    """An explicit pool makes every possible cited union fit the same budget."""
    result = deepcopy(legacy_schema)
    result['$id'] = 'urn:stratai:replay-hypothesis-fragment:2'
    nodes = result['oneOf'][0]['properties']['hypotheses']['properties']
    indices = {'type': 'array', 'minItems': 1, 'maxItems': MAX_REFERENCES,
               'uniqueItems': True, 'items': {'type': 'integer', 'minimum': 0,
                                             'maximum': MAX_REFERENCES - 1}}
    for node in nodes.values():
        props = node['properties']
        reference = deepcopy(props['support']['items']['properties']['fact_ids']['items'])
        props['references'] = {'type': 'array', 'minItems': 1,
                               'maxItems': MAX_REFERENCES, 'uniqueItems': True,
                               'items': reference}
        props.pop('explained_fact_ids')
        props['explained_reference_indices'] = deepcopy(indices)
        for links in (props['support'], props['counterevidence']['properties']['items']):
            link = deepcopy(links['items'])
            links['items'] = link
            link['properties'].pop('fact_ids')
            link['properties']['reference_indices'] = deepcopy(indices)
            link['required'] = ['reference_indices' if key == 'fact_ids' else key
                                for key in link['required']]
        node['required'] = ['explained_reference_indices' if key == 'explained_fact_ids' else key
                            for key in node['required']] + ['references']
        order = ('references', 'reading', 'explained_reference_indices', 'support',
                 'counterevidence', 'alternative')
        node['properties'] = {key: props[key] for key in order}
    return result


def expand_reference_pool(fragment, legacy_schema):
    """Resolve checked indices only; never repair IDs, groups or generated text."""
    Draft202012Validator(reference_pool_schema(legacy_schema)).validate(fragment)
    result = deepcopy(fragment)
    if result['status'] == 'abstention':
        return result
    for hypothesis in result['hypotheses'].values():
        references = hypothesis.pop('references')

        def resolve(indices):
            if any(type(index) is not int or not 0 <= index < len(references)
                   for index in indices):
                raise ValueError('reference index outside the selected pool')
            return [references[index] for index in indices]

        hypothesis['explained_fact_ids'] = resolve(hypothesis.pop('explained_reference_indices'))
        for links in (hypothesis['support'], hypothesis['counterevidence']['items']):
            for link in links:
                link['fact_ids'] = resolve(link.pop('reference_indices'))
        support = {identity for link in hypothesis['support'] for identity in link['fact_ids']}
        if not set(hypothesis['explained_fact_ids']) <= support:
            raise ValueError('explained phenomenon not in support')
    Draft202012Validator(legacy_schema).validate(result)
    return result


def last_observation_bound(identity, atom):
    """Native age belongs to its record snapshot, even when read at a later cut."""
    seconds = atom['seconds_in_window']
    if type(seconds) not in (int, float) or not math.isfinite(seconds):
        raise ValueError('finite native snapshot date required')
    dated = {key: atom['qualifiers'][key]
             for key in ('observation_tick', 'age_seconds', 'age_ticks')
             if key in atom['qualifiers']}
    literal = json.dumps(dated, allow_nan=False, separators=(',', ':'))
    return (f'{identity}: estado last_observed, calificadores nativos {literal} '
            f'en la muestra de {seconds} segundos de la ventana; '
            'ese registro no actualiza por sí solo la posición al corte final.')
