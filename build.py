from pathlib import Path
p=Path(__file__).resolve().parent
(p/'index.html').write_text((p/'index.template.html').read_text().replace('__LOGO__',(p/'logo.svg').read_text()).replace('__CATALOG__',(p/'catalog.json').read_text().replace('</','<\\/')),encoding='utf-8')
