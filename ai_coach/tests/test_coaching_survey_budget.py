"""The complete sweep must fit before a transport can be created."""
from decimal import Decimal
import pytest

from ai_coach.coaching import contracts


def test_screening_and_comparison_cannot_open_unscheduled_tools():
    for kind in ('screening', 'selection'):
        body = contracts.request(kind, {'source_alias': 'fixture'}, contracts.obj({}))
        assert body['tools'] == [] and body['tool_choice'] == 'none'
        assert body['truncation'] == 'disabled'
        assert body['text']['format']['strict'] is True


def test_complete_six_batch_path_has_a_fixed_call_and_cost_bound():
    bound = contracts.survey_commitment(6)
    assert bound['count_attempts'] == bound['generation_attempts'] == 14
    assert Decimal(bound['maximum_operational_commitment_usd']) <= contracts.BUDGET
    assert bound['judgments'] == 3 and bound['judgment_turns'] == 2
    for invalid in (0, True, 9, -1, 1.5):
        with pytest.raises(ValueError):
            contracts.survey_commitment(invalid)


@pytest.mark.parametrize('batches,turns', [(6, 6), (7, 5), (8, 4)])
def test_more_screenings_reserve_three_judgments_and_bound_all_remaining_turns(batches, turns):
    bound = contracts.survey_commitment(batches)
    assert bound['judgment_total_turns'] == turns
    assert bound['judgments'] == 3
    assert bound['count_attempts'] == bound['generation_attempts'] == 14
    assert Decimal(bound['maximum_operational_commitment_usd']) <= contracts.BUDGET
    assert contracts.CAPS['screening'] == 200000
