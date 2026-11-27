"""Writes graph/k1.ttl: commitment K1 ("recipients can only view") as a fragment of the paper's
decision graph, with the paper's vocabulary (Fig. 1 and Fig. 2), anchored in real artifacts:

- the requirement text R1 (requirements/R1-sharing.md), which doesn't state what recipients can do;
- ImageRegions on the Permissions screenshot (evidence/k1_permissions.png): the Recipients row and its Create, Update and Delete boxes;
- the code entities BookStack v25.11.6 uses to enforce it;
- checks C1 to C5 (checks/K1RecipientsCanOnlyViewTest.php), with their provenance and fault results.

    python3 -I e1-prototype/scripts/build_k1_graph.py      (from the repo root)
"""
import hashlib
import json
import pathlib

PROBE = pathlib.Path(__file__).resolve().parent.parent


def sha(p: str) -> str:
    return hashlib.sha256((PROBE / p).read_bytes()).hexdigest()


req = (PROBE / 'requirements/R1-sharing.md').read_text()
sentence = "A book's owner can share the book with a role. The role's members are then the book's recipients."
start = req.index(sentence)
rows = {r['role']: r for r in json.loads((PROBE / 'evidence/k1_permissions.regions.json').read_text())['rows']}
rec = rows['Recipients']
box = rec['region']
upd = rec['actions']['update']['region']
cre = rec['actions']['create']['region']
dele = rec['actions']['delete']['region']
code = 'v25.11.6 (8fcd3b2)'

ttl = f'''@prefix : <http://example.org/kamip-probe#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

# K1 of the KAMIP 2026 probe, built by scripts/build_k1_graph.py. Vocabulary as in the paper's
# Fig. 1 and Fig. 2; the namespace is a placeholder.

# --- Artifacts, each in one version -------------------------------------------------------------
:R1doc a :Artifact ; :modality :text ; rdfs:label "e1-prototype/requirements/R1-sharing.md" ; :sha256 "{sha('requirements/R1-sharing.md')}" .
:Shot1 a :Artifact ; :modality :screenshot ; rdfs:label "e1-prototype/evidence/k1_permissions.png" ;
    :sha256 "{sha('evidence/k1_permissions.png')}" ;
    :capturedFrom "BookStack {code}, /books/team-handbook/permissions, 1920 x 1080 CSS px at device scale 2" ;
    prov:generatedAtTime "2026-11-16T10:35:36Z"^^xsd:dateTime .
:Code a :Artifact ; :modality :code ; rdfs:label "BookStack" ; :version "{code}" ;
    :url "https://github.com/BookStackApp/BookStack/releases/tag/v25.11.6" ; :commit "8fcd3b24b327660de884b11b1a8c23c52ad00038" .

# --- Requirement fragment: silent on what recipients may do ---------------------------------------
:R1 a :Requirement ; rdfs:label "Sharing a book" ; :evidencedBy :R1span .
:R1span a :TextSpan ; :inArtifact :R1doc ; :modality :text ; :start {start} ; :end {start + len(sentence)} ;
    rdfs:comment "{sentence}" .

# --- Commitment K1 --------------------------------------------------------------------------------
:K1 a :Commitment ;
    rdfs:label "Recipients can only view the shared book" ;
    :refines :R1 ;
    :property :recipientPermission ; :value "view" ;
    :rejects :A1 ;
    :constrains :PageController_show, :PageController_edit, :PageController_update,
        :PageController_create, :PageController_showDelete, :PageController_destroy,
        :PermissionsController_showForBook, :PermissionsController_updateForBook ;
    :verifiedBy :C1, :C2, :C3, :C4, :C5 ;
    :evidencedBy :IR1, :IR1create, :IR1update, :IR1delete ;
    prov:wasGeneratedBy :ReferenceEntry .

:A1 a :Alternative ; rdfs:label "Recipients can edit the shared book" .

:IR1 a :ImageRegion ; :inArtifact :Shot1 ; :modality :screenshot ;
    :x {box['x']} ; :y {box['y']} ; :width {box['w']} ; :height {box['h']} ;
    rdfs:comment "The Recipients row: View on; Create, Update and Delete off." .
:IR1update a :ImageRegion ; :inArtifact :Shot1 ; :modality :screenshot ;
    :x {upd['x']} ; :y {upd['y']} ; :width {upd['w']} ; :height {upd['h']} ;
    rdfs:comment "The Recipients row's Update box, off." .
:IR1create a :ImageRegion ; :inArtifact :Shot1 ; :modality :screenshot ;
    :x {cre['x']} ; :y {cre['y']} ; :width {cre['w']} ; :height {cre['h']} ;
    rdfs:comment "The Recipients row's Create box, off." .
:IR1delete a :ImageRegion ; :inArtifact :Shot1 ; :modality :screenshot ;
    :x {dele['x']} ; :y {dele['y']} ; :width {dele['w']} ; :height {dele['h']} ;
    rdfs:comment "The Recipients row's Delete box, off." .

# --- Code entities that enforce it, in BookStack {code} ----------------------------------------
:PageController_show a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Entities\\\\Controllers\\\\PageController::show" ; :file "app/Entities/Controllers/PageController.php" ; :line 138 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L138" .
:PageController_edit a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Entities\\\\Controllers\\\\PageController::edit" ; :file "app/Entities/Controllers/PageController.php" ; :line 197 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L197" .
:PageController_update a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Entities\\\\Controllers\\\\PageController::update" ; :file "app/Entities/Controllers/PageController.php" ; :line 218 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L218" .
:PageController_create a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Entities\\\\Controllers\\\\PageController::create" ; :file "app/Entities/Controllers/PageController.php" ; :line 46 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L46" .
:PageController_showDelete a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Entities\\\\Controllers\\\\PageController::showDelete" ; :file "app/Entities/Controllers/PageController.php" ; :line 273 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L273" .
:PageController_destroy a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Entities\\\\Controllers\\\\PageController::destroy" ; :file "app/Entities/Controllers/PageController.php" ; :line 318 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L318" .
:PermissionsController_showForBook a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Permissions\\\\PermissionsController::showForBook" ; :file "app/Permissions/PermissionsController.php" ; :line 88 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Permissions/PermissionsController.php#L88" .
:PermissionsController_updateForBook a :CodeEntity ; :inArtifact :Code ; :modality :code ;
    :symbol "BookStack\\\\Permissions\\\\PermissionsController::updateForBook" ; :file "app/Permissions/PermissionsController.php" ; :line 103 ;
    :url "https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Permissions/PermissionsController.php#L103" .

# --- Checks, with provenance and planted-fault results ------------------------------------------
:C1 a :Check, :Test ; rdfs:label "A recipient can view a page of the shared book" ;
    :file "e1-prototype/checks/K1RecipientsCanOnlyViewTest.php" ; :testName "test_c1_recipient_can_view_page_in_shared_book" ;
    :runsOn :PageController_show ; :failsOn :F1 ; :passesOn :F2, :F3, :F4, :F5 ;
    prov:wasGeneratedBy :DraftChecks .
:C2 a :Check, :Test ; rdfs:label "A recipient can't open the editor or save an edit" ;
    :file "e1-prototype/checks/K1RecipientsCanOnlyViewTest.php" ; :testName "test_c2_recipient_cannot_edit_page_in_shared_book" ;
    :runsOn :PageController_edit, :PageController_update ; :failsOn :F2 ; :passesOn :F1, :F3, :F4, :F5 ;
    prov:wasGeneratedBy :DraftChecks .
:C3 a :Check, :Test ; rdfs:label "Only a permission manager can change the book's permissions" ;
    :file "e1-prototype/checks/K1RecipientsCanOnlyViewTest.php" ; :testName "test_c3_only_permission_managers_can_change_book_permissions" ;
    :runsOn :PermissionsController_showForBook, :PermissionsController_updateForBook ; :failsOn :F3 ; :passesOn :F1, :F2, :F4, :F5 ;
    prov:wasGeneratedBy :DraftChecks .
:C4 a :Check, :Test ; rdfs:label "A recipient can't create a page in the shared book, not even a draft" ;
    :file "e1-prototype/checks/K1RecipientsCanOnlyViewTest.php" ; :testName "test_c4_recipient_cannot_create_page_in_shared_book" ;
    :runsOn :PageController_create ; :failsOn :F4 ; :passesOn :F1, :F2, :F3, :F5 ;
    prov:wasGeneratedBy :DraftChecks2 .
:C5 a :Check, :Test ; rdfs:label "A recipient can't open the delete screen or delete a page" ;
    :file "e1-prototype/checks/K1RecipientsCanOnlyViewTest.php" ; :testName "test_c5_recipient_cannot_delete_page_in_shared_book" ;
    :runsOn :PageController_showDelete, :PageController_destroy ; :failsOn :F5 ; :passesOn :F1, :F2, :F3, :F4 ;
    prov:wasGeneratedBy :DraftChecks2 .

:F1 a :PlantedFault ; rdfs:label "Viewing a page requires edit rights" ; :file "e2-correctness/faults/F1.patch" .
:F2 a :PlantedFault ; rdfs:label "Saving a page checks view rights instead of edit rights" ; :file "e2-correctness/faults/F2.patch" .
:F3 a :PlantedFault ; rdfs:label "Saving a book's permissions checks view rights instead of permission-management rights" ; :file "e2-correctness/faults/F3.patch" .
:F4 a :PlantedFault ; rdfs:label "Starting a new page in a book checks view rights instead of create rights" ; :file "e2-correctness/faults/F4.patch" .
:F5 a :PlantedFault ; rdfs:label "Deleting a page checks view rights instead of delete rights" ; :file "e2-correctness/faults/F5.patch" .

# --- Provenance ------------------------------------------------------------------------------------
:ClaudeCode a prov:SoftwareAgent ;
    rdfs:label "Claude Code (Anthropic), in a session separate from the probe's coding agent" .
:TMPaiva a prov:Person ; rdfs:label "T. M. Paiva" .
:DraftChecks a prov:Activity ; prov:wasAssociatedWith :ClaudeCode ; prov:used :K1 ;
    prov:endedAtTime "2026-11-16T10:00:00Z"^^xsd:dateTime ;
    rdfs:comment "Checks drafted from K1 alone, before any agent change, for the author to review." .
:DraftChecks2 a prov:Activity ; prov:wasAssociatedWith :ClaudeCode ; prov:used :K1 ;
    prov:endedAtTime "2026-11-26T00:30:00Z"^^xsd:dateTime ;
    rdfs:comment "C4 and C5, for creating and deleting, drafted from K1 alone, before any agent change, for the author to review." .
:ReviewChecks a prov:Activity ; prov:wasAssociatedWith :TMPaiva ;
    prov:used :K1, :C1, :C2, :C3, :C4, :C5 ;
    prov:endedAtTime "2026-11-26T02:30:00Z"^^xsd:dateTime ;
    rdfs:comment "The author reviewed C1 to C5 against K1 and approved them as drafted, on 25 Nov 2026 (EST)." .
:ReferenceEntry a prov:Activity ; prov:wasAssociatedWith :ClaudeCode ; prov:used :Shot1 ;
    rdfs:comment "K1 entered by hand from the screenshot, as the reference for scoring the model's extraction." .
'''
out = PROBE / 'graph' / 'k1.ttl'
out.parent.mkdir(exist_ok=True)
out.write_text(ttl)
print('written', out, f'({len(ttl.splitlines())} lines)')
