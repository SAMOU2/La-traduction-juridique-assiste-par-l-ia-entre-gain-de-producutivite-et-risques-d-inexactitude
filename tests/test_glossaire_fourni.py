"""Le glossaire fourni avec l'application : ``donnees/glossaire_juridique.csv``.

Les autres tests utilisent le petit glossaire d'essai (voir ``conftest.py``). Ceux-ci
vérifient le fichier que l'application ouvre au démarrage : il se lit sans perte, ses
entrées sont complètes, et les deux écrans fonctionnent avec lui.

Les nombres attendus (nombre d'entrées, résultats pour « contrat »…) décrivent le
contenu actuel du fichier : ils sont à mettre à jour quand le glossaire est enrichi.
Le nombre d'entrées est écrit dans ``conftest.py``.

Depuis la version 0.8, le fichier a deux parties : 1 000 entrées complètes (définition et
phrase d'exemple), puis des « termes seuls » (terme, équivalent, catégorie, domaine). Depuis
la version 0.11, les termes seuls reçoivent à leur tour une phrase d'exemple, par étapes : la quatrième et
dernière est faite dans la version 0.14, et chaque terme seul a sa phrase. Depuis la version 0.13, chaque terme
seul a aussi sa définition, dans les deux langues, et des synonymes quand il en existe : le vocabulaire général,
puis les treize domaines du droit. La version 0.15 complète les synonymes des 1 000 entrées complètes. La
version 0.16 écrit la mention « à vérifier » de l'équivalent dans une colonne à elle, « source_equivalent », pour
les 5 000 entrées : jusque-là, seuls les termes seuls la portaient. La version 0.18 remplace cette mention par
« attesté », suivi du texte officiel et de l'article, pour les équivalents lus dans un texte officiel publié dans
les deux langues (``outils/glossaire/attester.py``) : le nombre attendu est écrit dans ``conftest.py``.
"""

from collections import Counter

import pytest
import regex
from conftest import (
    ENTREES_COMPLETES,
    EQUIVALENTS_ATTESTES,
    GLOSSAIRE_FOURNI,
    NOMBRE_D_ENTREES,
    TERMES_SEULS_AVEC_DEFINITION,
    TERMES_SEULS_AVEC_EXEMPLE,
)

from traducteur.glossaire import (
    COLONNES,
    definition_a_verifier,
    equivalent_a_verifier,
    equivalent_atteste,
    equivalents_a_verifier,
    lieu_de_l_attestation,
    mention_a_verifier,
    source_de_l_equivalent,
    synonymes_a_verifier,
)
from traducteur.langues import AR, FR, cle_souple, cle_stricte, contient_arabe
from traducteur.surlignage import positions_du_terme
from traducteur.traduction import (
    ATTESTE,
    NEUTRE,
    SOURCE,
    TERME,
    Traducteur,
    cle_phrase,
    se_remplace_dans_un_texte,
)

#: Catégories des noms, et catégories des mots que la traduction d'un texte ne remplace pas.
NOMS = {"nom", "nom masculin", "nom féminin", "nom masculin pluriel", "nom féminin pluriel",
        "locution nominale masculine", "locution nominale féminine", "locution nominale (masculin pluriel)",
        "locution nominale (féminin pluriel)"}
AUTRES_MOTS = {"adjectif", "locution adjectivale", "verbe", "locution verbale", "adverbe", "locution adverbiale",
               "préposition", "locution prépositive", "conjonction", "locution conjonctive"}


def nombre(valeur: int) -> str:
    """Un nombre écrit comme dans l'application : 1 000, avec une espace fine insécable."""
    return f"{valeur:,}".replace(",", "\u202f")


def balise(traduction) -> str:
    """Texte traduit, les termes du glossaire entre crochets et les mots non traduits entre accolades."""
    marques = {TERME: "[{}]", SOURCE: "{{{}}}", ATTESTE: "{}", NEUTRE: "{}"}
    return "".join(marques[morceau.nature].format(morceau.texte) for morceau in traduction.morceaux)


@pytest.fixture(scope="module")
def traducteur(glossaire_fourni):
    return Traducteur(glossaire_fourni)


# ------------------------------------------------------------------ contenu du fichier
def test_le_glossaire_fourni_se_charge(glossaire_fourni):
    assert len(glossaire_fourni) == NOMBRE_D_ENTREES
    assert glossaire_fourni.nom == "glossaire_juridique.csv"
    assert glossaire_fourni.encodage == "UTF-8" and glossaire_fourni.separateur == ";"
    assert glossaire_fourni.colonnes == list(COLONNES)  # toutes les colonnes, dans l'ordre documenté
    assert glossaire_fourni.colonnes_ignorees == [] and glossaire_fourni.lignes_ignorees == 0
    assert [entree.numero for entree in glossaire_fourni.entrees] == list(range(1, NOMBRE_D_ENTREES + 1))


def test_le_fichier_s_ouvre_dans_un_tableur():
    """Marque d'ordre des octets au début (Excel reconnaît ainsi l'UTF-8) et fins de ligne simples."""
    brut = GLOSSAIRE_FOURNI.read_bytes()
    assert brut.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in brut and brut.endswith(b"\n")


def test_chaque_entree_est_complete(glossaire_fourni):
    """Les 1 000 premières entrées : terme, catégorie, domaine, définition, source, ressources, exemple."""
    for entree in glossaire_fourni.entrees[:ENTREES_COMPLETES]:
        nom = f"n° {entree.numero} : {entree.terme_fr}"
        assert entree.categorie_fr in NOMS, nom
        assert entree.terme_fr and contient_arabe(entree.terme_ar), nom
        assert not contient_arabe(entree.terme_fr), nom
        assert entree.categorie_fr and entree.categorie_ar and entree.domaines, nom
        assert entree.definition_fr and contient_arabe(entree.definition_ar), nom
        assert not contient_arabe(entree.definition_fr), nom
        assert entree.source_definition and entree.ressources, nom
        # Depuis la version 0.16, l'équivalent d'une entrée complète porte la mention « à vérifier », comme celui
        # d'un terme seul. Depuis la version 0.18, il porte à la place le texte officiel où il est attesté, quand
        # il y en a un. Sa définition a sa propre mention, ou sa source.
        a_verifier = equivalent_a_verifier(entree) == "équivalent d’exemple"
        assert a_verifier != (equivalent_atteste(entree) is not None), nom
        assert definition_a_verifier(entree) in (None, "définition d’exemple"), nom
        assert entree.pluriel_fr or not entree.pluriel_ar, nom  # un pluriel arabe a son pluriel français
        assert entree.contextes, nom  # chaque entrée a sa phrase d'exemple
        for contexte in entree.contextes:
            assert contexte.fr and contexte.ar and contexte.source, nom
            assert not contient_arabe(contexte.fr) and contient_arabe(contexte.ar), nom


def test_les_termes_seuls(glossaire_fourni):
    """Les entrées suivantes (versions 0.8 et 0.9) : terme, équivalent, catégorie, domaine et ressources.

    Depuis la version 0.11, elles reçoivent une phrase d'exemple : d'abord tous les adjectifs, les verbes et
    les locutions, et une partie des noms (vocabulaire général, droit civil, justice et procédure, droit pénal ;
    dans la version 0.12, droit des affaires, droit constitutionnel, droit administratif, droit de la famille et
    droit du travail). Depuis la version 0.14, elles ont toutes la leur : les noms des derniers domaines l'ont
    reçue. Depuis la version 0.13, elles ont toutes une définition, dans les deux langues : les
    termes du vocabulaire général et ceux des domaines du droit. Aucune forme d'un nom seul ne désigne
    un autre nom : la traduction d'un texte n'aurait rien pour choisir entre les deux. Un adjectif, un verbe ou
    une locution peut partager une forme avec une autre entrée (« منع » : « interdiction » et « interdire »),
    puisque la traduction d'un texte ne le remplace pas.
    """
    seuls = glossaire_fourni.entrees[ENTREES_COMPLETES:]
    assert len(seuls) == NOMBRE_D_ENTREES - ENTREES_COMPLETES
    noms = Traducteur(glossaire_fourni)._noms  # les entrées que la traduction d'un texte remplace
    for entree in seuls:
        nom = f"n° {entree.numero} : {entree.terme_fr}"
        assert entree.terme_fr and not contient_arabe(entree.terme_fr) and contient_arabe(entree.terme_ar), nom
        assert entree.categorie_fr in NOMS | AUTRES_MOTS and contient_arabe(entree.categorie_ar), nom
        assert entree.domaines and entree.ressources, nom
        # L'équivalent porte la mention « à vérifier », ou le texte officiel où il est attesté (version 0.18) : la
        # fiche l'affiche à son pied. Quand le terme a sa définition (dans les deux langues, ou pas du tout), elle
        # a sa propre mention, dans la colonne « source_definition ». Avant la version 0.16, cette colonne portait
        # les deux mentions : « à vérifier (équivalent et définition d'exemple) ».
        a_verifier = equivalent_a_verifier(entree) == "équivalent d’exemple"
        assert a_verifier != (equivalent_atteste(entree) is not None), nom
        assert bool(entree.definition_fr) == bool(entree.definition_ar), nom
        if entree.definition_fr:
            assert contient_arabe(entree.definition_ar) and not contient_arabe(entree.definition_fr), nom
            assert entree.source_definition == "à vérifier (définition d’exemple)", nom
            assert definition_a_verifier(entree) == "définition d’exemple", nom
        else:
            assert entree.source_definition == "" and definition_a_verifier(entree) is None, nom
        # Une phrase d'exemple, et une seule, dans les deux langues, rédigée pour le glossaire : « à vérifier ».
        assert len(entree.contextes) == 1, nom
        for contexte in entree.contextes:
            assert contexte.fr and contient_arabe(contexte.ar) and not contient_arabe(contexte.fr), nom
            assert mention_a_verifier(contexte.source) == "phrase d’exemple", nom
        assert entree.pluriel_fr or not entree.pluriel_ar, nom
        if entree.categorie_fr in AUTRES_MOTS:
            # Chaque adjectif, chaque verbe et chaque locution a sa définition (version 0.13), comme les noms.
            assert entree.definition_fr, nom
            assert not entree.pluriel_fr and not entree.pluriel_ar, nom
            assert not se_remplace_dans_un_texte(entree), nom
            continue
        assert se_remplace_dans_un_texte(entree), nom
        for langue in (FR, AR):
            for forme in (*entree.formes(langue), *entree.synonymes(langue)):
                assert [autre for autre, _ in noms.reconnaitre(forme, langue)] == [entree], (nom, forme)
    # Les mots qui ne sont pas des noms se trouvent tous dans cette seconde partie.
    assert all(se_remplace_dans_un_texte(entree) for entree in glossaire_fourni.entrees[:ENTREES_COMPLETES])
    # Chaque terme seul a sa phrase (version 0.14) et sa définition (version 0.13) : les deux nombres attendus
    # sont celui des termes seuls.
    assert sum(1 for entree in seuls if entree.contextes) == len(seuls) == TERMES_SEULS_AVEC_EXEMPLE
    assert sum(1 for entree in seuls if entree.definition_fr) == len(seuls) == TERMES_SEULS_AVEC_DEFINITION


#: La source d'un équivalent attesté : le texte officiel, l'article, puis le numéro du Journal officiel et sa date.
SOURCE_ATTESTEE = regex.compile(
    r"attesté : (?:Constitution|Code [^,]+|Loi (?:organique )?n° \d\d-\d\d [^,]+), art\. \d+(?: (?:bis|ter))?(?: \d+)?"
    r" — (?:article modifié ou ajouté par la loi (?:organique )?n° \d\d-\d\d, )?"
    r"Journal officiel n° \d+ du \d+ \p{L}+ 20\d\d")


def test_chaque_equivalent_est_a_verifier_ou_atteste(glossaire_fourni):
    """La colonne « source_equivalent » porte la mention « à vérifier » (version 0.16) ou une attestation (0.18).

    Aucun équivalent du glossaire fourni n'est repris d'une source écrite à la main. La mention « à vérifier »
    s'affiche sous quatre équivalents sur cinq : elle vaut pour les autres équivalents (elle s'écrit alors au
    pluriel) et pour les synonymes. Les autres équivalents sont attestés : la colonne nomme le texte officiel et
    l'article où le terme et son équivalent se lisent ; leurs autres équivalents et leurs synonymes ne le sont pas.
    Les mentions des définitions ne changent pas : sept définitions citent le Code civil, les autres sont à
    vérifier.
    """
    assert glossaire_fourni.colonnes[:3] == ["terme_fr", "terme_ar", "source_equivalent"]
    avec_d_autres_equivalents = avec_des_synonymes = 0
    attestes = []
    for entree in glossaire_fourni.entrees:
        nom = f"n° {entree.numero} : {entree.terme_fr}"
        assert source_de_l_equivalent(entree) == "", nom
        atteste = equivalent_atteste(entree)
        if atteste is None:
            assert entree.source_equivalent == "à vérifier (équivalent d’exemple)", nom
            assert equivalent_a_verifier(entree) == "équivalent d’exemple", nom
        else:
            attestes.append(entree)
            assert SOURCE_ATTESTEE.fullmatch(entree.source_equivalent), (nom, entree.source_equivalent)
            assert entree.source_equivalent == f"attesté : {atteste}" and equivalent_a_verifier(entree) is None, nom
            assert " — " not in lieu_de_l_attestation(atteste) and ", art. " in lieu_de_l_attestation(atteste), nom
        for langue in (FR, AR):
            # Dans chaque sens de traduction : les synonymes de la langue cible sont les « autres équivalents ».
            synonymes = len(entree.synonymes(langue))
            if atteste is None:
                assert equivalents_a_verifier(entree, langue) == (
                    "équivalents d’exemple" if synonymes else "équivalent d’exemple"), nom
                assert synonymes_a_verifier(entree, langue) == (
                    None, "synonyme d’exemple", "synonymes d’exemple")[min(synonymes, 2)], nom
            else:
                assert equivalents_a_verifier(entree, langue) is None, nom
                assert synonymes_a_verifier(entree, langue) == (
                    None, "synonyme non attesté", "synonymes non attestés")[min(synonymes, 2)], nom
        avec_d_autres_equivalents += bool(entree.synonymes_ar)
        avec_des_synonymes += bool(entree.synonymes_fr)
    completes = glossaire_fourni.entrees[:ENTREES_COMPLETES]
    # Du français vers l'arabe : les entrées dont la fiche écrit la mention au pluriel, et celles dont le cercle
    # « Synonymes » porte la mention.
    assert sum(1 for entree in completes if entree.synonymes_ar) == 358
    assert sum(1 for entree in completes if entree.synonymes_fr) == 223
    assert (avec_d_autres_equivalents, avec_des_synonymes) == (358 + 296, 223 + 546)
    # Les équivalents attestés : 391 entrées complètes et 555 termes seuls. Du français vers l'arabe, 213 ont
    # d'autres équivalents, qui restent à vérifier, et 199 ont des synonymes, qui le restent aussi.
    assert len(attestes) == EQUIVALENTS_ATTESTES == 391 + 555
    assert sum(1 for entree in attestes if entree.numero <= ENTREES_COMPLETES) == 391
    assert sum(1 for entree in attestes if entree.synonymes_ar) == 213
    assert sum(1 for entree in attestes if entree.synonymes_fr) == 199
    # Chaque terme attesté cite un des quatorze textes lus ; quatre sur dix citent la Constitution.
    textes_cites = Counter(lieu_de_l_attestation(equivalent_atteste(entree)).rsplit(", art. ", 1)[0]
                           for entree in attestes)
    assert len(textes_cites) == 14 and textes_cites.most_common(1) == [("Constitution", 384)]
    sources = Counter(entree.source_definition for entree in glossaire_fourni.entrees)
    assert sources["à vérifier (définition d’exemple)"] == NOMBRE_D_ENTREES - 7 and len(sources) == 6
    assert all(mention_a_verifier(source) is None for source in sources if not source.startswith("à vérifier"))


def test_les_definitions_des_termes_seuls(glossaire_fourni):
    """Version 0.13 : la définition d'un terme seul est courte, ne reprend pas le terme, et ne sert qu'une fois."""
    seuls = [entree for entree in glossaire_fourni.entrees[ENTREES_COMPLETES:] if entree.definition_fr]
    for entree in seuls:
        nom = f"n° {entree.numero} : {entree.terme_fr}"
        assert entree.definition_fr[0].isupper() and "'" not in entree.definition_fr, nom  # apostrophes courbes
        for langue in (FR, AR):
            definition = entree.definition(langue)
            assert definition.endswith(".") and len(definition) <= 200, nom
            # Un synonyme n'est ni le terme, ni un synonyme déjà donné.
            cles = [cle_souple(forme) for forme in (entree.terme(langue), *entree.synonymes(langue))]
            assert len(cles) == len(set(cles)), nom
    # La définition d'un terme seul n'est celle d'aucune autre entrée, complète ou non.
    for langue in (FR, AR):
        emplois = Counter(cle_phrase(entree.definition(langue)) for entree in glossaire_fourni.entrees
                          if entree.definition(langue))
        assert [entree.terme_fr for entree in seuls if emplois[cle_phrase(entree.definition(langue))] != 1] == []
    # Le terme défini n'est pas dans sa définition. Deux exceptions, en arabe, sont des mots de même écriture :
    # « البلدية », la commune, dans la définition de « بلدي » (communal), et « الجمهورية », la République, dans
    # celle de « جمهوري » (républicain).
    reprises = [(entree.terme_fr, langue) for entree in seuls for langue in (FR, AR)
                if positions_du_terme(entree.definition(langue), entree, langue)]
    assert reprises == [("communal", AR), ("républicain", AR)]
    # « protégé », « protéger » et « protection » : trois termes seuls, chacun avec sa définition et ses synonymes.
    protege, = (entree for entree in seuls if entree.terme_fr == "protégé")
    assert protege.definition_fr == "Qui bénéficie d’une protection que la loi organise ou que le juge accorde."
    assert protege.definition_ar == "الذي يستفيد من حماية ينظمها القانون أو يمنحها القاضي."
    assert (protege.synonymes_fr, protege.synonymes_ar) == (["préservé", "sauvegardé"], ["مصون"])
    assert {"protéger", "protection"} <= {entree.terme_fr for entree in seuls}


#: Version 0.15 : entrées complètes qui ont au moins un synonyme ; celles qui en ont en français ; en arabe.
ENTREES_COMPLETES_AVEC_SYNONYMES = (462, 223, 358)
#: Synonymes d'une entrée complète qui sont aussi le terme, le pluriel ou un synonyme d'une autre entrée. Tous sont
#: antérieurs à la version 0.15 (« traite » s'écrit, à l'accent près, comme « traité »).
SYNONYMES_PARTAGES = [
    ("contrat", "convention"), ("contrat", "accord"), ("contrat", "اتفاق"), ("coutume", "usage"), ("usage", "coutume"),
    ("décision", "مقرر"), ("paiement", "دفع"), ("victime", "مضرور"), ("nantissement", "gage"), ("époux", "conjoint"),
    ("lettre de change", "traite"), ("crédit", "قرض"),
]


def test_les_synonymes_des_entrees_completes(glossaire_fourni):
    """Version 0.15 : 381 des 1 000 entrées complètes reçoivent 550 synonymes, en français et en arabe.

    Ce sont d'autres noms de la même chose (« acquéreur », « charia »), des formes courtes (« huissier »,
    « pourvoi »), des sigles (« OPJ », « PV ») et, en arabe, les mots d'autres pays (« كراء », « عقد الشغل »).
    Dans un texte à traduire, le synonyme d'un nom est remplacé comme ce nom.
    """
    completes = glossaire_fourni.entrees[:ENTREES_COMPLETES]
    avec = [entree for entree in completes if entree.synonymes_fr or entree.synonymes_ar]
    assert (len(avec), sum(1 for entree in avec if entree.synonymes_fr),
            sum(1 for entree in avec if entree.synonymes_ar)) == ENTREES_COMPLETES_AVEC_SYNONYMES
    assert sum(len(entree.synonymes_fr) + len(entree.synonymes_ar) for entree in completes) == 271 + 427
    # Un synonyme n'est ni le terme, ni son pluriel, ni un synonyme déjà donné.
    porteurs = {}
    for entree in glossaire_fourni.entrees:
        for langue in (FR, AR):
            for forme in (*entree.formes(langue), *entree.synonymes(langue)):
                porteurs.setdefault((langue, cle_souple(forme)), set()).add(entree.numero)
    partages = []
    for entree in completes:
        for langue in (FR, AR):
            formes = {cle_souple(forme) for forme in entree.formes(langue)}
            synonymes = [cle_souple(synonyme) for synonyme in entree.synonymes(langue)]
            assert len(synonymes) == len(set(synonymes)) and not formes & set(synonymes), entree.terme_fr
            # Il n'appartient qu'à une entrée : sinon la recherche de ce mot, et la traduction d'un texte,
            # hésiteraient entre deux fiches. Les douze cas connus sont plus anciens.
            partages += [(entree.terme_fr, synonyme) for synonyme in entree.synonymes(langue)
                         if porteurs[langue, cle_souple(synonyme)] != {entree.numero}]
    assert partages == SYNONYMES_PARTAGES
    # La recherche d'un synonyme ouvre la fiche de son terme, dans les deux langues.
    for langue, synonyme, terme in [
            (FR, "huissier", "huissier de justice"), (FR, "charia", "droit musulman"), (FR, "acquéreur", "acheteur"),
            (FR, "opj", "officier de police judiciaire"), (FR, "mise en examen", "inculpation"),
            (FR, "pacta sunt servanda", "force obligatoire du contrat"),
            (AR, "كراء", "bail"), (AR, "عقد الشغل", "contrat de travail"), (AR, "كاتب عدل", "notaire"),
            (AR, "الحراسة النظرية", "garde à vue"), (AR, "مذكرة توقيف", "mandat d'arrêt")]:
        assert glossaire_fourni.chercher(synonyme, langue)[0].terme_fr == terme, synonyme
    # Des synonymes ont été écartés après les essais. « JO » et « AG » : deux lettres, par lesquelles beaucoup de
    # termes commencent. « الجمارك » : « قانون الجمارك » n'est pas la loi de l'administration des douanes.
    # « résolution du contrat », « حق الشفعة » : les deux noms se traduisaient déjà un par un.
    for terme, langue, ecarte in [
            ("Journal officiel", FR, "JO"), ("assemblée générale", FR, "AG"),
            ("administration des douanes", AR, "الجمارك"), ("résolution", FR, "résolution du contrat"),
            ("préemption", AR, "حق الشفعة")]:
        entrees = [entree for entree in completes if entree.terme_fr == terme]
        assert entrees and all(ecarte not in entree.synonymes(langue) for entree in entrees), ecarte


def test_les_phrases_d_exemple(glossaire_fourni):
    """Chaque entrée complète a sa phrase d'exemple. Une phrase « à vérifier » est courte et emploie le terme.

    Les phrases des termes seuls (versions 0.11, 0.12 et 0.14) sont du nombre : un adjectif y est accordé, un
    verbe y est au passé.

    Dans la version 0.5, 969 phrases sur 1 002 portent la mention « à vérifier » : elles ont été rédigées pour
    le glossaire. Le test ne compte pas ces phrases : leur nombre baisse à mesure que le glossaire est relu
    et que leur source est écrite dans la colonne ``source_contexte``.
    """
    exemples = [(entree, contexte) for entree in glossaire_fourni.entrees for contexte in entree.contextes]
    assert len(exemples) >= ENTREES_COMPLETES
    assert all(entree.contextes for entree in glossaire_fourni.entrees[:ENTREES_COMPLETES])
    a_verifier = [(entree, contexte) for entree, contexte in exemples if contexte.a_verifier]
    for entree, contexte in a_verifier:
        nom = f"n° {entree.numero} : {entree.terme_fr}"
        # Une phrase courte, qui commence par une majuscule ou un nombre et finit par un point.
        for phrase in (contexte.fr, contexte.ar):
            assert len(phrase) <= 170 and phrase.endswith(".") and phrase == phrase.strip() and "  " not in phrase, nom
        assert contexte.fr[0].isupper() or contexte.fr[0].isdigit(), nom
        # Elle emploie le terme dans les deux langues : l'application l'y met en évidence.
        assert positions_du_terme(contexte.fr, entree, FR), (nom, contexte.fr)
        assert positions_du_terme(contexte.ar, entree, AR), (nom, contexte.ar)
    # Une entrée n'a qu'une phrase à vérifier : les entrées qui ont deux exemples citent un texte.
    assert len({entree.numero for entree, _ in a_verifier}) == len(a_verifier)


def test_une_phrase_redigee_ne_sert_qu_une_fois(glossaire_fourni):
    """Une phrase du texte identique à un exemple reçoit sa traduction : une phrase rédigée n'a donc qu'un emploi."""
    for langue in (FR, AR):
        vues: dict[str, tuple[str, bool]] = {}
        for entree in glossaire_fourni.entrees:
            for contexte in entree.contextes:
                cle = cle_phrase(contexte.texte(langue))
                if cle in vues:
                    # Seul un article du Code civil est cité dans plusieurs entrées.
                    assert not contexte.a_verifier and not vues[cle][1], (langue, entree.terme_fr, vues[cle][0])
                vues[cle] = (entree.terme_fr, contexte.a_verifier)


def test_aucun_couple_de_termes_n_est_repete(glossaire_fourni):
    couples = Counter((cle_souple(entree.terme_fr), cle_stricte(entree.terme_ar))
                      for entree in glossaire_fourni.entrees)
    assert [couple for couple, nombre in couples.items() if nombre > 1] == []


def test_les_termes_associes_sont_des_entrees(glossaire_fourni):
    """Les puces « Termes associés » ouvrent une fiche : chaque terme associé a son entrée."""
    absents = {terme for entree in glossaire_fourni.entrees for terme in entree.termes_associes
               if glossaire_fourni.par_terme(terme, FR) is None}
    assert absents == set()


def test_les_homonymes(glossaire_fourni):
    """Formes qui désignent plusieurs noms : la traduction d'un texte choisit d'après le contexte.

    Ces homonymes se trouvent tous parmi les 1 000 entrées complètes : un nom seul n'en ajoute aucun.
    """
    def homonymes(langue):
        return {entree.terme(langue) for entree in glossaire_fourni.entrees
                if sum(se_remplace_dans_un_texte(autre)
                       for autre in glossaire_fourni.homonymes(entree, langue)) > 1}

    assert homonymes(FR) == {"action", "auteur", "droit", "majorité"}
    assert homonymes(AR) == {"القانون المدني", "تأمين", "حكم", "دين", "شريك", "عرف", "قانون", "قرار", "كفالة",
                             "ولاية"}
    # Un verbe ou un adjectif peut s'écrire comme un nom : l'écran « Terme » propose alors les deux fiches.
    juger = glossaire_fourni.par_terme("juger", FR)
    assert [(autre.terme_fr, autre.categorie_fr) for autre in glossaire_fourni.homonymes(juger, AR)] == [
        ("disposition", "nom féminin"), ("jugement", "nom masculin"), ("juger", "verbe")]
    assert glossaire_fourni.libelle(juger, AR) == "حكم (juger)"


def test_les_termes_au_pluriel_sont_signales(glossaire_fourni):
    """« biens », « droits de l'homme »… : la catégorie contient « pluriel », pour l'article « les »."""
    complets = glossaire_fourni.entrees[:ENTREES_COMPLETES]
    pluriels = {entree.terme_fr for entree in complets if "pluriel" in entree.categorie_fr}
    assert len(pluriels) == 24
    assert {"biens", "dépens", "arrhes", "droits de l'homme", "libertés fondamentales"} <= pluriels
    assert all(terme.split()[0].endswith("s") for terme in pluriels)
    # Parmi les termes seuls aussi, un terme noté au pluriel commence par un mot au pluriel (« travaux publics »).
    seuls = {entree.terme_fr for entree in glossaire_fourni.entrees[ENTREES_COMPLETES:]
             if "pluriel" in entree.categorie_fr}
    assert all(terme.split()[0].endswith(("s", "x")) for terme in seuls), sorted(seuls)


# ------------------------------------------------------------------ recherche
#: Nombre d'entrées dont le terme contient « contrat », sans compter « contrat » lui-même.
EXPRESSIONS_AVEC_CONTRAT = 69


def test_recherche_dans_le_glossaire_fourni(glossaire_fourni):
    contrats = [entree.terme_fr for entree in glossaire_fourni.chercher("contrat", FR)]
    assert len(contrats) == EXPRESSIONS_AVEC_CONTRAT + 1
    assert contrats[:3] == ["contrat", "contrat-type", "contrat réel"]  # le terme, puis les plus courts
    assert {"contrat de bail", "contrat de vente", "contrat-cadre", "formation du contrat"} <= set(contrats)
    assert glossaire_fourni.chercher("عقد", AR)[0].terme_fr == "contrat"
    # Un synonyme passe avant les expressions qui commencent par lui : son entrée donne l'équivalent du mot cherché.
    prejudices = [entree.terme_fr for entree in glossaire_fourni.chercher("préjudice", FR)]
    assert prejudices[:2] == ["dommage", "préjudice futur"]
    assert prejudices[-2:] == ["réparer le préjudice", "divorce pour préjudice"]
    assert [entree.terme_ar for entree in glossaire_fourni.chercher("droit", FR)[:2]] == ["حق", "قانون"]
    assert [entree.terme_fr for entree in glossaire_fourni.propositions("contart", FR)] == ["contrat", "constat",
                                                                                           "constater"]
    assert glossaire_fourni.par_terme("procès-verbaux", FR).terme_ar == "محضر"
    assert glossaire_fourni.par_terme("المحاضر", AR).terme_fr == "procès-verbal"


# ------------------------------------------------------------------ traduction d'un texte
@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("Le procureur de la République exerce l'action publique devant le tribunal criminel.",
         "[وكيل الجمهورية] {exerce} [الدعوى العمومية] {devant} [محكمة الجنايات]."),
        ("Les droits de l'homme et les libertés fondamentales sont garantis par la Constitution.",
         "[حقوق الإنسان] {et} [الحريات الأساسية] {sont} {garantis} {par} [الدستور]."),
        ("Le créancier demande la saisie des biens meubles du débiteur.",
         "[الدائن] [طلب] [حجز] [منقولات] [المدين]."),
        ("Les fonds de commerce et les permis de construire.", "[المحلات التجارية] {et} [رخص البناء]."),
        # « cours » : pluriel de « cour » après « les », mot ordinaire après « au ».
        ("Les cours et les tribunaux rendent la justice.", "[المجالس القضائية] {et} [المحاكم] {rendent} [العدل]."),
        ("Au cours de l'audience, le juge entend les parties.",
         "{Au} {cours} {de} [الجلسة]، [القاضي] {entend} [الأطراف]."),
        # Les accents comptent : « condamne » n'est pas « condamné », ni « causé » « cause ».
        ("Le tribunal condamne le défendeur à réparer le dommage causé.",
         "[المحكمة] {condamne} [المدعى عليه] {à} {réparer} [الضرر] {causé}."),
        ("Le condamné et l'assuré ; la cause du contrat.", "[المحكوم عليه] {et} [المؤمن له]؛ [سبب العقد]."),
        # Une majuscule peut ne pas porter son accent.
        ("L'Etat garantit la propriété.", "[الدولة] {garantit} [الملكية]."),
        # Deux expressions qui se suivent : « principe de légalité » puis « légalité des délits et des peines »,
        # « délai d'exécution » puis « exécution du contrat » puis « contrat de vente ».
        ("Le principe de légalité des délits et des peines s'impose au juge.",
         "[مبدأ] [شرعية الجرائم والعقوبات] {s'}{impose} {au} [القاضي]."),
        ("Le principe de légalité soumet l'administration à la loi.",
         "[مبدأ المشروعية] {soumet} [الإدارة] {à} [القانون]."),
        ("Le délai d'exécution du contrat de vente est dépassé.", "[أجل] [تنفيذ] [عقد البيع] {est} {dépassé}."),
        ("Le wali veille au maintien de l'ordre public.", "[الوالي] {veille} {au} [حفظ النظام العام]."),
        # « nomination » est donné comme synonyme de « désignation » (تعيين).
        ("La nomination des fonctionnaires et la désignation d'un expert.",
         "[تعيين] [الموظفون] {et} [التعيين] {d'}[خبير]."),
        # Version 0.15, les synonymes des entrées complètes : une forme courte (« huissier »), un autre nom
        # (« acquéreur », « charia », « municipalité »), des sigles (« OPJ », « PV »).
        ("L'huissier signifie le jugement à l'acquéreur.", "[المحضر القضائي] {signifie} [الحكم] {à} [المشتري]."),
        ("La charia et la municipalité.", "[الشريعة الإسلامية] {et} [البلدية]."),
        ("L'OPJ rédige le PV de la garde à vue.", "[ضابط الشرطة القضائية] {rédige} [محضر] [التوقيف للنظر]."),
        # « résolution du contrat » n'a pas été donné comme synonyme de « résolution » : les deux noms se
        # traduisaient déjà un par un, et le synonyme aurait fait perdre « العقد ».
        ("La résolution du contrat est prononcée par le juge.", "[فسخ] [العقد] {est} {prononcée} {par} [القاضي]."),
        # Le nom complet du Journal officiel compte neuf mots : plus qu'une expression du glossaire n'en lit. Un
        # synonyme plus court en aurait avalé le début, et laissé « démocratique et populaire » seuls.
        ("Le Journal officiel de la République algérienne démocratique et populaire.",
         "[الجريدة الرسمية] [للجمهورية] {algérienne} {démocratique} {et} {populaire}."),
    ],
)
def test_du_francais_vers_l_arabe(traducteur, texte, attendu):
    assert balise(traducteur.traduire(texte, FR)) == attendu


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("يباشر وكيل الجمهورية الدعوى العمومية أمام محكمة الجنايات.",
         "{يباشر} [le procureur de la République] [l’action publique] {أمام} [le tribunal criminel]."),
        ("الحريات الأساسية وحقوق الإنسان مضمونة.",
         "[Les libertés fondamentales] {و} [les droits de l'homme] {مضمونة}."),
        ("قضت المحكمة العليا بنقض القرار.", "{قضت} [la Cour suprême] {بـ} [la cassation] [de l’arrêt]."),
        ("شركة المساهمة وشركات المساهمة والأسهم.",
         "[La société par actions] {و} [les sociétés par actions] {و} [les actions]."),
        # Des mots à double sens que des locutions gardent entiers : « حيز التنفيذ » (en vigueur) n'est pas
        # « l'exécution », « من طرف » (par) n'est pas « la partie », ni « من أجل » (pour) « le délai ».
        ("يدخل القانون حيز التنفيذ بعد نشره.", "{يدخل} [la loi] {حيز} {التنفيذ} {بعد} [sa publication]."),
        ("يعين الخبير من طرف القاضي من أجل تقييم الضرر.",
         "{يعين} [l’expert] {من} {طرف} [le juge] {من} {أجل} [l’évaluation] [du dommage]."),
        # « بحرية » : « maritime », ou « librement ». Le glossaire n'a que le pluriel « حريات » (libertés), pour
        # ne pas lire « ب + حرية » dans « عمارة بحرية » (bâtiment de mer).
        ("عمارة بحرية مخصصة للملاحة البحرية.", "{عمارة} {بحرية} {مخصصة} {لـ} [la navigation maritime]."),
        ("تعيين القضاة وحرياتهم.", "[La désignation] [des juges] {و} [leurs libertés]."),
        # « ديون الدولة » : les dettes de l'État. Aucune expression ne lit ici « دين » comme la religion.
        ("ارتفعت ديون الدولة.", "{ارتفعت} [les dettes] [de l’État]."),
        # Deux expressions qui se suivent : « حكم الطلاق » puis « طلاق بالتراضي ».
        ("صدر حكم الطلاق بالتراضي.", "{صدر} [le jugement] [du divorce par consentement mutuel]."),
        ("يحدد مكتب المجلس الشعبي الوطني جدول الأعمال.",
         "{يحدد} [le bureau] [de l’Assemblée populaire nationale] [l’ordre du jour]."),
        # Version 0.15 : les mots d'autres pays arabes sont donnés comme synonymes (« عقد الشغل », « عقد الكراء »,
        # « الحراسة النظرية », « مذكرة توقيف », « كاتب عدل », « مفوض قضائي »).
        ("عقد الشغل وعقد الكراء.", "[Le contrat de travail] {و} [le contrat de bail]."),
        ("الحراسة النظرية ومذكرة التوقيف.", "[La garde à vue] {و} [le mandat d'arrêt]."),
        # « huissier » a un « h » muet (« l'huissier »), « huis clos » un « h » aspiré (« le huis clos »).
        ("حضر كاتب العدل والمفوض القضائي.", "{حضر} [le notaire] {و} [l’huissier de justice]."),
        ("أتعاب المحضر القضائي.", "[Les honoraires] [de l’huissier de justice]."),
        ("تنعقد الجلسة السرية.", "{تنعقد} [le huis clos]."),
        # Le nom arabe complet du Journal officiel compte six mots : il est donné comme synonyme.
        ("ينشر القانون في الجريدة الرسمية للجمهورية الجزائرية الديمقراطية الشعبية.",
         "{ينشر} [la loi] {في} [le Journal officiel]."),
        # « الجمارك » n'a pas été donné comme synonyme de « إدارة الجمارك » : « قانون الجمارك » est un code.
        ("قانون الجمارك.", "[Loi] {الجمارك}."),
    ],
)
def test_de_l_arabe_vers_le_francais(traducteur, texte, attendu):
    assert balise(traducteur.traduire(texte, AR)) == attendu


@pytest.mark.parametrize(
    ("texte", "langue", "terme", "equivalent"),
    [
        ("L'auteur de l'infraction est puni d'une amende.", FR, "auteur", "فاعل"),
        ("L'auteur de l'œuvre jouit de droits moraux.", FR, "auteur", "مؤلف"),
        ("Les actions de la société sont cotées en bourse.", FR, "action", "سهم"),
        ("الولاية جماعة إقليمية للدولة.", AR, "ولاية", "wilaya"),
        ("الولاية على القاصر لأبيه.", AR, "ولاية", "tutelle"),
    ],
)
def test_homonymes_departages_par_le_contexte(traducteur, texte, langue, terme, equivalent):
    traduction = traducteur.traduire(texte, langue)
    cible = AR if langue == FR else FR
    trouve = next(detecte for detecte in traduction.termes if detecte.entree.terme(langue) == terme)
    assert trouve.entree.terme(cible) == equivalent and not trouve.incertain


def test_un_mot_courant_peut_etre_pris_pour_un_terme(traducteur):
    """Limite connue : le glossaire ne dit pas si « cause » est ici le nom ou le verbe."""
    assert balise(traducteur.traduire("Celui qui cause un dommage doit le réparer.", FR)) == (
        "{Celui} {qui} [سبب] [ضرر] {doit} {le} {réparer}.")


# ------------------------------------------------------------------ les deux écrans
pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtWidgets import QLabel  # noqa: E402
from test_interface import puces, textes  # noqa: E402

from traducteur.interface.fiche import LigneDeProvenance  # noqa: E402


@pytest.fixture
def fenetre_fournie(application, reglages, avertissements, monkeypatch):
    """La fenêtre de l'application, ouverte comme au lancement : avec le glossaire fourni."""
    from traducteur.interface import fenetre as module_fenetre

    monkeypatch.setattr(module_fenetre, "GLOSSAIRE_EXEMPLE", GLOSSAIRE_FOURNI)
    fenetre = module_fenetre.FenetrePrincipale(reglages=reglages)
    fenetre.resize(1440, 860)
    fenetre.show()
    application.processEvents()
    yield fenetre
    fenetre.close()
    fenetre.deleteLater()
    application.processEvents()


def test_ecran_terme_avec_le_glossaire_fourni(fenetre_fournie, application, avertissements):
    assert avertissements == []
    # Le glossaire est chargé à l'ouverture ; l'écran « Paramètres » le présente.
    parametres = fenetre_fournie.page_parametres
    assert parametres.nom_du_glossaire.texte_complet() == "Glossaire juridique"
    assert parametres.dossier_du_glossaire.texte_complet() == "Fourni avec l’application"
    assert parametres.taille_du_glossaire.text() == f"{nombre(NOMBRE_D_ENTREES)} entrées"
    assert fenetre_fournie.barre_etat.texte() == ""
    assert f"glossaire de {nombre(NOMBRE_D_ENTREES)} entrées" in fenetre_fournie.page_description.presentation.text()

    page = fenetre_fournie.page
    details = page.details
    # Les termes proposés à l'accueil sont pris à intervalles réguliers parmi les entrées dont l'équivalent n'est
    # pas « à vérifier » : depuis la version 0.18, ce sont les équivalents attestés dans un texte officiel. (Dans
    # les versions 0.16 et 0.17, tous les équivalents étaient à vérifier : les cinq termes étaient pris dans
    # tout le glossaire.)
    assert len(page.accueil.puces) == 5
    assert [entree.numero for entree in page._exemples()] == [1, 290, 963, 1623, 3194]
    assert all(equivalent_atteste(entree) is not None for entree in page._exemples())
    assert [puce.text() for puce in page.accueil.puces] == [entree.terme_fr for entree in page._exemples()] == [
        "contrat", "mémoire", "convention internationale", "démissionner", "emblème national"]
    page.rechercher("contrat")
    expressions = EXPRESSIONS_AVEC_CONTRAT
    assert page.barre.texte_du_resume() == f"1 terme · {expressions} expressions"
    assert fenetre_fournie.barre_etat.etat() == f"« contrat » : {expressions + 1} entrées trouvées dans le glossaire."
    assert page.fiche.colonne_terme.rang.texte_complet() == f"Entrée 1 sur {nombre(NOMBRE_D_ENTREES)}"
    # Le menu « Plus de détails » : les six cercles de « contrat » sont colorés, aucun n'est ouvert d'office.
    assert details.renseignes() == list(details.colonnes) and details.detail == ""
    assert details.etats()["expressions"] == (True, expressions)
    details.roue.boutons["expressions"].click()
    assert details.titre_du_detail.texte_complet() == "Expressions avec « contrat »"
    assert details.nombre.text() == str(expressions) and len(details.colonne_expressions.entrees()) == expressions

    # « loi organique » n'avait aucune phrase avant la version 0.5. La contextualisation affiche maintenant son
    # exemple, sous la mention « À vérifier » tant que le glossaire ne cite pas de source pour cette phrase.
    page.rechercher("loi organique")
    details.roue.boutons["contexte"].click()
    colonne = details.colonne_contexte
    exemple = colonne.emplois[0]
    assert exemple.origine == "propre" and exemple.entree.terme_fr == "loi organique"
    lignes = textes(colonne.corps)
    assert exemple.fr in lignes and exemple.ar in lignes
    assert (lignes[0] == "À vérifier") == exemple.a_verifier
    assert exemple.a_verifier or lignes[0] == exemple.source
    assert details.renseignes() == ["definition", "contexte", "ressources", "associes"]
    # « consentement » : son exemple (un article du Code civil, cité avec son numéro), puis la phrase d'une
    # autre entrée. L'étiquette de cette phrase dit d'où elle vient, si elle est à vérifier, et ouvre son entrée.
    page.rechercher("consentement")
    assert details.detail == "contexte"  # l'information choisie reste ouverte d'un terme à l'autre
    propre, autre = colonne.emplois
    assert (propre.origine, propre.a_verifier) == ("propre", False) and autre.origine != "propre"
    assert textes(colonne.corps)[0] == propre.source == "Code civil, art. 106"
    provenance, = colonne.corps.findChildren(LigneDeProvenance)
    assert provenance.lien.texte_complet == autre.provenance() and provenance.a_verifier() == autre.a_verifier
    assert ("À vérifier" in textes(colonne.corps)) == autre.a_verifier
    provenance.lien.click()
    assert page.fiche.colonne_terme.terme.terme == autre.entree.terme_fr != "consentement"

    # « droit » : deux entrées de même forme (un onglet chacune), puis les expressions et les termes proches.
    page.rechercher("droit")
    assert [onglet.text() for onglet in page.fiche.onglets.onglets] == ["Sens 1 : حق", "Sens 2 : قانون"]
    assert details.colonne_expressions.entrees()[0].terme_fr == "droit réel"
    assert details.roue.boutons["expressions"].libelle in ("Termes proches", "Proches")

    # Les suggestions pendant la saisie couvrent tout le glossaire. Un terme porté par plusieurs entrées n'est
    # proposé qu'une fois : « droit », « majorité », « action », « auteur », « récidiviste » (nom et adjectif) et
    # « en vigueur » (adjectif et adverbe).
    suggestions = page.suggestions.model().stringList()
    assert len(suggestions) == NOMBRE_D_ENTREES - 6 == len({entree.terme_fr for entree in page.glossaire.entrees})
    assert {"protégé", "protéger", "protection", "grève", "grevé", "de plein droit"} <= set(suggestions)

    # Fenêtre étroite : la fiche garde tout son contenu, et la liste des 33 expressions défile à droite de la roue.
    page.rechercher("responsabilité")
    details.choisir("expressions")
    fenetre_fournie.resize(1080, 620)
    application.processEvents()
    assert page.fiche.defilement.verticalScrollBar().maximum() == 0
    assert page.fiche.height() >= page.fiche.hauteur_du_contenu(page.fiche.width())
    assert details.height() >= details.HAUTEUR_MINIMALE
    assert len(details.colonne_expressions.entrees()) == 33
    assert details.colonne_expressions.grille.height() > details.height()  # plus haute que le panneau : elle défile


def test_les_mentions_d_une_entree_complete_avec_le_glossaire_fourni(fenetre_fournie, application):
    """Version 0.16 : l'équivalent et les synonymes d'une entrée complète portent la mention « À vérifier »."""
    page = fenetre_fournie.page
    details = page.details

    def haut_de_la_mention(colonne) -> int:
        """Hauteur, dans le menu « Plus de détails », de la première mention « À vérifier » d'une page."""
        mots = next(label for label in colonne.corps.findChildren(QLabel) if label.text() == "À vérifier")
        return mots.parentWidget().mapTo(details, QPoint(0, 0)).y()

    page.rechercher("préjudice corporel")  # un synonyme : la fiche ouverte est celle de « dommage corporel »
    application.processEvents()
    entree = page.entree
    assert (entree.numero, entree.terme_fr, entree.terme_ar) == (491, "dommage corporel", "ضرر جسماني")
    assert entree.numero <= ENTREES_COMPLETES and equivalent_atteste(entree) is None
    assert (entree.synonymes_fr, entree.synonymes_ar) == (["préjudice corporel"], ["ضرر جسدي", "ضرر بدني"])
    # Sous l'équivalent et ses deux autres équivalents : la mention, au pluriel. Avant la version 0.16, rien
    # n'était écrit ici pour une entrée complète.
    equivalent = page.fiche.colonne_equivalent
    assert textes(equivalent.corps)[-3:] == ["AUTRES ÉQUIVALENTS", "ضرر جسدي", "ضرر بدني"]
    assert equivalent.mention is not None and equivalent.mention.isVisible() and equivalent.attestation is None
    assert textes(equivalent.pied) == ["À vérifier", "· équivalents d’exemple"]
    # Dans le cercle « Synonymes » : la mention au-dessus de la puce « préjudice corporel », à la hauteur de la
    # mention d'une phrase d'exemple.
    details.choisir("synonymes")
    application.processEvents()
    assert textes(details.colonne_synonymes.corps) == ["À vérifier", "· synonyme d’exemple", "préjudice corporel"]
    hauteur = haut_de_la_mention(details.colonne_synonymes)
    details.choisir("contexte")
    application.processEvents()
    assert details.colonne_contexte.emplois[0].a_verifier
    assert haut_de_la_mention(details.colonne_contexte) == hauteur


def test_un_equivalent_atteste_avec_le_glossaire_fourni(fenetre_fournie, application):
    """Version 0.18 : la fiche d'un terme attesté cite le texte officiel et l'article, au pied de l'équivalent."""
    page = fenetre_fournie.page
    details = page.details
    equivalent = page.fiche.colonne_equivalent

    def infobulle_de(texte: str) -> str:
        """L'infobulle de l'étiquette qui porte ce texte, dans la colonne « équivalent » ou à son pied."""
        etiquette, = (label for partie in (equivalent.corps, equivalent.pied)
                      for label in partie.findChildren(QLabel) if label.text() == texte)
        return etiquette.toolTip()

    # « huissier de justice », trouvé par son synonyme : attesté dans le Code de procédure civile et administrative.
    page.rechercher("huissier")
    application.processEvents()
    entree = page.entree
    assert (entree.numero, entree.terme_fr, entree.terme_ar) == (261, "huissier de justice", "محضر قضائي")
    assert (entree.synonymes_fr, entree.synonymes_ar) == (["huissier"], ["مفوض قضائي", "عدل منفذ"])
    assert entree.source_equivalent == (
        "attesté : Code de procédure civile et administrative, art. 939 — article modifié ou ajouté par la loi "
        "n° 22-13, Journal officiel n° 48 du 17 juillet 2022")
    # Au pied de l'équivalent : « Attesté », le texte et l'article. La mention « À vérifier » n'y est plus.
    assert equivalent.mention is None and equivalent.source_de_l_equivalent is None
    assert equivalent.attestation is not None and equivalent.attestation.isVisible()
    assert textes(equivalent.pied) == ["Attesté", "· Code de procédure civile et administrative, art. 939"]
    assert equivalent.bouton_copier.isVisible()
    # L'infobulle donne la référence entière, et dit ce que la mention ne prouve pas.
    assert ("art. 939 — article modifié ou ajouté par la loi n° 22-13, Journal officiel n° 48 du 17 juillet 2022."
            in infobulle_de("Attesté"))
    assert "pas une preuve" in infobulle_de("Attesté") and "personne ne l’a relu" in infobulle_de("Attesté")
    # Les deux autres équivalents ne sont pas attestés : leur titre le dit.
    assert textes(equivalent.corps)[-3:] == ["AUTRES · À VÉRIFIER", "مفوض قضائي", "عدل منفذ"]
    assert "Seul l’équivalent écrit en grand est attesté" in infobulle_de("AUTRES · À VÉRIFIER")
    # Le synonyme non plus : il garde la mention « À vérifier », avec un autre détail.
    details.choisir("synonymes")
    application.processEvents()
    assert textes(details.colonne_synonymes.corps) == ["À vérifier", "· synonyme non attesté", "huissier"]

    # « contrat » : son équivalent est attesté dans la loi sur les marchés publics ; sa définition cite le Code
    # civil ; son autre équivalent et ses deux synonymes restent à vérifier.
    page.rechercher("contrat")
    application.processEvents()
    assert page.entree.numero == 1 and page.entree.synonymes_ar == ["اتفاق"]
    assert textes(equivalent.pied) == ["Attesté", "· Loi n° 23-12 sur les marchés publics, art. 31"]
    assert "AUTRE · À VÉRIFIER" in textes(equivalent.corps)
    assert textes(details.colonne_synonymes.corps)[:2] == ["À vérifier", "· synonymes non attestés"]
    assert page.entree.synonymes_fr == ["convention", "accord"]
    details.choisir("definition")
    assert textes(details.colonne_definition.pied) == ["Source :", "Code civil, art. 54"]
    # « loi organique » : ni autre équivalent, ni synonyme. Seule la mention du pied est écrite.
    page.rechercher("loi organique")
    application.processEvents()
    assert textes(equivalent.pied) == ["Attesté", "· Loi organique n° 22-10 sur l’organisation judiciaire, art. 1"]
    assert equivalent.titre_des_autres is None and details.etats()["synonymes"] == (False, 0)
    # De l'arabe vers le français, la même attestation : elle porte sur le couple, pas sur un sens de traduction.
    page.rechercher("محضر قضائي")
    application.processEvents()
    assert page.source == AR and page.entree.numero == 261
    assert textes(equivalent.pied) == ["Attesté", "· Code de procédure civile et administrative, art. 939"]
    assert textes(equivalent.corps)[-2:] == ["AUTRE · À VÉRIFIER", "huissier"]

    # Fenêtre étroite : le nom du texte est abrégé, le numéro de l'article reste lisible, et l'infobulle de
    # l'étiquette donne le lieu entier.
    lieu = equivalent.attestation.lieu
    assert lieu.texte_complet() == "· Code de procédure civile et administrative, art. 939"
    fenetre_fournie.resize(900, 600)
    application.processEvents()
    assert lieu.text() in ("· Code de procédure civile…, art. 939", "· Code de procédure…, art. 939",
                           "· Code…, art. 939", "· art. 939")
    assert "Code de procédure civile et administrative, art. 939" in lieu.toolTip()


def test_la_fiche_d_un_terme_seul_avec_le_glossaire_fourni(fenetre_fournie, application):
    """Un des 4 000 termes seuls : la fiche donne l'équivalent, attesté ou « à vérifier » ; le menu donne le reste."""
    page = fenetre_fournie.page
    details = page.details
    page.rechercher("protege")  # saisi sans accent
    application.processEvents()
    entree = page.entree
    assert entree.terme_fr == "protégé" and entree.numero > ENTREES_COMPLETES
    assert entree.definition_fr and entree.definition_ar and len(entree.contextes) == 1
    # La fiche : le terme, son équivalent et, au pied de l'équivalent, sa mention. Depuis la version 0.18,
    # « protégé = محمي » est attesté : l'article 71 de la Constitution écrit « protégés » et « محمية ».
    assert textes(page.fiche.colonne_terme.corps)[:2] == ["FRANÇAIS · SOURCE", "protégé"]
    assert page.fiche.colonne_equivalent.terme.terme == entree.terme_ar
    assert textes(page.fiche.colonne_equivalent.pied) == ["Attesté", "· Constitution, art. 71"]
    # L'arabe « مصون » est donné à côté de l'équivalent : il n'est pas attesté, son titre le dit.
    assert textes(page.fiche.colonne_equivalent.corps)[-2:] == ["AUTRE · À VÉRIFIER", "مصون"]
    # Depuis la version 0.13, le terme a sa définition : le cercle « Définition » est coloré, et la définition
    # s'affiche dans les deux langues. Au pied, la mention « À vérifier » dit que c'est une définition d'exemple.
    etats = details.etats()
    assert etats["definition"] == (True, 0) and "definition" in details.renseignes()
    details.roue.boutons["definition"].click()
    assert textes(details.colonne_definition.corps) == [
        "FRANÇAIS", entree.definition_fr, "العربية", entree.definition_ar]
    assert textes(details.colonne_definition.pied) == ["À vérifier", "· définition d’exemple"]
    # Ses synonymes : deux en français ; l'arabe « مصون » est donné à côté de l'équivalent. « préservé » n'a pas
    # d'entrée : sa puce est grise. « sauvegardé » s'écrit, aux accents près, comme le nom « sauvegarde » : sa
    # puce est bleue, et un clic ouvre cette entrée. Au-dessus des puces, la mention « À vérifier » (version 0.16) :
    # les synonymes d'un terme attesté ne sont pas attestés (version 0.18).
    assert etats["synonymes"] == (True, 2) and entree.synonymes_fr == ["préservé", "sauvegardé"]
    details.roue.boutons["synonymes"].click()
    assert textes(details.colonne_synonymes.corps) == ["À vérifier", "· synonymes non attestés", "préservé"]
    assert puces(details.colonne_synonymes.corps) == ["sauvegardé"]
    assert "مصون" in textes(page.fiche.colonne_equivalent.corps)
    # Chaque terme seul a sa définition, y compris les noms des domaines du droit. Un nom se trouve aussi par son
    # synonyme : « biodiversité », saisi sans accent, ouvre la fiche de « diversité biologique ». Depuis la version
    # 0.14, elle a aussi sa phrase d'exemple, comme toutes les entrées : le cercle « Contextualisation » est coloré.
    assert all(element.definition_fr and element.definition_ar for element in page.glossaire.entrees)
    assert all(element.contextes for element in page.glossaire.entrees)
    page.rechercher("biodiversite")
    application.processEvents()
    nom = page.entree
    assert nom.terme_fr == "diversité biologique" and nom.numero > ENTREES_COMPLETES
    assert [(contexte.fr, contexte.ar) for contexte in nom.contextes] == [
        ("La forêt de cèdres abrite une riche diversité biologique.", "تؤوي غابة الأرز تنوعا بيولوجيا غنيا.")]
    assert details.etats()["contexte"][0] and "contexte" in details.renseignes()
    assert (nom.synonymes_fr, nom.synonymes_ar) == (["biodiversité"], ["تنوع حيوي", "تنوع أحيائي"])
    assert details.etats()["definition"] == (True, 0) and "definition" in details.renseignes()
    assert textes(page.fiche.colonne_equivalent.pied) == ["À vérifier", "· équivalents d’exemple"]
    details.roue.boutons["definition"].click()
    assert textes(details.colonne_definition.corps) == [
        "FRANÇAIS", "Variété des animaux, des plantes et des milieux naturels d’une région.",
        "العربية", "تعدد الحيوانات والنباتات والأوساط الطبيعية في منطقة."]
    assert textes(details.colonne_definition.pied) == ["À vérifier", "· définition d’exemple"]
    page.rechercher("protege")
    application.processEvents()
    etats = details.etats()
    # Depuis la version 0.11, le terme a sa phrase d'exemple : le cercle « Contextualisation » est coloré. La
    # phrase porte la mention « À vérifier », et l'adjectif y est mis en évidence, accordé ou non.
    assert etats["contexte"][0] and "contexte" in details.renseignes()
    details.roue.boutons["contexte"].click()
    colonne = details.colonne_contexte
    exemple = colonne.emplois[0]
    assert exemple.origine == "propre" and exemple.a_verifier
    lignes = textes(colonne.corps)
    assert lignes[0] == "À vérifier" and exemple.fr in lignes and exemple.ar in lignes
    assert "protégé" in exemple.fr and "محمي" in exemple.ar
    # Un verbe : la phrase l'emploie au passé, « a abrogé » et « ألغى » ; les deux formes sont mises en évidence.
    page.rechercher("abroger")
    assert page.entree.terme_fr == "abroger" and details.detail == "contexte"
    abroger = colonne.emplois[0]
    assert abroger.origine == "propre" and "a abrogé" in abroger.fr and abroger.ar.startswith("ألغى ")
    riches = [label.text() for label in colonne.corps.findChildren(QLabel) if "font-weight" in label.text()]
    assert any(">abrogé</span>" in texte for texte in riches) and any(">ألغى</span>" in texte for texte in riches)
    # Un terme absent du glossaire : la première entrée trouvée est affichée, et la liste des autres s'ouvre.
    details.bouton_fermer.click()
    page.rechercher("magistrat")
    assert page.entree.terme_fr != "magistrat" and "magistrat" in page.entree.terme_fr
    assert details.detail == "expressions"
    assert details.titre_du_detail.texte_complet() == "Autres résultats pour « magistrat »"


def test_ecran_texte_avec_le_glossaire_fourni(fenetre_fournie, application):
    from traducteur.interface.fenetre import MODE_TERME, MODE_TEXTE

    fenetre_fournie.definir_mode(MODE_TEXTE)
    page = fenetre_fournie.page_texte
    page.inserer_un_exemple()
    page.traduire()
    application.processEvents()
    traduction = page.traduction
    # Les quatre phrases du Code civil viennent des exemples du glossaire ; la cinquième est traduite mot à mot.
    assert traduction.phrases_attestees == 4 and (traduction.mots, traduction.mots_reconnus) == (84, 83)
    assert [terme.entree.terme_fr for terme in traduction.termes] == [
        "contrat", "loi", "partie", "consentement", "cause", "bonne foi", "contractant", "usage", "équité",
        "obligation", "nullité", "contrat de vente", "acheteur"]
    assert traduction.texte.endswith("بطلان عقد البيع protège المشتري.")
    # L'écran en rend compte : état de la traduction, une case par terme, barre d'état.
    assert page.badge.texte() == "Traduction partielle · 83 mots sur 84 trouvés"
    cases = page.termes.cellules
    assert page.termes.nombre.text() == "13" and len(cases) == 13
    assert [case.entree for case in cases] == [terme.entree for terme in traduction.termes]
    assert cases[0].text() == "contrat — عقد"
    # Ces treize termes sont des entrées complètes. Depuis la version 0.16, leur équivalent est signalé « à
    # vérifier », comme celui d'un terme seul. Depuis la version 0.18, neuf d'entre eux sont attestés : l'infobulle
    # de chaque case dit l'un ou l'autre, avec le texte officiel et l'article.
    for case in cases:
        assert case.a_verifier != bool(case.atteste), case.text()
        assert ("Équivalent à vérifier : il n’est repris d’aucune source citée." in case.toolTip()) == case.a_verifier
        assert (f"Équivalent attesté : {case.atteste}." in case.toolTip()) == bool(case.atteste)
    assert [case.entree.terme_fr for case in cases if case.a_verifier] == [
        "consentement", "usage", "équité", "contrat de vente"]
    assert cases[0].atteste == "Loi n° 23-12 sur les marchés publics, art. 31"
    assert cases[0].accessibleDescription().endswith("Équivalent attesté")
    assert fenetre_fournie.barre_etat.etat() == "Traduction : 83 mots sur 84 trouvés dans le glossaire."
    # Un clic sur une case ouvre la fiche du terme : sa définition, ses exemples et ses références y sont.
    for case in (cases[0], cases[4], cases[-1]):
        case.click()
        assert fenetre_fournie.mode == MODE_TERME and fenetre_fournie.page.entree is case.entree
        etats = fenetre_fournie.page.details.etats()
        assert etats["definition"][0] and etats["contexte"][0] and etats["ressources"][0], case.text()
        assert etats["ressources"][1] == len(case.entree.ressources)
        fenetre_fournie.bouton_retour.click()
        assert fenetre_fournie.mode == MODE_TEXTE and page.traduction is traduction
