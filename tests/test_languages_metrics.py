from __future__ import annotations

import pytest

from conftest import make_docx
from style_analyzer import extraction, languages, metrics

ES = (
    "La reunión de ayer fue muy útil para todos nosotros porque pudimos revisar el calendario "
    "del proyecto y decidir qué tareas son más urgentes para las próximas semanas, aunque "
    "todavía nos falta hablar con el equipo de ventas sobre los plazos."
)
EN = (
    "The meeting yesterday was very useful for all of us because we were able to review the "
    "schedule of the project and to decide which tasks are the most urgent for the next weeks, "
    "but we still have to talk with the sales team about it."
)
PT = (
    "A reunião de ontem foi muito útil para todos nós porque conseguimos rever o calendário do "
    "projeto e decidir quais são as tarefas mais urgentes para as próximas semanas, mas ainda "
    "não falamos com a equipa de vendas sobre os prazos."
)
DE = (
    "Das Treffen gestern war für uns alle sehr nützlich, weil wir den Zeitplan des Projekts "
    "prüfen und entscheiden konnten, welche Aufgaben in den nächsten Wochen besonders dringend "
    "sind, obwohl wir noch mit dem Vertrieb über die Fristen sprechen müssen und das dauert."
)

KEYS = {
    "documents", "words", "avg_sentence", "avg_paragraph", "pct_list_paragraphs",
    "pct_docs_with_headings", "docs_with_tables", "exclamations_per_1000", "emojis_per_1000",
    "languages", "formality", "greetings", "sign_offs", "jargon",
}


@pytest.mark.parametrize("text, expected", [(ES, "es"), (EN, "en"), (PT, "pt"), (DE, "other")])
def test_detect_language(text, expected):
    assert languages.detect_language(text) == expected


def test_short_text_is_other():
    assert languages.detect_language("Esto es de la casa y no hay más.") == "other"


def test_stopword_lists():
    assert set(languages.STOPWORDS) == {"es", "en", "pt"}
    assert all(len(p) >= 130 for p in languages.STOPWORDS.values())


def test_metrics_exact_keys():
    assert set(metrics.compute_metrics([ES, EN]).keys()) == KEYS


def test_no_texts():
    m = metrics.compute_metrics([])
    assert set(m) == KEYS
    assert m["documents"] == 0 and m["avg_sentence"] == 0.0 and m["jargon"] == []


def test_numeric_metrics():
    m = metrics.compute_metrics(["Uno dos tres. Cuatro cinco!\n\nSeis siete ocho 🎉"])
    assert m["words"] == 8
    assert m["avg_sentence"] == 2.7
    assert m["avg_paragraph"] == 4.0
    assert m["exclamations_per_1000"] == 125.0
    assert m["emojis_per_1000"] == 125.0
    assert m["languages"] == {"other": 1}


def test_formality_es():
    doc = (
        "Estimado Sr. López:\n\nLe escribo para confirmar que hemos recibido la documentación "
        "que usted nos envió la semana pasada y que la revisaremos con mucho cuidado antes de "
        "la próxima reunión del comité.\n\nAtentamente,\nAna"
    )
    m = metrics.compute_metrics([doc, doc])
    assert m["formality"] == {"es": "formal"}
    assert m["greetings"]["formal"] == 2
    assert m["sign_offs"]["formal"] == 2


def test_formality_en_friendly():
    doc = (
        "Hey Tom,\nI'm sure we'll be able to finish the draft before the end of the week, and "
        "it's going to be great for the whole team if we can share it with them.\n\nCheers"
    )
    m = metrics.compute_metrics([doc, doc])
    assert m["formality"] == {"en": "friendly"}
    assert m["greetings"] == {"formal": 0, "neutral": 0, "friendly": 2}
    assert m["sign_offs"] == {"formal": 0, "neutral": 0, "friendly": 2}


def test_thanks_with_exclamation_is_informal():
    assert metrics.compute_metrics([EN + " Thanks!"])["formality"] == {"en": "friendly"}


def test_no_markers_is_mixed():
    assert metrics.compute_metrics([ES])["formality"] == {"es": "mixed"}


def test_sign_off_with_signature_and_long_sentence():
    signed = ES + "\n\nKind regards,\nAna Ruiz\nDirectora"
    m = metrics.compute_metrics([signed])
    assert m["sign_offs"] == {"formal": 0, "neutral": 1, "friendly": 0}
    without_sign_off = ES + "\n\nThis is the best option that we have for the team right now"
    assert sum(metrics.compute_metrics([without_sign_off])["sign_offs"].values()) == 0


def test_lists_and_headings():
    doc = "Resumen del trabajo\n\n" + ES + "\n\n- item uno\n\n- item dos"
    m = metrics.compute_metrics([doc])
    assert m["pct_list_paragraphs"] == 50.0
    assert m["pct_docs_with_headings"] == 100.0


def test_greeting_is_not_a_heading():
    assert metrics.compute_metrics(["Hola Ana,\n\n" + ES])["pct_docs_with_headings"] == 0.0


def test_tables():
    m = metrics.compute_metrics(["| a | b |", "uno\tdos", ES])
    assert m["docs_with_tables"] == 2


def test_jargon():
    first = ES + " Revisamos el Onboarding. desconocidoxyz 2024 2024 2024"
    second = ES + " El onboarding sigue igual."
    jargon = metrics.compute_metrics([first, second])["jargon"]
    assert "onboarding" in jargon
    assert "desconocidoxyz" not in jargon
    assert "2024" not in jargon
    assert "para" not in jargon
    assert len(jargon) <= 30


def test_jargon_limit_and_no_addresses():
    terms = ES + " " + " ".join(f"termino{chr(97 + i % 26)}{i // 26}" for i in range(50))
    extra = " escribe a secreta.persona@empresaoculta.com o https://intranet.ocultisima.com/ruta"
    m = metrics.compute_metrics([terms + extra] * 3)
    assert len(m["jargon"]) == 30
    only = metrics.compute_metrics([extra] * 3)["jargon"]
    assert only == ["escribe"]


def test_other_language_has_no_formality():
    m = metrics.compute_metrics([DE, DE])
    assert m["formality"] == {}
    assert sum(m["greetings"].values()) == 0
    assert m["languages"] == {"other": 2}
    assert m["words"] > 0 and m["avg_sentence"] > 0 and m["avg_paragraph"] > 0


def test_lists_in_docx(tmp_path):
    path = make_docx(tmp_path / "a.docx", [ES, EN, "- item uno", "- item dos"])
    text, _ = extraction.extract_text(path)
    assert metrics.compute_metrics([text])["pct_list_paragraphs"] == 50.0


def test_jargon_without_identifiers():
    text = "12345678z ES9121000418450200051332 exp2024a web3 b2b2 oauth2"
    jargon = metrics.compute_metrics([text] * 3)["jargon"]
    assert sorted(jargon) == ["b2b2", "oauth2", "web3"]


def test_possessives_are_not_informal():
    letter = (
        "Dear Ms. Smith,\n\nWe have reviewed the company's proposal and the client's comments, "
        "and the board's decision will be sent to you before the end of this month.\n\n"
        "Sincerely,\nAna"
    )
    assert metrics.compute_metrics([letter])["formality"] == {"en": "formal"}


@pytest.mark.parametrize(
    "contraction",
    ["it's", "that’s", "there's", "he's", "she's", "what's", "let's", "who's", "where's",
     "here's", "I'm", "we're", "we'll", "I've", "she'd", "don't"],
)
def test_informal_contractions(contraction):
    assert metrics.compute_metrics([f"{EN} {contraction}"])["formality"] == {"en": "friendly"}


def test_long_token_without_at_sign_is_linear():
    import time

    text = ES + " " + "a" * 200_000 + " fin"
    start = time.perf_counter()
    m = metrics.compute_metrics([text])
    assert time.perf_counter() - start < 2
    assert all(len(t) <= 64 for t in m["jargon"])
