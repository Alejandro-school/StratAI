"""Source-backed episode chronology; ordering never supplies tactical causation."""
from copy import deepcopy

from ai_coach.interpretation.replay_factual_reading import alias
from ai_coach.interpretation.replay_local_uncertainty import (
    LocalUncertaintyConsultation, LocalUncertaintySession, PROMPT,
)

VERSION = 'stratai.replay_temporal_context@1'
SCOPE = ('Secuencia fechada, no causa de victoria, ruta, cobertura ni intención. '
         'ended/resolved no borran acontecimientos anteriores. '
         'Filas con la misma fecha no tienen orden acreditado entre sí. '
         'Las relaciones comparan fechas registradas, no recepción humana efectiva.')


def episode_events(events):
    return sorted((f for f in events if f['key'] in ('death', 'kill') or f['key'].startswith('bomb_')),
                  key=lambda f: (f['seconds_in_window'], f['id']))


def chronology(events):
    """A compact duplicate of delivered records; originals remain available intact."""
    selected = episode_events(events)
    rows = []
    for fact in selected:
        key, value = fact['key'], fact['value']
        fields = ('team',) if key == 'death' else (
            ('victim_id', 'victim_team', 'killer_id', 'killer_team', 'weapon') if key == 'kill'
            else ('state_after', 'objective_phase'))
        detail = {k: alias(value[k]) if k.endswith('_id') else deepcopy(value[k])
                  for k in fields if k in value}
        rows.append([fact['seconds_in_window'], fact['id'], fact['status'], key, fact['subject'], detail])
    plants = [f for f in selected if f['key'] == 'bomb_plant']
    relations = []
    for death in selected:
        if death['key'] != 'death':
            continue
        for plant in plants:
            a, b = death['seconds_in_window'], plant['seconds_in_window']
            relations.append([death['id'], plant['id'], 'before' if a < b else 'after' if a > b else 'same_time'])
    return {'contract': VERSION, 'scope': SCOPE,
            'columns': ['seconds', 'fact_id', 'status', 'action', 'subject', 'detail'], 'rows': rows,
            'death_plant_columns': ['death_fact_id', 'completed_plant_fact_id', 'time_relation'],
            'death_plant_relations': relations}


class TemporalContextSession(LocalUncertaintySession):
    def __init__(self, packet):
        super().__init__(packet)
        self._view['contextual_reading_contract']['temporal_context'] = VERSION
        required = self._view['required_reading_facts']['evolution']
        # Neither salience selection nor a local unknown can erase the episode.
        required.extend(f['id'] for f in episode_events(self._view['events']) if f['id'] not in required)

    def consultation(self):
        return TemporalContextConsultation(self)

    def receipt(self):
        return {**super().receipt(), 'temporal_context_contract': VERSION}


class TemporalContextConsultation(LocalUncertaintyConsultation):
    temporal_context_selection = True

    def current_overview(self):
        overview = super().current_overview()
        overview['version'] = 'stratai.contextual_factual_overview@3'
        # Replace two redundant presentations; retain the entire raw input.
        del overview['event_index'], overview['public_killfeed']
        # Instructions and spatial measurements already occur in the complete
        # source message. Keep this duplicate focused on state and chronology
        # so the original full output reserve remains available before sampling.
        for key in ('purpose', 'output', 'limits', 'spatial_excerpt'):
            del overview[key]
        overview['chronology'] = chronology(self.initial()['events'])
        return overview

    def render(self, selection):
        reading, verification = super().render(selection)
        verification.update(temporal_context_contract=VERSION,
                            temporal_context=chronology(self.initial()['events']),
                            temporal_integrity_scope='dated_event_fields_and_order_only')
        return reading, verification
