import json
from pathlib import Path
import sys


def find_latest_jobs_json(out_dir: Path) -> Path:
    files = sorted(out_dir.glob("jobs_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def build_html(jobs):
    # Escape JSON and embed
    data_json = json.dumps(jobs)
    html = """
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>JobHunterAI - Viewer</title>
  <style>
    body{{font-family:Arial, Helvetica, sans-serif; padding:20px}}
    table{{border-collapse:collapse; width:100%}}
    th,td{{border:1px solid #ddd; padding:8px; font-size:14px}}
    th{{background:#f4f4f4}}
    tr:nth-child(even){{background:#fbfbfb}}
    .search{{margin-bottom:12px}}
    .desc{{max-width:400px; white-space:pre-wrap}}
    .controls{{margin-bottom:12px}}
  </style>
</head>
<body>
  <h2>JobHunterAI — Visualizador de Vagas</h2>
  <div class="controls">
    <input id="q" class="search" placeholder="Pesquisar título, empresa ou localidade" style="width:60%" />
    <button id="btnSearch">Pesquisar</button>
    <button id="btnReset">Limpar</button>
    <span id="stats" style="margin-left:12px"></span>
  </div>
  <div id="tablewrap"></div>

  <script id="data" type="application/json">__DATA_JSON__</script>
  <script>
    const jobs = JSON.parse(document.getElementById('data').textContent || '[]');
    const pageSize = 20;
    let filtered = jobs.slice();
    let page = 1;

    function render(){{
      const start = (page-1)*pageSize;
      const pageItems = filtered.slice(start, start+pageSize);
      const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
      const stats = `${{filtered.length}} vagas — página ${{page}} / ${{totalPages}}`;
      document.getElementById('stats').textContent = stats;

      let html = `<table><thead><tr><th>Título</th><th>Empresa</th><th>Local</th><th>Tipo</th><th>Fonte</th><th>Descrição</th></tr></thead><tbody>`;
      for (const j of pageItems) {{
        const title = j.title || '';
        const url = j.url || '#';
        const company = j.company || '';
        const loc = j.location || '';
        const type = j.job_type || '';
        const src = j.source || '';
        const desc = (j.description || '').substring(0, 300);
        html += `<tr><td><a href="${{url}}" target="_blank">${{escapeHtml(title)}}</a></td><td>${{escapeHtml(company)}}</td><td>${{escapeHtml(loc)}}</td><td>${{escapeHtml(type)}}</td><td>${{escapeHtml(src)}}</td><td class="desc">${{escapeHtml(desc)}}</td></tr>`;
      }}
      html += `</tbody></table>`;

      // pagination controls
      html += '<div style="margin-top:8px">';
      if (page>1) html += `<button onclick="goPage(${page-1})">Anterior</button>`;
      if (page<totalPages) html += ` <button onclick="goPage(${page+1})">Próxima</button>`;
      html += ` <span style="margin-left:8px">Página ${{page}} de ${{totalPages}}</span>`;
      html += '</div>';

      document.getElementById('tablewrap').innerHTML = html;
    }}

    function goPage(p){{ page = p; render(); }}

    function escapeHtml(str){{
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    }}

    function doSearch(){
      const q = document.getElementById('q').value.trim().toLowerCase();
      if(!q){ filtered = jobs.slice(); page=1; render(); return; }
      filtered = jobs.filter(j => ((j.title||'')+ ' ' + (j.company||'') + ' ' + (j.location||'')).toLowerCase().includes(q));
      page = 1; render();
    }

    document.getElementById('btnSearch').addEventListener('click', doSearch);
    document.getElementById('btnReset').addEventListener('click', () => { document.getElementById('q').value=''; doSearch(); });

    // init
    render();
  </script>
</body>
</html>
"""
    return html

    # embed JSON safely
    html = html.replace("__DATA_JSON__", data_json)


def main():
    out_dir = Path('output')
    out_dir.mkdir(exist_ok=True)
    src = find_latest_jobs_json(out_dir)
    if not src:
        print('Nenhum arquivo jobs_*.json encontrado em output/. Rode run.py primeiro.')
        sys.exit(1)

    with open(src, 'r', encoding='utf-8') as f:
        jobs = json.load(f)

    html = build_html(jobs)
    target = out_dir / 'viewer.html'
    with open(target, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f'Viewer gerado: {target}')


if __name__ == '__main__':
    main()
