"""Export an existing, hash-pinned review as a self-contained HTML file.

No factual reader or session regeneration: the embedded packet stays byte-for-byte.
Only the known presentation template's transport is replaced. Unknown templates fail
closed so a later template revision cannot silently produce a broken offline file.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path

from .replay_review_presentation import SAVE_SCRIPT, TEMPLATE

MAX_HTML_BYTES = 4 * 1024 * 1024
MAX_PACKET_BYTES = 2 * 1024 * 1024
PORTABLE_SCRIPT = TEMPLATE.with_name("replay_review_portable.js")
TRANSPORT_START = "let pendingOriginal=null,sealed=false;\n"


def portable_html(source: str) -> str:
    if len(source.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError("HTML supera 4 MiB.")
    template = TEMPLATE.read_text(encoding="utf-8")
    integrity = base64.b64encode(hashlib.sha256(SAVE_SCRIPT.read_bytes()).digest()).decode()
    prefix, suffix = template.replace("__SAVE_INTEGRITY__", integrity).split("__REVIEW_PACKET__")
    if not source.startswith(prefix) or not source.endswith(suffix):
        raise ValueError("La entrega no coincide con la plantilla actual.")
    packet = source[len(prefix):-len(suffix)]
    if len(packet.encode("utf-8")) > MAX_PACKET_BYTES:
        raise ValueError("El paquete JSON supera 2 MiB.")
    json.loads(packet)
    # Retain the shared response contract, including exact bytes and T1 lineage.
    transport = template.split(TRANSPORT_START, 1)[1]
    response_function = transport.splitlines()[0]
    assert response_function.startswith("function responseBody()")
    portable_script = PORTABLE_SCRIPT.read_text(encoding="utf-8")
    result = source.split(TRANSPORT_START, 1)[0] + response_function + "\n" + portable_script
    result += "\nshow();\n</script></body></html>\n"
    result = result.replace(
        '<script src="./save.js" integrity="sha256-' + integrity + '"></script>',
        '<script type="application/json" id="portable-response">null</script>', 1)
    result = result.replace("script-src 'self' 'unsafe-inline'; connect-src 'self'",
                            "script-src 'unsafe-inline'; connect-src 'none'", 1)
    result = result.replace('Guardar mi lectura</button><p class="hint">Guardado directo con confirmación.',
                            'Guardar mi lectura en HTML</button><p class="hint">Sin servidor ni caducidad. Guarda el HTML para conservar tu lectura.', 1)
    result = result.replace('id="export" type="button"', 'id="export" type="button" hidden', 1)
    if len(result.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError("HTML autónomo supera 4 MiB.")
    return result


def export_portable(source: Path, destination: Path, source_sha256: str) -> None:
    with source.open("rb") as handle:
        raw = handle.read(MAX_HTML_BYTES + 1)
    if len(raw) > MAX_HTML_BYTES:
        raise ValueError("HTML supera 4 MiB.")
    if hashlib.sha256(raw).hexdigest() != source_sha256:
        raise ValueError("SHA-256 de la entrega distinto del autorizado.")
    result = portable_html(raw.decode("utf-8"))
    with destination.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source-sha256", required=True)
    args = parser.parse_args()
    export_portable(args.source, args.destination, args.source_sha256)
