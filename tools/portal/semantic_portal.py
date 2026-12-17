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
    ("Resources associated with Financial Instrument", """SELECT ?entity ?label WHERE {
  ?entity fim:referencesConcept fim:CON-001 ; rdfs:label ?label .
} ORDER BY ?label"""),
    ("Logical entity and attribute traceability", """SELECT ?entity ?entityLabel ?attribute ?attributeLabel WHERE {
  ?entity fim:referencesConceptual fim:CE-001 ; rdfs:label ?entityLabel ;
          fim:hasAttribute ?attribute .
  ?attribute rdfs:label ?attributeLabel .
} ORDER BY ?entityLabel ?attributeLabel"""),
    ("End-to-end glossary to logical attribute traceability", """SELECT ?concept ?conceptLabel ?conceptual ?conceptualLabel ?logical ?logicalLabel ?attribute ?attributeLabel WHERE {
  ?concept a skos:Concept ; skos:prefLabel ?conceptLabel .
  ?conceptual fim:referencesConcept ?concept ; rdfs:label ?conceptualLabel .
  ?logical fim:referencesConceptual ?conceptual ; fim:hasAttribute ?attribute ;
           rdfs:label ?logicalLabel .
  ?attribute rdfs:label ?attributeLabel .
} ORDER BY ?conceptLabel ?logicalLabel ?attributeLabel"""),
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


def render_semantic_page(graph, validation_results, table, esc):
    def link(term):
        identifier = term_id(term)
        return '<a class="id-link" href="#%s">%s</a>' % (esc(identifier), esc(identifier))

    def link_list(terms):
        return " ".join(link(term) for term in sorted(terms, key=str)) or '<span class="muted">None</span>'

    def portal_link(term):
        identifier = term_id(term)
        if identifier.startswith(("CE-", "CR-")):
            target = "../conceptual-model.html#" + identifier
        elif identifier.startswith(("CON-", "PGX-")):
            target = "../glossary.html#" + identifier
        else:
            target = "#" + identifier
        return '<a class="id-link" href="%s">%s</a>' % (esc(target), esc(identifier))

    def portal_link_list(terms):
        return " ".join(portal_link(term) for term in sorted(terms, key=str)) or '<span class="muted">None</span>'

    def entry(term, label, definition, links):
        identifier = term_id(term)
        return ('<article class="glossary-entry semantic-entry" id="%s"><h3>%s · %s</h3>'
                '<p>%s</p><div class="entry-meta">%s</div></article>') % (
                    esc(identifier), esc(identifier), esc(label), esc(definition), links)

    classes = sorted(graph.subjects(RDF.type, OWL.Class), key=str)
    properties = sorted(graph.subjects(RDF.type, OWL.ObjectProperty), key=str)
    concepts = sorted(graph.subjects(RDF.type, SKOS.Concept), key=str)
    logical_entities = sorted(graph.subjects(RDF.type, FIM.LogicalEntity), key=str)
    logical_attributes = sorted(graph.subjects(RDF.type, OWL.DatatypeProperty), key=str)
    generalisations = sorted(graph.subjects(RDF.type, FIM.ConceptualGeneralisation), key=str)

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

    logical_entity_cards = []
    for term in logical_entities:
        identifier = term_id(term)
        conceptual_refs = list(graph.objects(term, FIM.referencesConceptual))
        concept_refs = list(graph.objects(term, FIM.referencesConcept))
        attributes = list(graph.objects(term, FIM.hasAttribute))
        links = (
            '<a href="../logical-model.html#%s">Logical model entity</a><br>'
            'Conceptual references: %s<br>Glossary references: %s<br>'
            'Attributes: %s'
        ) % (
            esc(identifier), portal_link_list(conceptual_refs), portal_link_list(concept_refs),
            link_list(attributes),
        )
        logical_entity_cards.append(entry(
            term, graph.value(term, RDFS.label), graph.value(term, RDFS.comment), links
        ))

    logical_attribute_cards = []
    for term in logical_attributes:
        identifier = term_id(term)
        owner = graph.value(term, FIM.attributeOf)
        if owner is None:
            raise ValueError("Missing logical entity owner for " + identifier)
        conceptual_refs = list(graph.objects(term, FIM.referencesConceptual))
        concept_refs = list(graph.objects(term, FIM.referencesConcept))
        pattern_id = graph.value(term, FIM.patternId)
        links = (
            '<a href="../logical-model.html#%s">Logical attribute</a><br>'
            '<a href="../logical-model.html#%s">Owning logical entity %s</a><br>'
            'Conceptual references: %s<br>Glossary references: %s<br>'
            'Logical datatype: %s; optional: %s'
        ) % (
            esc(identifier), esc(term_id(owner)), link(owner), portal_link_list(conceptual_refs),
            portal_link_list(concept_refs), esc(graph.value(term, FIM.logicalDatatype)),
            esc(graph.value(term, FIM.isOptional)),
        )
        if pattern_id is not None:
            links += '<br>Expanded from pattern %s' % esc(pattern_id)
        logical_attribute_cards.append(entry(
            term, graph.value(term, RDFS.label), graph.value(term, RDFS.comment), links
        ))

    generalisation_cards = []
    for term in generalisations:
        identifier = term_id(term)
        parent = graph.value(term, FIM.groupParent)
        children = list(graph.objects(term, FIM.groupChild))
        concepts_for_group = list(graph.objects(term, FIM.referencesConcept))
        links = (
            'Parent: %s<br>Children: %s<br>Business concepts: %s'
        ) % (link(parent), link_list(children), portal_link_list(concepts_for_group))
        generalisation_cards.append(entry(
            term, graph.value(term, RDFS.label),
            "Source generalisation " + identifier + "; class hierarchy links are shown above.",
            links,
        ))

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

    mapping_rows = [
        ("Conceptual entities (CE YAML)", "OWL classes with source labels and definitions.", "Implemented",
         "No equivalence to business concepts or instance data is asserted."),
        ("Conceptual generalisations (CG YAML)", "RDFS subclass links; source groupings remain traceable.", "Implemented",
         "No disjointness or completeness axioms are added."),
        ("Conceptual relationships (CR YAML)", "OWL object properties with source and target annotations; SHACL class and cardinality shapes.", "Implemented",
         "No global OWL domain, range, inverse or functionality axioms are inferred."),
        ("Business glossary concepts (CON / PGX YAML)", "SKOS concepts and concept schemes.", "Implemented",
         "No broader/narrower links or external thesaurus mappings are inferred."),
        ("Logical entities and attributes (logical-model.json)", "Logical entity resources and OWL datatype-property terms with explicit source references and pattern expansion.", "Implemented",
         "Technology-neutral logical datatypes remain literals; no XSD ranges are asserted."),
        ("Cross-layer references", "Generated links from explicit conceptualRefs and glossaryRefs; SPARQL traverses glossary, conceptual, logical and attribute resources.", "Implemented",
         "References are traceability, not semantic equivalence."),
        ("Relationship cardinalities", "SHACL minCount/maxCount and target-class checks for explicit forward and inverse bounds; pySHACL fixtures.", "Implemented",
         "Validation uses explicit values in synthetic, declared-scope graphs."),
        ("Logical datatype profile", "Potential mapping of logical datatypes to XSD datatypes.", "Proposed",
         "Requires an approved representation profile; Identifier, Code and Timestamp are not mapped."),
        ("Additional conceptual constraints (CC)", "Potential SHACL mappings for rules beyond the supported cardinality bounds.", "Proposed",
         "Current unsupported constraints and reasons are listed in the validation report."),
        ("Physical data products", "No physical mapping is emitted.", "Unsupported",
         "No authoritative physical data-product source exists in this repository."),
        ("External ontology alignment", "No external ontology terms or alignments are emitted.", "Unsupported",
         "No alignment has been implemented or validated."),
        ("Live SPARQL service / graph database", "None; SPARQL examples execute against the generated static graph during portal build.", "Unsupported",
         "No endpoint or graph database is introduced."),
    ]
    mapping_table = table(
        ["Source architectural artefact", "Generated semantic representation", "Status", "Scope"],
        [
            (esc(source), esc(representation), "<strong>%s</strong>" % esc(status), esc(scope))
            for source, representation, status, scope in mapping_rows
        ],
    )

    validation_rows = [
        (
            esc(case["name"]),
            "Conforms" if case["conforms"] else "Does not conform",
            esc(case["violationCount"]),
            "Expected " + ("conforms" if case["expectedConforms"] else "does not conform"),
        )
        for case in validation_results["cases"]
    ]
    constraint_rows = [
        (
            '<span id="%s" class="anchor-target"></span>%s' % (esc(item["id"]), esc(item["id"])),
            esc(item["type"]),
            "<strong>%s</strong>" % esc(item["status"]),
            esc(item["statement"]),
            esc(item["reason"]),
        )
        for item in validation_results["constraintCoverage"]
    ]
    validation_summary = (
        '<p>%d synthetic cases executed with %s. %d of %d conceptual constraints are reported '
        'as unsupported; they are not silently converted to business rules.</p>'
        % (
            len(validation_results["cases"]),
            esc(validation_results["engine"]),
            len(validation_results["unsupportedConstraints"]),
            len(validation_results["constraintCoverage"]),
        )
    )

    return (
        '<section class="page-heading"><p class="eyebrow">Model as code</p>'
        '<h1>Ontology &amp; Semantic Engineering</h1>'
        '<p><strong>Flagship semantic engineering reference implementation.</strong> It demonstrates the '
        'convergence of traditional enterprise conceptual and logical information modelling with W3C '
        'Semantic Web standards. Authoritative business concepts and information models are transformed '
        'into machine-readable RDF, OWL, RDFS and SKOS artefacts using a governed model-as-code approach, '
        'supporting SPARQL queries, semantic interoperability and knowledge graph development.</p>'
        '<p>RDF is generated as Turtle. SPARQL examples execute at build time; SHACL validation uses '
        'synthetic instances. The source business models remain proposed. No external ontology alignment, '
        'live SPARQL endpoint or graph database is implemented. Conceptual and logical resources are not '
        'business instances.</p>'
        '<p><a class="button" href="ontology.ttl">Download Turtle ontology</a> '
        '<a class="button" href="traceability.ttl">Download traceability graph</a> '
        '<a class="button" href="shapes.ttl">Download SHACL shapes</a> '
        '<a class="button" href="validation-results.json">Download validation results</a></p></section>'
        '<nav aria-label="Semantic sections"><a href="#mapping">Source-to-semantic mapping</a> · '
        '<a href="#classes">Classes</a> · '
        '<a href="#properties">Object properties</a> · <a href="#concepts">Glossary concepts</a> · '
        '<a href="#logical-entities">Logical entities</a> · <a href="#logical-attributes">Logical attributes</a> · '
        '<a href="#validation">SHACL validation</a> · <a href="#queries">SPARQL examples</a></nav>'
        '<h2 id="mapping">Source-to-semantic mapping matrix</h2>' + mapping_table +
        '<h2 id="classes">OWL classes</h2><div class="glossary-grid">' + "".join(class_cards) + '</div>'
        '<h2 id="properties">OWL object properties</h2>'
        '<p>Source and target are model annotations, not global OWL domain or range axioms.</p>'
        '<div class="glossary-grid">' + "".join(property_cards) + '</div>'
        '<h2 id="concepts">SKOS concepts</h2><div class="glossary-grid">' + "".join(concept_cards) + '</div>'
        '<h2 id="generalisations">Conceptual generalisations</h2><div class="glossary-grid">' +
        "".join(generalisation_cards) + '</div>'
        '<h2 id="logical-entities">Logical entities</h2><div class="glossary-grid">' +
        "".join(logical_entity_cards) + '</div>'
        '<h2 id="logical-attributes">Logical attributes</h2><div class="glossary-grid">' +
        "".join(logical_attribute_cards) + '</div>'
        '<h2 id="hierarchy">Class hierarchy</h2>' +
        table(["Child", "Child name", "Parent", "Parent name"], hierarchy_rows) +
        '<h2 id="vocabulary">Supporting vocabulary</h2>' + table(["Term", "Type"], auxiliary_rows) +
        '<h2 id="validation">SHACL validation</h2>' + validation_summary +
        table(["Synthetic instance case", "Result", "Violations", "Expected"], validation_rows) +
        '<h3>Conceptual constraint mapping status</h3>' +
        table(["ID", "Type", "Status", "Source statement", "Mapping note"], constraint_rows) +
        '<h2 id="queries">SPARQL examples</h2><p>Structural kinds follow the model hierarchy; '
        'they are not a legal or regulatory classification.</p>' + "".join(demonstrations)
    )
