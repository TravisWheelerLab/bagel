# Sphinx configuration for the BAGEL documentation.

project = 'BAGEL'
copyright = '2021-2026, BAGEL Authors'
author = 'BAGEL Authors'

extensions = []

exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', '.gitignore']

html_theme = 'alabaster'
html_theme_options = {
    'logo': 'bagel-logo.png',
    'logo_name': True,
    'description': 'Benchmarking sequence-search tools',
    'touch_icon': 'bagel-logo.png',
    'extra_nav_links': {
        'Wheeler Lab': 'https://wheelerlab.org',
        'BAGEL on GitHub': 'https://github.com/TravisWheelerLab/bagel',
    },
}
html_static_path = ['_static']
