def render_page(title: str, body_html: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} - CENG413 Tracker</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
  <nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
    <div class="container">
      <a class="navbar-brand" href="/">CENG413 Tracker</a>
      <div class="navbar-nav">
        <a class="nav-link" href="/projects">Projects & Epics</a>
        <a class="nav-link" href="/test-cases">Test Cases</a>
        <a class="nav-link" href="/sprints">Sprints & Board</a>
        <a class="nav-link" href="/healthz">Health</a>
      </div>
    </div>
  </nav>
  <main class="container pb-5">
    <h1 class="h3 mb-4">{title}</h1>
    {body_html}
  </main>
</body>
</html>"""