from doxxx.core.subdomain import label_problem, on_domain


def test_ordinary_names_can_be_looked_up():
    assert label_problem("tyler") is None
    assert label_problem("my-newsletter-2") is None
    assert label_problem("demo") is None  # platform-run sites are still real sites


def test_platform_infrastructure_names_are_never_accounts():
    """www/app/status answered as accounts on six subdomain modules."""
    for name in ("www", "app", "status", "help", "api", "WWW"):
        assert "reserved" in label_problem(name)


def test_names_that_cannot_be_a_dns_label_are_rejected():
    for name in ("john.doe", "-dash", "dash-", "under_score", "a" * 64, ""):
        assert label_problem(name) == "not a valid subdomain name"


def test_on_domain_matches_the_root_and_its_subdomains_only():
    assert on_domain("ghost.org", "ghost.org", "ghost.io")
    assert on_domain("help.ghost.org.", "ghost.org")
    assert not on_domain("notghost.org", "ghost.org")
    assert not on_domain("ghost.org.evil.test", "ghost.org")
    assert not on_domain("", "ghost.org")
