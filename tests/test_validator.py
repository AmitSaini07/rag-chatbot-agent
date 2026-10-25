from email_agent.schemas import ClientProfile, EmailRules, GeneratedEmail
from email_agent.validator import count_words, validate_email

CLIENT = ClientProfile(name="Jane Doe", company_name="Acme")
RULES = EmailRules(subject_min_words=4, subject_max_words=8, min_paragraphs=3, max_paragraphs=4,
                   forbidden_phrases=["synergy"])


def make_email(**kw):
    base = dict(subject="Ideas for Acme support automation", greeting="Hi Jane,",
                paragraphs=["Saw Acme launched a new product.", "We build agents.", "Open to a quick call?"],
                sign_off="Best,\nAarav")
    base.update(kw)
    return GeneratedEmail(**base)


def test_count_words():
    assert count_words("Hello there, it's me") == 4


def test_valid_email_passes():
    assert validate_email(make_email(), RULES, CLIENT).passed


def test_subject_too_short():
    r = validate_email(make_email(subject="Hello Acme"), RULES, CLIENT)
    assert not r.passed and "Subject" in r.issues[0]


def test_too_few_paragraphs_and_forbidden_phrase():
    r = validate_email(make_email(paragraphs=["Pure synergy for Acme."]), RULES, CLIENT)
    assert len(r.issues) == 2


def test_missing_company_and_name():
    r = validate_email(make_email(greeting="Hello,", subject="Ideas for your support automation", paragraphs=["a", "b", "c"]), RULES, CLIENT)
    assert any("greeting" in i.lower() for i in r.issues)
    assert any("company" in i.lower() for i in r.issues)
