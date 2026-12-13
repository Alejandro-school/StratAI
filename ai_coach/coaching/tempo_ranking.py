"""Assemble a match ranking from separate, completed Luna readings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .contracts import arr, canonical, check, obj, parse_response


def _references(value):
    if isinstance(value, list):
        for item in value:
            yield from _references(item)
    if isinstance(value, dict):
        if "ref" in value:
            yield value["ref"], value["acceso"]
        for item in value.values():
            yield from _references(item)


def ranking_request(prepared, responses):
    manifest = json.loads((prepared/"receipt.json").read_bytes())
    candidates = {}
    for cut in manifest["cuts"]:
        name = f"R{cut['round']:02}-{cut['tick']}"
        raw = (prepared/name/"request.json").read_bytes()
        response = json.loads((responses/(name+".json")).read_bytes())
        pin = sha256(raw).hexdigest()
        if cut["request_sha256"] != pin or response["request_sha256"] != pin or name in candidates:
            raise ValueError("reading does not match its unique prepared cut")
        calls, reading = parse_response(response["response"])
        request = json.loads(raw)
        check(reading, request["text"]["format"]["schema"])
        facts = json.loads(request["input"][1]["content"])
        access = dict(_references(facts))
        cited = set(reading["evidencias"])
        conditional = {eid for eid in cited if access.get(eid) in {"communication_conditional","team_context_conditional"}}
        if (calls or not cited <= access.keys() or set(reading["dependencias_condicionales"]) != conditional
                or facts["ronda"] != cut["round"] or facts["tick"] != cut["tick"]):
            raise ValueError("reading has unexposed or undeclared conditional evidence")
        candidates[name] = {k: reading[k] for k in ("prioridad_personal","conducta_y_valor","alternativa_viable","incertidumbre")}
    if not candidates:
        raise ValueError("no readings for comparison")
    schema = obj({"prioridades": arr(obj({"id": {"type": "string", "enum": list(candidates)},
                                         "valor_para_el_jugador": {"type": "string"}}), 0, min(3,len(candidates)))})
    return {"model": "gpt-6-luna", "service_tier": "default", "store": False, "tools": [], "truncation": "disabled",
            "reasoning": {"effort":"low"}, "max_output_tokens":1536,
            "input": [{"role":"system","content":"Compara el aprendizaje personal de todas estas lecturas independientes del mismo jugador. "
                       "Escoge de cero a tres momentos distintos, agrupando decisiones repetidas. Da prioridad a lo que el jugador "
                       "puede practicar o repetir. Una distancia o la forma del trayecto por sí solas no dan prioridad. "
                       "Expresa el aprendizaje como una decisión de juego. Valora cada acción según su propia lectura fechada. Conserva los límites "
                       "y las alternativas equivalentes. No uses el desenlace de un momento para reinterpretar otro."},
                      {"role":"user","content":canonical(candidates).decode()}],
            "text":{"format":{"type":"json_schema","name":"prioridades_de_tempo","strict":True,"schema":schema}}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("prepared","responses","output"):
        parser.add_argument("--"+field,type=Path,required=True)
    args=parser.parse_args()
    body=ranking_request(args.prepared,args.responses)
    with args.output.open("xb") as stream:
        stream.write(canonical(body))
