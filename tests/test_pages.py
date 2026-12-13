from app import main, projects_routes


def test_user_text_is_escaped(monkeypatch):
    class FakeDB:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def cursor(self): return self
        def execute(self, *args): pass
        def fetchall(self): return [(1, "<script>x</script>", False)]

    monkeypatch.setattr(projects_routes, "get_connection", FakeDB)
    html = main.app.test_client().get("/projects").get_data(as_text=True)
    assert "<script>x" not in html
    assert "&lt;script&gt;x" in html
