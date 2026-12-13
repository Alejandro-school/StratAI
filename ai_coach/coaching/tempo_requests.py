"""Prepare isolated Luna inputs at existing marks, without network access."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from ai_coach.coaching.context_compiler import project_source
from ai_coach.coaching.contracts import EID, arr, canonical, obj
from ai_coach.coaching.preparation import _save, _temporary_output
from ai_coach.coaching.tempo import tempo_context
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import index_match


PROMPT = """Revisa si merece enseñarse a este jugador la decisión de seguir esperando o cambiar el ritmo.
Usa sólo lo que estaba a su alcance en este corte. Compara el valor de lo que ya está haciendo con
una alternativa concreta y realizable para el jugador o su equipo. Una espera útil puede merecer
repetirse o ser rutinaria. Puedes omitir la jugada o declarar que faltan datos. No llenes cupos.
Explica al jugador qué decisión importaba y qué aportaba a la ronda. Las distancias quedan en la evidencia
para comprobar qué hizo. Una cifra, un rodeo o seguir en la misma zona no justifican destacar una jugada.
Puedes proponer un destino y un propósito sin trazar el camino. En un retake CT ya planteado, compara
accesos sólo si el tiempo, el apoyo o la utilidad conocidos cambian una opción real. Puede haber varias
entradas defendibles. Evita puntuar el trayecto o añadir de rutina que se desconoce la ruta perfecta.
E identifica una fuente local de este corte. obs es el tick observado y disp el tick disponible.
Cita en evidencias la referencia de cada hecho que uses: marcador_publico.ref para los vivos y movimiento.ref para el movimiento.
El recorrido suma tramos horizontales muestreados. El desplazamiento compara los extremos. Una muestra
aislada no acredita movimiento. La distancia en recta al C4 no demuestra que sea alcanzable.
Las zonas usan geometría local de build sin verificar. Las posiciones de aliados son contexto de equipo sujeto a HUD, observación o comunicación.
individual_proxy indica visión o audición posible. communication_conditional depende de que el
observador identificado comunicara esa señal; team_context_conditional también requiere acceso
justificado. Usa siempre la fecha de cada hecho, también para el C4. Los contactos conservan la primera
y última señal de cada origen; no acreditan atención ni posiciones actuales. En sonido, contact_id agrupa emisiones anónimas;
source_side es una estimación y una región puede admitir varias ubicaciones. La utilidad propia
puede seguirse fuera de la vista; su última muestra tampoco prueba un efecto actual.
El historial de señales está resumido. La ausencia de señales en una zona no implica que esté libre.
Explica los límites en incertidumbre. En evidencias enumera las fuentes que usas, un identificador E
por elemento, sin frases ni rangos. En dependencias_condicionales repite exactamente los identificadores
de evidencias cuyo acceso sea communication_conditional o team_context_conditional. Si no usas ninguno
de esos dos tipos, deja la lista vacía."""


def reading_request(facts):
    string = {"type": "string"}
    schema = obj({"prioridad_personal": {"type": "string", "enum": ["mostrar", "rutina", "insuficiente"]},
                  "conducta_y_valor": string, "alternativa_viable": string, "incertidumbre": string,
                  "evidencias": arr(EID, 1, 16), "dependencias_condicionales": arr(EID, 0, 16)})
    return {"model": "gpt-6-luna", "service_tier":"default", "store": False, "truncation": "disabled", "tools": [],
            "reasoning": {"effort": "low"}, "max_output_tokens": 1536,
            "input": [{"role": "system", "content": PROMPT},
                      {"role": "user", "content": canonical(facts).decode()}],
            "text": {"format": {"type": "json_schema", "name": "lectura_de_tempo", "strict": True, "schema": schema}}}


def _prepare_cut(job):
    source, source_sha, directory, number, tick, target, alias, rate = job
    directory.mkdir()
    projection_dir = directory / "projection"
    projection_dir.mkdir()
    projection, ledger, receipt = project_source(source, source_sha, tick, projection_dir, target, alias, "M"+target)
    if not receipt["future_invariance"] or receipt["round"] != number or receipt["tick_rate"] != rate:
        raise ValueError("fresh prefix differs from source")
    context = build_player_evidence(projection, ledger["roster"], target_player_id=target, source_alias=alias,
                                    purpose="judgment", tick_rate=rate, public_deaths_complete=True,
                                    map_reference=ledger["map_reference"])
    facts, bindings = tempo_context(context["model_input"])
    basis = [*bindings["muestras_del_recorrido"], *bindings.get("base_vivos_publicos", {}).get("bajas", [])]
    evidence = context["bindings"]["evidence"]
    bindings["punteros_a_proyeccion"] = {
        ref: evidence[bindings["fuentes"][ref]]["source_pointer"] for ref in basis
    }
    request = canonical(reading_request(facts))
    provenance = canonical(bindings)
    _save(directory / "request.json", request)
    _save(directory / "sources.local.json", provenance)
    return {"round": number, "tick": tick, "side": facts["bando"], "target": facts["jugador"],
            "request_bytes": len(request), "request_sha256": sha256(request).hexdigest(),
            "projection_sha256": receipt["projection_sha256"], "future_invariance": True,
            "bindings_sha256": sha256(provenance).hexdigest(), "ledger_sha256": receipt["ledger_sha256"],
            "source_records": len(context["model_input"]["records"]), "signals": len(facts["senales"])}


def prepare(source, digest, cuts, output, target, alias, jobs=1):
    output = _temporary_output(output)
    if not 1 <= jobs <= 4:
        raise ValueError("one to four local workers required")
    if Path(source).stat().st_size > 512 * 1024**2:
        raise ValueError("replay exceeds local limit")
    raw = Path(source).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("native replay hash differs")
    native = json.loads(raw)
    del raw
    if native.get("metadata", {}).get("map_name") != "de_mirage":
        raise ValueError("this tempo reader requires a Mirage replay")
    index = index_match(native, target_id=target, source_alias=alias, identity_scope="match_global")
    valid = {(r["round"], f["tick"]) for r in native["rounds"] for f in r["frames"]}
    if not cuts or any(len(c) != 2 or any(type(v) is not int for v in c) or tuple(c) not in valid for c in cuts):
        raise ValueError("every cut must be an exact round and frame")
    selected = set(map(tuple, cuts))
    if len(selected) != len(cuts):
        raise ValueError("duplicate decision instant")
    tasks = []
    for r in native["rounds"]:
        number = r["round"]
        dates = sorted(t for n, t in selected if n == number)
        if not dates:
            continue
        source_path = output / f"R{number:02}-source.local.json"
        single = canonical({"metadata": native["metadata"], "rounds": [r]})
        _save(source_path, single)
        pin = sha256(single).hexdigest()
        for tick in dates:
            tasks.append((source_path, pin, output/f"R{number:02}-{tick}", number, tick,
                          target, alias, index["tick_rate"]))
    del native
    if jobs == 1:
        receipts = list(map(_prepare_cut, tasks))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            receipts = list(pool.map(_prepare_cut, tasks))
    summary = {"schema": "stratai.tempo_priority_inputs@2", "source_sha256": digest,
               "participant": index["participant_ref"], "source_alias": alias, "input_match_rounds": len(index["rounds"]),
               "model": "gpt-6-luna", "API_calls": 0, "cuts": receipts}
    _save(output / "receipt.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sha256", "cuts", "output", "target", "source-alias"):
        parser.add_argument("--"+field, required=True)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    result = prepare(args.source, args.sha256, json.loads(Path(args.cuts).read_bytes()),
                     args.output, args.target, args.source_alias, args.jobs)
    print(f"{len(result['cuts'])} isolated local requests")
