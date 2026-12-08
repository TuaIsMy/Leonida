from leonida.search import format_result


def names(res):
    return [p["name"] for p in res.items]


def test_exact_name(index):
    res = index.search("dov'è il Test Grand Hotel?")
    assert res.kind == "match"
    assert names(res)[0] == "Test Grand Hotel"


def test_typo(index):
    assert names(index.search("test grnad hotel"))[0] == "Test Grand Hotel"
    assert names(index.search("dov'è il tst grand hotl"))[0] == "Test Grand Hotel"


def test_italian_synonym_uses_tags_and_names(index):
    res = index.search("negozio di armi")
    assert res.category == "armi"
    # per tag (#guns) e per nome (Ammu-Nation non ha il tag)
    assert {"Bullet Barn", "Ammu-Nation", "Far Guns", "Hidden Guns"} <= set(names(res))


def test_english_synonym_and_region(index):
    res = index.search("gun store in Vice City")
    assert res.category == "armi" and res.region == "Vice City"
    assert "Far Guns" not in names(res)  # e' a Port Gellhorn
    assert "Bullet Barn" in names(res)


def test_region_filter_with_sub_area(index):
    res = index.search("hotel a Vice Beach")
    assert names(res) == ["Test Grand Hotel"]


def test_nearest_only_positioned(index):
    res = index.search("il negozio di armi più vicino al Test Grand Hotel")
    assert res.kind == "nearest"
    assert res.anchor["name"] == "Test Grand Hotel"
    assert "Hidden Guns" not in names(res)  # posizione sconosciuta: esclusa
    assert names(res)[0] == "Ammu-Nation"  # (500,2500): ~707 unita' = ~1414 m
    assert round(res.distances[0]) == round(2 * (500**2 + 500**2) ** 0.5)
    assert res.distances == sorted(res.distances)


def test_nearest_preposition_variants(index):
    for q in ("benzinaio vicino al Test Grand Hotel", "benzinaio più vicino all'Ammu-Nation",
              "il benzinaio più vicino a Bullet Barn"):
        res = index.search(q)
        assert res.kind == "nearest", q
        assert names(res)[0] == "Sunny Gas", q


def test_nearest_english(index):
    res = index.search("nearest gas station to Test Grand Hotel")
    assert res.kind == "nearest" and names(res)[0] == "Sunny Gas"


def test_nearest_from_unknown_position(index):
    res = index.search("benzinaio più vicino a Hidden Guns")
    assert res.kind == "anchor_unknown"
    assert any("sconosciuta" in l for l in format_result(res))


def test_unknown_position_is_declared(index):
    res = index.search("Hidden Guns")
    line = format_result(res)[0]
    assert "posizione sconosciuta" in line


def test_extra_words_do_not_match_partial_name(index):
    # "Grand Hotel" esiste solo come parte di "Test Grand Hotel": con parole in piu'
    # che non esistono nel nome, non deve trovare nulla
    assert index.search("Royal Sunset Ocean Grand Hotel").kind == "empty"
    assert index.search("Hidden Bay Lighthouse").kind == "empty"


def test_nothing_found(index):
    assert index.search("ciao come stai").kind == "empty"
    assert index.search("").kind == "empty"
