"""Sampling is explicit, bounded, recorded and replayable; never learning."""
from dataclasses import asdict
import pytest

from ai_coach.interpretation import context_comparison_ollama as local
from ai_coach.tests.test_context_comparison_ollama import session, finish, FakeClient


def test_legacy_sampler_bytes_and_budgets_are_unchanged():
    access = session().consultation()
    config = local.Config()
    body = local.request_body(access, [], config)
    assert local.compact(body['options']) == ('{"num_ctx":65536,"num_predict":8192,"temperature":0,'
                                             '"seed":17,"presence_penalty":0}')


def test_explicit_sampling_options_reach_the_provider_and_metadata():
    config = local.Config(temperature=1.0, presence_penalty=1.5, top_p=.95, top_k=20, min_p=0.0, repeat_penalty=1.0)
    body = local.request_body(session().consultation(), [], config)
    for key in ('temperature','presence_penalty','top_p','top_k','min_p','repeat_penalty'):
        assert body['options'][key] == asdict(config)[key]
    assert config.num_ctx == 65536 and config.num_predict == 8192 and config.max_calls == 8


def test_sampler_configuration_is_part_of_the_causal_replay():
    source = session()
    client = FakeClient([finish(source.consultation())])
    client.config = local.Config(temperature=.7, presence_penalty=1.5, top_p=.95, top_k=20)
    result = local.interpret(source, client)
    assert local.verify_replay(source, result)['causal_replay']
    assert result['metadata']['configuration']['temperature'] == .7
    result['transcript'][0]['request']['options']['temperature'] = 1.0
    with pytest.raises(ValueError, match='request differs'):
        local.verify_replay(source, result)


@pytest.mark.parametrize('options', [
    {'temperature': float('nan')}, {'temperature': -1}, {'temperature': True},
    {'presence_penalty': 3}, {'top_p': 1.1}, {'top_k': True}, {'min_p': -.1}, {'repeat_penalty': 0},
    {'temperature': None}, {'presence_penalty': None},
])
def test_invalid_sampling_values_fail_before_any_provider_call(options):
    with pytest.raises(ValueError):
        local.Config(**options)
