# PropertyTaxFigure (propertytaxfigure.com)

Static US property tax calculator site. Python generator, no dependencies.

    python3 build.py    # writes the finished site to ./dist

- `data/` — state effective rates and county medians (Census ACS, via the Tax Foundation table; county rates are recomputed as median tax ÷ median value).
- `content/` — long-form state guides (HTML fragments).
- `assets/` — CSS and calculator JavaScript.

Deploy (planned, same as CostFigure): push to `main`; GitHub Actions builds and publishes `dist` to the `deploy` branch; Hostinger auto-deploys it.
