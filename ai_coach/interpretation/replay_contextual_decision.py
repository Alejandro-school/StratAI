"""Visible output semantics, protected analysis budget and reviewed sufficiency.

No tactical label is selected by this module. The complete raw source remains
unchanged; the readable ledger duplicates source facts for the local model.
"""
from copy import deepcopy

from ai_coach.interpretation.replay_grounded_reading import CORE
from ai_coach.interpretation.replay_premise_review import (
    PremiseReviewSession, PremiseReviewConsultation, PROMPT as PREMISE_PROMPT,
    update_conditions,
)
from ai_coach.interpretation.replay_temporal_context import episode_events
from ai_coach.support.anchors import require

VERSION = 'stratai.replay_contextual_decision@1'
PROMPT = PREMISE_PROMPT + """
The last output_contract message explains the actual allowed output, choices and
remaining calls. The decoder schema is a constraint, not additional source data.
contextual_basis is a brief evidence-based justification of your contextual
decision, not a chain of thought. Cite relevant positive context in context_evidence.
If insufficient, explain why that context cannot anchor any compatible explanation;
unknown exact intent or hidden enemy positions alone do not establish this.
If hypotheses, explain what gives them contextual relevance without claiming proof.
Never add a generic explanation merely to avoid abstaining. Keep alternatives open.
"""
AUDIT_PROMPT = """Review one Spanish contextual card against ALL actual dated sources.
Return JSON using the visible output_contract and schema. Copy source_quotes
from the supplied catalogue as {fact_id,text} objects, covering every evidence ID
you cite. Read their UNION: a detail absent from one quote may be present in
another source. No single quote needs to contain the entire explanation.
Check subjects, dates, sides, state and scope before evaluating the inferential
bridge. Existing IDs alone do not support a claim. State what the claim adds and
test a concrete alternative/match. Missing or contradicted factual premises give
unsupported or unknown, with premises_match_source false. A compatible conditional
interpretation need not be proved or uniquely preferred; absence of a parser
thought/intent field does not refute it. Conditional wording never excuses
invented physical facts, current motion, routes, effective support or causality.
Chronology and planting do not themselves identify the cause of victory.
For decision contextual_basis, check relevance as well as factual premises.
Does the cited positive context support the stated contextual decision? An
insufficient decision needs an actual reason why no relevant compatible explanation
can be grounded. Missing exact intent, hidden enemy positions or totals alone do
not establish this. Reject that blanket implication without prescribing a tactical
answer. A conditional explanation need not be proved or uniquely preferred.
Unknown is not contrary evidence; an empty counterevidence list is not_asserted.
Copy mechanical_catalogue fields exactly; they are already checked source gaps
and scoped observation methods, not open tactical judgments. New observations can
reinforce/weaken a reading without proving intent or changing recorded history.
This is a same-model judgment, not an independent evaluation of interpretation.
"""


class ContextualDecisionSession(PremiseReviewSession):
    def __init__(self, packet):
        super().__init__(packet)
        self._view['contextual_reading_contract']['contextual_decision'] = VERSION

    def consultation(self):
        return ContextualDecisionConsultation(self)

    def receipt(self):
        return {**super().receipt(), 'contextual_decision_contract': VERSION}


class ContextualDecisionConsultation(PremiseReviewConsultation):
    decision_basis_selection = True
    # Draft + at least one hypothesis audit + decision audit must remain possible.
    draft_audit_reserve = 2

    def current_overview(self):
        initial = self.initial()
        selected = [f for f in initial['situation'] if f['key'] in CORE]
        selected.extend(episode_events(initial['events']))
        return {'version': 'stratai.contextual_source_ledger@1',
                'scope': 'Duplicate source text only; full original context and causal history remain available.',
                'facts': [{'id': f['id'], 'text': self._claim(f)['text']} for f in selected]}

    def envelope_schema(self):
        if self.grounding_stage == 'draft':
            require(self._remaining_model_calls >= 3,
                    'insufficient execution budget for an open contextual decision; not missing game information')
        schema = super().envelope_schema()
        if self.grounding_stage == 'draft':
            decisions = schema['anyOf'][0]['properties']['reading']['properties']['interpretation']['anyOf']
            positive = sorted(identity for identity in self._consulted if self._facts[identity]['status'] != 'unknown')
            for decision in decisions:
                properties = decision['properties']
                text = deepcopy(properties['hypotheses']['items']['properties']['hypothesis'])
                # The brief basis is a judgment, not another forced hypothesis.
                prefix = '^(Podría |Podrían |Es compatible con )'
                require(text['pattern'].startswith(prefix), 'conditional text grammar differs')
                text['pattern'] = '^' + text['pattern'][len(prefix):]
                properties['contextual_basis'] = text
                properties['context_evidence'] = {'type': 'array', 'minItems': 1, 'maxItems': 16,
                                                 'uniqueItems': True, 'items': {'enum': positive}}
                decision['required'].extend(('contextual_basis', 'context_evidence'))
        elif self.grounding_stage == 'audit':
            fields = schema['properties']['reading']['properties']['checks']['items']['properties']['dimensions']['properties']
            for rules in fields.values():
                if 'enum' in rules or 'source_check' not in rules.get('properties', {}):
                    continue
                review = rules['properties']['source_check']
                review['required'] = ['source_quotes', 'claim_adds', 'alternative_or_match', 'premises_match_source']
                del review['properties']['source_quote']
                review['properties']['source_quotes'] = {'type': 'array', 'minItems': 1, 'maxItems': 16,
                    'uniqueItems': True, 'items': {'enum': self.audit_packet()['source_quotes']}}
            if 'contextual_basis' in fields:
                fields['contextual_basis']['properties']['verdict']['enum'] = ['conditional_inference','unsupported','unknown']
        return schema

    def output_contract(self):
        schema = self.envelope_schema()
        if self.grounding_stage == 'audit':
            fields = schema['properties']['reading']['properties']['checks']['items']['properties']['dimensions']['properties']
            presentation = {}
            for field, rules in fields.items():
                if 'enum' in rules:
                    presentation[field] = {'copy_exact_object': rules['enum'][0]}
                else:
                    props = rules['properties']
                    presentation[field] = {'required': rules['required'], 'quote': props['quote']['enum'][0],
                        'verdict_select_one': props['verdict']['enum']}
                    if 'source_check' in props:
                        presentation[field]['source_check_required'] = props['source_check']['required']
            return {'output_contract': VERSION, 'action': 'audit', 'indices': [],
                    'reading': {'checks': [{'target': self.audit_packet()['targets'][0], 'dimensions': presentation}]}}
        decisions = schema['anyOf'][0]['properties']['reading']['properties']['interpretation']['anyOf']
        maximum = decisions[0]['properties']['hypotheses']['maxItems']
        return {'output_contract': VERSION,
                'remaining_calls_including_this_one': self._remaining_model_calls,
                'allowed_actions_select_one': [branch['properties']['action']['enum'][0] for branch in schema['anyOf']],
                'consultation': 'indices select actual available sample indices; reading is null. Never re-request delivered data.',
                'finish': {'indices': [], 'reading': {
                    'situation': 'optional delivered IDs or []', 'evolution': 'optional delivered IDs or []',
                    'uncertainty': 'optional delivered IDs or []', 'interpretation': {
                        'status_select_one': ['hypotheses', 'insufficient'],
                        'contextual_basis': 'brief Spanish justification of contextual relevance; no quantities or evidence IDs in prose',
                        'context_evidence': 'nonempty relevant delivered positive fact IDs',
                        'missing_information_select_one': [row['text'] for row in self.limit_catalog()],
                        'hypotheses': {'if_insufficient': [],
                            'if_hypotheses': 'Only distinct relevant explanations; do not fill capacity with generic or redundant possibilities.',
                            'maximum_execution_capacity_not_target': maximum,
                            'required_object': {'hypothesis': 'conditional Spanish contextual explanation; no free quantities',
                                'plausibility_select_one': ['possible', 'preferred', 'undetermined'],
                                'evidence': 'nonempty delivered fact IDs', 'counterevidence': 'contrary delivered IDs or []',
                                'limits_select_one': [row['text'] for row in self.limit_catalog()],
                                'would_change_select_one': update_conditions(self.initial()['situation'])}}}}}}

    def audit_messages(self):
        from ai_coach.interpretation import replay_model_context as wire
        from ai_coach.interpretation.replay_grounded_reading import wire_json
        return [{'role': 'system', 'content': AUDIT_PROMPT + '\n' + wire.TEMPLATE_INSTRUCTIONS},
                {'role': 'user', 'content': wire_json(self.audit_packet())}]

    def _check_open_source_review(self, field, assessment):
        review = assessment['source_check']
        quotes = review['source_quotes']
        require({row['fact_id'] for row in quotes} == set(assessment['evidence']),
                'source quote coverage differs from cited evidence')
        require(all(self._claim(self._facts[row['fact_id']])['text'] == row['text'] for row in quotes),
                'source quote does not match cited source')
        require(review['premises_match_source'], 'source review found unsupported premises')
        if field in ('hypothesis', 'contextual_basis'):
            require(assessment['verdict'] == 'conditional_inference', 'contextual judgment is not a recorded fact')

    def _check_source_reviews(self):
        super()._check_source_reviews()
        if self._audit is not None:
            for check in self._audit['checks']:
                if 'contextual_basis' in check['dimensions']:
                    require(check['dimensions']['contextual_basis']['verdict'] == 'conditional_inference',
                            'contextual decision is not a recorded fact')

    def render(self, selection):
        reading, verification = super().render(selection)
        verification.update(contextual_decision_contract=VERSION,
                            decision_relevance='same_model_assisted_not_independent',
                            persistent_review_memory='not_connected', model_weights_updated=False)
        return reading, verification
