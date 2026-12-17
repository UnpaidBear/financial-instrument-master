"""Render the generated RDF graph and execute the static SPARQL examples."""

from rdflib import URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS

from tools.generate_semantics import FIM


PREFIXES = """PREFIX fim: <https://unpaidbear.github.io/financial-instrument-master/semantic/#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
"""

QUERIES = (
    ("Business glossary discovery", """SELECT ?concept ?label WHERE {
  ?concept a skos:Concept ; skos:prefLabel ?label .
} ORDER BY ?label"""),
    ("Financial instrument structural kinds", """SELECT ?kind ?label WHERE {
  ?kind rdfs:subClassOf+ fim:CE-001 ; rdfs:label ?label .
} ORDER BY ?label"""),
    ("Class inheritance", """SELECT ?child ?childLabel ?parent ?parentLabel WHERE {
  ?child rdfs:subClassOf ?parent ; rdfs:label ?childLabel .
  ?parent rdfs:label ?parentLabel .
} ORDER BY ?childLabel ?parentLabel"""),
    ("Relationship discovery", """SELECT ?property ?label ?source ?target WHERE {
  ?property a owl:ObjectProperty ; rdfs:label ?label ;
    fim:sourceEntity ?source ; fim:targetEntity ?target .
} ORDER BY ?property"""),
    ("Concept-to-class traceability", """SELECT ?concept ?class WHERE {
  ?class fim:referencesConcept ?concept .
} ORDER BY ?concept ?class"""),
    ("Entities associated with Financial Instrument", """SELECT ?entity ?label WHERE {
  ?entity fim:referencesConcept fim:CON-001 ; rdfs:label ?label .
} ORDER BY ?label"""),
)


def term_id(term):
    value = str(term)
    if not value.startswith(str(FIM)):
        raise ValueError("Unexpected semantic URI: " + value)
    return value[len(str(FIM)):]


def query_results(graph):
    results = []
    for title, body in QUERIES:
        query = PREFIXES + body
        result = graph.query(query)
        results.append((title, query, [str(variable) for variable in result.vars], list(result)))
    return results


def render_semantic_page(graph, table, esc):
    def link(term):
        identifier = term_id(term)
        return '<a class="id-link" href="#%s">%s</a>' % (esc(identifier), esc(identifier))

    def link_list(terms):
        return " ".join(link(term) for term in sorted(terms, key=str)) or '<span class="muted">None</span>'

    def entry(term, label, definition, links):
        identifier = term_id(term)
        return ('<article class="glossary-entry semantic-entry" id="%s"><h3>%s · %s</h3>'
                '<p>%s</p><div class="entry-meta">%s</div></article>') % (
                    esc(identifier), esc(identifier), esc(label), esc(definition), links)

    classes = sorted(graph.subjects(RDF.type, OWL.Class), key=str)
    properties = sorted(graph.subjects(RDF.type, OWL.ObjectProperty), key=str)
    concepts = sorted(graph.subjects(RDF.type, SKOS.Concept), key=str)
    class_cards = []
    for term in classes:
        identifier = term_id(term)
        refs = list(graph.objects(term, FIM.referencesConcept))
        links = ('<a href="../conceptual-model.html#%s">Conceptual entity</a><br>'
                 'Business concepts: %s') % (esc(identifier), link_list(refs))
        class_cards.append(entry(term, graph.value(term, RDFS.label),
                                 graph.value(term, RDFS.comment), links))
    property_cards = []
    for term in properties:
        identifier = term_id(term)
        source = graph.value(term, FIM.sourceEntity)
        target = graph.value(term, FIM.targetEntity)
        if source is None or target is None:
            raise ValueError("Missing source or target for " + identifier)
        links = ('<a href="../conceptual-model.html#%s">Conceptual relationship</a><br>'
                 'Source: %s &nbsp; Target: %s') % (esc(identifier), link(source), link(target))
        property_cards.append(entry(term, graph.value(term, RDFS.label), "", links))
    concept_cards = []
    for term in concepts:
        identifier = term_id(term)
        classes_for_concept = list(graph.subjects(FIM.referencesConcept, term))
        links = ('<a href="../glossary.html#%s">Business glossary</a><br>'
                 'Conceptual classes: %s<br>Status: %s') % (
                     esc(identifier), link_list(classes_for_concept),
                     esc(graph.value(term, FIM.approvalStatus)))
        concept_cards.append(entry(term, graph.value(term, SKOS.prefLabel),
                                   graph.value(term, SKOS.definition), links))

    hierarchy = sorted(graph.subject_objects(RDFS.subClassOf), key=lambda pair: (str(pair[0]), str(pair[1])))
    hierarchy_rows = [
        (link(child), esc(graph.value(child, RDFS.label)), link(parent),
         esc(graph.value(parent, RDFS.label))) for child, parent in hierarchy
    ]
    auxiliary = sorted(set(graph.subjects(RDF.type, OWL.AnnotationProperty)) |
                       set(graph.subjects(RDF.type, SKOS.ConceptScheme)), key=str)
    auxiliary_rows = [
        ('<span id="%s" class="anchor-target"></span>%s' % (esc(term_id(term)), link(term)),
         "Concept scheme" if (term, RDF.type, SKOS.ConceptScheme) in graph else "Annotation property")
        for term in auxiliary
    ]

    demonstrations = []
    for index, (title, query, variables, rows) in enumerate(query_results(graph), 1):
        rendered_rows = []
        for row in rows:
            rendered_rows.append(tuple(
                link(value) if isinstance(value, URIRef) and str(value).startswith(str(FIM))
                else esc(value) for value in row
            ))
        results = table(variables, rendered_rows) if rendered_rows else '<p class="muted">No results.</p>'
        demonstrations.append(
            '<section id="query-%d"><h3>%s</h3><pre><code>%s</code></pre>'
            '<p>%d result(s), executed against the generated graph during the portal build.</p>%s</section>'
            % (index, esc(title), esc(query), len(rows), results)
        )

    return (
        '<section class="page-heading"><p class="eyebrow">Model as code</p>'
        '<h1>Ontology &amp; Semantic Engineering</h1>'
        '<p>Browse the generated ontology and results from SPARQL queries executed at build time. '
        'The framework is proposed; classes and glossary concepts are not instance data.</p>'
        '<p><a class="button" href="ontology.ttl">Download Turtle ontology</a></p></section>'
        '<nav aria-label="Semantic sections"><a href="#classes">Classes</a> · '
        '<a href="#properties">Object properties</a> · <a href="#concepts">Glossary concepts</a> · '
        '<a href="#hierarchy">Class hierarchy</a> · <a href="#queries">SPARQL examples</a></nav>'
        '<h2 id="classes">OWL classes</h2><div class="glossary-grid">' + "".join(class_cards) + '</div>'
        '<h2 id="properties">OWL object properties</h2>'
        '<p>Source and target are model annotations, not global OWL domain or range axioms.</p>'
        '<div class="glossary-grid">' + "".join(property_cards) + '</div>'
        '<h2 id="concepts">SKOS concepts</h2><div class="glossary-grid">' + "".join(concept_cards) + '</div>'
        '<h2 id="hierarchy">Class hierarchy</h2>' +
        table(["Child", "Child name", "Parent", "Parent name"], hierarchy_rows) +
        '<h2 id="vocabulary">Supporting vocabulary</h2>' + table(["Term", "Type"], auxiliary_rows) +
        '<h2 id="queries">SPARQL examples</h2><p>Structural kinds follow the model hierarchy; '
        'they are not a legal or regulatory classification.</p>' + "".join(demonstrations)
    )
