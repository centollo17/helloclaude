"""Emails and notes like the ones people write: short, informal and with threads."""

from __future__ import annotations

from email.message import EmailMessage

import pytest
from conftest import make_eml

from style_analyzer import extraction, metrics

SHORT = [
    "Hola Marta,\n\n¿Me puedes mandar el informe antes del jueves? Te lo agradezco.\n\nUn abrazo,\nLuis",
    "Buenas Pedro,\n\nTe paso la propuesta. Si quieres, la vemos mañana.\n\nGracias,\nLuis",
    "Hola equipo,\n\nOs dejo el acta. Decidme si falta algo.\n\nAbrazos,\nLuis",
]


def test_short_emails_count():
    m = metrics.compute_metrics(SHORT)
    assert m["languages"] == {"es": 3}
    assert m["greetings"] == {"formal": 0, "neutral": 0, "friendly": 3}
    assert m["sign_offs"] == {"formal": 0, "neutral": 1, "friendly": 2}
    assert m["formality"] == {"es": "friendly"}


def test_informal_address_without_subject_pronoun():
    email_text = (
        "Te escribo porque tu factura sigue pendiente y necesito que me digas cuándo puedes "
        "enviarla. Si tienes dudas con tus datos, me llamas y lo vemos contigo sin problema."
    )
    assert metrics.compute_metrics([email_text])["formality"] == {"es": "friendly"}


@pytest.mark.parametrize(
    "greeting, sign_off, categories",
    [
        ("Estimados señores:", "Reciban un cordial saludo,", ("formal", "neutral")),
        ("Buenas noches, Ana:", "Muchas gracias,", ("neutral", "neutral")),
        ("Oi João,", "Abraços,", ("friendly", "friendly")),
        ("Prezados senhores,", "Obrigada,", ("formal", "neutral")),
        ("Hi Tom,", "Thanks,", ("friendly", "neutral")),
    ],
)
def test_common_formulas(greeting, sign_off, categories):
    m = metrics.compute_metrics([f"{greeting}\n\nTexto.\n\n{sign_off}\nLuis"])
    assert m["greetings"][categories[0]] == 1
    assert m["sign_offs"][categories[1]] == 1


def test_list_without_full_stops_is_not_a_long_sentence():
    bullets = "Pasos:\n- uno dos tres cuatro\n- cinco seis siete ocho\n- nueve diez once doce"
    m = metrics.compute_metrics([bullets])
    assert m["avg_sentence"] <= 4
    assert m["pct_list_paragraphs"] == 75.0


def test_other_language_does_not_fill_the_term_list():
    de = (
        "Sehr geehrte Frau Müller, vielen Dank für Ihre Nachricht. Wir werden den Bericht morgen "
        "an Sie schicken und uns dann bei Ihnen melden, sobald alles fertig ist."
    )
    assert metrics.compute_metrics([de, de])["jargon"] == []


def test_passwords_and_formulas_kept_out_of_terms():
    base = "Hola Ana, puedes entrar con Tigre99! en el Onboarding cuando quieras. Gracias."
    assert metrics.compute_metrics([base] * 3)["jargon"] == ["entrar", "onboarding", "quieras"]


@pytest.mark.parametrize(
    "thread",
    [
        "-----Mensaje original-----\nDe: Zurbaran\nAsunto: x\n\nTexto ajeno.",
        "El lun, 3 nov 2025 a las 10:00, Ana Zurbaran <a@y.es> escribió:\n\nTexto ajeno.",
        "El lun, 3 nov 2025 a las 10:00, Ana Zurbaran\n<a@y.es> escribió:\n> Texto ajeno.",
        "On Mon, Nov 3, 2025 at 10:00 AM Zurbaran <a@y.es> wrote:\nTexto ajeno.",
        "Em seg., 3 de nov. de 2025, Zurbaran <a@y.es> escreveu:\nTexto ajeno.",
        "De: Zurbaran <a@y.es>\nEnviado: lunes\nPara: Luis\nAsunto: x\n\nTexto ajeno.",
        "________________________________\nFrom: Zurbaran\nSent: Monday\nTo: Luis\n\nTexto ajeno.",
        "---------- Forwarded message ---------\nFrom: Zurbaran\n\nTexto ajeno.",
    ],
)
@pytest.mark.parametrize("extension", ["eml", "txt"])
def test_other_peoples_thread_is_dropped(tmp_path, thread, extension):
    body = "Hola Ana, te confirmo la cita.\n\n" + thread + "\n"
    path = tmp_path / f"a.{extension}"
    if extension == "eml":
        make_eml(path, "x", body)
    else:
        path.write_text(body, encoding="utf-8")
    text, reason = extraction.extract_text(path)
    assert reason is None
    assert "te confirmo la cita" in text
    assert "ajeno" not in text and "Zurbaran" not in text


def test_reply_below_the_quote_is_kept(tmp_path):
    path = make_eml(tmp_path / "a.eml", "x", "El lunes, Ana escribió:\n> ajeno\n\nMi respuesta.\n")
    text, _ = extraction.extract_text(path)
    assert text.strip() == "Mi respuesta."


def test_email_exported_to_txt_keeps_its_body(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("De: Luis\nPara: Ana\nAsunto: cita\n\nTe confirmo la cita.", encoding="utf-8")
    text, _ = extraction.extract_text(path)
    assert "Te confirmo la cita." in text


def test_normal_text_resembling_a_thread_is_not_cut(tmp_path):
    original = "Mi abuela escribió:\n\nDe: todo un poco.\n\nEl final del cuento."
    path = tmp_path / "a.txt"
    path.write_text(original, encoding="utf-8")
    assert extraction.extract_text(path)[0] == original


def test_html_only_eml(tmp_path):
    message = EmailMessage()
    message.set_content(
        "<html><head><style>p{color:red}</style></head><body><p>Hola Ana,</p><p>Te mando el "
        "informe.<br>Mañana hablamos.</p><blockquote><p>Texto ajeno</p></blockquote>"
        "<ul><li>uno</li></ul><script>malo()</script></body></html>",
        subtype="html",
    )
    path = tmp_path / "a.eml"
    path.write_bytes(bytes(message))
    text, reason = extraction.extract_text(path)
    assert reason is None
    assert "Hola Ana," in text and "\nMañana hablamos." in text and "- uno" in text
    for unwanted in ("ajeno", "malo", "color", "<"):
        assert unwanted not in text


@pytest.mark.parametrize(
    "attribution",
    [
        "No dia 9/11/2026, Zurbaran <a@y.pt> escreveu:",
        "A 09/11/2026 10:00, Zurbaran escreveu:",
        "Zurbaran <a@y.pt> escreveu (segunda, 9/11/2026 à(s) 10:00):",
        "Zurbaran <a@y.es> escribió:",
    ],
)
def test_more_attributions(tmp_path, attribution):
    path = make_eml(tmp_path / "a.eml", "x", f"Confirmo.\n\n{attribution}\n\nTexto ajeno.\n")
    assert extraction.extract_text(path)[0].strip() == "Confirmo."


def test_european_portuguese():
    formal = metrics.compute_metrics(
        ["Exmo. Sr. Silva,\n\nVenho por este meio enviar a V. Exa. o orçamento que nos pediu "
         "para a campanha de outono, com os prazos e os valores.\n\nCom os melhores cumprimentos,"
         "\nRita"]
    )
    assert formal["formality"] == {"pt": "formal"}
    assert formal["greetings"]["formal"] == 1
    friendly = metrics.compute_metrics(
        ["Olá Joana,\n\nPodes ver o texto que te mandei? Se queres, falamos amanhã sobre isso e "
         "também sobre o teu calendário para o mês.\n\nBeijinhos,\nRita"]
    )
    assert friendly["formality"] == {"pt": "friendly"}
    assert friendly["sign_offs"]["friendly"] == 1


def test_averages_use_prose_only():
    email_text = "Hola Ana,\n\nTe paso el acta del Sr. López de ayer por la tarde.\n\nUn abrazo,\nLuis"
    m = metrics.compute_metrics(["# Notas\n\n- uno\n- dos\n", email_text])
    assert m["avg_sentence"] == 12.0
    assert m["avg_paragraph"] == 12.0


def test_signature_is_not_a_heading():
    m = metrics.compute_metrics(["Hola Ana,\n\nTe paso el acta.\n\nUn abrazo\n\nLuis\n\nTel"])
    assert m["pct_docs_with_headings"] == 0.0
