"""Original-based screening with separate decision and replay observation times.

Screening and selection are retrospective. Their reasons and observed-window
ends must stay outside the fresh causal judgment input. No tactical free-text
claim is automatically approved by these structural validators.
"""
from collections import Counter
from copy import deepcopy
import re

from ai_coach.interpretation.replay_player_evidence import ADMITTED_ACCESS, resolve_player_candidates
from ai_coach.interpretation.replay_player_match import check_archive
from .contracts import TEXT, EID, arr, check, obj

MAX_CANDIDATES_PER_ROUND = 3
MAX_SELECTED = 3
IDENTIFIER = {'type': 'string', 'minLength': 1, 'maxLength': 160,
              'pattern': r'^[A-Za-z0-9][A-Za-z0-9_.:/-]*$'}

SCREENING_PROMPT = """Examina los originales de TODAS las unidades/partes recibidas antes de proponer candidatos.
Devuelve una disposición por unit_key exactamente una vez: candidate, no_candidate o insufficient.
Sus cited_evidence_ids deben pertenecer a esa parte y estar recibidos. no_candidate no declara juego correcto ni revisión exhaustiva.
Una unidad con inventario factual realmente vacío puede declarar no_candidate con citas vacías y límites explícitos; vacío no prueba falta de conocimiento del jugador.
candidate debe citar la decisión propia de al menos un candidato propuesto; insufficient puede tener cero citas, con el límite concreto.
No descartes preparación, movimiento, espera, información, recursos u objetivo porque no haya combate.
Propón cero a tres candidatos por ronda de este lote; no reduzcas prematuramente el conjunto a tres para toda la partida.
Cada candidato tiene candidate_id local único, round, decision_evidence_id, observed_start_evidence_id,
observed_end_evidence_id, decision_support_evidence_ids, execution_observation_evidence_ids y why_review.
La decisión es propia y anterior a la muerte. decision_support sólo usa información disponible hasta esa decisión e incluye su ancla.
El intervalo observado contiene la decisión y puede terminar después, incluso después de la muerte: describe ejecución, no conocimiento previo.
execution_observation_evidence_ids incluye ambos extremos y sólo hechos disponibles dentro de ese intervalo; todos deben estar recibidos.
No elijas automáticamente el fin del episodio como fecha de la decisión. Para revisar una continuación puedes señalar una decisión intermedia.
El desarrollo posterior nunca justifica retrospectivamente una elección anterior. Un intervalo corto no es automáticamente insuficiente ni suficiente.
Seleccionar un candidato no demuestra un error. No llenes cupos, no conviertas daño/muerte en error ni excluyas todos los clutches.
Devuelve dispositions,candidates,limits. Conserva toda incertidumbre y toda información admitida por IC100.
"""

SELECTION_PROMPT = """Compara TODOS los candidatos del conjunto recibido antes de priorizar la partida.
Declara considered_candidate_ids con cada ID del conjunto exactamente una vez y selected_ids con cero a tres IDs únicos de ese mismo conjunto.
No inventes candidatos, no cambies sus decisiones ni ventanas y no te limites a los tres primeros.
Compara el posible aprendizaje personal y la información que permitiría contrastar alternativas; no priorices sólo por daño, muerte o desenlace.
Un rodeo o una cifra de distancia, por sí solos, tampoco justifican una prioridad.
Mantén casos sin selección cuando no aportan una mejora defendible. Una reacción puede ser útil; un clutch no queda excluido por definición.
Este orden es una propuesta para juicios causales frescos, no una aprobación táctica ni prueba de cobertura exhaustiva.
Devuelve considered_candidate_ids,selected_ids,limits.
"""

JUDGMENT_FEASIBILITY_PROMPT = """Valora el acto o decisión del protagonista en el corte causal recibido, no una orden para el final posterior del replay.
Para proponer un cambio, concreta qué podía controlar entonces y contrasta su viabilidad con recursos, información, tiempo y exposición disponibles.
Describe al jugador la decisión y su efecto en la ronda. Reserva las distancias para el respaldo factual.
En un retake CT, comparar dos accesos puede ayudar si el tiempo, la utilidad o el apoyo conocidos hacen viable una entrada. Admite alternativas defendibles.
Cita el soporte relevante de la alternativa y examina la contraevidencia o condiciones que podrían hacerla peor; no inventes una ruta, cobertura o lanzamiento seguro.
Si una condición esencial no está acreditada, distingue la alternativa condicional de una mejora demostrada y explica qué queda indeterminado.
No exijas certeza absoluta ni una única respuesta táctica. Expresa alternativas defendibles, incertidumbre y límites sin forzar un consejo.
Recibir daño no prueba por sí solo un error ni obliga a retirarse; una reacción puede ser útil. Un clutch no se descarta automáticamente.
No uses hechos posteriores para justificar una decisión anterior. mantener, abstenerse y cero recomendaciones siguen siendo resultados válidos.
"""


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _units(units):
    _require(isinstance(units, (list, tuple)) and units, 'nonempty screening units required')
    result = {}
    for unit in units:
        _require(isinstance(unit, dict), 'screening unit object required')
        key, cell, number = (unit.get(k) for k in ('unit_key', 'unit_id', 'round'))
        _require(isinstance(key, str) and 0 < len(key) <= 256 and key not in result
                 and isinstance(cell, str) and cell and type(number) is int and number > 0,
                 'unique unit part identity and positive round required')
        ids = unit.get('prepared_evidence_ids')
        _require(isinstance(ids, list) and all(isinstance(eid, str) and re.fullmatch(r'E[1-9][0-9]*', eid) for eid in ids)
                 and len(ids) == len(set(ids)), 'unique prepared original IDs required per unit')
        result[key] = unit
    return result


def _candidate_schema(rounds):
    # Keep room for caller-owned batch qualification (for example S01/).
    local_identifier = {**deepcopy(IDENTIFIER), 'maxLength': 128}
    return obj({'candidate_id': local_identifier, 'round': {'type': 'integer', 'enum': rounds},
                'decision_evidence_id': deepcopy(EID), 'observed_start_evidence_id': deepcopy(EID),
                'observed_end_evidence_id': deepcopy(EID), 'decision_support_evidence_ids': arr(deepcopy(EID), 1, 12),
                'execution_observation_evidence_ids': arr(deepcopy(EID), 1, 12), 'why_review': deepcopy(TEXT)})


def screening_schema(units):
    """One declared disposition per transmitted part, up to three candidates/round."""
    by_key = _units(units)
    rounds = sorted({unit['round'] for unit in by_key.values()})
    return obj({'dispositions': arr(obj({
                    'unit_key': {'type': 'string', 'enum': list(by_key)},
                    'status': {'type': 'string', 'enum': ['candidate', 'no_candidate', 'insufficient']},
                    'cited_evidence_ids': arr(deepcopy(EID), 0, 12), 'limits': arr(deepcopy(TEXT), 1, 12),
                }), len(by_key), len(by_key)),
                'candidates': arr(_candidate_schema(rounds), 0, MAX_CANDIDATES_PER_ROUND * len(rounds)),
                'limits': arr(deepcopy(TEXT), 1, 12)})


def validate_screening(value, units, load, exposure):
    """Resolve received originals; never seed a causal judgment with execution rows.

    `exposure` is caller-confirmed {(round, E-id): archive_sha256}. `units` list
    prepared IDs only; preparation alone never authorizes a citation. The
    returned observed_window is local replay/selection metadata, not judge input.
    """
    by_key = _units(units)
    check(value, screening_schema(units))
    dispositions = value['dispositions']
    keys = [row['unit_key'] for row in dispositions]
    _require(len(keys) == len(set(keys)) and set(keys) == set(by_key), 'every unit part must be disposed exactly once')
    archives, rows_by_round, identity = {}, {}, None

    def archive_for(number):
        nonlocal identity
        if number not in archives:
            archive = check_archive(load(number))
            packet = archive['context']['model_input']
            _require(archive['round'] == number and packet['purpose'] == 'discovery'
                     and archive['cut_tick'] == archive['end_tick'], 'screening requires complete round archive')
            current_identity = archive['source_alias'], archive['participant_ref']
            _require(identity is None or current_identity == identity, 'screening mixes match/player identities')
            identity = current_identity
            archives[number] = archive
            native = {row['evidence_id']: row for row in packet['records']}
            rows_by_round[number] = {short: native[native_id]
                                    for short, native_id in archive['wire_bindings']['evidence_aliases'].items()}
        return archives[number]

    def original(number, eid):
        _require((number, eid) in exposure, 'original was not confirmed received')
        archive = archive_for(number)
        _require(exposure[(number, eid)] == archive['archive_sha256'], 'received original belongs to another archive')
        row = rows_by_round[number].get(eid)
        _require(row is not None and row['recipient_id'] == archive['target_label'] and row['access'] in ADMITTED_ACCESS,
                 'unknown or inadmissible individual original')
        _require(row['observation_tick'] <= row['availability_tick'] <= archive['cut_tick'], 'original outside causal source')
        return row

    for disposition in dispositions:
        unit = by_key[disposition['unit_key']]
        ids = disposition['cited_evidence_ids']
        _require(len(ids) == len(set(ids)) and set(ids) <= set(unit['prepared_evidence_ids']), 'citation outside its unit part')
        if disposition['status'] == 'no_candidate' and not ids:
            # Empty transport samples or deferred interiors are not empty source
            # inventory. Check the complete admitted interval before allowing
            # an acknowledgement that needs no invented original citation.
            coverage = unit.get('coverage', {})
            _require(unit.get('status') == 'empty' and unit.get('records') == []
                     and unit['prepared_evidence_ids'] == []
                     and all(type(coverage.get(key)) is int and coverage[key] == 0
                             for key in ('available_records', 'selected_records', 'pending_records')),
                     'citation-free no_candidate requires genuinely empty factual unit')
            archive = archive_for(unit['round'])
            low, high = unit.get('from_tick'), unit.get('before_tick')
            _require(type(low) is int and type(high) is int
                     and archive['start_tick'] <= low < high <= archive['end_tick'] + 1,
                     'empty factual unit must have a valid source interval')
            _require(not any(low <= row['availability_tick'] < high
                             for row in archive['context']['model_input']['records']),
                     'claimed empty unit contains available original records')
        else:
            _require(disposition['status'] == 'insufficient' or ids, 'non-insufficient unit disposition requires original citations')
        for eid in ids:
            original(unit['round'], eid)

    candidates = value['candidates']
    candidate_ids = [row['candidate_id'] for row in candidates]
    _require(len(candidate_ids) == len(set(candidate_ids)), 'candidate IDs must be locally unique')
    _require(all(count <= MAX_CANDIDATES_PER_ROUND for count in Counter(row['round'] for row in candidates).values()),
             'at most three candidates per round')
    anchors, candidate_decisions = [], set()
    for candidate in candidates:
        number, decision = candidate['round'], candidate['decision_evidence_id']
        basis, observations = candidate['decision_support_evidence_ids'], candidate['execution_observation_evidence_ids']
        start_id, end_id = candidate['observed_start_evidence_id'], candidate['observed_end_evidence_id']
        _require(len(basis) == len(set(basis)) and decision in basis, 'unique decision support must include decision anchor')
        _require(len(observations) == len(set(observations)) and {start_id, end_id} <= set(observations),
                 'unique execution observations must include both observed endpoints')
        for eid in set(basis + observations + [decision, start_id, end_id]):
            original(number, eid)
        archive = archives[number]
        native = archive['wire_bindings']['evidence_aliases'][decision]
        cut = resolve_player_candidates(archive['context'], [native])[0]['cut_tick']
        start, end = (original(number, eid)['availability_tick'] for eid in (start_id, end_id))
        _require(archive['start_tick'] <= start <= cut <= end <= archive['end_tick'], 'decision outside observed window')
        _require(all(original(number, eid)['availability_tick'] <= cut for eid in basis), 'decision support includes future information')
        _require(all(start <= original(number, eid)['availability_tick'] <= end for eid in observations),
                 'execution observation outside observed window')
        candidate_decisions.add((number, decision))
        _require(any(row['status'] == 'candidate' and by_key[row['unit_key']]['round'] == number
                     and decision in row['cited_evidence_ids'] for row in dispositions),
                 'candidate decision must be cited by a candidate unit disposition')
        anchors.append({'candidate_id': candidate['candidate_id'], 'round': number, 'cut_tick': cut,
                        'decision_evidence_id': decision,
                        'review_scope': {'start_tick': start, 'end_tick': cut, 'mode': 'instant' if start == cut else 'continuation'},
                        'observed_window': {'start_tick': start, 'end_tick': end}})
    for row in dispositions:
        if row['status'] == 'candidate':
            number = by_key[row['unit_key']]['round']
            _require(any((number, eid) in candidate_decisions for eid in row['cited_evidence_ids']),
                     'candidate unit disposition has no proposed decision')
    return {'dispositions': deepcopy(dispositions), 'candidates': anchors, 'limits': deepcopy(value['limits']),
            'insufficient_unit_keys': [row['unit_key'] for row in dispositions if row['status'] == 'insufficient'],
            'tactical_quality_approved': False, 'exhaustive_review_verified': False}


def _pool(pool):
    _require(isinstance(pool, (list, tuple)), 'candidate pool must be a sequence')
    by_id = {}
    for candidate in pool:
        _require(isinstance(candidate, dict), 'candidate pool entry required')
        cid = candidate.get('candidate_id')
        check(cid, IDENTIFIER)
        _require(cid not in by_id, 'candidate pool IDs must be unique')
        number, cut = candidate.get('round'), candidate.get('cut_tick')
        _require(type(number) is int and number > 0 and type(cut) is int and cut >= 0,
                 'positive round and nonnegative decision cut required')
        check(candidate.get('decision_evidence_id'), EID)
        scope, observed = candidate.get('review_scope'), candidate.get('observed_window')
        _require(isinstance(scope, dict) and set(scope) == {'start_tick', 'end_tick', 'mode'}
                 and all(type(scope[key]) is int for key in ('start_tick', 'end_tick'))
                 and 0 <= scope['start_tick'] <= scope['end_tick'] == cut
                 and scope['mode'] == ('instant' if scope['start_tick'] == cut else 'continuation'),
                 'neutral causal review scope must end at decision cut')
        _require(isinstance(observed, dict) and set(observed) == {'start_tick', 'end_tick'}
                 and all(type(observed[key]) is int for key in ('start_tick', 'end_tick'))
                 and observed['start_tick'] == scope['start_tick'] <= cut <= observed['end_tick'],
                 'neutral observed window must contain decision cut')
        by_id[cid] = candidate
    return by_id


def selection_schema(pool):
    """Declare all considered candidates; select zero to three existing IDs."""
    by_id = _pool(pool)
    identifier = {'type': 'string', 'enum': list(by_id)} if by_id else {'type': 'string'}
    return obj({'considered_candidate_ids': arr(deepcopy(identifier), len(by_id), len(by_id)),
                'selected_ids': arr(deepcopy(identifier), 0, min(MAX_SELECTED, len(by_id))),
                'limits': arr(deepcopy(TEXT), 1, 12)})


def validate_selection(value, pool):
    """Selection cannot invent/rewrite a candidate or silently skip pool entries.

    Declaring consideration is not proof of model attention or tactical quality.
    Caller must separately confirm receipt of the pool and its cited originals.
    """
    by_id = _pool(pool)
    check(value, selection_schema(pool))
    considered, selected = value['considered_candidate_ids'], value['selected_ids']
    _require(len(considered) == len(set(considered)) and set(considered) == set(by_id), 'all pool candidate IDs must be considered exactly once')
    _require(len(selected) == len(set(selected)) and set(selected) <= set(by_id), 'selected IDs must be unique pool members')
    cuts = {(by_id[cid]['round'], by_id[cid]['cut_tick']) for cid in selected}
    _require(len(cuts) == len(selected), 'duplicate decision cuts cannot occupy multiple priorities')
    keys = ('candidate_id', 'round', 'cut_tick', 'decision_evidence_id', 'review_scope', 'observed_window')
    anchors = []
    for cid in selected:
        candidate = by_id[cid]
        _require(all(key in candidate for key in keys), 'validated neutral candidate anchor required')
        anchors.append({key: deepcopy(candidate[key]) for key in keys})
    return {'considered_candidate_ids': list(considered), 'selected_ids': list(selected),
            'anchors': anchors, 'limits': deepcopy(value['limits']),
            'tactical_quality_approved': False, 'exhaustive_review_verified': False}
