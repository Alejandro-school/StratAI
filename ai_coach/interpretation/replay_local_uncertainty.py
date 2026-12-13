"""Closed source-backed limits alongside open contextual hypotheses."""
from copy import deepcopy

from ai_coach.interpretation.replay_grounded_reading import (
    GroundedConsultation, GroundedReadingSession, PROMPT as GROUNDED_PROMPT,
)

VERSION='stratai.replay_local_uncertainty@1'
INTENT_LIMIT='La intención final se mantiene como inferencia, no como hecho observado.'
PROMPT=GROUNDED_PROMPT+"""
limits and missing_information select ONE exact source-backed sentence allowed by
the schema. Unknowns are local: missing hidden-enemy positions does not erase own
state, estimated signals or recorded events. Hypotheses and would_change remain
open interpretations. A selected limit is not counterevidence or a tactical label.
"""


def local_limits(current):
    """Only current source gaps; past unknowns never override current facts."""
    candidates={INTENT_LIMIT:{'kind':'interpretation_scope','contract':VERSION,'text':INTENT_LIMIT}}
    def add(fact,path,text):
        value=fact
        for key in path:value=value[key]
        candidates[text]={'kind':'source_limit','text':text,'source_fact_id':fact['id'],
            'path':list(path),'value':deepcopy(value),'status':fact['status'],
            'seconds_in_window':fact['seconds_in_window']}
    facets={
        'hidden_enemy_positions':'La posición actual de los rivales ocultos no está acreditada.',
        'enemy_resources':'El inventario rival completo no está acreditado.',
        'enemy_alive_count':'El recuento completo de rivales vivos no está acreditado.',
        'visual_contact_between_samples':'El contacto visual entre las muestras no está acreditado.',
        'prior_round_patterns':'Los patrones de rondas anteriores no están acreditados con estos datos.',
    }
    for fact in current:
        key,value,who=fact['key'],fact['value'],fact['subject']
        if key=='objective':
            if not value:
                add(fact,('value',),'El estado actual del C4 no está acreditado.')
            else:
                if value.get('state')=='unknown':
                    add(fact,('value','state'),'El estado actual del C4 no está acreditado.')
                if value.get('position_status') in ('unknown','unavailable','ambiguous'):
                    add(fact,('value','position_status'),'La posición actual del C4 no está acreditada.')
        elif key=='uncertainty':
            for name,text in facets.items():
                if value.get(name) in ('unknown','not_supplied','unavailable'):
                    add(fact,('value',name),text)
        elif key=='round_context' and value.get('phase')=='unknown':
            add(fact,('value','phase'),'La fase actual de la ronda no está acreditada.')
        elif key=='place_context' and value.get('status') in ('unavailable','ambiguous','boundary'):
            add(fact,('value','status'),f'La zona de {who} no está resuelta de forma única en la referencia local.')
        elif key=='own_inventory' and value.get('status') in ('unavailable','last_observed'):
            add(fact,('value','status'),f'El inventario actual de {who} no está acreditado por esa observación.')
        elif key=='sound_information_policy' and value.get('source_status')=='estimated_source_supplied':
            add(fact,('value','source_status'),'Las señales sonoras son estimaciones de recepción posible; no confirman escucha humana.')
        elif key=='utility_information_policy' and value.get('source_status')=='estimated_source_supplied':
            add(fact,('value','source_status'),'Las señales visuales de utilidad son estimaciones; no confirman percepción humana ni eficacia.')
    return [candidates[text] for text in sorted(candidates)]


class LocalUncertaintySession(GroundedReadingSession):
    def __init__(self,packet):
        super().__init__(packet)
        self._view['contextual_reading_contract']['local_uncertainty']=VERSION

    def consultation(self):
        return LocalUncertaintyConsultation(self)

    def receipt(self):
        return {**super().receipt(),'local_uncertainty_contract':VERSION}


class LocalUncertaintyConsultation(GroundedConsultation):
    local_uncertainty_selection=True

    def limit_catalog(self):
        return local_limits(self.initial()['situation'])

    def envelope_schema(self):
        schema=super().envelope_schema()
        if self.grounding_stage!='draft':return schema
        choice={'enum':[item['text'] for item in self.limit_catalog()]}
        decisions=schema['anyOf'][0]['properties']['reading']['properties']['interpretation']['anyOf']
        for decision in decisions:
            decision['properties']['missing_information']=deepcopy(choice)
            decision['properties']['hypotheses']['items']['properties']['limits']=deepcopy(choice)
        return schema

    def _limit_provenance(self,selection):
        catalog={item['text']:item for item in self.limit_catalog()}
        return {'decision':deepcopy(catalog[selection['missing_information']]),
            **{f'H{i+1}':deepcopy(catalog[h['limits']]) for i,h in enumerate(selection['hypotheses'])}}

    def audit_packet(self):
        packet=super().audit_packet()
        target=packet['targets'][0]
        packet['local_uncertainty']={'contract':VERSION,
            'selected_limit':self._limit_provenance(self._draft['interpretation'])[target]}
        return packet

    def render(self,selection):
        reading,verification=super().render(selection)
        provenance=self._limit_provenance(selection['interpretation'])
        for index,row in enumerate(reading['interpretation']):
            row['local_uncertainty']={'contract':VERSION,'missing_information':deepcopy(provenance['decision'])}
            if selection['interpretation']['status']=='hypotheses':
                row['local_uncertainty']['limits']=deepcopy(provenance[f'H{index+1}'])
        verification.update(local_uncertainty_contract=VERSION,
            local_uncertainty_scope='limits_and_missing_information_only',
            local_uncertainty_provenance=provenance)
        return reading,verification
