"""Conditional interpretation with extractive, contrastive premise review."""
from copy import deepcopy
from ai_coach.interpretation.replay_grounded_reading import wire_json
from ai_coach.interpretation.replay_temporal_context import TemporalContextSession, TemporalContextConsultation
from ai_coach.support.anchors import require

VERSION = 'stratai.replay_premise_review@1'
PREFIXES = ('Podría ', 'Podrían ', 'Es compatible con ')
RETROSPECTIVE = ('Una fuente adicional fechada sobre esta ronda podría reforzar o debilitar la explicación; '
                 'no cambiaría los hechos ya registrados.')
POSITIONS = ('Nuevas muestras propias fechadas podrían reforzar o debilitar la explicación; '
             'no demostrarían por sí solas una ruta o intención.')
OBJECTIVE = ('Un nuevo acontecimiento C4 registrado permitiría actualizar su estado; '
             'por sí solo no confirmaría esta intención.')
CONTACTS = ('Nuevos contactos estimados podrían reforzar o debilitar la explicación; '
            'no acreditarían por sí solos intención ni apoyo efectivo.')
MECHANICAL_FIELDS = ('limits', 'missing_information', 'would_change')
PROMPT = """Explain the CS2 context in Spanish. JSON only; use the supplied schema.
The application renders dated facts separately. Interpretation must add possible
explanations, not rename a phase or repeat positions as a tactical conclusion.
Start each hypothesis with Podría, Podrían, or Es compatible con. Several compatible
intentions may coexist; never force an attack, route, destination or tactical label.
Conditional wording does NOT excuse invented factual premises. Use current state,
dated events and relevant actual history; cite only delivered IDs. A round winner,
resolved C4 and past plant do not themselves give the victory cause. Preplant is a
phase, not an intention. Positions do not prove continuous motion, destination,
covering, defending, coordination or effective support. A dated killfeed does give
its recorded victim, killer and weapon; a dead snapshot alone does not give time.
Consult few relevant earlier indices before a motion/waiting claim; endpoints do
not prove the intervening route. consult_history returns own position/place/life,
objective and round; consult returns full historical facets. Sample indices are
not seconds. A budget refusal gives no new facts. Final available call finishes.
Select up to eight optional references per factual section; required facts are
automatic. interpretation is hypotheses with contextual explanations, or insufficient
with none. Use insufficient only when no contextual explanation can be anchored in
the source, not merely when no explanation is proved or uniquely preferred. Unknown
enemy positions alone need not prevent compatible alternatives. Never fill a slot
with a generic label lacking relevant evidence. Keep uncertainty local: unknown intent/enemy positions never erase known
events or own state. Choose exact limits/missing_information/would_change sentences
from the schema. Updates reinforce/weaken explanations; they do not reverse history
or confirm intent. No quantities, clocks, counts or percentages in free prose; C4
and delivered participant aliases are identifiers. No recommendations or hindsight.
Signals are estimates, possible sharing is simulated, native sound map points are
not model evidence. Early utility can be routine anti-rush. Unknown is not contrary
evidence. All explanations are unverified drafts; a same-model check is not truth.
"""
AUDIT_PROMPT = """Contrast the single target_card with the actual dated sources.
Do not endorse a draft by repeating it. First copy one exact source_quote from
source_quotes, cite its ID in evidence, then state what the claim ADDS beyond that
record. Test a concrete alternative/counterexample before deciding if its factual
premises match. source_quote is source text, NOT the draft quote or your paraphrase.
For hypotheses, assess compatible CONDITIONAL interpretation, never observed truth.
Use conditional_inference only if all factual premises match and the explanation
is conditional and compatible. Missing/contradicted physical premises require
unsupported or unknown even if the sentence starts Podría. Conditional intentions
need no parser thought field; factual covering/motion/destination needs evidence.
Winning, resolved C4 or completing a plant does not itself identify a victory cause.
Chronology is not causation. Compare event dates, sides and source scope. Preplant
does not prove preparation to plant. Snapshots/endpoints do not establish a route,
current motion, destination or covering roles. Do not demand voice proof merely
for a possible intention or possible coordination. Death/killfeed facts keep their
actual dates and fields; do not erase them when enemy positions are unknown.
would_change selects an observation method that can reinforce/weaken, not confirm
intent or change already recorded facts. Review its actual text. A sound/utility
signal alone cannot confirm a plant or safe route. Empty counterevidence is
not_asserted. Limits are local source-backed statements, not counterevidence.
Mark premises_match_source false whenever a physical/event premise is invented or
contradicted. Your reason must explain the concrete match/gap, not echo the draft.
This is same-model assistance, not independent semantic or tactical evaluation.
Fields with validation_origin=mechanical_catalogue are fixed by the application.
Copy those exact schema objects; do not reassess their already checked source gaps
or observation methods as though they were open model claims.
"""


def update_conditions(current):
    round_fact = next((f for f in current if f['key'] == 'round_context'), None)
    phase = (round_fact or {}).get('value', {}).get('phase')
    choices = [RETROSPECTIVE]
    if phase in ('preplant', 'planted'):
        choices.extend((POSITIONS, OBJECTIVE, CONTACTS))
    return choices


def mechanical_assessment(field, card, selected_limit, current):
    """Closed statements retain their actual provenance, without a model verdict."""
    require(field in MECHANICAL_FIELDS, 'open field is not a mechanical statement')
    text = card[field]
    round_fact = next((f for f in current if f['key'] == 'round_context'), current[0])
    if field == 'would_change':
        require(text in update_conditions(current), 'update method outside current round scope')
        provenance = {'kind': 'allowed_observation_method', 'contract': VERSION,
            'round_fact_id': round_fact['id'], 'round_phase': round_fact['value'].get('phase'), 'text': text}
        identity = round_fact['id']
        verdict = 'conditional_inference'
        reason = 'Observation method checked against the current round scope; no event or intention is confirmed.'
    else:
        require(text == selected_limit['text'], 'selected limit differs from its provenance')
        provenance = deepcopy(selected_limit)
        identity = selected_limit.get('source_fact_id', round_fact['id'])
        verdict = 'supported'
        reason = 'Exact catalogue statement; source provenance or interpretation scope checked by the application.'
    return {'quote': text, 'evidence': [identity], 'reason': reason, 'verdict': verdict,
            'validation_origin': 'mechanical_catalogue', 'scope_provenance': provenance}


class PremiseReviewSession(TemporalContextSession):
    def __init__(self, packet):
        super().__init__(packet)
        self._view['contextual_reading_contract']['premise_review'] = VERSION

    def consultation(self):
        return PremiseReviewConsultation(self)

    def receipt(self):
        return {**super().receipt(), 'premise_review_contract': VERSION}


class PremiseReviewConsultation(TemporalContextConsultation):
    premise_review_selection = True

    def current_overview(self):
        overview = super().current_overview()
        overview['source_boundary'] = [self._claim(f)['text'] for f in self.initial()['situation']
                                       if f['key'] in ('round_context', 'objective')]
        return overview

    def envelope_schema(self):
        schema = super().envelope_schema()
        if self.grounding_stage == 'draft':
            decisions = schema['anyOf'][0]['properties']['reading']['properties']['interpretation']['anyOf']
            for index, decision in enumerate(decisions):
                # Inherited decision branches share their hypothesis schema.
                decision = deepcopy(decision)
                decisions[index] = decision
                properties = decision['properties']['hypotheses']['items']['properties']
                properties['would_change'] = {'enum': update_conditions(self.initial()['situation'])}
                # Keep the original alphabet/quantity guard and 600-character check.
                pattern = properties['hypothesis']['pattern']
                properties['hypothesis']['pattern'] = '^(Podría |Podrían |Es compatible con )' + pattern[1:]
        elif self.grounding_stage == 'audit':
            packet = self.audit_packet()
            fields = schema['properties']['reading']['properties']['checks']['items']['properties']['dimensions']['properties']
            quotes = [q['text'] for q in packet['source_quotes']]
            for field, assessment in fields.items():
                if assessment['properties']['verdict']['enum'] == ['not_asserted']:
                    continue
                if field in MECHANICAL_FIELDS:
                    fields[field] = {'enum': [mechanical_assessment(field, packet['target_card'],
                        packet['local_uncertainty']['selected_limit'], packet['current'])]}
                    continue
                properties = assessment['properties']
                review = {'type': 'object', 'additionalProperties': False,
                    'required': ['source_quote', 'claim_adds', 'alternative_or_match', 'premises_match_source'],
                    'properties': {'source_quote': {'enum': quotes},
                        'claim_adds': {'type': 'string', 'minLength': 1, 'maxLength': 250},
                        'alternative_or_match': {'type': 'string', 'minLength': 1, 'maxLength': 250},
                        'premises_match_source': {'type': 'boolean'}}}
                assessment['required'] = ['quote', 'evidence', 'source_check', 'reason', 'verdict']
                assessment['properties'] = {k: properties[k] for k in ('quote', 'evidence')}
                assessment['properties'].update(source_check=review, reason=properties['reason'], verdict=properties['verdict'])
                if field == 'hypothesis':
                    assessment['properties']['verdict']['enum'] = ['conditional_inference', 'unsupported', 'unknown']
        return schema

    def audit_packet(self):
        packet = super().audit_packet()
        card = packet['target_card']
        selected = set(card.get('evidence', []) + card.get('counterevidence', []))
        selected.add(packet['local_uncertainty']['selected_limit'].get('source_fact_id'))
        quotes = []
        for fact in packet['current'] + packet['events'] + packet['cited_history']:
            if fact['id'] not in selected and fact['key'] not in ('round_context', 'objective', 'death', 'kill') and not fact['key'].startswith('bomb_'):
                continue
            text = self._claim(fact)['text']
            if len(text) <= 800:
                quotes.append({'fact_id': fact['id'], 'text': text})
        packet['source_quotes'] = quotes
        packet['premise_review_contract'] = VERSION
        return packet

    def audit_messages(self):
        from ai_coach.interpretation import replay_model_context as wire
        return [{'role': 'system', 'content': AUDIT_PROMPT + '\n' + wire.TEMPLATE_INSTRUCTIONS},
                {'role': 'user', 'content': wire_json(self.audit_packet())}]

    def _check_source_reviews(self):
        if self._audit is None:
            return
        for check in self._audit['checks']:
            target = check['target']
            decision = self._draft['interpretation']
            card = ({'missing_information': decision['missing_information']} if target == 'decision'
                    else decision['hypotheses'][int(target[1:])-1])
            for field, assessment in check['dimensions'].items():
                if assessment['verdict'] == 'not_asserted':
                    continue
                if field in MECHANICAL_FIELDS:
                    expected = mechanical_assessment(field, card, self._limit_provenance(decision)[target],
                                                     self.initial()['situation'])
                    require(assessment == expected, 'mechanical source assessment differs')
                    continue
                self._check_open_source_review(field, assessment)

    def _check_open_source_review(self, field, assessment):
        review = assessment['source_check']
        quoted = review['source_quote']
        require(any(self._claim(self._facts[i])['text'] == quoted for i in assessment['evidence']),
                'source quote does not match cited source')
        require(review['premises_match_source'], 'source review found unsupported premises')
        if field == 'hypothesis':
            require(assessment['verdict'] == 'conditional_inference',
                    'open explanation is not a recorded fact')

    def complete_audit(self, answer):
        result = super().complete_audit(answer)
        self._check_source_reviews()
        return result

    def render(self, selection):
        self._check_source_reviews()
        reading, verification = super().render(selection)
        verification.update(premise_review_contract=VERSION,
                            premise_review_scope='extractive_source_link_and_conditional_mode_not_semantic_truth',
                            mechanically_checked_fields=list(MECHANICAL_FIELDS))
        return reading, verification
