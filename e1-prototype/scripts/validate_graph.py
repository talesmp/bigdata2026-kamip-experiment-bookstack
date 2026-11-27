"""Runs the paper's Fig. 2 on graph/k1.ttl: queries (a) to (c) and SHACL shapes (d), as printed,
with only the omitted prefixes added and query (a)'s :share replaced by the code entity an agent
would edit. Also runs two negative tests, and writes logs/graph-validation.txt.

    <python with rdflib and pyshacl> -I e1-prototype/scripts/validate_graph.py      (from the repo root)
"""
import pathlib

from pyshacl import validate
from rdflib import Graph, Namespace, URIRef

PROBE = pathlib.Path(__file__).resolve().parent.parent
NS = 'http://example.org/kamip-probe#'
PREFIXES = f'PREFIX : <{NS}>\nPREFIX prov: <http://www.w3.org/ns/prov#>\n'

QA = '''SELECT ?k ?check ?ev WHERE {
  ?k a :Commitment ; :constrains :share ;
     :verifiedBy ?check ; :evidencedBy ?ev .
  FILTER NOT EXISTS { ?k2 :supersedes ?k }
  FILTER NOT EXISTS { ?k prov:wasInvalidatedBy ?r } }'''
QB = '''SELECT ?k ?ev ?x WHERE {
  ?k a :Commitment ; :evidencedBy ?ev ; :conflictsWith ?x .
  ?ev :modality ?m . ?x :modality ?n .
  FILTER (?m != ?n)
  FILTER NOT EXISTS { ?k2 :supersedes ?k }
  FILTER NOT EXISTS { ?k prov:wasInvalidatedBy ?r } }'''
QC = '''SELECT ?k ?ev WHERE {
  ?k a :Commitment ; :evidencedBy ?ev . ?ev :modality ?m .
  FILTER (?m IN (:mockup, :screenshot, :diagram))
  FILTER NOT EXISTS { ?k :evidencedBy/:modality :text }
  FILTER NOT EXISTS { ?k2 :supersedes ?k }
  FILTER NOT EXISTS { ?k prov:wasInvalidatedBy ?r } }'''
SHAPES = f'''@prefix : <{NS}> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
:CommitmentShape a sh:NodeShape ;
  sh:targetClass :Commitment ;
  sh:property [sh:path :refines; sh:minCount 1],
              [sh:path :verifiedBy; sh:minCount 1],
              [sh:path :evidencedBy; sh:minCount 1],
              [sh:path prov:wasGeneratedBy;
               sh:minCount 1] .
:CheckShape a sh:NodeShape ; sh:targetClass :Check ;
  sh:property [sh:path prov:wasGeneratedBy;
               sh:minCount 1] .
'''


def short(term) -> str:
    return str(term).replace(NS, ':')


def rows(g: Graph, query: str) -> list[tuple]:
    return sorted(tuple(short(v) for v in r) for r in g.query(PREFIXES + query))


def main() -> None:
    g = Graph().parse(PROBE / 'graph' / 'k1.ttl')
    shapes = Graph().parse(data=SHAPES, format='turtle')
    out = [f'graph/k1.ttl: {len(g)} triples', '']

    conforms, _, text = validate(g, shacl_graph=shapes)
    out.append(f'(d) SHACL shapes as printed: conforms = {conforms}')
    if not conforms:
        out.append(text)

    qa = QA.replace(':share', ':PageController_update')
    out.append('\n(a) before editing PageController::update (":share" replaced):')
    out += [f'    {r}' for r in rows(g, qa)] or ['    (none)']
    out.append('\n(b) live commitments another modality contradicts (none expected before any change):')
    out += [f'    {r}' for r in rows(g, QB)] or ['    (none)']
    out.append('\n(c) gaps, as printed (K1 expected: only the screenshot states it):')
    out += [f'    {r}' for r in rows(g, QC)] or ['    (none)']

    ex = Namespace(NS)
    no_checks = Graph(); [no_checks.add(t) for t in g if t[1] != ex.verifiedBy]
    ok, _, _ = validate(no_checks, shacl_graph=shapes)
    out.append(f'\nNegative test 1, K1 without :verifiedBy: conforms = {ok} (expected False)')
    out.append(f"    (a) on it returns {len(rows(no_checks, qa))} rows (expected 0: the query drops a commitment with no check)")
    prov_gen = URIRef('http://www.w3.org/ns/prov#wasGeneratedBy')
    no_prov = Graph(); [no_prov.add(t) for t in g if not (t[1] == prov_gen and str(t[0]).endswith(('C1', 'C2', 'C3', 'C4', 'C5')))]
    ok2, _, _ = validate(no_prov, shacl_graph=shapes)
    out.append(f'Negative test 2, checks without prov:wasGeneratedBy: conforms = {ok2} (expected False)')

    text = '\n'.join(out) + '\n'
    (PROBE / 'logs' / 'graph-validation.txt').write_text(text)
    print(text)


if __name__ == '__main__':
    main()
