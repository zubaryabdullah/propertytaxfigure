"""Rates-by-state page. Imported by build.py after its helpers are defined."""
from build import *  # noqa: F401,F403  (build.py helpers and data)

RATE_FAQS = [
 ("Which state has the highest property tax rate?", "New Jersey has the highest effective rate, about 2.11% of home value, with a median bill of $9,590 a year. Illinois is next at about 2.01%."),
 ("Which state has the lowest property tax rate?", "Hawaii has the lowest effective rate, about 0.27% of home value. Alabama is second lowest at about 0.38% and has the lowest median bill, $788 a year."),
 ("What is the average property tax rate in the US?", "The middle state has an effective rate of about 0.80% of home value. Twenty states are at 1% or more."),
 ("Which states have no property tax?", "None. All 50 states and Washington, DC tax homes, although rates in states such as Hawaii and Alabama are very low."),
 ("Why are property taxes so high in New Jersey?", "New Jersey's local governments, especially school districts, raise much of their money from property tax, and home values are high, so both the rate and the bill are the highest in the country."),
 ("Is Texas property tax high?", "Yes. Texas has the seventh-highest effective rate, about 1.49%, partly because it has no state income tax, so local services rely more on property tax."),
 ("How is an effective property tax rate calculated?", "It is the median property tax paid divided by the median value of owner-occupied homes, times 100. It shows what share of a home's value goes in tax each year."),
]


def state_table():
    rows = ''
    for x in sorted(states, key=lambda x: (x['rank'] or 99, x['state'])):
        name = f'<a href="{LIVE[x["state"]]}">{e(x["state"])}</a>' if x['state'] in LIVE else e(x['state'])
        rows += (f'<tr id="{slug(x["state"])}"><td class="n">{x["rank"] or "–"}</td><td>{name}</td><td class="n">{x["rate"]:.2f}%</td>'
                 f'<td class="n">{usd(x["tax"])}</td><td class="n">{usd(x["value"])}</td><td class="n">{x["inc_share"]:.1f}%</td></tr>')
    return ('<div class="tbl tall"><table class="sortable"><thead><tr><th class="n">Rank</th><th>State</th><th class="n">Effective rate</th>'
            '<th class="n">Median tax paid</th><th class="n">Median home value</th><th class="n">Tax as % of income</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="note">Washington, DC is shown but not ranked. Income is median household income for all households.</p>')


def state_chart():
    data = sorted(states, key=lambda x: -x['rate'])
    bh, gap, top, left, w = 11, 3, 56, 150, 520
    mx = max(x['rate'] for x in data)
    h = top + len(data) * (bh + gap) + 30
    med = US_MEDIAN_STATE_RATE
    bars = ''
    for i, x in enumerate(data):
        y = top + i * (bh + gap)
        bw = x['rate'] / mx * w
        col = '#1f4a3f' if x['rate'] >= 1 else '#9fb9ae'
        bars += (f'<text x="{left-8}" y="{y+bh-2}" text-anchor="end" font-size="11" fill="#4a5a55">{e(x["state"])}</text>'
                 f'<rect x="{left}" y="{y}" width="{bw:.1f}" height="{bh}" rx="2" fill="{col}"><title>{e(x["state"])}: {x["rate"]:.2f}%</title></rect>'
                 f'<text x="{left+bw+5:.1f}" y="{y+bh-2}" font-size="10.5" fill="#1d2a26">{x["rate"]:.2f}%</text>')
    mxp = left + med / mx * w
    svg = (f'<svg viewBox="0 0 760 {h}" role="img" aria-label="Effective property tax rate by state, highest to lowest" font-family="IBM Plex Sans, Arial, sans-serif">'
           f'<text x="0" y="20" font-size="16" font-weight="600" fill="#1d2a26">New Jersey taxes homes at nearly eight times Hawaii\'s rate</text>'
           f'<text x="0" y="40" font-size="12" fill="#6f7c78">Effective property tax rate, % of home value. Dark bars: 1% or more.</text>'
           f'{bars}<line x1="{mxp:.1f}" x2="{mxp:.1f}" y1="{top-6}" y2="{h-26}" stroke="#a07a35" stroke-dasharray="3 3"/>'
           f'<text x="{mxp+4:.1f}" y="{h-12}" font-size="11" fill="#a07a35">Middle state {med:.2f}%</text></svg>')
    return f'<figure class="map" style="margin:28px 0">{svg}<figcaption>Source: US Census Bureau, American Community Survey 2020–2024, tables B25103 and B25077.</figcaption></figure>'


SOURCES = [
    ('US Census Bureau, ACS table B25103: median real estate taxes paid', 'https://data.census.gov/table/ACSDT5Y2024.B25103'),
    ('US Census Bureau, ACS table B25077: median value of owner-occupied homes', 'https://data.census.gov/table/ACSDT5Y2024.B25077'),
    ('US Census Bureau, ACS table B19013: median household income', 'https://data.census.gov/table/ACSDT5Y2024.B19013'),
    ('Lincoln Institute of Land Policy, New report analyzes variation in effective property tax rates across US states', 'https://www.lincolninst.edu/publications/land-lines-magazine/articles/new-report-analyzes-variation-in-effective-property-tax-rates-across-us-states/'),
    ('Lincoln Institute of Land Policy, 50-State Property Tax Comparison Study (taxes paid in 2025)', 'https://www.lincolninst.edu/publications/other/50-state-property-tax-comparison-study-2025/'),
]


def build_rates():
    path = RATES_URL
    title = 'Property Tax Rates by State 2026 (All 50 States + DC)'
    desc = 'Property tax rates run from 2.11% of home value in New Jersey to 0.27% in Hawaii. See all 50 states ranked by rate, median bill and share of income.'
    items = [('Home', '/'), ('Property tax rates by state', None)]
    body = open(os.path.join(ROOT, 'content/rates-by-state.html')).read().replace('{{STATE_TABLE}}', state_table()).replace('{{STATE_CHART}}', state_chart())
    src = '<section><h2 id="sources">Sources</h2><ul class="sources">' + ''.join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in SOURCES) + '</ul></section>'
    toc = [('#table', 'Rates by state'), ('#effective-rate', 'Effective rate'), ('#highest', 'Highest states'), ('#lowest', 'Lowest states'),
           ('#why', 'Why rates differ'), ('#income', 'Share of income'), ('#regions', 'By region'), ('#faq', 'FAQs')]
    aside = ('<aside class="aside"><div class="box"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{a}">{t}</a></li>' for a, t in toc) + '</ul></div>'
             '<div class="box"><h2>Calculators</h2><ul><li><a href="/">Property tax calculator</a></li>'
             + ''.join(f'<li><a href="{u}">{e(n)}</a></li>' for n, u in LIVE.items()) + '</ul></div></aside>')
    schema = [bc_schema(items), faq_schema(RATE_FAQS), {"@context": "https://schema.org", "@type": "Article", "headline": title, "dateModified": UPDATED,
              "author": {"@type": "Person", "name": "Zubary A.", "url": SITE + "/about/"}, "publisher": {"@type": "Organization", "name": NAME}}]
    page = head(title, desc, path, schema) + HEADER + (
        f'<main class="wrap">{crumbs(items)}<h1>Property Tax Rates by State</h1>'
        '<p class="lede">All 50 states and Washington, DC ranked by effective property tax rate, typical bill and share of income.</p>'
        f'{byline()}<div class="layout"><article class="prose">{body}{faq_html(RATE_FAQS)}{src}</article>{aside}</div></main>') + FOOTER
    write(path, page)
